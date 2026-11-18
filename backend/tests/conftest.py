from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.v1.dependencies import get_db
from app.core.config import settings
from app.core.database import get_async_db
from app.core.rate_limit import reset_rate_limits
from app.main import app
from app.models.base import Base

settings.ENVIRONMENT = "testing"

# Use in-memory SQLite for tests
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


async def override_get_async_db() -> AsyncGenerator[AsyncSession, None]:
    async with TestSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


app.dependency_overrides[get_async_db] = override_get_async_db
app.dependency_overrides[get_db] = override_get_async_db



@pytest_asyncio.fixture(scope="session")
async def setup_db():
    """Create all tables once per session."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(autouse=True)
async def clean_db(setup_db):
    """Clean tables between tests."""
    reset_rate_limits()
    yield
    reset_rate_limits()
    async with test_engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            await conn.execute(table.delete())



@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with TestSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def async_client(setup_db) -> AsyncGenerator[AsyncClient, None]:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client


@pytest.fixture
def test_user_data() -> dict[str, str]:
    return {
        "email": "test@example.com",
        "password": "securepass123",
        "full_name": "Test User",
        "organisation_name": "Test Organisation",
    }


@pytest_asyncio.fixture
async def create_user_and_org(async_client: AsyncClient, test_user_data: dict):
    """Register a user and org, return (token_response_json, user_data)."""
    resp = await async_client.post("/api/v1/auth/register", json=test_user_data)
    assert resp.status_code == 201, resp.text
    return resp.json(), test_user_data
