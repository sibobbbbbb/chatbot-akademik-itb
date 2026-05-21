"""TF-5 — Progressive disclosure: three-level source display (black-box)."""
import asyncio
from tests.utils.sse_client import consume_sse_stream


async def test_tf5_progressive_disclosure(user_client, chat_session, chat_ai_mock, db_session):
    """Verify Level 1 (metadata), Level 2 (snippet), Level 3 (context) are all present."""
    session_id = chat_session["id"]

    # Send a chat query so there are bot messages with sources
    async with user_client.stream(
        "POST",
        "/api/v1/chat/stream",
        json={"session_id": session_id, "message": "Apa syarat kelulusan program sarjana?"},
    ) as response:
        assert response.status_code == 200
        await consume_sse_stream(response)

    await asyncio.sleep(0.5)

    # STEP 1: Get session messages from history API
    resp = await user_client.get(f"/api/v1/chat/sessions/{session_id}")
    assert resp.status_code == 200
    messages = resp.json()["messages"]

    # STEP 2: Filter bot messages that have sources
    bot_msgs_with_sources = [
        m for m in messages if m["sender"] == "bot" and m.get("sources")
    ]
    assert len(bot_msgs_with_sources) >= 1, "No bot messages with sources found"

    for msg in bot_msgs_with_sources:
        for src in msg["sources"]:
            # STEP 3: Level 1 — Metadata always present
            assert src.get("document_name"), f"document_name missing: {src}"
            assert src.get("document_version"), f"document_version missing: {src}"
            assert src.get("page_number") is not None, f"page_number missing: {src}"
            assert src.get("similarity_score") is not None, f"similarity_score missing: {src}"

            # STEP 4: Level 2 — Snippet (chunk text)
            assert src.get("snippet"), f"snippet missing: {src}"

            # STEP 5: Level 3 — Parent context (at least one neighbouring chunk)
            has_prev = src.get("previous_snippet") is not None
            has_next = src.get("next_snippet") is not None
            assert has_prev or has_next, (
                f"Neither previous_snippet nor next_snippet present: {src}"
            )
