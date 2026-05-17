"""S1 — Saga A happy path: 5 iterations upload → ACTIVE (NFR-1.1, SWIFI)."""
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


async def test_s1_saga_a_happy(admin_client, ai_engine_mock, sample_pdf_path):
    """5/5 iterations: document reaches ACTIVE, indexing job reaches DONE."""
    results = []

    for iteration in range(1, 6):
        # ITER SETUP: truncate data tables (keep users so client tokens remain valid)
        sf = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with sf() as db:
            await truncate_data_tables(db)

        # STEP 1: Upload document
        with open(sample_pdf_path, "rb") as f:
            resp = await admin_client.post(
                "/api/v1/admin/documents/upload",
                files={"file": ("sample.pdf", f, "application/pdf")},
                data={
                    "name": f"Peraturan Akademik ITB Iter{iteration}",
                    "version": f"v{iteration}",
                    "year": "2024",
                },
            )
        assert resp.status_code == 202, f"[iter {iteration}] Upload failed: {resp.text}"
        document_id = resp.json()["document_id"]

        # STEP 2: Poll until not INDEXING
        for _ in range(30):
            await asyncio.sleep(0.2)
            r = await admin_client.get(f"/api/v1/admin/documents/{document_id}")
            if r.status_code == 200 and r.json().get("status") != "INDEXING":
                break

        await asyncio.sleep(1.0)

        # VERIFIKASI DB
        async with sf() as db:
            status = await get_document_status(db, document_id)
            job = await get_indexing_job_by_doc(db, document_id)
            active_count = await count_active_documents(db)

        lulus = (
            status == "ACTIVE"
            and job is not None
            and job["status"] == "DONE"
            and job["finished_at"] is not None
            and active_count == 1
        )
        results.append({"iteration": iteration, "status": status, "lulus": lulus})

    passed = sum(1 for r in results if r["lulus"])
    assert passed == 5, (
        f"S1 passed {passed}/5 iterations.\n"
        + "\n".join(
            f"  iter {r['iteration']}: status={r['status']} lulus={r['lulus']}"
            for r in results
        )
    )
