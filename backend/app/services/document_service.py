import logging
import os
import asyncio
import time
import aiofiles
import httpx
from datetime import datetime, timezone
from typing import Optional, Tuple

from fastapi import UploadFile, HTTPException, BackgroundTasks
from sqlalchemy.exc import IntegrityError
from sqlalchemy import text
from sqlmodel.ext.asyncio.session import AsyncSession

from app import crud
from app.core.config import settings
from app.models.document import Document, DocumentStatus
from app.models.indexing import IndexingJob, JobStatus

logger = logging.getLogger(__name__)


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
        safe_name = os.path.basename(upload_file.filename or "file").replace("..", "")
        path = os.path.join(upload_dir, f"{doc_id}_{safe_name}")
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
        _MAX_RETRIES = 100  # 100 * 3s = 300s (5 minutes) timeout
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
            ai_url = f"{settings.CORE_AI_URL.rstrip('/')}/api/documents/index"
            logger.info("AI POST %s doc_id=%s", ai_url, doc.id)
            t0 = time.monotonic()
            response = await self.http_client.post("/api/documents/index", json=payload)
            logger.info("AI POST /index → %d (%.2fs) doc_id=%s", response.status_code, time.monotonic() - t0, doc.id)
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

                logger.debug("poll %d/%d doc_id=%s status=%s", attempt + 1, _MAX_RETRIES, doc.id, ai_status)

                if ai_status == "done":
                    await crud.indexing.update(
                        db, db_obj=job,
                        obj_in={
                            "status": JobStatus.DONE,
                            "progress_pct": 100.0,
                            "finished_at": datetime.now(timezone.utc),
                        },
                    )
                    logger.info("indexing done doc_id=%s (poll %d)", doc.id, attempt + 1)
                    return

                if ai_status == "failed":
                    logger.error("AI engine reported failure doc_id=%s error=%s", doc.id, data.get("error"))
                    raise RuntimeError(
                        f"AI engine indexing failed: {data.get('error', 'Unknown error')}"
                    )
                # "processing" — keep polling

            logger.error("indexing timeout doc_id=%s after %ds", doc.id, int(_MAX_RETRIES * _POLL_INTERVAL))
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
            logger.info("AI DELETE /api/documents/%s", document_id)
            t0 = time.monotonic()
            response = await self.http_client.delete(f"/api/documents/{document_id}")
            logger.info("AI DELETE → %d (%.2fs) doc_id=%s", response.status_code, time.monotonic() - t0, document_id)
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
        background_tasks: BackgroundTasks,
    ) -> Tuple[Document, IndexingJob]:
        """
        Saga A — Upload a brand-new document.

        TL-A1: Save file + create Document(INDEXING) + create IndexingJob(PENDING) [atomic]
        TL-A2/TL-A3: Runs in BackgroundTask to prevent blocking the HTTP response.
        """
        temp_path: Optional[str] = None

        # ── TL-A1 ────────────────────────────────────────────────────
        logger.info("TL-A1 start doc_id=%s name=%r", doc_in.id, doc_in.name)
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
            logger.info("TL-A1 committed doc_id=%s job_id=%s", doc_in.id, job.id)
        except Exception as e:
            self._cleanup_file(temp_path)
            raise HTTPException(status_code=500, detail=f"TL-A1 failed: {e}")

        # ── BACKGROUND TASK FOR TL-A2 & TL-A3 ────────────────────────
        async def _run_saga_a_background(doc_id: str, job_id: int, file_path: str):
            from app.core.db import engine
            from sqlalchemy.orm import sessionmaker
            async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
            
            async with async_session() as bg_db:
                bg_doc = await crud.document.get_by_id(bg_db, id=doc_id)
                bg_job = await crud.indexing.get_by_id(bg_db, id=job_id)
                
                if not bg_doc or not bg_job:
                    self._cleanup_file(file_path)
                    return

                try:
                    # ── TL-A2 ────────────────────────────────────────────────────
                    logger.info("TL-A2 start doc_id=%s", doc_id)
                    await self._call_ai_index(bg_db, bg_doc, file_path, bg_job)
                    
                    # ── TL-A3 ────────────────────────────────────────────────────
                    logger.info("TL-A3 activating doc_id=%s", doc_id)
                    bg_doc.status = DocumentStatus.ACTIVE
                    bg_db.add(bg_doc)
                    await bg_db.commit()
                    logger.info("TL-A3 doc_id=%s now ACTIVE", doc_id)
                    
                except Exception as e:
                    error = str(e)
                    logger.error("[SAGA A] background task failed: %s", error)
                    try:
                        bg_doc.status = DocumentStatus.FAILED
                        bg_db.add(bg_doc)
                        bg_job.status = JobStatus.FAILED
                        bg_job.error_msg = error
                        bg_job.finished_at = datetime.now(timezone.utc)
                        bg_db.add(bg_job)
                        await bg_db.commit()
                    except Exception as comp_err:
                        logger.error("[SAGA A] compensation failed: %s", comp_err)
                finally:
                    self._cleanup_file(file_path)

        background_tasks.add_task(_run_saga_a_background, doc_in.id, job.id, temp_path)
        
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
        background_tasks: BackgroundTasks,
    ) -> Tuple[Document, IndexingJob]:
        """
        Saga B — Replace an existing ACTIVE document.

        TL-B1: Atomic — old doc → PENDING_SUPERSESSION, new doc(INDEXING) + job(PENDING)
        TL-B2/B3/B4/B5: Runs in BackgroundTask to prevent blocking HTTP response.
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
        logger.info("TL-B1 start new_doc=%s replaces=%s", doc_in.id, old_doc_id)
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
            logger.info("TL-B1 committed new_doc=%s job_id=%s", doc_in.id, job.id)
        except Exception as e:
            self._cleanup_file(temp_path)
            raise HTTPException(status_code=500, detail=f"TL-B1 failed: {e}")

        # ── BACKGROUND TASK FOR TL-B2 TO TL-B5 ───────────────────────
        async def _run_saga_b_background(new_doc_id: str, old_doc_id_bg: str, job_id: int, file_path: str):
            from app.core.db import engine
            from sqlalchemy.orm import sessionmaker
            async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
            
            async with async_session() as bg_db:
                bg_new_doc = await crud.document.get_by_id(bg_db, id=new_doc_id)
                bg_old_doc = await crud.document.get_by_id(bg_db, id=old_doc_id_bg)
                bg_job = await crud.indexing.get_by_id(bg_db, id=job_id)
                
                if not bg_new_doc or not bg_old_doc or not bg_job:
                    self._cleanup_file(file_path)
                    return

                # Compensation helper
                async def _compensate(reason: str) -> None:
                    logger.error("[SAGA B] compensating new_doc=%s old_doc=%s reason=%s", new_doc_id, old_doc_id_bg, reason)
                    try:
                        bg_old_doc.status = DocumentStatus.ACTIVE
                        bg_db.add(bg_old_doc)
                        bg_new_doc.status = DocumentStatus.FAILED
                        bg_db.add(bg_new_doc)
                        bg_job.status = JobStatus.FAILED
                        bg_job.error_msg = reason
                        bg_job.finished_at = datetime.now(timezone.utc)
                        bg_db.add(bg_job)
                        await bg_db.commit()
                    except Exception as comp_err:
                        logger.error("[SAGA B] compensation DB write failed: %s", comp_err)

                try:
                    # ── TL-B2 ────────────────────────────────────────────────────
                    logger.info("TL-B2 indexing new_doc=%s", new_doc_id)
                    await self._call_ai_index(bg_db, bg_new_doc, file_path, bg_job)

                    # ── TL-B3 ────────────────────────────────────────────────────
                    await bg_db.refresh(bg_job)
                    if bg_job.status != JobStatus.DONE:
                        error = f"TL-B3: IndexingJob not DONE after indexing (status={bg_job.status})"
                        logger.error("TL-B3 failed new_doc=%s status=%s", new_doc_id, bg_job.status)
                        await _compensate(error)
                        return
                    logger.info("TL-B3 confirmed new_doc=%s DONE", new_doc_id)

                except Exception as e:
                    error = str(e)
                    logger.error("[SAGA B] TL-B2/TL-B3 failed: %s", error)
                    await _compensate(error)
                    self._cleanup_file(file_path)
                    return

                # ── TL-B4 ────────────────────────────────────────────────────
                # Separate try/except: failure here is "managed inconsistency" —
                # v2 is already indexed so it becomes ACTIVE; v1 embedding was not
                # removed so v1 also stays ACTIVE. Both docs remain queryable.
                logger.info("TL-B4 deleting old embeddings old_doc=%s", old_doc_id_bg)
                tl_b4_ok = True
                try:
                    await self._call_ai_delete(old_doc_id_bg)
                except Exception as e:
                    tl_b4_ok = False
                    logger.warning(
                        "[SAGA B] TL-B4 failed (managed inconsistency) old_doc=%s: %s",
                        old_doc_id_bg, e,
                    )

                # ── TL-B5 ────────────────────────────────────────────────────
                if tl_b4_ok:
                    logger.info("TL-B5 finalising new_doc=%s → ACTIVE  old_doc=%s → SUPERSEDED", new_doc_id, old_doc_id_bg)
                    bg_old_doc.status = DocumentStatus.SUPERSEDED
                    bg_new_doc.status = DocumentStatus.ACTIVE
                else:
                    logger.info("TL-B5 managed inconsistency new_doc=%s → ACTIVE  old_doc=%s → ACTIVE", new_doc_id, old_doc_id_bg)
                    bg_old_doc.status = DocumentStatus.ACTIVE
                    bg_new_doc.status = DocumentStatus.ACTIVE

                bg_db.add(bg_old_doc)
                bg_db.add(bg_new_doc)
                await bg_db.commit()
                logger.info("TL-B5 complete new_doc=%s tl_b4_ok=%s", new_doc_id, tl_b4_ok)
                self._cleanup_file(file_path)

        background_tasks.add_task(_run_saga_b_background, doc_in.id, old_doc_id, job.id, temp_path)
        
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
        background_tasks: BackgroundTasks,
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
                background_tasks=background_tasks,
            )
        else:
            return await self.upload_document(
                db=db,
                upload_file=upload_file,
                doc_in=doc_in,
                uploaded_by=uploaded_by,
                background_tasks=background_tasks,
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
        ):
            raise HTTPException(
                status_code=400,
                detail=f"Cannot delete document with status '{doc.status}'.",
            )

        if doc.status == DocumentStatus.ACTIVE:
            await self._call_ai_delete(document_id)

        # Nullify FK references in chat_message_sources before deleting the document
        await db.execute(
            text("UPDATE chat_message_sources SET document_id = NULL WHERE document_id = :doc_id"),
            {"doc_id": document_id},
        )

        try:
            await crud.document.delete(db, id=document_id)
        except IntegrityError:
            await db.rollback()
            raise HTTPException(
                status_code=409,
                detail=(
                    "Gagal menghapus dokumen. Dokumen ini masih direferensikan oleh dokumen lain "
                    "(supersession). Hapus terlebih dahulu versi terbaru yang menggantikannya."
                ),
            )
        return {"id": document_id, "message": "Document successfully deleted"}

    async def update_metadata(
        self, db: AsyncSession, document_id: str, metadata_in: dict
    ) -> Document:
        """Update document metadata in PostgreSQL and sync relevant fields to ChromaDB."""
        doc = await crud.document.get_by_id(db, document_id)
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

        updated_doc = await crud.document.update(db, db_obj=doc, obj_in=metadata_in)

        chroma_metadata = {}
        key_remap = {"version": "document_version"}
        for key in ["version", "year", "category", "access_level", "status"]:
            if key in metadata_in:
                chroma_key = key_remap.get(key, key)
                chroma_metadata[chroma_key] = metadata_in[key]
        
        if chroma_metadata:
            ai_url = f"{settings.CORE_AI_URL}/api/documents/{document_id}/metadata"
            payload = {"metadata": chroma_metadata}
            try:
                import httpx
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.put(ai_url, json=payload)
                    resp.raise_for_status()
                    logger.info(f"Successfully synced metadata for {document_id} to AI Engine")
            except Exception as e:
                logger.error(f"Failed to sync metadata for {document_id} to AI Engine: {str(e)}")
                raise HTTPException(
                    status_code=502,
                    detail=f"Metadata updated in DB but failed to sync to AI Engine: {str(e)}"
                )

        return updated_doc


document_service = DocumentService()
