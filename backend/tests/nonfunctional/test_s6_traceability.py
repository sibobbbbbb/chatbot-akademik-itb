"""S6 — Document status transition traceability (NFR-1.2, Observational)."""
import asyncio
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.db import engine
from tests.utils.db_helpers import get_document_status, get_full_document_timeline


async def _upload_and_wait_active(admin_client, sample_pdf_path, name, version, replaces_id=None):
    data = {"name": name, "version": version, "year": "2024"}
    if replaces_id:
        data["replaces_id"] = replaces_id
    with open(sample_pdf_path, "rb") as f:
        resp = await admin_client.post(
            "/api/v1/admin/documents/upload",
            files={"file": ("sample.pdf", f, "application/pdf")},
            data=data,
        )
    assert resp.status_code == 202, f"Upload failed: {resp.text}"
    doc_id = resp.json()["document_id"]
    for _ in range(40):
        await asyncio.sleep(0.2)
        r = await admin_client.get(f"/api/v1/admin/documents/{doc_id}")
        if r.status_code == 200 and r.json().get("status") == "ACTIVE":
            return doc_id
    raise AssertionError(f"Document {doc_id} never reached ACTIVE")


async def test_s6_traceability(admin_client, ai_engine_mock, sample_pdf_path, db_session):
    """Three-document supersession chain: verify all transitions are traceable."""
    # STEP 1-3: Upload chain A → B → C
    doc_a_id = await _upload_and_wait_active(admin_client, sample_pdf_path, "Peraturan A", "v1")
    doc_b_id = await _upload_and_wait_active(
        admin_client, sample_pdf_path, "Peraturan B", "v2", replaces_id=doc_a_id
    )
    doc_c_id = await _upload_and_wait_active(
        admin_client, sample_pdf_path, "Peraturan C", "v3", replaces_id=doc_b_id
    )

    # VERIFIKASI STATUS FINAL
    a_status = await get_document_status(db_session, doc_a_id)
    b_status = await get_document_status(db_session, doc_b_id)
    c_status = await get_document_status(db_session, doc_c_id)

    assert a_status == "SUPERSEDED", f"doc_A status: {a_status}"
    assert b_status == "SUPERSEDED", f"doc_B status: {b_status}"
    assert c_status == "ACTIVE", f"doc_C status: {c_status}"

    # VERIFIKASI TIMELINE
    timeline = await get_full_document_timeline(db_session, [doc_a_id, doc_b_id, doc_c_id])
    assert len(timeline) == 3, f"Expected 3 timeline entries, got {len(timeline)}"

    for entry in timeline:
        assert entry["job_status"] == "DONE", f"Job not DONE for doc {entry['id']}: {entry['job_status']}"
        assert entry["started_at"] is not None, f"started_at is null for doc {entry['id']}"
        assert entry["finished_at"] is not None, f"finished_at is null for doc {entry['id']}"
        assert entry["finished_at"] >= entry["started_at"], "finished_at before started_at"

    started_ats = [e["started_at"] for e in timeline if e["started_at"]]
    assert started_ats == sorted(started_ats), "Job start times are not in chronological order"

    # VERIFIKASI RELASI SUPERSESI (rantai C → B → A)
    result = await db_session.execute(
        text("SELECT id, replaces_id FROM documents WHERE id = ANY(:ids)"),
        {"ids": [doc_a_id, doc_b_id, doc_c_id]},
    )
    rows = {r[0]: r[1] for r in result.fetchall()}

    assert rows[doc_b_id] == doc_a_id, f"doc_B.replaces_id={rows[doc_b_id]}, expected={doc_a_id}"
    assert rows[doc_c_id] == doc_b_id, f"doc_C.replaces_id={rows[doc_c_id]}, expected={doc_b_id}"
    assert rows[doc_a_id] is None, f"doc_A.replaces_id should be None, got {rows[doc_a_id]}"
