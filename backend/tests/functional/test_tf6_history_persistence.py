"""TF-6 — Sources persist identically in conversation history (black-box)."""
import asyncio
from tests.utils.sse_client import consume_sse_stream


async def test_tf6_history_persistence(user_client, chat_session, chat_ai_mock):
    """Sources from the SSE stream match sources loaded from history API."""
    session_id = chat_session["id"]

    # STEP 1: Send query and capture sources from SSE
    async with user_client.stream(
        "POST",
        "/api/v1/chat/stream",
        json={"session_id": session_id, "message": "Berapa SKS maksimal per semester?"},
    ) as response:
        assert response.status_code == 200
        sse_result = await consume_sse_stream(response)

    sources_from_sse = sse_result.sources
    assert len(sources_from_sse) >= 1, "SSE returned no sources"

    # STEP 2: Wait for BackgroundTask, then reload history
    await asyncio.sleep(0.5)

    resp = await user_client.get(f"/api/v1/chat/sessions/{session_id}")
    assert resp.status_code == 200
    messages = resp.json()["messages"]

    bot_msgs = [m for m in messages if m["sender"] == "bot" and m.get("sources")]
    assert len(bot_msgs) >= 1, "No bot messages with sources in history"

    sources_from_db = bot_msgs[-1]["sources"]
    assert len(sources_from_db) >= 1, "DB sources list is empty"

    # STEP 3: Compare critical fields — SSE snapshot must match DB snapshot
    for sse_src, db_src in zip(sources_from_sse[:3], sources_from_db[:3]):
        assert sse_src.get("document_id") == db_src.get("document_id"), (
            f"document_id mismatch: SSE={sse_src.get('document_id')} DB={db_src.get('document_id')}"
        )
        assert sse_src.get("document_version") == db_src.get("document_version"), (
            f"document_version mismatch: SSE={sse_src.get('document_version')} DB={db_src.get('document_version')}"
        )
        assert sse_src.get("snippet") == db_src.get("snippet"), (
            f"snippet mismatch: SSE={sse_src.get('snippet')!r} DB={db_src.get('snippet')!r}"
        )
