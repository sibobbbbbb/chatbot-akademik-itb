import asyncio
from logging.config import fileConfig

from sqlalchemy.ext.asyncio import create_async_engine
from alembic import context
from app.core.config import settings

from sqlmodel import SQLModel
from app.models.user import User
from app.models.audit import AuditLog 
from app.models.chat import ChatSession, ChatMessage
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set MetaData from SQLModel
target_metadata = SQLModel.metadata

# Get Database URL
def get_url():
    url = settings.POSTGRES_URL
    if not url:
        # Fallback
        return "postgresql+asyncpg://admin:passwordchatbotitb123@localhost:5432/chatbotdb"
    
    # Ensure the driver is async
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (create sql file)."""
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()

async def run_migrations_online() -> None:
    """Run migrations in 'online' mode (apply sql to database)."""
    connectable = create_async_engine(
        get_url(),
        echo=True,
        future=True
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()

def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())