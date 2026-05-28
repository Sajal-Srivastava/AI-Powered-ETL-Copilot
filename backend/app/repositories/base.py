"""Generic async repository base class using SQLAlchemy 2.0."""
from __future__ import annotations

import uuid
from typing import Generic, TypeVar

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """Provides common CRUD operations for all repositories."""

    model: type[ModelType]

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get_by_id(self, record_id: uuid.UUID) -> ModelType | None:
        result = await self._db.execute(
            select(self.model).where(self.model.id == record_id)
        )
        return result.scalar_one_or_none()

    async def get_all(self, skip: int = 0, limit: int = 100) -> list[ModelType]:
        result = await self._db.execute(
            select(self.model).offset(skip).limit(limit)
        )
        return list(result.scalars().all())

    async def count(self) -> int:
        result = await self._db.execute(select(func.count()).select_from(self.model))
        return result.scalar_one()

    async def delete(self, record_id: uuid.UUID) -> bool:
        record = await self.get_by_id(record_id)
        if not record:
            return False
        await self._db.delete(record)
        await self._db.flush()
        return True

    async def save(self, instance: ModelType) -> ModelType:
        self._db.add(instance)
        await self._db.flush()
        await self._db.refresh(instance)
        return instance
