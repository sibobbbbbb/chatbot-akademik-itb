import os
import asyncio
import aiofiles
import httpx
from datetime import datetime, timezone
from typing import Optional, Tuple

from fastapi import UploadFile, HTTPException
from sqlmodel.ext.asyncio.session import AsyncSession

from app import crud
from app.core.config import settings
from app.models.document import Document, DocumentStatus
from app.models.indexing import IndexingJob, JobStatus


class DocumentService:
    def __init__(self):
        self.http_client = httpx.AsyncClient(
            base_url=settings.CORE_AI_URL,
            timeout=httpx.Timeout(connect=10.0, read=300.0, write=60.0, pool=10.0),
        )

    # ----------------------------------------------------------------
    # Private helpers
    # ----------------------------------------------------------------


    async def _save_temp_file(self, upload_file: UploadFile, doc_id: str) -> str:
        """Persist upload to shared volume and return the path."""
        upload_dir = os.environ.get("SHARED_UPLOADS_DIR", "/app/uploads")
        os.makedirs(upload_dir, exist_ok=True)
        path = os.path.join(upload_dir, f"{doc_id}_{upload_file.filename}")
        async with aiofiles.open(path, "wb") as f:
            while chunk := await upload_file.read(1024 * 1024):
                await f.write(chunk)
        return path

    def _cleanup_file(self, path: Optional[str]) -> None:
        if path and os.path.exists(path):
            os.remove(path)

    async def _call_ai_index(
        self,
        db: AsyncSession,
        doc: Document,
        file_path: str,
        job: IndexingJob,
    ) -> None:
        """
        TL-A2 / TL-B2 — POST /index to Core AI Service (non-blocking).
        AI engine starts indexing as a background task and returns 202 immediately.
        Polls GET /api/documents/status/{id} every 3s (max 20 retries = 60s).
        Raises RuntimeError on failure or timeout so the caller can compensate.
        """
        _MAX_RETRIES = 20
        _POLL_INTERVAL = 3.0

        try:
            # 1. Update job status to EXTRACTING
            now = datetime.now(timezone.utc)
            await crud.indexing.update(
                db, db_obj=job,
                obj_in={"status": JobStatus.EXTRACTING, "progress_pct": 10.0, "started_at": now},
            )

            # 2. POST to AI engine — expects 202 Accepted
            payload = {
                "document_id": doc.id,
                "file_path": file_path,
                "document_name": doc.name,
                "document_version": doc.version or "v1",
                "year": doc.year,
                "category": doc.category,
            }
            response = await self.http_client.post("/api/documents/index", json=payload)
            if response.status_code not in (200, 202):
                response.raise_for_status()

            # 3. Poll until done / failed / timeout
            for attempt in range(_MAX_RETRIES):
                await asyncio.sleep(_POLL_INTERVAL)

                # Update progress hint so the frontend monitor looks alive
                pct = min(10.0 + (attempt + 1) * (85.0 / _MAX_RETRIES), 95.0)
                await crud.indexing.update(db, db_obj=job, obj_in={"progress_pct": round(pct, 1)})

                status_resp = await self.http_client.get(f"/api/documents/status/{doc.id}")
                status_resp.raise_for_status()
                data = status_resp.json()
                ai_status = data.get("status")

                if ai_status == "done":
                    await crud.indexing.update(
                        db, db_obj=job,
                        obj_in={
                            "status": JobStatus.DONE,
                            "progress_pct": 100.0,
                            "finished_at": datetime.now(timezone.utc),
                        },
                    )
                    return

                if ai_status == "failed":
                    raise RuntimeError(
                        f"AI engine indexing failed: {data.get('error', 'Unknown error')}"
                    )
                # "processing" — keep polling

            raise RuntimeError(
                f"Indexing timed out after {int(_MAX_RETRIES * _POLL_INTERVAL)}s. "
                "The document has been marked as FAILED — delete it and re-upload to retry."
            )

        except httpx.HTTPStatusError as e:
            try:
                detail = e.response.json().get("detail", str(e))
            except Exception:
                detail = str(e)
            raise RuntimeError(f"Indexing service returned an error: {detail}") from e
        except RuntimeError:
            raise
        except Exception as e:
            if isinstance(e, (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout)):
                raise RuntimeError(
                    "Unable to reach the indexing service. Please ensure the AI engine is running."
                ) from e
            raise RuntimeError(f"Indexing failed: {e}") from e

    async def _call_ai_delete(self, document_id: str) -> None:
        """
        TL-B4 — DELETE /api/documents/{id} embeddings from ChromaDB via Core AI.
        Raises RuntimeError on failure so the caller can compensate.
        """
        try:
            response = await self.http_client.delete(f"/api/documents/{document_id}")
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            try:
                detail = e.response.json().get("detail", str(e))
            except Exception:
                detail = str(e)
            raise RuntimeError(f"Index cleanup service returned an error: {detail}") from e
        except Exception as e:
            if isinstance(e, (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout)):
                raise RuntimeError(
                    "Unable to reach the indexing service. Please ensure the AI engine is running."
                ) from e
            raise RuntimeError(f"Failed to remove document from index: {e}") from e

    # ----------------------------------------------------------------
    # Saga A — upload_document (new document, no supersession)
    # ----------------------------------------------------------------

    async def upload_document(
        self,
        db: AsyncSession,
        upload_file: UploadFile,
        doc_in: Document,
        uploaded_by: int,
    ) -> Tuple[Document, IndexingJob]:
        """
        Saga A — Upload a brand-new document.

        TL-A1: Save file + create Document(INDEXING) + create IndexingJob(PENDING) [atomic]
        TL-A2: POST /index to Core AI (synchronous — blocks until DONE)
        TL-A3: Document status INDEXING → ACTIVE
        Compensation (TL-A2 or TL-A3 fails): Document → FAILED, job.error_msg set
        """
        temp_path: Optional[str] = None

        # ── TL-A1 ────────────────────────────────────────────────────
        try:
            temp_path = await self._save_temp_file(upload_file, doc_in.id)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")

        try:
            doc_in.uploaded_by = uploaded_by
            doc_in.status = DocumentStatus.INDEXING
            db.add(doc_in)

            job = IndexingJob(document_id=doc_in.id, status=JobStatus.PENDING)
            db.add(job)

            await db.commit()
            await db.refresh(doc_in)
            await db.refresh(job)
        except Exception as e:
            self._cleanup_file(temp_path)
            raise HTTPException(status_code=500, detail=f"TL-A1 failed: {e}")

        # ── TL-A2 ────────────────────────────────────────────────────
        try:
            await self._call_ai_index(db, doc_in, temp_path, job)
        except Exception as e:
            error = str(e)
            try:
                doc_in.status = DocumentStatus.FAILED
                db.add(doc_in)
                job.status = JobStatus.FAILED
                job.error_msg = error
                job.finished_at = datetime.now(timezone.utc)
                db.add(job)
                await db.commit()
            except Exception as comp_err:
                print(f"[SAGA A] Compensation failed: {comp_err}")
            self._cleanup_file(temp_path)
            raise HTTPException(
                status_code=502,
                detail=f"Document indexing failed. {error} The document has been marked as FAILED — delete it and re-upload to retry.",
            )

        # ── TL-A3 ────────────────────────────────────────────────────
        try:
            doc_in.status = DocumentStatus.ACTIVE
            db.add(doc_in)
            await db.commit()
            await db.refresh(doc_in)
        except Exception as e:
            error = str(e)
            try:
                doc_in.status = DocumentStatus.FAILED
                db.add(doc_in)
                job.status = JobStatus.FAILED
                job.error_msg = f"TL-A3 failed: {error}"
                job.finished_at = datetime.now(timezone.utc)
                db.add(job)
                await db.commit()
            except Exception as comp_err:
                print(f"[SAGA A] TL-A3 compensation failed: {comp_err}")
            self._cleanup_file(temp_path)
            raise HTTPException(
                status_code=500,
                detail=f"TL-A3 failed — could not activate document: {error}",
            )

        self._cleanup_file(temp_path)
        return doc_in, job

    # ----------------------------------------------------------------
    # Saga B — supersede_document (replace an existing active document)
    # ----------------------------------------------------------------

    async def supersede_document(
        self,
        db: AsyncSession,
        upload_file: UploadFile,
        doc_in: Document,
        old_doc_id: str,
        uploaded_by: int,
    ) -> Tuple[Document, IndexingJob]:
        """
        Saga B — Replace an existing ACTIVE document.

        TL-B1: Atomic — old doc → PENDING_SUPERSESSION, new doc(INDEXING) + job(PENDING)
        TL-B2: POST /index for new doc to Core AI (synchronous)
        TL-B3: Confirm IndexingJob.status == DONE
        TL-B4: DELETE old embeddings from ChromaDB
        TL-B5: Atomic — old → SUPERSEDED, new → ACTIVE
        Compensation at any failure point: old → ACTIVE, new → FAILED
        """
        # Validate old document
        old_doc = await crud.document.get_by_id(db, id=old_doc_id)
        if not old_doc:
            raise HTTPException(status_code=404, detail="Document to supersede not found.")
        if old_doc.status != DocumentStatus.ACTIVE:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Cannot supersede document with status '{old_doc.status}'. "
                    "Only ACTIVE documents can be superseded."
                ),
            )

        temp_path: Optional[str] = None

        # Save file before touching the DB
        try:
            temp_path = await self._save_temp_file(upload_file, doc_in.id)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")

        # ── TL-B1 ────────────────────────────────────────────────────
        try:
            old_doc.status = DocumentStatus.PENDING_SUPERSESSION
            db.add(old_doc)

            doc_in.uploaded_by = uploaded_by
            doc_in.status = DocumentStatus.INDEXING
            doc_in.replaces_id = old_doc_id
            db.add(doc_in)

            job = IndexingJob(document_id=doc_in.id, status=JobStatus.PENDING)
            db.add(job)

            await db.commit()
            await db.refresh(old_doc)
            await db.refresh(doc_in)
            await db.refresh(job)
        except Exception as e:
            self._cleanup_file(temp_path)
            raise HTTPException(status_code=500, detail=f"TL-B1 failed: {e}")

        # Compensation helper: old → ACTIVE, new → FAILED
        async def _compensate(reason: str) -> None:
            try:
                old_doc.status = DocumentStatus.ACTIVE
                db.add(old_doc)
                doc_in.status = DocumentStatus.FAILED
                db.add(doc_in)
                job.status = JobStatus.FAILED
                job.error_msg = reason
                job.finished_at = datetime.now(timezone.utc)
                db.add(job)
                await db.commit()
            except Exception as comp_err:
                print(f"[SAGA B] Compensation failed: {comp_err}")

        # ── TL-B2 ────────────────────────────────────────────────────
        try:
            await self._call_ai_index(db, doc_in, temp_path, job)
        except Exception as e:
            error = str(e)
            await _compensate(error)
            self._cleanup_file(temp_path)
            raise HTTPException(
                status_code=502,
                detail=f"Document indexing failed. {error} The supersession was cancelled — the original document remains active.",
            )

        # ── TL-B3 ────────────────────────────────────────────────────
        await db.refresh(job)
        if job.status != JobStatus.DONE:
            error = f"TL-B3: IndexingJob not DONE after indexing (status={job.status})"
            await _compensate(error)
            self._cleanup_file(temp_path)
            raise HTTPException(status_code=502, detail=error)

        # ── TL-B4 ────────────────────────────────────────────────────
        try:
            await self._call_ai_delete(old_doc_id)
        except Exception as e:
            error = str(e)
            await _compensate(error)
            self._cleanup_file(temp_path)
            raise HTTPException(
                status_code=502,
                detail=f"Failed to remove old document from the index. {error} The supersession was cancelled — the original document remains active.",
            )

        # ── TL-B5 ────────────────────────────────────────────────────
        try:
            old_doc.status = DocumentStatus.SUPERSEDED
            db.add(old_doc)
            doc_in.status = DocumentStatus.ACTIVE
            db.add(doc_in)
            await db.commit()
            await db.refresh(old_doc)
            await db.refresh(doc_in)
        except Exception as e:
            error = str(e)
            await _compensate(f"TL-B5 failed: {error}")
            self._cleanup_file(temp_path)
            raise HTTPException(
                status_code=500,
                detail=f"TL-B5 failed — final status update error: {error}",
            )

        self._cleanup_file(temp_path)
        return doc_in, job

    # ----------------------------------------------------------------
    # Entry point — routes to Saga A or Saga B
    # ----------------------------------------------------------------

    async def handle_upload(
        self,
        db: AsyncSession,
        upload_file: UploadFile,
        doc_in: Document,
        uploaded_by: int,
    ) -> Tuple[Document, IndexingJob]:
        """
        Route to Saga A (new document) or Saga B (supersession) based on replaces_id.
        replaces_id must be explicitly provided by the caller — no auto-detection.
        """
        if doc_in.replaces_id:
            old_doc = await crud.document.get_by_id(db, id=doc_in.replaces_id)
            if not old_doc:
                raise HTTPException(status_code=404, detail="Document to replace not found.")
            if old_doc.status != DocumentStatus.ACTIVE:
                raise HTTPException(
                    status_code=409,
                    detail=f"Cannot supersede document with status '{old_doc.status}'. Only ACTIVE documents can be superseded.",
                )
            return await self.supersede_document(
                db=db,
                upload_file=upload_file,
                doc_in=doc_in,
                old_doc_id=doc_in.replaces_id,
                uploaded_by=uploaded_by,
            )
        else:
            return await self.upload_document(
                db=db,
                upload_file=upload_file,
                doc_in=doc_in,
                uploaded_by=uploaded_by,
            )

    # ----------------------------------------------------------------
    # Other methods
    # ----------------------------------------------------------------

    async def delete_document(self, db: AsyncSession, document_id: str) -> dict:
        """Delete document from PostgreSQL; skip ChromaDB for FAILED docs."""
        doc = await crud.document.get_by_id(db, document_id)
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

        if doc.status in (
            DocumentStatus.INDEXING,
            DocumentStatus.PENDING_SUPERSESSION,
            DocumentStatus.SUPERSEDED,
        ):
            raise HTTPException(
                status_code=400,
                detail=f"Cannot delete document with status '{doc.status}'.",
            )

        if doc.status == DocumentStatus.ACTIVE:
            await self._call_ai_delete(document_id)

        await crud.document.delete(db, id=document_id)
        return {"id": document_id, "message": "Document successfully deleted"}

    async def update_metadata(
        self, db: AsyncSession, document_id: str, metadata_in: dict
    ) -> Document:
        """Update document metadata in PostgreSQL and sync relevant fields to ChromaDB."""
        doc = await crud.document.get_by_id(db, document_id)
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

        updated_doc = await crud.document.update(db, db_obj=doc, obj_in=metadata_in)

        chroma_metadata = {
            key: metadata_in[key]
            for key in ["version", "year", "category", "access_level", "status"]
            if key in metadata_in
        }
        if chroma_metadata:
            # NOTE: Replace with real HTTP call when AI service is ready
            print(f"[MOCK AI] Sync metadata for {document_id}: {chroma_metadata}")
            await asyncio.sleep(0.5)

        return updated_doc


document_service = DocumentService()
