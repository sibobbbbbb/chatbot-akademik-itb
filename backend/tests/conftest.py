import os

_TEST_DB_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5434/chatbot_test",
)
os.environ["POSTGRES_URL"] = _TEST_DB_URL
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("CORE_AI_URL", "http://localhost:19999")  
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-secure-at-all")
os.environ.setdefault("ALGORITHM", "HS256")
os.environ.setdefault("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
os.environ.setdefault("PROJECT_NAME", "Chatbot Akademik ITB")
os.environ.setdefault("BASE_URL", "http://localhost:8000")
os.environ.setdefault("API_V1_STR", "/api/v1")
os.environ.setdefault("SUPER_ADMINS", "SUPERADMIN001")
os.environ.setdefault("MICROSOFT_CLIENT_ID", "test-client-id")
os.environ.setdefault("MICROSOFT_CLIENT_SECRET", "test-client-secret")
os.environ.setdefault("MICROSOFT_TENANT", "common")
os.environ.setdefault("POSTGRES_USER", "postgres")
os.environ.setdefault("POSTGRES_PASSWORD", "postgres")
os.environ.setdefault("POSTGRES_DB", "chatbot_test")
os.environ.setdefault("POSTGRES_HOST", "localhost")
os.environ.setdefault("POSTGRES_PORT", "5434")
os.environ.setdefault("SHARED_UPLOADS_DIR", "/tmp/chatbot_test_uploads")

import asyncio
import pytest
import pytest_asyncio


@pytest.fixture(scope="session")
def event_loop():
    """Single event loop for the entire test session.
    Prevents asyncpg connections from becoming invalid between tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


from unittest.mock import patch
from datetime import datetime, timezone
from typing import AsyncGenerator

from httpx import AsyncClient, ASGITransport
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy import text

# All app imports happen AFTER env vars are set above.
from app.main import app
from app.core.db import engine, get_session
from app.core.security import create_access_token
from app.models.user import User, UserRole
from app import crud
from app.models.indexing import JobStatus


# ── DB helpers ──────────────────────────────────────────────────────────────

_TRUNCATE_SQL = (
    "TRUNCATE audit_logs, chat_message_sources, chat_messages, "
    "chat_sessions, indexing_jobs, documents, users RESTART IDENTITY CASCADE"
)


async def _truncate_all() -> None:
    async with engine.begin() as conn:
        await conn.execute(text(_TRUNCATE_SQL))


# ── App fixture (session-scoped, sync) ──────────────────────────────────────

@pytest.fixture(scope="session")
def test_app():
    """FastAPI app with test-DB session override."""

    async def _override():
        sf = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with sf() as session:
            await session.execute(text("SET lock_timeout = '30s'"))
            await session.execute(text("SET statement_timeout = '60s'"))
            yield session

    app.dependency_overrides[get_session] = _override
    yield app
    app.dependency_overrides.clear()


# ── DB cleanup — runs before every test ─────────────────────────────────────

@pytest_asyncio.fixture(autouse=True)
async def cleanup_db():
    await _truncate_all()
    yield


# ── Raw DB session ───────────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    sf = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with sf() as session:
        await session.execute(text("SET lock_timeout = '30s'"))
        await session.execute(text("SET statement_timeout = '60s'"))
        yield session


# ── User/client helpers ──────────────────────────────────────────────────────

async def _create_user(identity_number: str, email: str, is_admin: bool) -> None:
    sf = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with sf() as session:
        user = User(
            identity_number=identity_number,
            email=email,
            full_name=f"Test {identity_number}",
            role=UserRole.STUDENT,
            is_admin=is_admin,
            is_active=True,
        )
        session.add(user)
        await session.commit()


@pytest_asyncio.fixture
async def unauthenticated_client(test_app) -> AsyncGenerator[AsyncClient, None]:
    async with AsyncClient(
        transport=ASGITransport(app=test_app), base_url="http://testserver"
    ) as client:
        yield client


@pytest_asyncio.fixture
async def user_client(test_app, cleanup_db) -> AsyncGenerator[AsyncClient, None]:
    await _create_user("13521001", "user@std.stei.itb.ac.id", is_admin=False)
    token = create_access_token(subject="13521001", role=UserRole.STUDENT)
    async with AsyncClient(
        transport=ASGITransport(app=test_app),
        base_url="http://testserver",
        cookies={"access_token": token},
    ) as client:
        yield client


@pytest_asyncio.fixture
async def admin_client(test_app, cleanup_db) -> AsyncGenerator[AsyncClient, None]:
    await _create_user("13521002", "admin@itb.ac.id", is_admin=True)
    token = create_access_token(subject="13521002", role=UserRole.STUDENT)
    async with AsyncClient(
        transport=ASGITransport(app=test_app),
        base_url="http://testserver",
        cookies={"access_token": token},
    ) as client:
        yield client


@pytest_asyncio.fixture
async def super_admin_client(test_app, cleanup_db) -> AsyncGenerator[AsyncClient, None]:
    await _create_user("SUPERADMIN001", "superadmin@itb.ac.id", is_admin=True)
    token = create_access_token(subject="SUPERADMIN001", role=UserRole.STUDENT)
    async with AsyncClient(
        transport=ASGITransport(app=test_app),
        base_url="http://testserver",
        cookies={"access_token": token},
    ) as client:
        yield client


# ── Sample PDF (session-scoped) ──────────────────────────────────────────────

@pytest.fixture(scope="session")
def sample_pdf_path(tmp_path_factory) -> str:
    from tests.utils.file_helpers import create_test_pdf

    d = tmp_path_factory.mktemp("pdfs")
    p = str(d / "sample.pdf")
    create_test_pdf(p)
    return p


# ── AI engine mock ────────────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def ai_engine_mock():
    """Mock _call_ai_index → instant DONE, _call_ai_delete → no-op."""
    from app.services.document_service import document_service as ds

    async def _mock_index(db, doc, file_path, job):
        now = datetime.now(timezone.utc)
        await crud.indexing.update(
            db,
            db_obj=job,
            obj_in={
                "status": JobStatus.DONE,
                "progress_pct": 100.0,
                "started_at": now,
                "finished_at": now,
            },
        )

    async def _mock_delete(document_id: str):
        pass

    with (
        patch.object(ds, "_call_ai_index", side_effect=_mock_index),
        patch.object(ds, "_call_ai_delete", side_effect=_mock_delete),
    ):
        yield


# ── Chat AI mock ──────────────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def chat_ai_mock(active_document):
    """Patch _proxy_ai_stream to return fake SSE events using the active document's ID."""
    from tests.utils.ai_engine_stub import make_fake_proxy

    fake_proxy = make_fake_proxy(
        document_id=active_document["id"],
        document_name=active_document["name"],
        document_version=active_document.get("version") or "v1",
    )
    with patch("app.api.v1.endpoints.chat._proxy_ai_stream", new=fake_proxy):
        yield active_document


@pytest_asyncio.fixture
async def chat_ai_fallback_mock(active_document):
    """Patch _proxy_ai_stream to return fallback (not-found) responses."""
    from tests.utils.ai_engine_stub import make_fallback_proxy

    with patch("app.api.v1.endpoints.chat._proxy_ai_stream", new=make_fallback_proxy()):
        yield active_document


# ── Chat session helper ────────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def chat_session(user_client):
    """Create a chat session for the test user and return its data."""
    resp = await user_client.post("/api/v1/chat/sessions", json={"title": "Test Session"})
    assert resp.status_code == 200, f"Failed to create chat session: {resp.text}"
    return resp.json()


# ── Active-document fixture ───────────────────────────────────────────────────

@pytest_asyncio.fixture
async def active_document(admin_client, ai_engine_mock, sample_pdf_path):
    """Upload a document and wait until it becomes ACTIVE."""
    with open(sample_pdf_path, "rb") as f:
        resp = await admin_client.post(
            "/api/v1/admin/documents/upload",
            files={"file": ("sample.pdf", f, "application/pdf")},
            data={
                "name": "Peraturan Akademik ITB 2024",
                "version": "v1",
                "year": "2024",
                "access_level": "public",
            },
        )
    assert resp.status_code == 202, f"Upload failed: {resp.text}"
    doc_id = resp.json()["document_id"]

    for _ in range(30):
        await asyncio.sleep(0.2)
        r = await admin_client.get(f"/api/v1/admin/documents/{doc_id}")
        if r.status_code == 200 and r.json().get("status") == "ACTIVE":
            return r.json()

    r = await admin_client.get(f"/api/v1/admin/documents/{doc_id}")
    assert r.json().get("status") == "ACTIVE", f"Document not ACTIVE: {r.json()}"
    return r.json()
