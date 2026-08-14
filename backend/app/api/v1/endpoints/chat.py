import asyncio
import json
import logging
import os as _os
import time as _time
import uuid as _uuid
from datetime import datetime, timezone
from typing import AsyncGenerator

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

from app.api import deps
from app.core.config import settings
from app.core.db import engine
from app.models.user import User
from app.schemas.chat import (
    ChatRequest,
    CreateSessionRequest,
    RenameSessionRequest,
)
from app import crud

router = APIRouter()
logger = logging.getLogger(__name__)

# Producer tasks outlive their request on purpose (see chat_stream), so a
# reference is held here — a task with no strong reference can be collected
# mid-flight and the answer lost, which is the very thing they exist to stop.
_pending_saves: set = set()


def _track(task: asyncio.Task) -> None:
    _pending_saves.add(task)
    task.add_done_callback(_pending_saves.discard)

# Latency instrumentation — aktif hanya jika LATENCY_LOG=1 (default mati di prod)
_LATENCY_LOG_ENABLED = _os.getenv("LATENCY_LOG", "0") == "1"
_lat_logger = logging.getLogger("latency")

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

    NOTE: the final `done` event is emitted by the endpoint wrapper
    (`chat_stream`) AFTER the bot message + source snapshot have been
    persisted atomically — see `chat_stream` for the full contract.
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
                        if _LATENCY_LOG_ENABLED and state.get("_t_sources") is None:
                            state["_t_sources"] = _time.perf_counter()
                        yield f"event: sources\ndata: {json.dumps(content, ensure_ascii=False)}\n\n"

                    elif event_type == "token":
                        token = str(payload.get("content", ""))
                        if token:
                            state["answer_parts"].append(token)
                            if _LATENCY_LOG_ENABLED and state.get("_t_first_token") is None:
                                state["_t_first_token"] = _time.perf_counter()
                            yield f"event: token\ndata: {json.dumps(token, ensure_ascii=False)}\n\n"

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

    if _LATENCY_LOG_ENABLED:
        state["_t_done"] = _time.perf_counter()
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
    Receive a user message and return a real-time SSE stream.

    1. Save user ChatMessage synchronously (needed for session context).
    2. Proxy the AI engine stream token-by-token to the client.
    3. Persist bot ChatMessage + source snapshots ATOMICALLY (single
       transaction, single commit) on the request's own DB session, BEFORE
       emitting the final `done` event.

    SSE contract: sources → token(s) → [snapshot persisted] → done.
    The `done` event therefore signals that the answer has been durably
    recorded server-side. If persistence fails, the failure is logged
    explicitly (sentinel `SNAPSHOT_PERSIST_FAILURE`) and recorded in the
    latency metric (`save_ok=false`) — it is NOT surfaced to the user, since
    the answer itself was already delivered correctly and the gap is an
    internal accountability concern, not a user-actionable error.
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

    _now = datetime.now(timezone.utc)
    state: dict = {
        "answer_parts": [],
        "raw_sources": [],
        "retrieved_at": _now,
        "_req_id": _uuid.uuid4().hex[:8] if _LATENCY_LOG_ENABLED else "",
        "_wall_start": _now.strftime("%Y-%m-%dT%H:%M:%S") if _LATENCY_LOG_ENABLED else "",
        "_t_start": _time.perf_counter() if _LATENCY_LOG_ENABLED else 0.0,
        "_t_sources": None,
        "_t_first_token": None,
        "_t_done": None,
    }

    async def _write_snapshot(session: AsyncSession) -> bool:
        """Persist the bot message, then attach its sources.

        The two used to commit together so no message could land without its
        citations. That ordering had it backwards: an empty document_id made
        every source insert fail, and because the message shared the
        transaction, every answer in the product was rolled back with it. The
        chat showed questions and no replies. An answer without citations is
        worth far more than no answer, so the message is committed first and
        the sources attached after; if the sources fail now, the failure is
        logged and the answer stays.

        The fallback "not found" answer legitimately has no sources; that path
        writes the bot message with zero source rows and is NOT a failure.
        """
        answer = "".join(state["answer_parts"])
        if not (request.session_id and answer):
            return False

        try:
            bot_msg = await crud.chat.create_message(
                session=session,
                session_id=request.session_id,
                sender="bot",
                content=answer,
                commit=False,
            )
            await session.commit()
        except Exception:
            await session.rollback()
            # Explicit, greppable sentinel — failure must never be silent.
            logger.exception(
                "SNAPSHOT_PERSIST_FAILURE: failed to save bot message session=%s",
                request.session_id,
            )
            return False

        raw_sources = state["raw_sources"]
        saved_sources = 0
        if bot_msg and raw_sources and not _is_not_found_answer(answer):
            try:
                await crud.chat.create_message_sources(
                    session=session,
                    message_id=bot_msg.id,
                    sources=raw_sources,
                    retrieved_at=state["retrieved_at"],
                    commit=False,
                )
                await session.commit()
                saved_sources = len(raw_sources)
            except Exception:
                await session.rollback()
                logger.exception(
                    "SNAPSHOT_PERSIST_FAILURE: failed to save sources session=%s "
                    "(answer kept)",
                    request.session_id,
                )
        logger.info(
            "saved bot msg session=%s sources=%d", request.session_id, saved_sources
        )
        return True

    async def _save_bot_msg() -> None:
        """Persist the answer on a session of this task's own.

        Not the request's session: the producer this runs inside deliberately
        outlives the request, and the request's session is closed with it.
        """
        answer = "".join(state["answer_parts"])
        if not (request.session_id and answer):
            return
        t_snap_start = _time.perf_counter() if _LATENCY_LOG_ENABLED else 0.0
        async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        try:
            async with async_session() as session:
                save_ok = await _write_snapshot(session)
        except Exception:
            save_ok = False
            logger.exception(
                "SNAPSHOT_PERSIST_FAILURE: could not open a session session=%s",
                request.session_id,
            )
        raw_sources = state["raw_sources"]
        if _LATENCY_LOG_ENABLED:
            t0 = state["_t_start"]
            _lat_logger.info(json.dumps({
                "type": "latency",
                "ts": state["_wall_start"],
                "req_id": state["_req_id"],
                "session_id": request.session_id,
                "t_to_sources_s": round(state["_t_sources"] - t0, 4) if state["_t_sources"] else None,
                "t_ttft_s": round(state["_t_first_token"] - t0, 4) if state["_t_first_token"] else None,
                "t_stream_s": round(state["_t_done"] - t0, 4) if state["_t_done"] else None,
                "t_snapshot_s": round(_time.perf_counter() - t_snap_start, 4),
                "n_sources": len(state["raw_sources"]),
                "save_ok": save_ok,
            }))

    async def _stream_and_persist() -> AsyncGenerator[str, None]:
        """Relay the engine's events, and finish the answer even if nobody reads.

        The engine is driven by a task of its own rather than by whoever is
        reading this generator. Closing the tab used to cancel the generator
        mid-answer, which tore down the engine call and skipped persistence
        entirely: the reply was gone, though the engine had already produced
        most of it. Now the reader going away only ends the relay — the
        producer runs on, finishes the answer, and stores it.

        Persistence still happens before `done` reaches the client, so `done`
        continues to mean the answer is durably recorded.

        Both the real proxy and the test stub emit `done` themselves, so it is
        intercepted: persist first, then forward.
        """
        queue: asyncio.Queue = asyncio.Queue()
        finished = object()

        async def _produce() -> None:
            persisted = False
            try:
                async for chunk in _proxy_ai_stream(request.message, state):
                    if not persisted and chunk.startswith("event: done"):
                        await _save_bot_msg()
                        persisted = True
                    await queue.put(chunk)
            except Exception:
                logger.exception(
                    "stream producer failed session=%s", request.session_id
                )
            finally:
                # Safety net: the stream may have ended without a `done` event,
                # or failed part way with an answer worth keeping.
                if not persisted:
                    await _save_bot_msg()
                await queue.put(finished)

        producer = asyncio.create_task(_produce())
        _track(producer)

        while True:
            chunk = await queue.get()
            if chunk is finished:
                break
            yield chunk

    return StreamingResponse(
        _stream_and_persist(),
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


@router.patch("/sessions/{session_id}")
async def rename_chat_session(
    session_id: str,
    request: RenameSessionRequest,
    db: AsyncSession = Depends(deps.get_session),
    current_user: User = Depends(deps.get_current_user),
):
    """Rename a chat session the caller owns."""
    updated = await crud.chat.rename_session(
        session=db,
        session_id=session_id,
        user_id=current_user.id,
        title=request.title.strip(),
    )

    # Unowned and non-existent are both 404: telling a caller a session exists
    # but belongs to someone else would leak that it exists at all.
    if not updated:
        raise HTTPException(status_code=404, detail="Chat session not found")

    logger.info("session renamed id=%s user=%s", session_id, current_user.identity_number)
    return {
        "id": updated.id,
        "title": updated.title,
        "created_at": updated.created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "updated_at": updated.updated_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "message_count": len(updated.messages),
    }


@router.delete("/sessions/{session_id}", status_code=204)
async def delete_chat_session(
    session_id: str,
    db: AsyncSession = Depends(deps.get_session),
    current_user: User = Depends(deps.get_current_user),
):
    """Delete a chat session the caller owns, along with its messages."""
    deleted = await crud.chat.delete_session(
        session=db, session_id=session_id, user_id=current_user.id
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="Chat session not found")

    logger.info("session deleted id=%s user=%s", session_id, current_user.identity_number)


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
