import json
import logging
from datetime import datetime, timezone
from typing import AsyncGenerator

import re
import asyncio
import httpx
from fastapi import APIRouter, BackgroundTasks, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

from app.api import deps
from app.core.config import settings
from app.core.db import engine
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
# Real-passthrough SSE proxy
# ----------------------------------------------------------------

async def _proxy_ai_stream(
    message: str,
    state: dict,
) -> AsyncGenerator[str, None]:
    """
    Stream tokens directly from the AI engine to the client.

    Collects tokens and sources into *state* so the background task
    can persist them after the stream is exhausted.

    AI engine SSE format (plain `data:` lines):
      data: {"type": "sources", "content": [...]}
      data: {"type": "token",   "content": "..."}
      data: {"type": "done"}
      data: {"type": "error",   "content": "..."}

    Client SSE format (named events):
      event: sources  data: [...]
      event: token    data: "..."
      event: done     data: {}
    """
    ai_url = f"{settings.CORE_AI_URL.rstrip('/')}/api/chat"
    try:
        timeout = httpx.Timeout(connect=15.0, read=600.0, write=30.0, pool=30.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream(
                "POST",
                ai_url,
                json={"query": message},
                headers={"Accept": "text/event-stream"},
            ) as response:
                if response.status_code >= 400:
                    detail = await response.aread()
                    msg = detail.decode("utf-8", errors="ignore")
                    logger.error("AI engine error %s: %s", response.status_code, msg)
                    yield f"event: error\ndata: {json.dumps('Gagal memproses pertanyaan di AI engine.')}\n\n"
                    yield "event: done\ndata: {}\n\n"
                    return

                async for line in response.aiter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    raw_data = line[len("data:"):].strip()
                    if not raw_data:
                        continue

                    try:
                        payload = json.loads(raw_data)
                    except json.JSONDecodeError:
                        continue

                    if not isinstance(payload, dict):
                        continue

                    event_type = payload.get("type")

                    if event_type == "sources":
                        content = payload.get("content", [])
                        if isinstance(content, list):
                            state["raw_sources"] = content
                        yield f"event: sources\ndata: {json.dumps(content, ensure_ascii=False)}\n\n"

                    elif event_type == "token":
                        token = str(payload.get("content", ""))
                        if token:
                            state["answer_parts"].append(token)
                            
                            sub_tokens = re.split(r'(\s+)', token)
                            for st in sub_tokens:
                                if st:
                                    yield f"event: token\ndata: {json.dumps(st, ensure_ascii=False)}\n\n"
                                    await asyncio.sleep(0.01)
                                    
                    elif event_type == "error":
                        err_msg = str(payload.get("content", "Terjadi kesalahan di AI engine."))
                        yield f"event: error\ndata: {json.dumps(err_msg)}\n\n"
                        yield "event: done\ndata: {}\n\n"
                        return

                    elif event_type == "done":
                        break

    except Exception:
        logger.exception("Error while proxying AI engine stream")
        yield f"event: error\ndata: {json.dumps('Terjadi error saat menghubungkan ke AI engine.')}\n\n"
        return

    yield "event: done\ndata: {}\n\n"


# ----------------------------------------------------------------
# Endpoints
# ----------------------------------------------------------------

@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(deps.get_session),
    current_user: User = Depends(deps.get_current_user),
):
    """
    Receive a user message and return a real-time SSE stream.

    1. Save user ChatMessage synchronously (needed for session context).
    2. Proxy the AI engine stream token-by-token to the client.
    3. Save bot ChatMessage + sources via BackgroundTask after stream ends.
    """
    logger.info("chat stream session=%s qlen=%d", request.session_id or "none", len(request.message))

    # Step 1 — persist user message (sync — needed for session context)
    if request.session_id:
        await crud.chat.create_message(
            session=db,
            session_id=request.session_id,
            sender="user",
            content=request.message,
        )

    state: dict = {
        "answer_parts": [],
        "raw_sources": [],
        "retrieved_at": datetime.now(timezone.utc),
    }

    async def _save_bot_msg() -> None:
        """Persist bot message + source snapshots after the stream completes."""
        answer = "".join(state["answer_parts"])
        if not (request.session_id and answer):
            return
        async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with async_session() as new_db:
            try:
                bot_msg = await crud.chat.create_message(
                    session=new_db,
                    session_id=request.session_id,
                    sender="bot",
                    content=answer,
                )
                raw_sources = state["raw_sources"]
                if bot_msg and raw_sources and not _is_not_found_answer(answer):
                    await crud.chat.create_message_sources(
                        session=new_db,
                        message_id=bot_msg.id,
                        sources=raw_sources,
                        retrieved_at=state["retrieved_at"],
                    )
                logger.info("saved bot msg session=%s sources=%d", request.session_id, len(raw_sources) if raw_sources else 0)
            except Exception:
                logger.exception("BackgroundTask: failed to save bot message")

    background_tasks.add_task(_save_bot_msg)

    return StreamingResponse(
        _proxy_ai_stream(request.message, state),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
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
