"""TF-1 — Full upload and indexing cycle (black-box)."""
import asyncio
import pytest
from tests.utils.db_helpers import get_document_status, get_indexing_job_by_doc


async def test_tf1_upload_cycle(admin_client, ai_engine_mock, sample_pdf_path, db_session):
    """Upload a new document and verify it reaches ACTIVE status with a DONE indexing job."""
    # STEP 1: Upload document
    with open(sample_pdf_path, "rb") as f:
        resp = await admin_client.post(
            "/api/v1/admin/documents/upload",
            files={"file": ("sample.pdf", f, "application/pdf")},
            data={
                "name": "Peraturan Akademik ITB 2024",
                "version": "v1",
                "year": "2024",
                "access_level": "public",
            },
        )
    assert resp.status_code == 202, f"Upload failed: {resp.text}"
    body = resp.json()
    document_id = body["document_id"]
    job_id = body["job_id"]
    assert document_id
    assert job_id

    # STEP 2: Verify initial status is reasonable
    status = await get_document_status(db_session, document_id)
    assert status in ("INDEXING", "ACTIVE"), f"Unexpected initial status: {status}"

    # STEP 3: Poll until ACTIVE (mock completes immediately, polling is for safety)
    for _ in range(30):
        await asyncio.sleep(0.2)
        r = await admin_client.get(f"/api/v1/admin/documents/{document_id}")
        if r.status_code == 200 and r.json().get("status") == "ACTIVE":
            break
    else:
        r = await admin_client.get(f"/api/v1/admin/documents/{document_id}")
        pytest.fail(f"Document not ACTIVE after timeout: {r.json()}")

    # STEP 4: Verify indexing job
    job = await get_indexing_job_by_doc(db_session, document_id)
    assert job is not None, "IndexingJob not found"
    assert job["status"] == "DONE", f"Job status is {job['status']}"
    assert job["finished_at"] is not None, "finished_at is null"

    # STEP 5: Verify document appears in active list
    list_resp = await admin_client.get("/api/v1/admin/documents")
    assert list_resp.status_code == 200
    doc_ids = [d["id"] for d in list_resp.json()["data"]]
    assert document_id in doc_ids, "Document not found in active list"
