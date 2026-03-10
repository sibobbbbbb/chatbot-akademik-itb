import asyncio
import json
import logging

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
import httpx
from sqlmodel.ext.asyncio.session import AsyncSession

from app.api import deps
from app.models.user import User
from app.models.chat import ChatMessage
from app.schemas.chat import ChatRequest, CreateSessionRequest
from app import crud
from app.core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)


async def rag_stream_generator(prompt: str, db: AsyncSession, session_id: str | None):
    """
    Proxy stream to ai-engine and normalize SSE format for frontend.

    Frontend expects:
    - data: "token"
    - data: [DONE]
    """
    full_response_parts: list[str] = []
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
                    yield f"data: {json.dumps('Gagal memproses pertanyaan di AI engine.')}\n\n"
                    yield "data: [DONE]\n\n"
                    return

                async for line in response.aiter_lines():
                    if not line or not line.startswith("data:"):
                        continue

                    raw_data = line[len("data:") :].strip()
                    if not raw_data:
                        continue

                    try:
                        payload = json.loads(raw_data)
                    except json.JSONDecodeError:
                        # Non-JSON chunk fallback
                        full_response_parts.append(raw_data)
                        yield f"data: {json.dumps(raw_data)}\n\n"
                        continue

                    if isinstance(payload, dict):
                        event_type = payload.get("type")

                        if event_type == "token":
                            token = str(payload.get("content", ""))
                            if token:
                                full_response_parts.append(token)
                                yield f"data: {json.dumps(token)}\n\n"

                        elif event_type == "error":
                            err_msg = str(payload.get("content", "Terjadi kesalahan di AI engine."))
                            yield f"data: {json.dumps(err_msg)}\n\n"
                            yield "data: [DONE]\n\n"
                            return

                        elif event_type == "done":
                            break
                    else:
                        token = str(payload)
                        full_response_parts.append(token)
                        yield f"data: {json.dumps(token)}\n\n"

        full_response = "".join(full_response_parts).strip()
        if session_id and full_response:
            await crud.chat.create_message(
                session=db,
                session_id=session_id,
                sender="bot",
                content=full_response,
            )

        yield "data: [DONE]\n\n"

    except Exception as e:
        logger.exception("Error while proxying AI stream")
        fallback = f"Terjadi error saat menghubungkan ke AI engine: {str(e)}"
        yield f"data: {json.dumps(fallback)}\n\n"
        yield "data: [DONE]\n\n"


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    db: AsyncSession = Depends(deps.get_session),
    current_user: User = Depends(deps.get_current_user),
):
    """
    Main endpoint to receive messages and return streaming SSE responses.
    """
    if request.session_id:
        await crud.chat.create_message(
            session=db,
            session_id=request.session_id,
            sender="user",
            content=request.message,
        )

    return StreamingResponse(
        rag_stream_generator(request.message, db, request.session_id),
        media_type="text/event-stream",
    )


@router.get("/sessions")
async def get_chat_sessions(
    db: AsyncSession = Depends(deps.get_session),
    current_user: User = Depends(deps.get_current_user),
):
    """
    Retrieve the list of chat session history belonging to the logged-in user.
    """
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
    """
    Retrieve the list of messages for a specific chat session.
    """
    messages = await crud.chat.get_session_messages(
        session=db, session_id=session_id, user_id=current_user.id
    )

    if messages is None or len(messages) == 0:
        return {"messages": [], "session_id": session_id}

    formatted_messages = [
        {
            "id": m.id,
            "sender": m.sender,
            "content": m.content,
            "created_at": m.created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        for m in messages
    ]

    return {"messages": formatted_messages, "session_id": session_id}
