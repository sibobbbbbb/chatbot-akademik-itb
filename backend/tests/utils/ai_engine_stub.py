"""Helpers to create fake AI engine proxies for chat stream tests."""
import json

FAKE_ANSWER = (
    "Kegiatan kokurikuler adalah kegiatan akademik yang dilakukan di luar "
    "kurikulum formal, seperti penelitian, pengabdian masyarakat, dan kegiatan "
    "penunjang lainnya sesuai peraturan akademik ITB."
)

NOT_FOUND_ANSWER = (
    "Maaf, informasi tersebut tidak ditemukan di dalam dokumen yang tersedia "
    "dalam sistem. Pertanyaan Anda mungkin berada di luar cakupan dokumen akademik ITB."
)


def make_fake_proxy(document_id: str, document_name: str, document_version: str = "v1"):
    """Return an async generator that mimics _proxy_ai_stream using real document IDs."""

    async def _fake(message: str, state: dict):
        sources = [
            {
                "document_id": document_id,
                "document_name": document_name,
                "document_version": document_version,
                "chunk_index": 0,
                "snippet": "Kegiatan kokurikuler adalah kegiatan akademik di luar kurikulum formal.",
                "previous_snippet": "Bab I Ketentuan Umum mengenai kegiatan akademik di ITB.",
                "next_snippet": "Kegiatan ini termasuk penelitian, pengabdian masyarakat, dan lainnya.",
                "page_number": 5,
                "similarity_score": 0.85,
            }
        ]
        state["raw_sources"] = sources
        yield f"event: sources\ndata: {json.dumps(sources)}\n\n"

        for word in FAKE_ANSWER.split():
            state["answer_parts"].append(word + " ")
            yield f"event: token\ndata: {json.dumps(word + ' ')}\n\n"

        yield "event: done\ndata: {}\n\n"

    return _fake


def make_fallback_proxy():
    """Return a proxy that generates a not-found (fallback) answer with no sources."""

    async def _fake(message: str, state: dict):
        state["raw_sources"] = []
        yield f"event: sources\ndata: {json.dumps([])}\n\n"

        for word in NOT_FOUND_ANSWER.split():
            state["answer_parts"].append(word + " ")
            yield f"event: token\ndata: {json.dumps(word + ' ')}\n\n"

        yield "event: done\ndata: {}\n\n"

    return _fake
