"""S13 — Audit log integrity: 3 iterations × 20 admin requests (NFR-3.2, Observational)."""
import asyncio
from datetime import datetime, timezone
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.db import engine
from tests.utils.db_helpers import get_audit_logs_since, truncate_data_tables


async def _upload_and_wait_active(admin_client, sample_pdf_path, name):
    with open(sample_pdf_path, "rb") as f:
        resp = await admin_client.post(
            "/api/v1/admin/documents/upload",
            files={"file": ("sample.pdf", f, "application/pdf")},
            data={"name": name, "version": "v1", "year": "2024"},
        )
    assert resp.status_code == 202, f"Upload failed: {resp.text}"
    doc_id = resp.json()["document_id"]
    for _ in range(40):
        await asyncio.sleep(0.2)
        r = await admin_client.get(f"/api/v1/admin/documents/{doc_id}")
        if r.status_code == 200 and r.json().get("status") == "ACTIVE":
            return doc_id
    raise AssertionError(f"Document {doc_id} never reached ACTIVE")


async def test_s13_audit_log(
    admin_client, super_admin_client, ai_engine_mock, sample_pdf_path
):
    """3/3 iterations: COUNT(audit_logs) == 20 per iteration, no null on critical fields."""
    results = []

    for iteration in range(1, 4):
        sf = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with sf() as db:
            await truncate_data_tables(db)

        # Upload 3 documents for use as test targets (not counted in the 20)
        doc1_id = await _upload_and_wait_active(
            admin_client, sample_pdf_path, f"S13 Doc1 Iter{iteration}"
        )
        doc2_id = await _upload_and_wait_active(
            admin_client, sample_pdf_path, f"S13 Doc2 Iter{iteration}"
        )
        doc3_id = await _upload_and_wait_active(
            admin_client, sample_pdf_path, f"S13 Doc3 Iter{iteration}"
        )

        # Reset timestamp AFTER setup — only the 20 test requests below are counted
        t_start = datetime.now(timezone.utc)

        # Requests 1-5
        await admin_client.get("/api/v1/admin/documents")
        await admin_client.get("/api/v1/admin/documents")
        await admin_client.get("/api/v1/admin/audit-logs")
        await super_admin_client.get("/api/v1/admin/users")
        await admin_client.get("/api/v1/admin/indexing")
        # Requests 6-10
        await admin_client.get(f"/api/v1/admin/documents/{doc1_id}")
        await admin_client.delete(f"/api/v1/admin/documents/{doc1_id}")
        await admin_client.get("/api/v1/admin/documents")
        with open(sample_pdf_path, "rb") as f:
            await admin_client.post(
                "/api/v1/admin/documents/upload",
                files={"file": ("s13_req9.pdf", f, "application/pdf")},
                data={"name": f"S13 Req9 Iter{iteration}", "version": "v1", "year": "2024"},
            )
        await admin_client.get("/api/v1/admin/audit-logs")
        # Requests 11-15
        await admin_client.get("/api/v1/admin/users")
        await admin_client.get("/api/v1/admin/indexing")
        with open(sample_pdf_path, "rb") as f:
            await admin_client.post(
                "/api/v1/admin/documents/upload",
                files={"file": ("s13_req13.pdf", f, "application/pdf")},
                data={"name": f"S13 Req13 Iter{iteration}", "version": "v1", "year": "2024"},
            )
        await admin_client.get(f"/api/v1/admin/documents/{doc2_id}")
        await admin_client.delete(f"/api/v1/admin/documents/{doc2_id}")
        # Requests 16-20
        await admin_client.get("/api/v1/admin/documents")
        await admin_client.get("/api/v1/admin/audit-logs")
        await super_admin_client.post("/api/v1/admin/promote/13521001", json={})
        await super_admin_client.get("/api/v1/admin/users")
        await admin_client.delete(f"/api/v1/admin/documents/{doc3_id}")

        await asyncio.sleep(0.5)

        async with sf() as db:
            logs = await get_audit_logs_since(db, t_start)

        count = len(logs)
        null_fields = [
            log for log in logs
            if log.get("user_identity") is None
            or log.get("action") is None
            or log.get("status") is None
            or log.get("timestamp") is None
        ]

        # Non-repudiation: request yang gagal otorisasi harus tetap tercatat
        # Req 11 dalam test ini adalah admin mencoba GET /admin/users -> 403
        # Audit log harus mencatat request ini meskipun gagal otorisasi
        logs_with_error_status = [
            log for log in logs
            if log.get("status") == "ERROR"
        ]
        assert len(logs_with_error_status) >= 1, (
            f"Iterasi {iteration}: Non-repudiation FAIL — tidak ada log dengan status "
            f"'ERROR'. Audit harus mencatat request yang gagal otorisasi (403), "
            f"bukan hanya yang berhasil. "
            f"Statuses ditemukan: {[l.get('status') for l in logs]}"
        )

        lulus = count == 20 and len(null_fields) == 0 and len(logs_with_error_status) >= 1
        results.append({
            "iteration": iteration,
            "count": count,
            "nulls": len(null_fields),
            "error_logs": len(logs_with_error_status),
            "lulus": lulus,
        })

    passed = sum(1 for r in results if r["lulus"])
    assert passed == 3, (
        f"S13 passed {passed}/3 iterations.\n"
        + "\n".join(
            f"  iter {r['iteration']}: count={r['count']} nulls={r['nulls']} "
            f"error_logs={r['error_logs']} lulus={r['lulus']}"
            for r in results
        )
    )
