from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession
from app.core.config import settings

if settings.POSTGRES_URL and settings.POSTGRES_URL.startswith("postgresql://"):
    settings.POSTGRES_URL = settings.POSTGRES_URL.replace("postgresql://", "postgresql+asyncpg://", 1)

engine = create_async_engine(
    settings.POSTGRES_URL,
    echo=False,
    future=True,
    # Pool sizing is env-overridable (see Settings.DB_*). Mitigation for
    # connection contention under load — the durability guarantee comes from
    # the inline atomic snapshot persistence, not from a bigger pool.
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_timeout=settings.DB_POOL_TIMEOUT,
    pool_pre_ping=True,
)

async def get_session() -> AsyncSession:
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with async_session() as session:
        yield session