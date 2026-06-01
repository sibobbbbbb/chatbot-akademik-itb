"""S10 — Historical snapshot reconstruction after document supersession (NFR-2.2, Observational).

Tests that a ChatMessageSource snapshot is readable from PostgreSQL alone
after the source document is superseded and its ChromaDB embedding has been
removed (TL-B4). Proves PostgreSQL snapshot independence from ChromaDB.
"""
import asyncio
from unittest.mock import patch
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.db import engine
from tests.utils.ai_engine_stub import make_fake_proxy
from tests.utils.sse_client import consume_sse_stream
from tests.utils.db_helpers import (
    get_bot_messages_in_session,
    get_snapshot_for_message,
    truncate_data_tables,
)


async def test_s10_historical_reconstruction(
    admin_client,
    user_client,
    ai_engine_mock,
    db_session,
    sample_pdf_path,
):
    """3/3 iterations: snapshot readable from PostgreSQL alone after document supersession."""
    results = []

    for iteration in range(1, 4):
        # Reset data tables between iterations (preserves users + JWT tokens)
        if iteration > 1:
            sf = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
            async with sf() as db:
                await truncate_data_tables(db)

        # ── Step 1: Upload doc_v1 and wait for ACTIVE ─────────────────────
        with open(sample_pdf_path, "rb") as f:
            resp = await admin_client.post(
                "/api/v1/admin/documents/upload",
                files={"file": (f"s10_v1_iter{iteration}.pdf", f, "application/pdf")},
                data={
                    "name": f"S10 Peraturan Akademik Iter{iteration}",
                    "version": "v1",
                    "year": "2024",
                },
            )
        assert resp.status_code == 202, f"Iter {iteration}: upload v1 failed: {resp.text}"
        doc_v1_id = resp.json()["document_id"]

        r = None
        for _ in range(40):
            await asyncio.sleep(0.2)
            r = await admin_client.get(f"/api/v1/admin/documents/{doc_v1_id}")
            if r.status_code == 200 and r.json().get("status") == "ACTIVE":
                break
        assert r is not None and r.json().get("status") == "ACTIVE", (
            f"Iter {iteration}: doc_v1 never reached ACTIVE"
        )
        doc_v1_name = r.json().get("name", f"S10 Peraturan Akademik Iter{iteration}")
        doc_v1_version = r.json().get("version") or "v1"

        # ── Step 2: Create chat session and send query using doc_v1 context ──
        sess_resp = await user_client.post(
            "/api/v1/chat/sessions",
            json={"title": f"S10 Session Iter{iteration}"},
        )
        assert sess_resp.status_code == 200, f"Iter {iteration}: session creation failed"
        session_id = sess_resp.json()["id"]

        fake_proxy = make_fake_proxy(
            document_id=doc_v1_id,
            document_name=doc_v1_name,
            document_version=doc_v1_version,
        )
        with patch("app.api.v1.endpoints.chat._proxy_ai_stream", new=fake_proxy):
            async with user_client.stream(
                "POST",
                "/api/v1/chat/stream",
                json={"session_id": session_id, "message": "Apa itu kegiatan kokurikuler?"},
            ) as response:
                assert response.status_code == 200
                sse_result = await consume_sse_stream(response)
            assert sse_result.done, f"Iter {iteration}: SSE stream did not complete"

        await asyncio.sleep(0.5)  # wait for BackgroundTask (_save_bot_msg)

        # ── Step 3: Verify snapshot T2 was created with doc_v1 version ───────
        bot_msgs = await get_bot_messages_in_session(db_session, session_id)
        assert len(bot_msgs) >= 1, f"Iter {iteration}: no bot messages saved to DB"
        bot_msg_id = bot_msgs[0]["id"]

        snapshot_before = await get_snapshot_for_message(db_session, bot_msg_id)
        assert len(snapshot_before) > 0, (
            f"Iter {iteration}: no snapshot before supersession"
        )
        assert snapshot_before[0]["document_version"] == doc_v1_version, (
            f"Iter {iteration}: pre-supersession snapshot version "
            f"{snapshot_before[0]['document_version']!r} != {doc_v1_version!r}"
        )
        await db_session.commit()  # release open transaction before Saga B modifies rows

        # ── Step 4: Saga B — supersede doc_v1 with doc_v2 ────────────────────
        # After this: doc_v1.status=SUPERSEDED, v1 embedding removed from ChromaDB (TL-B4),
        # v2 embedding indexed in ChromaDB.
        with open(sample_pdf_path, "rb") as f:
            resp2 = await admin_client.post(
                "/api/v1/admin/documents/upload",
                files={"file": (f"s10_v2_iter{iteration}.pdf", f, "application/pdf")},
                data={
                    "name": f"S10 Peraturan Akademik Iter{iteration} (Revisi)",
                    "version": "v2",
                    "year": "2024",
                    "replaces_id": doc_v1_id,
                },
            )
        assert resp2.status_code == 202, f"Iter {iteration}: upload v2 failed: {resp2.text}"
        doc_v2_id = resp2.json()["document_id"]

        r2 = None
        for _ in range(40):
            await asyncio.sleep(0.2)
            r2 = await admin_client.get(f"/api/v1/admin/documents/{doc_v2_id}")
            if r2.status_code == 200 and r2.json().get("status") == "ACTIVE":
                break
        assert r2 is not None and r2.json().get("status") == "ACTIVE", (
            f"Iter {iteration}: doc_v2 never reached ACTIVE"
        )

        # ── Step 5: Verify historical snapshot via chat history endpoint ──────
        hist_resp = await user_client.get(f"/api/v1/chat/sessions/{session_id}")
        v1 = hist_resp.status_code == 200  # session still accessible after supersession

        messages = hist_resp.json().get("messages", []) if v1 else []
        bot_message_with_sources = next(
            (m for m in messages if m.get("sender") == "bot" and m.get("sources")),
            None,
        )
        v2 = bot_message_with_sources is not None  # bot message with sources exists

        if v2:
            src = bot_message_with_sources["sources"][0]
            v3 = src.get("snippet") is not None           # snippet preserved in PostgreSQL
            v4 = src.get("document_name") is not None     # denormalized name preserved
            v5 = src.get("document_version") == doc_v1_version  # historical version correct
            v6 = (                                        # neighbouring chunk context preserved
                src.get("previous_snippet") is not None
                or src.get("next_snippet") is not None
            )
        else:
            v3 = v4 = v5 = v6 = False

        # SQL verification — data must be readable directly from chat_message_sources
        snapshot_after = await get_snapshot_for_message(db_session, bot_msg_id)
        sql_ok = (
            len(snapshot_after) > 0
            and snapshot_after[0]["snippet"] is not None
            and snapshot_after[0]["document_name"] is not None
            and snapshot_after[0]["document_version"] == doc_v1_version
            and snapshot_after[0]["retrieved_at"] is not None
        )
        await db_session.commit()  # close transaction before next iteration's truncate

        lulus = v1 and v2 and v3 and v4 and v5 and sql_ok
        results.append({
            "iteration": iteration,
            "v1_accessible": v1,
            "v2_has_sources": v2,
            "v3_snippet": v3,
            "v4_doc_name": v4,
            "v5_version_match": v5,
            "v6_context": v6,
            "sql_ok": sql_ok,
            "lulus": lulus,
        })

    passed = sum(1 for r in results if r["lulus"])
    assert passed == 3, (
        f"S10 passed {passed}/3 iterations.\n"
        + "\n".join(
            f"  iter {r['iteration']}: "
            f"V1={r['v1_accessible']} V2={r['v2_has_sources']} V3={r['v3_snippet']} "
            f"V4={r['v4_doc_name']} V5={r['v5_version_match']} V6={r['v6_context']} "
            f"sql={r['sql_ok']}"
            for r in results
        )
    )
