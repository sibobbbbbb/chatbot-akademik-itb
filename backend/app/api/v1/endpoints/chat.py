import asyncio
import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlmodel.ext.asyncio.session import AsyncSession

from app.api import deps
from app.models.user import User
from app.models.chat import ChatMessage
from app.schemas.chat import ChatRequest, CreateSessionRequest
from app import crud

router = APIRouter()


async def mock_rag_generator(prompt: str, db: AsyncSession, session_id: str | None):
    """
    Mock generator to simulate RAG latency and local LLM streaming.
    """
    # Pretend to search documents in Vector Database for 1.5 seconds
    await asyncio.sleep(1.5)

    dummy_text = f"""Halo! Kamu bertanya tentang: **"{prompt}"**

Berdasarkan dokumen akademik ITB yang tersedia, berikut informasi yang relevan:

> *Ini adalah respons simulasi. Mesin RAG sesungguhnya akan mengambil data dari dokumen resmi kampus seperti peraturan akademik, kurikulum, dan panduan mahasiswa.*

Beberapa hal yang mungkin dapat membantu:
* Pastikan kamu merujuk pada **buku panduan akademik** tahun ajaran terkini.
* Untuk pertanyaan spesifik terkait jadwal atau nilai, silakan cek **Portal Akademik ITB**.
* Jika butuh bantuan lebih lanjut, kamu bisa menghubungi **Biro Akademik** fakultasmu.

Apakah ada hal lain yang ingin kamu tanyakan?
"""

    words = dummy_text.split(" ")
    for i, word in enumerate(words):
        token = word + " " if i < len(words) - 1 else word
        yield f"data: {json.dumps(token)}\n\n"
        await asyncio.sleep(0.05)

    if session_id:
        bot_msg = ChatMessage(session_id=session_id, sender="bot", content=dummy_text)
    db.add(bot_msg)
    await db.commit()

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
    # TODO: Integrate actual RAG engine and local LLM.
    if request.session_id:
        await crud.chat.create_message(
            session=db,
            session_id=request.session_id,
            sender="user",
            content=request.message,
        )
    return StreamingResponse(
        mock_rag_generator(request.message, db, request.session_id),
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
