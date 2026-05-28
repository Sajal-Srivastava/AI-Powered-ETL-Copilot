"""Pytest configuration, fixtures, and shared test utilities."""
from __future__ import annotations

import asyncio
from typing import AsyncIterator
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.database import Base, get_db
from app.main import create_application
from app.config import settings

# Use in-memory SQLite for tests
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    """Use a session-scoped event loop."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(test_engine) -> AsyncIterator[AsyncSession]:
    """Provide a test database session that rolls back after each test."""
    factory = async_sessionmaker(test_engine, expire_on_commit=False, autoflush=False)
    async with factory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncIterator[AsyncClient]:
    """Provide an async test HTTP client with DB override."""
    app = create_application()

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def mock_llm_client():
    """Mock LLM client that returns deterministic responses."""
    mock = AsyncMock()
    mock.generate.return_value = "SELECT * FROM customers WHERE email IS NOT NULL;"
    mock.generate_structured.return_value = {
        "pipeline_name": "test_pipeline",
        "pipeline_type": "full_load",
        "source": {"type": "csv", "table_or_file": "customers.csv"},
        "target": {"type": "postgresql", "table": "public.customers", "write_mode": "append"},
        "transformations": [{"type": "dedup", "fields": ["email"]}],
        "schedule": "@daily",
        "incremental_key": None,
        "validation_rules": [],
        "description": "Test pipeline",
    }
    return mock


@pytest.fixture
def mock_kafka_producer():
    mock = AsyncMock()
    mock.publish.return_value = None
    return mock


@pytest.fixture
def mock_airflow_client():
    mock = AsyncMock()
    mock.trigger_dag.return_value = {"dag_run_id": "test_run_001", "state": "queued"}
    mock.deploy_dag.return_value = True
    return mock


@pytest.fixture
def sample_pipeline_data():
    return {
        "name": "test_customer_pipeline",
        "description": "Test pipeline",
        "pipeline_type": "full_load",
        "schedule_interval": "@daily",
    }


@pytest.fixture
def sample_source_schema():
    return {
        "customer_id": {"type": "bigint", "nullable": False},
        "email": {"type": "text", "nullable": True},
        "phone": {"type": "text", "nullable": True},
        "first_name": {"type": "text", "nullable": True},
        "last_name": {"type": "text", "nullable": True},
        "created_at": {"type": "timestamp", "nullable": False},
    }
