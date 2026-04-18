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

    async def _auto_detect_replaces_id(
        self, db: AsyncSession, name: str, year: Optional[int]
    ) -> Optional[str]:
        """Return the ID of the current ACTIVE document with the same name/year, if any."""
        filters = [Document.name == name, Document.status == DocumentStatus.ACTIVE]
        if year:
            filters.append(Document.year == year)
        else:
            filters.append(Document.year.is_(None))
        documents = await crud.document.get_multi_by_filters(db, *filters)
        return documents[0].id if documents else None

    async def _save_temp_file(self, upload_file: UploadFile, doc_id: str) -> str:
        """Persist upload to /tmp and return the path."""
        os.makedirs("/tmp/chatbot_docs", exist_ok=True)
        path = f"/tmp/chatbot_docs/{doc_id}_{upload_file.filename}"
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
        TL-A2 / TL-B2 — POST /index to Core AI Service (synchronous).
        Updates IndexingJob status through to DONE before returning.
        Raises RuntimeError on failure so the caller can compensate.

        NOTE: Replace the MOCK block with the REAL block when AI service is ready.
        """
        # --- MOCK ---
        print(f"[MOCK AI] Starting indexing for document {doc.id}...")
        try:
            now = datetime.now(timezone.utc)
            await crud.indexing.update(
                db, db_obj=job,
                obj_in={"status": JobStatus.EXTRACTING, "progress_pct": 25.0, "started_at": now},
            )
            await asyncio.sleep(1)
            await crud.indexing.update(
                db, db_obj=job,
                obj_in={"status": JobStatus.CHUNKING, "progress_pct": 50.0},
            )
            await asyncio.sleep(1)
            await crud.indexing.update(
                db, db_obj=job,
                obj_in={"status": JobStatus.EMBEDDING, "progress_pct": 80.0},
            )
            await asyncio.sleep(1)
            await crud.indexing.update(
                db, db_obj=job,
                obj_in={
                    "status": JobStatus.DONE,
                    "progress_pct": 100.0,
                    "finished_at": datetime.now(timezone.utc),
                },
            )
            print(f"[MOCK AI] Indexing complete for document {doc.id}")
        except Exception as e:
            raise RuntimeError(f"Mock AI indexing failed: {e}") from e

        # --- REAL (uncomment when AI service is ready, remove MOCK block above) ---
        # try:
        #     with open(file_path, "rb") as f:
        #         files = {"file": (os.path.basename(file_path), f, "application/pdf")}
        #         data = {
        #             "metadata": str({
        #                 "document_id": doc.id,
        #                 "filename": doc.filename,
        #                 "version": doc.version,
        #                 "access_level": doc.access_level.value,
        #                 "category": doc.category,
        #             })
        #         }
        #         response = await self.http_client.post("/api/documents/index", files=files, data=data)
        #         response.raise_for_status()
        # except Exception as e:
        #     raise RuntimeError(f"AI indexing failed: {e}") from e

    async def _call_ai_delete(self, document_id: str) -> None:
        """
        TL-B4 — DELETE /documents/{id} embeddings from ChromaDB via Core AI.
        Raises RuntimeError on failure so the caller can compensate.

        NOTE: Replace the MOCK block with the REAL block when AI service is ready.
        """
        # --- MOCK ---
        print(f"[MOCK AI] Deleting embeddings for document {document_id}...")
        await asyncio.sleep(0.5)
        print(f"[MOCK AI] Embeddings deleted for document {document_id}")

        # --- REAL ---
        # try:
        #     response = await self.http_client.delete(f"/documents/{document_id}")
        #     response.raise_for_status()
        # except Exception as e:
        #     raise RuntimeError(f"AI delete embeddings failed: {e}") from e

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
                detail=f"TL-A2 failed — AI indexing error, document marked FAILED: {error}",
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
                detail=f"TL-B2 failed — AI indexing error: {error}",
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
                detail=f"TL-B4 failed — ChromaDB delete error: {error}",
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
        Detect whether this is a new upload (Saga A) or a supersession (Saga B).
        Auto-detects replaces_id if not explicitly provided.
        """
        if doc_in.replaces_id is None:
            doc_in.replaces_id = await self._auto_detect_replaces_id(
                db, doc_in.name, doc_in.year
            )

        if doc_in.replaces_id:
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
        """Delete document embeddings from ChromaDB then remove PostgreSQL record."""
        doc = await crud.document.get_by_id(db, document_id)
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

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
