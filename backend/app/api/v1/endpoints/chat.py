import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import AsyncGenerator

import httpx
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlmodel.ext.asyncio.session import AsyncSession

from app.api import deps
from app.core.config import settings
from app.models.user import User
from app.schemas.chat import ChatRequest, CreateSessionRequest
from app import crud

router = APIRouter()
logger = logging.getLogger(__name__)

_NOT_FOUND_PHRASES = [
    "tidak ditemukan di dalam dokumen",
    "informasi tersebut tidak ditemukan",
    "maaf, informasi",
]

def _is_not_found_answer(answer: str) -> bool:
    lower = answer.lower()
    return any(phrase in lower for phrase in _NOT_FOUND_PHRASES)


# ----------------------------------------------------------------
# Core AI integration
# ----------------------------------------------------------------

async def _call_core_ai(prompt: str) -> dict:
    """
    Call the AI engine at CORE_AI_URL/api/chat, collect the full streamed
    response, and return {"answer": str, "sources": list[dict]}.

    The AI engine streams SSE events in this format:
      data: {"type": "token",  "content": "..."}
      data: {"type": "done"}
      data: {"type": "error",  "content": "..."}

    NOTE: sources are not yet returned by the AI engine.
    Update this function when the /api/chat contract is extended with sources.
    """
    full_response_parts: list[str] = []
    raw_sources: list[dict] = []
    ai_url = f"{settings.CORE_AI_URL.rstrip('/')}/api/chat"

    try:
        timeout = httpx.Timeout(connect=15.0, read=600.0, write=30.0, pool=30.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream(
                "POST",
                ai_url,
                json={"query": prompt},
                headers={"Accept": "text/event-stream"},
            ) as response:
                if response.status_code >= 400:
                    detail = await response.aread()
                    msg = detail.decode("utf-8", errors="ignore")
                    logger.error("AI engine error %s: %s", response.status_code, msg)
                    return {
                        "answer": "Gagal memproses pertanyaan di AI engine.",
                        "sources": [],
                    }

                async for line in response.aiter_lines():
                    if not line or not line.startswith("data:"):
                        continue

                    raw_data = line[len("data:"):].strip()
                    if not raw_data:
                        continue

                    try:
                        payload = json.loads(raw_data)
                    except json.JSONDecodeError:
                        full_response_parts.append(raw_data)
                        continue

                    if isinstance(payload, dict):
                        event_type = payload.get("type")

                        if event_type == "sources":
                            content = payload.get("content", [])
                            if isinstance(content, list):
                                raw_sources = content

                        elif event_type == "token":
                            token = str(payload.get("content", ""))
                            if token:
                                full_response_parts.append(token)

                        elif event_type == "error":
                            err_msg = str(
                                payload.get("content", "Terjadi kesalahan di AI engine.")
                            )
                            return {"answer": err_msg, "sources": []}

                        elif event_type == "done":
                            break
                    else:
                        full_response_parts.append(str(payload))

    except Exception:
        logger.exception("Error while calling AI engine")
        return {
            "answer": "Terjadi error saat menghubungkan ke AI engine.",
            "sources": [],
        }

    return {
        "answer": "".join(full_response_parts).strip(),
        "sources": raw_sources,
    }


# ----------------------------------------------------------------
# SSE stream generator
# ----------------------------------------------------------------

async def _sse_stream(
    answer: str,
    sources_payload: list[dict],
) -> AsyncGenerator[str, None]:
    """
    Yield SSE events in guaranteed order:
      1. event: sources  — always first, even when list is empty
      2. event: token    — one per word, with a small delay to simulate streaming
      3. event: done     — signals end of stream to the client
    """
    # 1. Sources — always the first event
    yield f"event: sources\ndata: {json.dumps(sources_payload)}\n\n"

    # 2. Tokens
    words = answer.split(" ")
    for i, word in enumerate(words):
        token = word + (" " if i < len(words) - 1 else "")
        yield f"event: token\ndata: {json.dumps(token)}\n\n"
        await asyncio.sleep(0.01)

    # 3. Done
    yield "event: done\ndata: {}\n\n"


# ----------------------------------------------------------------
# Endpoints
# ----------------------------------------------------------------

@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    db: AsyncSession = Depends(deps.get_session),
    current_user: User = Depends(deps.get_current_user),
):
    """
    Receive a user message and return a streaming SSE response.

    All DB writes complete BEFORE streaming begins:
    1. Save user ChatMessage to DB
    2. Call Core AI (collects full answer synchronously)
    3. Save bot ChatMessage to DB
    4. Save ChatMessageSource records to DB
    5. Stream: event:sources → event:token (per word) → event:done
    """
    # Step 1 — persist user message
    if request.session_id:
        await crud.chat.create_message(
            session=db,
            session_id=request.session_id,
            sender="user",
            content=request.message,
        )

    # Step 2 — call Core AI; capture timestamp before the call
    retrieved_at = datetime.now(timezone.utc)
    ai_response = await _call_core_ai(request.message)
    answer: str = ai_response.get("answer", "")
    raw_sources: list[dict] = ai_response.get("sources", [])

    # Step 3 — persist bot message
    bot_msg = None
    if request.session_id and answer:
        bot_msg = await crud.chat.create_message(
            session=db,
            session_id=request.session_id,
            sender="bot",
            content=answer,
        )

    # Step 4 — persist source snapshots + build SSE payload
    # Skip sources when AI answer indicates information was not found in documents
    sources_payload: list[dict] = []
    if bot_msg and raw_sources and not _is_not_found_answer(answer):
        await crud.chat.create_message_sources(
            session=db,
            message_id=bot_msg.id,
            sources=raw_sources,
            retrieved_at=retrieved_at,
        )
        sources_payload = [
            {
                "document_id": s.get("document_id"),
                "document_name": s.get("document_name", ""),
                "document_version": s.get("document_version"),
                "chunk_index": s.get("chunk_index"),
                "snippet": s.get("snippet", ""),
                "previous_snippet": s.get("previous_snippet"),
                "next_snippet": s.get("next_snippet"),
                "similarity_score": s.get("similarity_score", 0.0),
            }
            for s in raw_sources
        ]

    # Step 5 — stream
    return StreamingResponse(
        _sse_stream(answer, sources_payload),
        media_type="text/event-stream",
    )


