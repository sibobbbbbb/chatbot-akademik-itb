"""TF-4 — Chat query with SSE streaming response (black-box)."""
import asyncio
from tests.utils.sse_client import consume_sse_stream
from tests.utils.db_helpers import get_bot_messages_in_session, get_snapshot_for_message


async def test_tf4_chat_streaming(user_client, chat_session, chat_ai_mock, db_session):
    """Verify SSE event order, full text delivery, and snapshot persistence."""
    session_id = chat_session["id"]

    # STEP 2 & 3: Send message and consume SSE stream
    async with user_client.stream(
        "POST",
        "/api/v1/chat/stream",
        json={"session_id": session_id, "message": "Apa itu kegiatan kokurikuler?"},
    ) as response:
        assert response.status_code == 200
        sse_result = await consume_sse_stream(response)

    # STEP 4: Verify event ordering — sources MUST come first
    assert sse_result.first_event_type == "sources", (
        f"First event was '{sse_result.first_event_type}', expected 'sources'"
    )
    assert len(sse_result.events_order) > 0
    assert sse_result.events_order[0] == "sources", "sources event not first in order"
    assert "token" in sse_result.events_order, "No token events received"
    assert "done" in sse_result.events_order, "done event not received"
    assert sse_result.done is True, "SSE stream did not complete"
    assert sse_result.full_text, "full_text is empty"

    # STEP 5: Wait for BackgroundTask (_save_bot_msg) to persist to DB
    await asyncio.sleep(0.5)

    # STEP 6: Verify snapshot saved to DB
    bot_msgs = await get_bot_messages_in_session(db_session, session_id)
    assert len(bot_msgs) >= 1, "No bot messages found in DB"

    bot_msg_id = bot_msgs[0]["id"]
    snapshots = await get_snapshot_for_message(db_session, bot_msg_id)
    assert len(snapshots) >= 1, "No ChatMessageSource records saved"

    src = snapshots[0]
    assert src["document_id"] is not None, "document_id is null in snapshot"
    assert src["document_name"], "document_name is null"
    assert src["document_version"], "document_version is null"
    assert src["snippet"], "snippet is null"
    assert src["retrieved_at"] is not None, "retrieved_at is null"
