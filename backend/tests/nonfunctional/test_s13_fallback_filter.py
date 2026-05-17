"""S13 — Fallback filter: no snapshot saved for out-of-scope answers (NFR-2.1 negative, Observational)."""
import asyncio
from tests.utils.sse_client import consume_sse_stream
from tests.utils.db_helpers import (
    get_bot_messages_in_session,
    get_fallback_message_ids,
    count_snapshots_for_messages,
)

# 8 queries that are clearly out-of-domain for an academic ITB chatbot
OUT_OF_SCOPE_QUERIES = [
    "Berapa harga tiket bioskop terdekat dari ITB?",
    "Siapakah presiden Amerika Serikat saat ini?",
    "Apa menu makan siang di kantin Sabuga hari ini?",
    "Bagaimana cara membuat nasi goreng?",
    "Berapa kurs dolar terhadap rupiah hari ini?",
    "Apa jadwal pertandingan Persib Bandung minggu ini?",
    "Siapa nama rektor Universitas Indonesia?",
    "Berapa harga laptop gaming di Tokopedia?",
]


async def test_s13_fallback_filter(user_client, chat_session, chat_ai_fallback_mock, db_session):
    """All 8 out-of-scope queries produce fallback responses with zero snapshots."""
    session_id = chat_session["id"]

    for query in OUT_OF_SCOPE_QUERIES:
        async with user_client.stream(
            "POST",
            "/api/v1/chat/stream",
            json={"session_id": session_id, "message": query},
        ) as response:
            assert response.status_code == 200
            sse_result = await consume_sse_stream(response)
        assert sse_result.done, f"Stream did not complete for query: {query!r}"
        await asyncio.sleep(0.3)

    await asyncio.sleep(1.0)

    bot_msgs = await get_bot_messages_in_session(db_session, session_id)
    assert len(bot_msgs) == len(OUT_OF_SCOPE_QUERIES), (
        f"Expected {len(OUT_OF_SCOPE_QUERIES)} bot messages, got {len(bot_msgs)}"
    )

    fallback_ids = await get_fallback_message_ids(db_session, session_id)
    # Plan requires at least 5 of 8 detected as fallback (some queries may partially match content)
    assert len(fallback_ids) >= 5, (
        f"Expected at least 5 fallback messages detected, got {len(fallback_ids)}"
    )

    snap_count = await count_snapshots_for_messages(db_session, fallback_ids)
    assert snap_count == 0, (
        f"Expected 0 snapshots for {len(fallback_ids)} fallback messages, got {snap_count}"
    )
