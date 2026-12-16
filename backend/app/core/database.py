from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

_async_connect_args: dict[str, Any] = {}
if settings.async_database_url.startswith("postgresql+asyncpg"):
    if settings.async_ssl_required:
        _async_connect_args["ssl"] = "require"
    if settings.DB_STATEMENT_CACHE_SIZE is not None:
        _async_connect_args["statement_cache_size"] = settings.DB_STATEMENT_CACHE_SIZE
    elif ":6543/" in settings.async_database_url:
        # Supabase Transaction Pooler (PgBouncer port 6543) does not support prepared statements
        _async_connect_args["statement_cache_size"] = 0

# Async engine (asyncpg) — pool sized for Supabase Session Pooler limits
async_engine = create_async_engine(
    settings.async_database_url,
    echo=settings.ENVIRONMENT == "development",
    pool_pre_ping=True,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_timeout=30,
    pool_recycle=1800,
    connect_args=_async_connect_args,
)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)

# Sync engine for Alembic (direct connection)
sync_engine = create_engine(
    settings.sync_database_url,
    pool_pre_ping=True,
    pool_timeout=30,
    pool_recycle=1800,
)


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
