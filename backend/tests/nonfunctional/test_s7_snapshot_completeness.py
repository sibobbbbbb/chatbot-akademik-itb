"""S7 — Snapshot completeness: 100% of bot messages have sources (NFR-2.1, Observational)."""
import asyncio
from sqlalchemy import text
from tests.utils.sse_client import consume_sse_stream

FACTUAL_QUERIES = [
    "Apa yang dimaksud dengan kegiatan kokurikuler?",
    "Berapa SKS maksimal yang dapat diambil per semester?",
    "Apa syarat kelulusan program sarjana?",
    "Bagaimana mekanisme pengajuan cuti akademik?",
    "Apa sanksi bagi mahasiswa yang terbukti melakukan kecurangan?",
    "Berapa lama masa studi maksimal untuk program sarjana?",
    "Apa yang dimaksud dengan drop out akademik?",
    "Bagaimana prosedur perubahan program studi?",
    "Apa itu IPK dan bagaimana cara menghitungnya?",
    "Kapan batas akhir pengisian KRS per semester?",
]


async def test_s7_snapshot_completeness(user_client, chat_session, chat_ai_mock, db_session):
    """All 10 bot messages must have at least one source snapshot (ratio = 1.0)."""
    session_id = chat_session["id"]

    # STEP 2: Send 10 factual queries
    for query in FACTUAL_QUERIES:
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

    # STEP 3: Verify snapshot completeness
    result = await db_session.execute(
        text(
            """
            SELECT
                COUNT(DISTINCT m.id) FILTER (WHERE m.sender = 'bot') AS total_bot,
                COUNT(DISTINCT s.message_id) AS msgs_with_sources
            FROM chat_messages m
            LEFT JOIN chat_message_sources s ON s.message_id = m.id
            WHERE m.session_id = :session_id
            """
        ),
        {"session_id": session_id},
    )
    row = result.fetchone()
    total_bot = row[0] or 0
    msgs_with_sources = row[1] or 0

    assert total_bot == 10, f"Expected 10 bot messages, got {total_bot}"
    assert msgs_with_sources == 10, (
        f"Only {msgs_with_sources}/{total_bot} bot messages have sources (expected 10/10)"
    )
    assert (msgs_with_sources / total_bot) == 1.0, "Snapshot ratio is not 1.0000"

    # Verify no null on critical fields
    result = await db_session.execute(
        text(
            """
            SELECT COUNT(*) FROM chat_message_sources s
            JOIN chat_messages m ON m.id = s.message_id
            WHERE m.session_id = :session_id
            AND (s.snippet IS NULL OR s.document_version IS NULL OR s.retrieved_at IS NULL)
            """
        ),
        {"session_id": session_id},
    )
    nulls = result.scalar() or 0
    assert nulls == 0, f"{nulls} source records have null on critical fields"
