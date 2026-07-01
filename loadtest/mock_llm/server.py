"""
Mock OpenAI-compatible LLM server untuk load testing lokal.

Membedakan 3 jenis panggilan berdasarkan stream + max_tokens:
  - stream=True                 → generasi: SSE stream ~100 token kalengan
  - stream=False, max_tokens<=5  → domain classifier: returns "ya"
  - stream=False, max_tokens>5   → query rewrite: echo query pengguna

Tidak ada artificial delay — kecepatan response mencerminkan overhead
jaringan dan marshalling saja, bukan latensi model.
"""
import asyncio
import json

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

app = FastAPI(title="LLM Mock", version="1.0.0")

_CANNED_TOKENS = (
    "Berdasarkan dokumen resmi yang tersedia, berikut adalah informasi "
    "yang Anda tanyakan. Ketentuan ini diatur dalam peraturan akademik "
    "Institut Teknologi Bandung yang berlaku. Mahasiswa diwajibkan "
    "memenuhi persyaratan yang telah ditetapkan oleh institusi sesuai "
    "dengan program studi masing-masing. Untuk informasi lebih lanjut "
    "dapat menghubungi bagian akademik fakultas yang bersangkutan."
).split()


def _sse_chunk(content: str, finish: bool = False) -> str:
    payload = {
        "id": "mock-chunk",
        "object": "chat.completion.chunk",
        "choices": [
            {
                "index": 0,
                "delta": {} if finish else {"content": content},
                "finish_reason": "stop" if finish else None,
            }
        ],
    }
    return f"data: {json.dumps(payload)}\n\n"


async def _stream_generation():
    for token in _CANNED_TOKENS:
        yield _sse_chunk(token + " ")
        await asyncio.sleep(0)  # yield event loop, no artificial delay
    yield _sse_chunk("", finish=True)
    yield "data: [DONE]\n\n"


def _handle_sync(body: dict) -> JSONResponse:
    max_tokens = body.get("max_tokens", 2048)
    messages = body.get("messages", [])

    if max_tokens <= 5:
        # Domain classifier call — always approve
        content = "ya"
    else:
        # Query rewrite call — echo last user message (pertanyaan setelah "Pertanyaan:")
        user_msgs = [m for m in messages if m.get("role") == "user"]
        raw = user_msgs[-1]["content"] if user_msgs else ""
        if "Pertanyaan:" in raw:
            content = raw.split("Pertanyaan:")[-1].strip()
        else:
            content = raw.strip()[:500]  # cap echo length

    return JSONResponse(
        {
            "id": "mock-sync",
            "object": "chat.completion",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 0,
                "completion_tokens": len(content.split()),
                "total_tokens": 0,
            },
        }
    )


async def _completions(request: Request):
    body = await request.json()
    if body.get("stream", False):
        return StreamingResponse(
            _stream_generation(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )
    return _handle_sync(body)


# Expose di dua path supaya URL-resolution httpx tidak jadi masalah
app.add_api_route("/v1/chat/completions", _completions, methods=["POST"])
app.add_api_route("/chat/completions", _completions, methods=["POST"])


@app.get("/health")
def health():
    return {"status": "ok", "service": "llm-mock"}
