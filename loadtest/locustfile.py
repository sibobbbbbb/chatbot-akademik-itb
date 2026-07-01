"""
Locust harness untuk load testing chatbot-akademik-itb.

Konfigurasi yang didukung:
  - Konfigurasi 1 (utama): sistem utuh + mock LLM
      locust -f locustfile.py --host http://localhost:8000 --profile realistic
  - Konfigurasi 2 (pendukung, LLM asli, users kecil):
      locust -f locustfile.py --host http://localhost:8000 --profile realistic --users 5
  - Konfigurasi 3 (backend-isolated, opsional):
      Set USE_AI_STUB=1 di backend .env (tidak perlu diubah di sini)

Dua profil think-time:
  - realistic (default): wait_time = between(1, 5) detik
  - stress: wait_time = constant(0)

Pilih profil via env var LOCUST_PROFILE=stress (default: realistic).

Metrik yang dilaporkan sebagai "request" terpisah di Locust:
  - POST /api/v1/chat/stream         — waktu total hingga event:done
  - [sse] time_to_sources            — waktu hingga event:sources
  - [sse] time_to_first_token (TTFT) — waktu hingga event:token pertama
"""
import os
import random
import sys
import time
from pathlib import Path

from locust import HttpUser, LoadTestShape, between, constant, task

# Tambah direktori loadtest/ ke path supaya bisa import queries.py
sys.path.insert(0, str(Path(__file__).parent))
from queries import ALL_QUERIES

# ── Profil think-time ────────────────────────────────────────────────────────

_PROFILE = os.getenv("LOCUST_PROFILE", "realistic").lower()
_THINK_TIME = constant(0) if _PROFILE == "stress" else between(1, 5)


# ── SSE parser helper ────────────────────────────────────────────────────────

def _parse_sse_stream(response, on_sources, on_first_token, on_done, on_error):
    """
    Iterate SSE lines dari requests streaming response.
    Panggil callback sesuai event type. Return True jika stream selesai normal.
    """
    current_event = None
    first_token_seen = False
    try:
        for raw_line in response.iter_lines(decode_unicode=True):
            line = raw_line.strip()
            if not line:
                current_event = None
                continue
            if line.startswith("event: "):
                current_event = line[7:]
            elif line.startswith("data: "):
                if current_event == "sources":
                    on_sources()
                elif current_event == "token" and not first_token_seen:
                    first_token_seen = True
                    on_first_token()
                elif current_event == "done":
                    on_done()
                    return True
                elif current_event == "error":
                    on_error(line[6:])
                    return False
    except Exception as exc:
        on_error(str(exc))
        return False
    return True


# ── Locust user ───────────────────────────────────────────────────────────────

class ChatUser(HttpUser):
    wait_time = _THINK_TIME
    _session_counter = 0

    def on_start(self):
        """Ambil JWT test-token dan buat satu chat session per user."""
        resp = self.client.post(
            "/api/v1/auth/test-token",
            name="/api/v1/auth/test-token",
        )
        if resp.status_code != 200:
            raise Exception(f"test-token gagal: {resp.status_code} {resp.text}")

        token = resp.json()["access_token"]
        # Bearer header — lebih mudah dari cookie di Locust
        self.headers = {"Authorization": f"Bearer {token}"}

        ChatUser._session_counter += 1
        resp2 = self.client.post(
            "/api/v1/chat/sessions",
            json={"title": f"loadtest-{ChatUser._session_counter}"},
            headers=self.headers,
            name="/api/v1/chat/sessions",
        )
        if resp2.status_code != 200:
            raise Exception(f"buat session gagal: {resp2.status_code}")
        self.session_id = resp2.json()["id"]

    @task
    def chat(self):
        message = random.choice(ALL_QUERIES)
        t_start = time.perf_counter()
        t_sources_ms: float | None = None
        t_ttft_ms: float | None = None

        def _on_sources():
            nonlocal t_sources_ms
            t_sources_ms = (time.perf_counter() - t_start) * 1000

        def _on_first_token():
            nonlocal t_ttft_ms
            t_ttft_ms = (time.perf_counter() - t_start) * 1000

        with self.client.post(
            "/api/v1/chat/stream",
            json={"message": message, "session_id": self.session_id},
            headers=self.headers,
            stream=True,
            name="/api/v1/chat/stream",
            catch_response=True,
        ) as response:
            if response.status_code != 200:
                response.failure(f"HTTP {response.status_code}")
                return

            ok = _parse_sse_stream(
                response,
                on_sources=_on_sources,
                on_first_token=_on_first_token,
                on_done=lambda: None,
                on_error=lambda msg: response.failure(f"SSE error: {msg}"),
            )
            if ok:
                response.success()

        # Fire sub-metrik setelah context manager selesai
        if t_sources_ms is not None:
            self.environment.events.request.fire(
                request_type="SSE",
                name="[sse] time_to_sources",
                response_time=t_sources_ms,
                response_length=0,
                exception=None,
                context={},
            )
        if t_ttft_ms is not None:
            self.environment.events.request.fire(
                request_type="SSE",
                name="[sse] time_to_first_token (TTFT)",
                response_time=t_ttft_ms,
                response_length=0,
                exception=None,
                context={},
            )


# ── Load shape bertingkat ────────────────────────────────────────────────────

class SteppedLoadShape(LoadTestShape):
    """
    Naik bertahap, tahan tiap level ~3 menit.
    Level: 1 → 2 → 3 → 5 → 8 → 10 → 15 → 20 → 50 → 100 users.
    Total: ~30 menit per profil (1800 detik).

    Hentikan sebelum selesai dengan Ctrl+C — Locust menyelesaikan
    request yang sedang berjalan sebelum berhenti.
    """
    # (durasi_kumulatif_detik, jumlah_users, spawn_rate_per_detik)
    stages = [
        (180,  1,   1),
        (360,  2,   2),
        (540,  3,   2),
        (720,  5,   2),
        (900,  8,   3),
        (1080, 10,  2),
        (1260, 15,  5),
        (1440, 20,  5),
        (1620, 50,  15),
        (1800, 100, 20),
    ]

    def tick(self):
        run_time = self.get_run_time()
        for cumulative_s, users, rate in self.stages:
            if run_time < cumulative_s:
                return users, rate
        return None  # selesai — Locust berhenti otomatis