@router.get("/sessions")
async def get_chat_sessions(
    db: AsyncSession = Depends(deps.get_session),
    current_user: User = Depends(deps.get_current_user),
):
    """Retrieve the list of chat sessions belonging to the logged-in user."""
    sessions = await crud.chat.get_user_sessions(session=db, user_id=current_user.id)

    formatted_sessions = [
        {
            "id": s.id,
            "title": s.title,
            "created_at": s.created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "updated_at": s.updated_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "message_count": len(s.messages),
        }
        for s in sessions
    ]
    return {"sessions": formatted_sessions, "total": len(formatted_sessions)}


@router.post("/sessions")
async def create_chat_session(
    request: CreateSessionRequest,
    db: AsyncSession = Depends(deps.get_session),
    current_user: User = Depends(deps.get_current_user),
):
    """Create a new chat session with the given title."""
    new_session = await crud.chat.create_session(
        session=db, user_id=current_user.id, title=request.title
    )
    return {
        "id": new_session.id,
        "title": new_session.title,
        "created_at": new_session.created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "updated_at": new_session.updated_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "message_count": 0,
    }


@router.get("/sessions/{session_id}")
async def get_chat_session_messages(
    session_id: str,
    db: AsyncSession = Depends(deps.get_session),
    current_user: User = Depends(deps.get_current_user),
):
    """Retrieve messages for a specific session (validates user ownership)."""
    messages = await crud.chat.get_session_messages(
        session=db, session_id=session_id, user_id=current_user.id
    )

    if not messages:
        return {"messages": [], "session_id": session_id}

    formatted_messages = [
        {
            "id": m.id,
            "sender": m.sender,
            "content": m.content,
            "created_at": m.created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sources": [
                {
                    "document_id": s.document_id,
                    "document_name": s.document_name,
                    "document_version": s.document_version,
                    "chunk_index": s.chunk_index,
                    "snippet": s.snippet,
                    "previous_snippet": s.previous_snippet,
                    "next_snippet": s.next_snippet,
                    "page_number": s.page_number,
                    "similarity_score": s.similarity_score,
                }
                for s in m.sources
            ] if m.sources else [],
        }
        for m in messages
    ]
    return {"messages": formatted_messages, "session_id": session_id}
