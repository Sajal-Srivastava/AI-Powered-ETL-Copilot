"""Pipeline repository — data access for Pipeline model."""
from __future__ import annotations

import uuid

from sqlalchemy import or_, select, update

from app.models.pipeline import Pipeline, PipelineCollaborator, PipelineStatus
from app.repositories.base import BaseRepository


class PipelineRepository(BaseRepository[Pipeline]):
    model = Pipeline

    async def create(
        self,
        name: str,
        owner_id: uuid.UUID | None = None,
        **kwargs,
    ) -> Pipeline:
        pipeline = Pipeline(name=name, owner_id=owner_id, **kwargs)
        return await self.save(pipeline)

    async def get_by_owner(
        self, owner_id: uuid.UUID, skip: int = 0, limit: int = 50
    ) -> list[Pipeline]:
        """Return pipelines owned by user OR where user is a collaborator."""
        collab_subq = (
            select(PipelineCollaborator.pipeline_id)
            .where(PipelineCollaborator.user_id == owner_id)
            .scalar_subquery()
        )
        result = await self._db.execute(
            select(Pipeline)
            .where(or_(Pipeline.owner_id == owner_id, Pipeline.id.in_(collab_subq)))
            .order_by(Pipeline.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_all(self, skip: int = 0, limit: int = 100) -> list[Pipeline]:
        result = await self._db.execute(
            select(Pipeline).order_by(Pipeline.created_at.desc()).offset(skip).limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_dag_id(self, dag_id: str) -> Pipeline | None:
        result = await self._db.execute(
            select(Pipeline).where(Pipeline.dag_id == dag_id)
        )
        return result.scalar_one_or_none()

    async def update_status(
        self, pipeline_id: uuid.UUID, status: PipelineStatus
    ) -> Pipeline:
        await self._db.execute(
            update(Pipeline)
            .where(Pipeline.id == pipeline_id)
            .values(status=status)
        )
        await self._db.flush()
        return await self.get_by_id(pipeline_id)  # type: ignore[return-value]

    async def update_generated_artifacts(
        self,
        pipeline_id: uuid.UUID,
        sql: str | None = None,
        dag_code: str | None = None,
    ) -> Pipeline:
        values = {}
        if sql is not None:
            values["generated_sql"] = sql
        if dag_code is not None:
            values["generated_dag_code"] = dag_code
        if values:
            await self._db.execute(
                update(Pipeline).where(Pipeline.id == pipeline_id).values(**values)
            )
            await self._db.flush()
        return await self.get_by_id(pipeline_id)  # type: ignore[return-value]

    # ── Collaborator management ─────────────────────────────────────────────

    async def get_collaborators(self, pipeline_id: uuid.UUID) -> list[PipelineCollaborator]:
        result = await self._db.execute(
            select(PipelineCollaborator)
            .where(PipelineCollaborator.pipeline_id == pipeline_id)
            .order_by(PipelineCollaborator.created_at.asc())
        )
        return list(result.scalars().all())

    async def add_collaborator(
        self,
        pipeline_id: uuid.UUID,
        user_id: uuid.UUID,
        assigned_by: uuid.UUID,
    ) -> PipelineCollaborator:
        collab = PipelineCollaborator(
            pipeline_id=pipeline_id,
            user_id=user_id,
            assigned_by=assigned_by,
        )
        self._db.add(collab)
        await self._db.flush()
        await self._db.refresh(collab)
        return collab

    async def remove_collaborator(self, pipeline_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        result = await self._db.execute(
            select(PipelineCollaborator)
            .where(
                PipelineCollaborator.pipeline_id == pipeline_id,
                PipelineCollaborator.user_id == user_id,
            )
        )
        collab = result.scalar_one_or_none()
        if not collab:
            return False
        await self._db.delete(collab)
        await self._db.flush()
        return True
