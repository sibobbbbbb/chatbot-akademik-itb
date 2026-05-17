"""S5 — Saga B fault injection TL-B4: embedding deletion fails → managed inconsistency (NFR-1.1)."""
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


async def _upload_and_wait_terminal(admin_client, sample_pdf_path, name, version, replaces_id=None):
    """Upload a document and poll until ACTIVE or FAILED."""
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
        if r.status_code == 200 and r.json().get("status") in ("ACTIVE", "FAILED"):
            return doc_id
    return doc_id


async def test_s5_saga_b_tl4_fail(admin_client, ai_engine_mock, sample_pdf_path):
    """5/5 iterations: TL-B4 fail → both v1 and v2 ACTIVE (managed inconsistency)."""
    results = []

    async def _mock_delete_fail(document_id: str):
        raise RuntimeError("Simulated: DELETE embedding failed at TL-B4")

    for iteration in range(1, 6):
        sf = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with sf() as db:
            await truncate_data_tables(db)

        # STEP 1: Upload v1 without patch (happy path)
        doc_v1_id = await _upload_and_wait_terminal(
            admin_client, sample_pdf_path, f"Peraturan v1 Iter{iteration}", "v1"
        )

        # STEP 2: Patch _call_ai_delete (TL-B4 failure), upload v2
        with patch.object(ds, "_call_ai_delete", side_effect=_mock_delete_fail):
            doc_v2_id = await _upload_and_wait_terminal(
                admin_client,
                sample_pdf_path,
                f"Peraturan v2 Iter{iteration}",
                "v2",
                replaces_id=doc_v1_id,
            )

        await asyncio.sleep(3.0)

        async with sf() as db:
            v1_status = await get_document_status(db, doc_v1_id)
            v2_status = await get_document_status(db, doc_v2_id)
            active_count = await count_active_documents(db)

        # System must still respond
        health_resp = await admin_client.get("/api/v1/admin/documents")
        system_ok = health_resp.status_code == 200

        # Managed inconsistency: v2 ACTIVE (indexed), v1 ACTIVE (embedding not deleted)
        lulus = (
            v2_status == "ACTIVE"
            and v1_status == "ACTIVE"
            and active_count == 2
            and system_ok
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
        f"S5 passed {passed}/5 iterations.\n"
        + "\n".join(
            f"  iter {r['iteration']}: v1={r['v1_status']} v2={r['v2_status']} "
            f"count={r['count']} lulus={r['lulus']}"
            for r in results
        )
    )
