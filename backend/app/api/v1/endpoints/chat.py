import asyncio
import json
from datetime import datetime, timezone
from typing import AsyncGenerator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlmodel.ext.asyncio.session import AsyncSession

from app.api import deps
from app.models.user import User
from app.schemas.chat import ChatRequest, CreateSessionRequest
from app import crud

router = APIRouter()


# ----------------------------------------------------------------
# Core AI integration
# ----------------------------------------------------------------

async def _call_core_ai(prompt: str) -> dict:
    """
    POST /query to Core AI and return {"answer": str, "sources": list[dict]}.

    Expected response contract:
    {
      "answer": "string",
      "sources": [
        {
          "document_id": "uuid or null",
          "document_name": "string",
          "document_version": "string or null",
          "chunk_index": 0,
          "snippet": "string",
          "page_number": null,
          "similarity_score": 0.95
        }
      ]
    }

    NOTE: Replace MOCK block with REAL block when AI service is ready.
    """
    # --- MOCK ---
    await asyncio.sleep(1.5)  # simulate retrieval + generation latency
    return {
        "answer": (
            "Halo! Berdasarkan dokumen akademik ITB yang tersedia, "
            "berikut informasi yang relevan:\n\n"
            "> *Ini adalah respons simulasi. Mesin RAG sesungguhnya akan mengambil "
            "data dari dokumen resmi kampus seperti peraturan akademik, kurikulum, "
            "dan panduan mahasiswa.*\n\n"
            "Beberapa hal yang mungkin dapat membantu:\n"
            "* Pastikan kamu merujuk pada **buku panduan akademik** tahun ajaran terkini.\n"
            "* Untuk pertanyaan spesifik terkait jadwal atau nilai, "
            "silakan cek **Portal Akademik ITB**.\n"
            "* Jika butuh bantuan lebih lanjut, kamu bisa menghubungi "
            "**Biro Akademik** fakultasmu.\n\n"
            "Apakah ada hal lain yang ingin kamu tanyakan?"
        ),
        "sources": [
            {
                "document_id": None,
                "document_name": "Peraturan Akademik ITB 2024",
                "document_version": "v2",
                "chunk_index": 0,
                "snippet": "Mahasiswa wajib mengambil minimum 12 SKS per semester kecuali pada semester akhir.",
                "page_number": 5,
                "similarity_score": 0.92,
            }
        ],
    }

    # --- REAL (uncomment when AI service is ready, remove MOCK block above) ---
    # import httpx
    # from app.core.config import settings
    # async with httpx.AsyncClient(base_url=settings.CORE_AI_URL, timeout=60.0) as client:
    #     response = await client.post("/query", json={"query": prompt})
    #     response.raise_for_status()
    #     return response.json()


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
        await asyncio.sleep(0.05)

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

    Order of operations — all DB writes complete BEFORE streaming begins:
    1. Save user ChatMessage to DB
    2. Call Core AI POST /query (synchronous, awaited in full)
    3. Save bot ChatMessage to DB
    4. Save ChatMessageSource snapshot records to DB
    5. Return StreamingResponse:
         event: sources  → always first
         event: token    → one per word
         event: done     → end of stream
    """
    # Step 1 — persist user message
    if request.session_id:
        await crud.chat.create_message(
            session=db,
            session_id=request.session_id,
            sender="user",
            content=request.message,
        )

    # Step 2 — query Core AI; capture timestamp before the call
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
    sources_payload: list[dict] = []
    if bot_msg and raw_sources:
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
        }
        for m in messages
    ]
    return {"messages": formatted_messages, "session_id": session_id}
