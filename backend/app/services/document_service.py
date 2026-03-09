import os
import httpx
import aiofiles
from fastapi import UploadFile, HTTPException, BackgroundTasks
from sqlmodel.ext.asyncio.session import AsyncSession
from typing import Optional

from app import crud
from app.core.config import settings
from app.models.document import Document
from app.models.indexing import IndexingJob, JobStatus
from app.core.db import engine
import asyncio


class DocumentService:
    def __init__(self):
        self.http_client = httpx.AsyncClient(
            base_url=settings.CORE_AI_URL, timeout=60.0
        )

    # --- Helper Methods ---
    async def _auto_detect_replaces_id(
        self, db: AsyncSession, name: str, year: Optional[int]
    ) -> Optional[str]:
        """Auto-detect replaces_id based on name and year."""

        filters = [Document.name == name, Document.is_active]

        if year:
            filters.append(Document.year == year)
        else:
            # NOTE: Can be false positive if the admin insert same document name but its different.
            filters.append(Document.year.is_(None))

        documents = await crud.document.get_multi_by_filters(db, *filters)

        if documents:
            return documents[0].id

        return None

    async def _deactivate_in_chromadb(self, document_id: str):
        """Deactivate old document in ChromaDB when a new version is uploaded with replaces_id."""
        try:
            response = await self.http_client.post(
                "/api/chromadb/update",
                json={
                    "filter": {"document_id": document_id},
                    "metadata": {"active": False},
                },
            )
            response.raise_for_status()
        except Exception as e:
            print(f"⚠️ Failed to update ChromaDB for doc {document_id}: {e}")

    async def _trigger_ai_indexing(
        self, doc_id: str, file_path: str, metadata: dict, job_id: int
    ):
        """Trigger AI indexing via HTTP call to Core AI Service."""
        try:
            with open(file_path, "rb") as f:
                files = {"file": (os.path.basename(file_path), f, "application/pdf")}
                data = {"metadata": str(metadata)}
                response = await self.http_client.post(
                    "/api/documents/index",  # NOTE: CHECK ENDPOINT
                    files=files,
                    data=data,
                )
                response.raise_for_status()

        except Exception as e:
            print(f"❌ Failed to trigger indexing for doc {doc_id}: {e}")
            async with AsyncSession(engine) as db_bg:
                job = await crud.indexing.get_by_id(db_bg, job_id)
                if job:
                    await crud.indexing.update(
                        db_bg,
                        db_obj=job,
                        obj_in={"status": JobStatus.FAILED, "error_msg": str(e)},
                    )

                doc = await crud.document.get_by_id(db_bg, id=doc_id)
                if doc:
                    await crud.document.update(
                        db_bg, db_obj=doc, obj_in={"status": "failed"}
                    )
        finally:
            if os.path.exists(file_path):
                os.remove(file_path)

    async def _test_trigger_ai_indexing(
        self, doc_id: str, file_path: str, metadata: dict, job_id: int
    ):
        """
        [MOCK FOR TESTING]
        """
        print(f"🤖 [MOCK AI] Starting mock indexing process for document {doc_id}...")

        try:
            # Open DB connection for background task
            async with AsyncSession(engine) as db_bg:
                job = await crud.indexing.get_by_id(db_bg, job_id)
                if not job:
                    return

                # 1. Simulate EXTRACTING status (Wait 3 seconds)
                await asyncio.sleep(3)
                await crud.indexing.update(
                    db_bg,
                    db_obj=job,
                    obj_in={"status": JobStatus.EXTRACTING, "progress_pct": 25.0},
                )
                print("🤖 [MOCK AI] Status -> EXTRACTING")

                # 2. Simulate CHUNKING status (Wait 4 seconds)
                await asyncio.sleep(4)
                await crud.indexing.update(
                    db_bg,
                    db_obj=job,
                    obj_in={"status": JobStatus.CHUNKING, "progress_pct": 50.0},
                )
                print("🤖 [MOCK AI] Status -> CHUNKING")

                # 3. Simulate EMBEDDING status (Wait 5 seconds)
                await asyncio.sleep(5)
                await crud.indexing.update(
                    db_bg,
                    db_obj=job,
                    obj_in={"status": JobStatus.EMBEDDING, "progress_pct": 80.0},
                )
                print("🤖 [MOCK AI] Status -> EMBEDDING")

                # 4. Simulate DONE status (Complete!)
                await asyncio.sleep(2)
                await crud.indexing.update(
                    db_bg,
                    db_obj=job,
                    obj_in={"status": JobStatus.DONE, "progress_pct": 100.0},
                )
                print("✅ [MOCK AI] Indexing Complete!")

        except Exception as e:
            print(f"❌ [MOCK AI] Error simulasi: {e}")
            async with AsyncSession(engine) as db_bg:
                job = await crud.indexing.get_by_id(db_bg, job_id)
                if job:
                    await crud.indexing.update(
                        db_bg,
                        db_obj=job,
                        obj_in={"status": JobStatus.FAILED, "error_msg": str(e)},
                    )
        finally:
            if os.path.exists(file_path):
                os.remove(file_path)

    # --- Main Methods ---
    async def upload_document(
        self,
        db: AsyncSession,
        upload_file: UploadFile,
        doc_in: Document,
        uploaded_by: int,
        background_tasks: BackgroundTasks,
    ) -> Document:
        """Handle document upload, including DB insertion, file saving, and triggering AI indexing."""

        # -- Check replaces_id
        if doc_in.replaces_id is None:
            doc_in.replaces_id = await self._auto_detect_replaces_id(
                db, doc_in.name, doc_in.year
            )

        # -- Insert to Db
        doc_in.uploaded_by = uploaded_by
        doc_in.filename = upload_file.filename
        new_doc = await crud.document.create(db, doc_in)

        # -- Update old document if replaces_id exists
        if new_doc.replaces_id:
            old_doc = await crud.document.get_by_id(db, id=new_doc.replaces_id)
            if old_doc:
                await crud.document.update(
                    db, db_obj=old_doc, obj_in={"is_active": False}
                )
                background_tasks.add_task(
                    self._deactivate_in_chromadb, new_doc.replaces_id
                )

        # -- Save file temporarily
        os.makedirs("/tmp/chatbot_docs", exist_ok=True)
        temp_file_path = f"/tmp/chatbot_docs/{new_doc.id}_{upload_file.filename}"

        try:
            async with aiofiles.open(temp_file_path, "wb") as out_file:
                while content := await upload_file.read(1024 * 1024):
                    await out_file.write(content)
        except Exception as e:
            await crud.document.delete(db, id=new_doc.id)
            raise HTTPException(
                status_code=500, detail=f"Failed to save temporary file: {str(e)}"
            )

        # -- Create Indexing Job & Trigger AI Service
        job = IndexingJob(document_id=new_doc.id, status=JobStatus.PENDING)
        new_job = await crud.indexing.create(db, job)

        background_tasks.add_task(
            self._test_trigger_ai_indexing, # NOTE: CHANGE TO _trigger_ai_indexing WHEN AI SERVICE IS READY
            doc_id=new_doc.id,
            file_path=temp_file_path,
            metadata={
                "document_id": new_doc.id,
                "filename": new_doc.filename,
                "version": new_doc.version,
                "active": True,
                "access_level": new_doc.access_level.value,
                "category": new_doc.category,
            },
            job_id=new_job.id,
        )

        return new_doc

    async def delete_document(self, db: AsyncSession, document_id: str) -> dict:
        """
        Handle document deletion, including DB deletion and ChromaDB cleanup. Returns summary of deletion.
        """
        doc = await crud.document.get_by_id(db, document_id)
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

        # --- DELETE ChromaDB
        # --- NOTE: Delete Mock when AI Service is ready
        print(f"🤖 [MOCK AI] Deleting chunks for document {document_id} in ChromaDB...")
        deleted_count = 15  
        await asyncio.sleep(1)
        
        # try:
        #     resp = await self.http_client.request(
        #         "DELETE", "/chunks", json={"document_id": document_id}
        #     )
        #     resp.raise_for_status()
        #     deleted_count = resp.json().get("deleted_count", 0)
        # except httpx.RequestError as e:
        #     raise HTTPException(
        #         status_code=503,
        #         detail=f"Failed to delete from ChromaDB, canceling DB deletion. Error: {str(e)}",
        #     )

        # --- DELETE PostgreSQL
        await crud.document.delete(db, id=document_id)

        return {
            "id": document_id,
            "deleted_chunks": deleted_count,
            "message": "Document successfully deleted",
        }

    async def update_metadata(
        self, db: AsyncSession, document_id: str, metadata_in: dict
    ) -> Document:
        """Update document metadata in PostgreSQL and sync relevant fields to ChromaDB."""

        doc = await crud.document.get_by_id(db, document_id)
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

        # --- Update PostgreSQL
        updated_doc = await crud.document.update(db, db_obj=doc, obj_in=metadata_in)
        
        # --- Extract relevant fields for ChromaDB
        chroma_metadata = {}
        for key in ["version", "year", "category", "access_level", "is_active"]:
            if key in metadata_in:
                chroma_key = "active" if key == "is_active" else key
                chroma_metadata[chroma_key] = metadata_in[key]

        # --- Sync ChromaDB if there are relevant changes
        if chroma_metadata:
            # NOTE: Mock sync for testing, replace with actual HTTP call when AI Service is ready
            print(f"🤖 [MOCK AI] sync new metadata {document_id}: {chroma_metadata}")
            await asyncio.sleep(0.5)
            # try:
            #     resp = await self.http_client.patch(
            #         "/chunks/metadata",
            #         json={"document_id": document_id, "metadata": chroma_metadata},
            #     )
            #     resp.raise_for_status()
            # except httpx.RequestError as e:
            #     raise HTTPException(
            #         status_code=503,
            #         detail=f"Failed to sync ChromaDB. Data inconsistent! Error: {str(e)}",
            #     )

        return updated_doc


document_service = DocumentService()
