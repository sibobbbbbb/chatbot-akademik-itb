import asyncio
import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from app.api import deps
from app.models.user import User
from app.schemas.chat import ChatRequest

router = APIRouter()

async def mock_rag_generator(prompt: str):
    """
    Mock generator to simulate RAG latency and local LLM streaming.
    """
    # Pretend to search documents in Vector Database for 1.5 seconds
    await asyncio.sleep(1.5)
    
    # dummy_text = f"Hello! This is a simulated streaming response from the server using Server-Sent Events (SSE). You sent the message: '{prompt}'. Currently, the RAG engine is in development. This system will be very fast once connected to the local LLM! "
    
    dummy_text = """Halo! Ini adalah contoh balasan dengan **Markdown**.

Berikut adalah alasan mengapa RAG itu keren:
* **Akurat:** Mengambil data dari dokumen kampus.
* **Cepat:** Menggunakan Vector Database.

Contoh kodenya seperti ini:
```python
print("Halo ITB!")
``` 

Semoga membantu!
"""
    
    words = dummy_text.split(" ")
    for i, word in enumerate(words):
        token = word + " " if i < len(words) - 1 else word
        yield f"data: {json.dumps(token)}\n\n"
        await asyncio.sleep(0.05)
        
    yield "data: [DONE]\n\n"


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    current_user: User = Depends(deps.get_current_user)
):
    """
    Main endpoint to receive messages and return streaming SSE responses.
    """
    # TODO: Integrate actual RAG engine and local LLM.
    return StreamingResponse(
        mock_rag_generator(request.message),
        media_type="text/event-stream"
    )