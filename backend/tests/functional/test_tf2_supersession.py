"""TF-2 — Document supersession by a newer version (black-box)."""
import asyncio
import pytest
from tests.utils.db_helpers import get_document_status


async def test_tf2_supersession(admin_client, active_document, sample_pdf_path, db_session):
    """Upload a replacement document and verify the old one becomes SUPERSEDED."""
    # STEP 1: doc_v1 is already ACTIVE via the fixture
    doc_v1_id = active_document["id"]
    assert active_document["status"] == "ACTIVE"

    # STEP 2: Upload doc_v2 that replaces doc_v1
    with open(sample_pdf_path, "rb") as f:
        resp = await admin_client.post(
            "/api/v1/admin/documents/upload",
            files={"file": ("sample_v2.pdf", f, "application/pdf")},
            data={
                "name": "Peraturan Akademik ITB 2024 (Revisi)",
                "version": "v2",
                "year": "2024",
                "access_level": "public",
                "replaces_id": doc_v1_id,
            },
        )
    assert resp.status_code == 202, f"Upload v2 failed: {resp.text}"
    doc_v2_id = resp.json()["document_id"]

    # STEP 3: Poll until doc_v2 is ACTIVE
    for _ in range(30):
        await asyncio.sleep(0.2)
        r = await admin_client.get(f"/api/v1/admin/documents/{doc_v2_id}")
        if r.status_code == 200 and r.json().get("status") == "ACTIVE":
            break
    else:
        r = await admin_client.get(f"/api/v1/admin/documents/{doc_v2_id}")
        pytest.fail(f"doc_v2 not ACTIVE after timeout: {r.json()}")

    # STEP 4: Verify both document statuses
    v1_status = await get_document_status(db_session, doc_v1_id)
    v2_status = await get_document_status(db_session, doc_v2_id)

    assert v1_status == "SUPERSEDED", f"doc_v1 status is {v1_status}, expected SUPERSEDED"
    assert v2_status == "ACTIVE", f"doc_v2 status is {v2_status}, expected ACTIVE"

    # STEP 5: Verify list — doc_v1 gone from ACTIVE, doc_v2 present
    list_resp = await admin_client.get("/api/v1/admin/documents")
    assert list_resp.status_code == 200
    all_docs = list_resp.json()["data"]
    active_ids = {d["id"] for d in all_docs if d["status"] == "ACTIVE"}
    assert doc_v2_id in active_ids, "doc_v2 not in active document list"
    assert doc_v1_id not in active_ids, "doc_v1 still appears as ACTIVE"
