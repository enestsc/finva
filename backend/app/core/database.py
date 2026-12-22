import uuid
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Session
from app.core.config import settings


# Async engine
engine = create_async_engine(
    settings.database_url_async,
    echo=settings.ENVIRONMENT == "development",
    pool_pre_ping=True,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    connect_args={
        "prepared_statement_cache_size": 0,
        "statement_cache_size": 0,
        "prepared_statement_name_func": lambda: f"__asyncpg_{uuid.uuid4().hex}__",
    },
)

# Session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


_SET_USER = text("SELECT set_config('app.current_user_id', :user_id, TRUE)")


@event.listens_for(Session, "after_begin")
def _apply_rls_user(session: Session, transaction, connection) -> None:
    # Ayar transaction'a ozeldir: her commit'ten sonra yeniden uygulanmali.
    user_id = session.info.get("rls_user_id")
    if user_id:
        connection.execute(_SET_USER, {"user_id": user_id})


async def set_rls_context(user_id: str, db: AsyncSession) -> None:
    """Bu session'daki tum sorgulari RLS icin user_id ile isaretler."""
    db.info["rls_user_id"] = str(user_id)
    await db.execute(_SET_USER, {"user_id": str(user_id)})


class Base(DeclarativeBase):
    """SQLAlchemy declarative base for all models."""
    pass


async def get_db() -> AsyncSession:
    """FastAPI dependency: yields an async DB session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
