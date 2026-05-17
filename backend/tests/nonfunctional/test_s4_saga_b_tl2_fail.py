"""S4 — Saga B fault injection TL-B2: indexing v2 fails → v1 rolls back to ACTIVE (NFR-1.1)."""
import asyncio
from unittest.mock import patch
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.db import engine
from app.services.document_service import document_service as ds
from tests.utils.db_helpers import (
    get_document_status,
    count_active_documents,
    truncate_data_tables,
)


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


async def test_s4_saga_b_tl2_fail(admin_client, ai_engine_mock, sample_pdf_path):
    """5/5 iterations: TL-B2 fail → v1 returns to ACTIVE, v2=FAILED, count=1."""
    results = []

    async def _mock_index_fail(db, doc, file_path, job):
        raise RuntimeError("Simulated: TL-B2 indexing v2 failed")

    for iteration in range(1, 6):
        sf = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with sf() as db:
            await truncate_data_tables(db)

        # STEP 1: Upload v1 without patch (happy path, ai_engine_mock active)
        doc_v1_id = await _upload_and_wait_active(
            admin_client, sample_pdf_path, f"Peraturan v1 Iter{iteration}", "v1"
        )

        # STEP 2: Activate failure patch, upload v2
        with patch.object(ds, "_call_ai_index", side_effect=_mock_index_fail):
            data = {
                "name": f"Peraturan v2 Iter{iteration}",
                "version": "v2",
                "year": "2024",
                "replaces_id": doc_v1_id,
            }
            with open(sample_pdf_path, "rb") as f:
                resp = await admin_client.post(
                    "/api/v1/admin/documents/upload",
                    files={"file": ("sample.pdf", f, "application/pdf")},
                    data=data,
                )
            assert resp.status_code == 202, f"[iter {iteration}] Upload v2 failed: {resp.text}"
            doc_v2_id = resp.json()["document_id"]

        # Wait for Saga B compensation to complete
        await asyncio.sleep(3.0)

        async with sf() as db:
            v1_status = await get_document_status(db, doc_v1_id)
            v2_status = await get_document_status(db, doc_v2_id)
            active_count = await count_active_documents(db)

        lulus = (
            v1_status == "ACTIVE"
            and v2_status == "FAILED"
            and active_count == 1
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
        f"S4 passed {passed}/5 iterations.\n"
        + "\n".join(
            f"  iter {r['iteration']}: v1={r['v1_status']} v2={r['v2_status']} "
            f"count={r['count']} lulus={r['lulus']}"
            for r in results
        )
    )
