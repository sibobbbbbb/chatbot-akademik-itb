"""SQL query helpers reused across multiple test files."""
from typing import List, Optional
from sqlalchemy import text
from sqlmodel.ext.asyncio.session import AsyncSession


async def get_document_status(session: AsyncSession, document_id: str) -> Optional[str]:
    result = await session.execute(
        text("SELECT status FROM documents WHERE id = :document_id"),
        {"document_id": document_id},
    )
    row = result.fetchone()
    return row[0] if row else None


async def get_indexing_job_by_doc(session: AsyncSession, document_id: str) -> Optional[dict]:
    result = await session.execute(
        text(
            "SELECT status, error_msg, progress_pct, finished_at, started_at "
            "FROM indexing_jobs WHERE document_id = :document_id "
            "ORDER BY created_at DESC LIMIT 1"
        ),
        {"document_id": document_id},
    )
    row = result.fetchone()
    if not row:
        return None
    return {
        "status": row[0],
        "error_msg": row[1],
        "progress_pct": row[2],
        "finished_at": row[3],
        "started_at": row[4],
    }


async def count_active_documents(session: AsyncSession) -> int:
    result = await session.execute(
        text("SELECT COUNT(*) FROM documents WHERE status = 'ACTIVE'")
    )
    return result.scalar() or 0


async def get_snapshot_for_message(session: AsyncSession, message_id: str) -> List[dict]:
    result = await session.execute(
        text(
            "SELECT document_id, document_name, document_version, "
            "snippet, previous_snippet, next_snippet, "
            "page_number, similarity_score, retrieved_at "
            "FROM chat_message_sources WHERE message_id = :message_id"
        ),
        {"message_id": message_id},
    )
    rows = result.fetchall()
    return [
        {
            "document_id": r[0],
            "document_name": r[1],
            "document_version": r[2],
            "snippet": r[3],
            "previous_snippet": r[4],
            "next_snippet": r[5],
            "page_number": r[6],
            "similarity_score": r[7],
            "retrieved_at": r[8],
        }
        for r in rows
    ]


async def count_snapshots_for_messages(session: AsyncSession, message_ids: List[str]) -> int:
    if not message_ids:
        return 0
    result = await session.execute(
        text(
            "SELECT COUNT(*) FROM chat_message_sources "
            "WHERE message_id = ANY(:message_ids)"
        ),
        {"message_ids": message_ids},
    )
    return result.scalar() or 0


async def get_bot_messages_in_session(session: AsyncSession, session_id: str) -> List[dict]:
    result = await session.execute(
        text(
            "SELECT id, content FROM chat_messages "
            "WHERE session_id = :session_id AND sender = 'bot'"
        ),
        {"session_id": session_id},
    )
    rows = result.fetchall()
    return [{"id": r[0], "content": r[1]} for r in rows]


async def get_audit_logs_since(session: AsyncSession, since_timestamp) -> List[dict]:
    result = await session.execute(
        text(
            "SELECT user_identity, endpoint, action, status, timestamp "
            "FROM audit_logs WHERE timestamp > :since_timestamp ORDER BY timestamp"
        ),
        {"since_timestamp": since_timestamp},
    )
    rows = result.fetchall()
    return [
        {
            "user_identity": r[0],
            "endpoint": r[1],
            "action": r[2],
            "status": r[3],
            "timestamp": r[4],
        }
        for r in rows
    ]


async def get_full_document_timeline(
    session: AsyncSession, document_ids: List[str]
) -> List[dict]:
    if not document_ids:
        return []
    result = await session.execute(
        text(
            "SELECT d.id, d.name, d.status, d.updated_at, d.replaces_id, "
            "j.status AS job_status, j.started_at, j.finished_at, j.created_at "
            "FROM documents d "
            "LEFT JOIN indexing_jobs j ON j.document_id = d.id "
            "WHERE d.id = ANY(:document_ids) "
            "ORDER BY j.created_at ASC NULLS LAST"
        ),
        {"document_ids": document_ids},
    )
    rows = result.fetchall()
    return [
        {
            "id": r[0],
            "name": r[1],
            "status": r[2],
            "updated_at": r[3],
            "replaces_id": r[4],
            "job_status": r[5],
            "started_at": r[6],
            "finished_at": r[7],
            "job_created_at": r[8],
        }
        for r in rows
    ]


async def get_fallback_message_ids(session: AsyncSession, session_id: str) -> List[str]:
    result = await session.execute(
        text(
            "SELECT id FROM chat_messages "
            "WHERE session_id = :session_id AND sender = 'bot' "
            "AND (content ILIKE '%tidak ditemukan di dalam dokumen%' "
            "     OR content ILIKE '%informasi tersebut tidak ditemukan%' "
            "     OR content ILIKE '%maaf, informasi%')"
        ),
        {"session_id": session_id},
    )
    rows = result.fetchall()
    return [r[0] for r in rows]


async def truncate_data_tables(session: AsyncSession) -> None:
    """Truncate data tables (preserving users) for multi-iteration test cleanup."""
    await session.execute(
        text(
            "TRUNCATE audit_logs, chat_message_sources, chat_messages, "
            "chat_sessions, indexing_jobs, documents RESTART IDENTITY CASCADE"
        )
    )
    await session.commit()
