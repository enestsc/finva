import asyncio
from logging.config import fileConfig
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config
from alembic import context
import os
import sys

# app modüllerini path'e ekle
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.core.config import settings
from app.core.database import Base

# Alembic Config nesnesi
config = context.config

# Logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# SQLAlchemy metadata (autogenerate için)
target_metadata = Base.metadata

# Async DB URL (asyncpg yerine psycopg2 sync URL kullanılır migration için)
def get_sync_url() -> str:
    url = settings.DATABASE_DIRECT_URL or settings.DATABASE_URL
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    elif url.startswith("postgresql+asyncpg://"):
        url = url.replace("postgresql+asyncpg://", "postgresql://", 1)
    return url


def run_migrations_offline() -> None:
    """Migration SQL'i dosyaya yaz (DB bağlantısı olmadan)."""
    url = get_sync_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Async engine ile migration çalıştır."""
    configuration = config.get_section(config.config_ini_section, {})
    # Migration yetkili rolle calisir; uygulama rolu (finva_app) sema degistiremez.
    configuration["sqlalchemy.url"] = get_sync_url().replace("postgresql://", "postgresql+asyncpg://", 1)

    import uuid
    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
        connect_args={
            "prepared_statement_cache_size": 0,
            "statement_cache_size": 0,
            "prepared_statement_name_func": lambda: f"__asyncpg_{uuid.uuid4().hex}__",
        }
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
