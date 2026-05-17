"""S8 — Snapshot version accuracy before and after supersession (NFR-2.2, Observational)."""
import asyncio
from unittest.mock import patch
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.db import engine
from tests.utils.sse_client import consume_sse_stream
from tests.utils.db_helpers import (
    get_snapshot_for_message,
    get_bot_messages_in_session,
    truncate_data_tables,
)
from tests.utils.ai_engine_stub import make_fake_proxy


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
            return doc_id, r.json()
    raise AssertionError(f"Document {doc_id} never reached ACTIVE")


async def _chat_and_get_bot_id(user_client, session_id, question, db):
    async with user_client.stream(
        "POST",
        "/api/v1/chat/stream",
        json={"session_id": session_id, "message": question},
    ) as response:
        assert response.status_code == 200
        await consume_sse_stream(response)
    await asyncio.sleep(0.5)
    msgs = await get_bot_messages_in_session(db, session_id)
    return msgs[-1]["id"]


async def test_s8_snapshot_version(user_client, admin_client, ai_engine_mock, sample_pdf_path):
    """3/3 iterations: snapshot T2 retains v1 version even after v2 supersession."""
    results = []

    for iteration in range(1, 4):
        sf = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with sf() as db:
            await truncate_data_tables(db)

        # Create chat session
        sess = await user_client.post("/api/v1/chat/sessions", json={"title": f"S8-iter{iteration}"})
        assert sess.status_code == 200
        session_id = sess.json()["id"]

        # STEP 1: Upload doc_v1
        doc_v1_id, doc_v1_data = await _upload_and_wait_active(
            admin_client, sample_pdf_path, f"Kalender v1 Iter{iteration}", "v1"
        )
        v1_version = doc_v1_data.get("version") or "v1"

        # STEP 2: Chat query T2 BEFORE supersession (uses v1 mock)
        with patch(
            "app.api.v1.endpoints.chat._proxy_ai_stream",
            new=make_fake_proxy(doc_v1_id, doc_v1_data["name"], v1_version),
        ):
            async with sf() as db:
                msg_t2_id = await _chat_and_get_bot_id(
                    user_client, session_id, "Kapan jadwal ujian akhir semester?", db
                )

        async with sf() as db:
            snap_t2 = await get_snapshot_for_message(db, msg_t2_id)
        assert snap_t2, "No snapshot for T2"
        assert snap_t2[0]["document_version"] == v1_version

        # STEP 3: Supersede v1 with v2
        doc_v2_id, doc_v2_data = await _upload_and_wait_active(
            admin_client, sample_pdf_path, f"Kalender v2 Iter{iteration}", "v2",
            replaces_id=doc_v1_id,
        )
        v2_version = doc_v2_data.get("version") or "v2"

        # STEP 4: Chat query T4 AFTER supersession (uses v2 mock)
        with patch(
            "app.api.v1.endpoints.chat._proxy_ai_stream",
            new=make_fake_proxy(doc_v2_id, doc_v2_data["name"], v2_version),
        ):
            async with sf() as db:
                msg_t4_id = await _chat_and_get_bot_id(
                    user_client, session_id, "Kapan jadwal ujian akhir semester?", db
                )

        async with sf() as db:
            snap_t4 = await get_snapshot_for_message(db, msg_t4_id)
            snap_t2_reread = await get_snapshot_for_message(db, msg_t2_id)

        assert snap_t4, "No snapshot for T4"
        assert snap_t4[0]["document_version"] == v2_version, f"T4 version={snap_t4[0]['document_version']}"
        assert snap_t4[0]["document_version"] != v1_version, "T4 still references old version"

        # STEP 5: T2 historical snapshot must be unchanged
        assert snap_t2_reread, "T2 snapshot disappeared after supersession"
        t2_version_now = snap_t2_reread[0]["document_version"]
        assert t2_version_now == v1_version, f"T2 version changed: {t2_version_now}"
        assert snap_t2_reread[0]["snippet"] is not None

        results.append({"iteration": iteration, "lulus": True})

    assert all(r["lulus"] for r in results), f"S8 results: {results}"
