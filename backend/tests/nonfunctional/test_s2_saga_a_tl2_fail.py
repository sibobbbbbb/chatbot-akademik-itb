"""S2 — Saga A fault injection at TL-A2: AI Engine unreachable (NFR-1.1, SWIFI)."""
import asyncio
from unittest.mock import patch
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.db import engine
from app.services.document_service import document_service as ds
from tests.utils.db_helpers import (
    get_document_status,
    get_indexing_job_by_doc,
    count_active_documents,
    truncate_data_tables,
)


async def test_s2_saga_a_tl2_fail(admin_client, sample_pdf_path):
    """5/5 iterations: TL-A2 failure → document FAILED, no ACTIVE documents."""
    results = []

    async def _mock_index_fail(db, doc, file_path, job):
        raise RuntimeError("Simulated: AI Engine unreachable at TL-A2")

    for iteration in range(1, 6):
        sf = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with sf() as db:
            await truncate_data_tables(db)

        with patch.object(ds, "_call_ai_index", side_effect=_mock_index_fail):
            with open(sample_pdf_path, "rb") as f:
                resp = await admin_client.post(
                    "/api/v1/admin/documents/upload",
                    files={"file": ("sample.pdf", f, "application/pdf")},
                    data={
                        "name": f"Dokumen Iter{iteration}",
                        "version": f"v{iteration}",
                        "year": "2024",
                    },
                )
            assert resp.status_code == 202, f"[iter {iteration}] Upload failed: {resp.text}"
            document_id = resp.json()["document_id"]

        # Wait for compensation saga to complete
        await asyncio.sleep(2.0)

        async with sf() as db:
            status = await get_document_status(db, document_id)
            job = await get_indexing_job_by_doc(db, document_id)
            active_count = await count_active_documents(db)

        lulus = (
            status == "FAILED"
            and job is not None
            and job["status"] == "FAILED"
            and job["error_msg"] is not None
            and active_count == 0
        )
        results.append({"iteration": iteration, "status": status, "lulus": lulus})

    passed = sum(1 for r in results if r["lulus"])
    assert passed == 5, (
        f"S2 passed {passed}/5 iterations.\n"
        + "\n".join(
            f"  iter {r['iteration']}: status={r['status']} lulus={r['lulus']}"
            for r in results
        )
    )
