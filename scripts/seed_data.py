#!/usr/bin/env python
"""
Seed script — creates admin user, sample pipelines, and test datasets.
Run: python scripts/seed_data.py
Or:  docker compose exec backend python scripts/seed_data.py
"""
from __future__ import annotations

import asyncio
import sys
import uuid
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from app.config import get_settings
from app.core.security import hash_password
from app.models.user import User, UserRole
from app.models.pipeline import Pipeline, PipelineStatus, PipelineType
from app.models.dataset import Dataset, DatasetFormat

settings = get_settings()


async def seed(session: AsyncSession) -> None:
    print("Seeding admin user...")
    admin = User(
        id=uuid.uuid4(),
        username="admin",
        email="admin@etl-copilot.local",
        hashed_password=hash_password("AdminPass123!"),
        role=UserRole.ADMIN,
        is_active=True,
        is_verified=True,
    )
    session.add(admin)

    print("Seeding engineer user...")
    engineer = User(
        id=uuid.uuid4(),
        username="engineer",
        email="engineer@etl-copilot.local",
        hashed_password=hash_password("EngineerPass123!"),
        role=UserRole.ENGINEER,
        is_active=True,
        is_verified=True,
    )
    session.add(engineer)

    await session.flush()

    print("Seeding sample pipelines...")
    pipelines_data = [
        {
            "name": "customer_daily_etl",
            "description": "Daily customer deduplication and cleaning pipeline",
            "original_prompt": "Load customer CSV, remove duplicate emails, clean nulls, schedule daily",
            "status": PipelineStatus.ACTIVE,
            "pipeline_type": PipelineType.FULL_LOAD,
            "dag_id": f"etl_copilot_customer_daily_etl_{uuid.uuid4().hex[:8]}",
            "schedule_interval": "@daily",
            "source_config": {"type": "csv", "path": "/data/customers.csv"},
            "target_config": {"type": "postgresql", "table": "public.customers"},
            "generated_sql": (
                "WITH deduped AS (\n"
                "  SELECT *, ROW_NUMBER() OVER (PARTITION BY email ORDER BY created_at DESC) AS rn\n"
                "  FROM customers_staging\n"
                ")\n"
                "INSERT INTO customers SELECT * FROM deduped WHERE rn = 1;"
            ),
            "owner_id": engineer.id,
        },
        {
            "name": "orders_incremental",
            "description": "Hourly incremental orders load using updated_at watermark",
            "original_prompt": "Incremental load from orders_staging using updated_at watermark",
            "status": PipelineStatus.DRAFT,
            "pipeline_type": PipelineType.INCREMENTAL,
            "dag_id": f"etl_copilot_orders_incremental_{uuid.uuid4().hex[:8]}",
            "schedule_interval": "@hourly",
            "source_config": {"type": "postgresql", "table": "orders_staging"},
            "target_config": {"type": "postgresql", "table": "public.orders"},
            "generated_sql": (
                "INSERT INTO orders\n"
                "SELECT * FROM orders_staging\n"
                "WHERE updated_at > %(watermark)s\n"
                "ON CONFLICT (order_id) DO UPDATE SET\n"
                "  status = EXCLUDED.status,\n"
                "  updated_at = EXCLUDED.updated_at;"
            ),
            "owner_id": engineer.id,
        },
    ]

    for data in pipelines_data:
        pipeline = Pipeline(id=uuid.uuid4(), **data)
        session.add(pipeline)

    await session.commit()
    print(f"\nSeeding complete!")
    print(f"  Admin:    admin / AdminPass123!")
    print(f"  Engineer: engineer / EngineerPass123!")
    print(f"  Pipelines: {len(pipelines_data)} created")


async def main() -> None:
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    SessionFactory = async_sessionmaker(engine, expire_on_commit=False)

    async with SessionFactory() as session:
        await seed(session)

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
