# Chatbot Akademik ITB

> AI-powered academic assistant for Institut Teknologi Bandung — answers questions about official academic regulations using a retrieval-augmented generation (RAG) pipeline with a cloud LLM.

![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React_19-61DAFB?style=flat&logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat&logo=docker&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat&logo=typescript&logoColor=white)

---

## What It Does

Students and staff can ask questions in natural language about documents like the Academic Regulation Book, Master's Program Guide (P3M), and Doctoral Guide. The system retrieves the most relevant passages, re-ranks them, and generates a cited answer using a cloud LLM (OpenRouter or Google Gemini — configurable via `LLM_PROVIDER`; a fully local model is also supported as a fallback).

Admins can upload new documents, monitor indexing jobs, manage user roles, and review a full audit trail — all from a web dashboard.

---

## System Overview

```
┌─────────────┐     ┌─────────────┐     ┌──────────────────────┐
│   Frontend  │────▶│   Backend   │────▶│      AI Engine       │
│  React + TS │     │   FastAPI   │     │  RAG + Cloud LLM     │
└─────────────┘     └──────┬──────┘     └──────────────────────┘
                           │
                    ┌──────▼──────┐
                    │  PostgreSQL │
                    └─────────────┘
```

| Service | Stack | Port |
|---------|-------|------|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS | `5173` dev / `80` prod |
| Backend | FastAPI, SQLModel, Alembic, asyncpg | `8000` |
| AI Engine | FastAPI, ChromaDB + BM25, sentence-transformers, OpenRouter/Gemini | `8001` |
| Database | PostgreSQL | `5435` dev / `5434` test |

---

## RAG Pipeline

The AI Engine runs a three-stage retrieval pipeline optimized for Indonesian academic text:

1. **Hybrid Retrieval** — semantic search (ChromaDB + dense embeddings) combined with BM25 keyword search, fused via Reciprocal Rank Fusion (RRF)
2. **Cross-Encoder Re-Ranking** — results re-ranked with `mmarco-mMiniLMv2-L12-H384-v1` for precision
3. **LLM Generation** — structured answer generated from top-ranked context with source citations, streamed token-by-token via SSE. The LLM runs through a configurable provider (`LLM_PROVIDER`): OpenRouter (default), Google Gemini, or a local HuggingFace/GGUF model

**Notable details:**
- Chunking preserves document hierarchy: Chapter → Article → Clause
- Page numbers extracted from PDF footers for accurate human-readable citations
- Duplicate references across overlapping chunks are automatically deduplicated

---

## Backend

Layered clean architecture: `Models → CRUD → Schemas → Endpoints`

- Fully async — all DB ops via `AsyncSession` + `asyncpg`
- Every API request is automatically audit-logged via `AuditLogRoute` middleware
- Schema migrations managed with Alembic
- Authentication via Microsoft Entra ID (SSO / OAuth2 / OIDC)

---

## Getting Started

### Prerequisites
- Docker & Docker Compose
- Source PDFs placed in `ai-engine/uploads/`

### Step 1 — Ingest Documents

Index your PDFs (from `ai-engine/uploads/`) into ChromaDB + BM25 (run once; wipes and rebuilds the index):

```bash
cd ai-engine && python ingest_local.py && cd ..
```

### Step 2 — Configure Environment

```bash
cp backend/.env.example backend/.env
cp ai-engine/.env.example ai-engine/.env
```

Key variables:

```env
# backend/.env
POSTGRES_URL=postgresql://postgres:secretpostgres@db:5432/postgres
MICROSOFT_CLIENT_ID=...
MICROSOFT_CLIENT_SECRET=...
MICROSOFT_TENANT=common
CORE_AI_URL=http://ai-engine:8001

# ai-engine/.env — cloud LLM provider (choose one)
LLM_PROVIDER=openrouter        # openrouter | gemini | local | auto
OPENROUTER_API_KEY=...         # required when LLM_PROVIDER=openrouter
# GOOGLE_API_KEY=...           # required when LLM_PROVIDER=gemini
```

### Step 3 — Start All Services

```bash
docker compose up -d --build
```

| URL | Description |
|-----|-------------|
| http://localhost:5173 | Frontend |
| http://localhost:8000/docs | Backend API (Swagger) |
| http://localhost:8001/docs | AI Engine API (Swagger) |

---

## Development

### Windows (PowerShell helper)

```powershell
.\scripts\dev.ps1 up              # Start containers
.\scripts\dev.ps1 down            # Stop containers
.\scripts\dev.ps1 rebuild         # Rebuild all services
.\scripts\dev.ps1 rebuild-be      # Rebuild backend only
.\scripts\dev.ps1 logs-be         # Tail backend logs
.\scripts\dev.ps1 migrate "msg"   # Create & apply migration
.\scripts\dev.ps1 reset-db        # Full DB reset
.\scripts\dev.ps1 shell backend   # Shell into backend container
.\scripts\dev.ps1 shell db        # PostgreSQL shell
```

### Backend

```bash
pytest                                             # Run tests
alembic upgrade head                               # Apply migrations
alembic revision --autogenerate -m "description"  # New migration
```

### Frontend

```bash
bun install && bun run dev   # Install deps and start dev server
bun run build                # Production build
bun run lint                 # ESLint
```

---

## Production Deployment

Deployment is automated — pushing to `main` runs tests, builds the images,
pushes them to GHCR, and rolls them out on the server:

```bash
git push origin main
```

The server runs `docker-compose.prod.yml` standalone against prebuilt images;
it holds no application source and builds nothing.

Full guide:
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) — server setup, operations, rollback

---

## Project Structure

```
chatbot-akademik-itb/
├── backend/               # FastAPI application
├── frontend/              # React application
├── ai-engine/             # RAG pipeline & LLM service
├── docs/                  # Architecture & design documents
├── scripts/               # Dev helper scripts
├── docker-compose.yml
└── docker-compose.prod.yml
```
