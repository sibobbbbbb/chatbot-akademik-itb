# ============================================================
# AI Engine — Dockerfile
# Multi-stage build: builder installs deps, runtime runs app.
# ============================================================

# ── Stage 1: Builder ─────────────────────────────────────────
FROM python:3.11-slim AS builder

# System dependencies for ChromaDB, pdfplumber, and PyTorch
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential gcc g++ \
    libglib2.0-0 libgomp1 \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
# Production VM has no GPU: install the CPU-only torch build so the CUDA
# libraries (~5-6GB) are never pulled in, avoiding disk exhaustion on CI
# runners and keeping the runtime image lean.
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --timeout 1000 --retries 5 --upgrade pip \
    && pip install --timeout 1000 --retries 5 --index-url https://download.pytorch.org/whl/cpu torch \
    && pip install --timeout 1000 --retries 5 -r requirements.txt

# ── Stage 2: Runtime ─────────────────────────────────────────
FROM python:3.11-slim AS runtime

# Only runtime system libraries (no build tools).
# tesseract with Indonesian training data: two of the ITB regulations are
# scanned signed copies with no text layer at all, and pdfplumber returns
# nothing for them. Without OCR they index as a single chunk of page markers
# and the assistant cannot answer anything they cover.
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 libgomp1 curl \
    tesseract-ocr tesseract-ocr-ind tesseract-ocr-eng \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# Suppress AI library noise
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TRANSFORMERS_VERBOSITY=error \
    HF_HUB_DISABLE_SYMLINKS_WARNING=1 \
    TOKENIZERS_PARALLELISM=false \
    HF_HOME=/app/.cache/huggingface \
    TRANSFORMERS_CACHE=/app/.cache/huggingface

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.11 /usr/local/lib/python3.11
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application source
COPY . .

# Create runtime directories (overridden by Docker volumes in production)
RUN mkdir -p chroma_db indices uploads documents .cache/huggingface

EXPOSE 8001

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
