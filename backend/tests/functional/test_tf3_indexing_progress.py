"""TF-3 — Real-time indexing progress monitoring (black-box)."""
import asyncio
import pytest
from datetime import datetime, timezone
from tests.utils.db_helpers import get_indexing_job_by_doc


async def test_tf3_indexing_progress(admin_client, ai_engine_mock, sample_pdf_path, db_session):
    """Monitor indexing progress and verify monotonic increase to 100%."""
    start_time = datetime.now(timezone.utc)

    # STEP 1: Upload and extract job_id
    with open(sample_pdf_path, "rb") as f:
        resp = await admin_client.post(
            "/api/v1/admin/documents/upload",
            files={"file": ("sample.pdf", f, "application/pdf")},
            data={"name": "Peraturan Akademik ITB 2024", "version": "v1", "year": "2024"},
        )
    assert resp.status_code == 202, f"Upload failed: {resp.text}"
    document_id = resp.json()["document_id"]
    job_id = resp.json()["job_id"]

    # STEP 2 & 3: Poll job status until DONE or FAILED
    progress_history: list = []
    status_history: list = []

    for _ in range(60):
        r = await admin_client.get(f"/api/v1/admin/indexing/{job_id}")
        assert r.status_code == 200, f"Failed to get job: {r.text}"
        data = r.json()
        progress_history.append(data["progress_pct"])
        status_history.append(data["status"])
        if data["status"] in ("done", "failed"):
            break
        await asyncio.sleep(1.0)

    # STEP 4: Verify progress is monotonically non-decreasing
    for i in range(1, len(progress_history)):
        assert progress_history[i] >= progress_history[i - 1], (
            f"Progress decreased: {progress_history[i - 1]} → {progress_history[i]} at index {i}"
        )

    assert progress_history[-1] == 100.0, f"Final progress is {progress_history[-1]}, expected 100.0"
    assert status_history[-1] == "done", f"Final status is {status_history[-1]}"
    assert "failed" not in status_history, "Job reached FAILED state"

    # STEP 5: Verify timing from DB
    job = await get_indexing_job_by_doc(db_session, document_id)
    assert job is not None
    assert job["finished_at"] is not None, "finished_at is null"
    if job["started_at"] is not None:
        assert job["finished_at"] >= job["started_at"], "finished_at before started_at"
    assert job["finished_at"] >= start_time, "finished_at before test start"
