"""S3 — Saga B happy path: 5 iterations supersession → ACTIVE (NFR-1.1, SWIFI)."""
import asyncio
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.db import engine
from tests.utils.db_helpers import (
    get_document_status,
    get_indexing_job_by_doc,
    count_active_documents,
    truncate_data_tables,
)


async def _upload_and_wait_active(admin_client, sample_pdf_path, name, version, replaces_id=None):
    """Upload a document and poll until ACTIVE. Returns document_id."""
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


async def test_s3_saga_b_happy(admin_client, ai_engine_mock, sample_pdf_path):
    """5/5 iterations: supersession completes → v1=SUPERSEDED, v2=ACTIVE, count=1."""
    results = []

    for iteration in range(1, 6):
        sf = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with sf() as db:
            await truncate_data_tables(db)

        # STEP 1: Upload v1 and wait until ACTIVE (setup phase)
        doc_v1_id = await _upload_and_wait_active(
            admin_client, sample_pdf_path, f"Peraturan v1 Iter{iteration}", "v1"
        )

        # STEP 2: Upload v2 as supersession
        doc_v2_id = await _upload_and_wait_active(
            admin_client,
            sample_pdf_path,
            f"Peraturan v2 Iter{iteration}",
            "v2",
            replaces_id=doc_v1_id,
        )

        # VERIFIKASI DB
        async with sf() as db:
            v1_status = await get_document_status(db, doc_v1_id)
            v2_status = await get_document_status(db, doc_v2_id)
            active_count = await count_active_documents(db)
            job_v2 = await get_indexing_job_by_doc(db, doc_v2_id)

        lulus = (
            v1_status == "SUPERSEDED"
            and v2_status == "ACTIVE"
            and active_count == 1
            and job_v2 is not None
            and job_v2["status"] == "DONE"
        )
        results.append({
            "iteration": iteration,
            "v1_status": v1_status,
            "v2_status": v2_status,
            "count": active_count,
            "lulus": lulus,
        })

    passed = sum(1 for r in results if r["lulus"])
    assert passed == 5, (
        f"S3 passed {passed}/5 iterations.\n"
        + "\n".join(
            f"  iter {r['iteration']}: v1={r['v1_status']} v2={r['v2_status']} "
            f"count={r['count']} lulus={r['lulus']}"
            for r in results
        )
    )
