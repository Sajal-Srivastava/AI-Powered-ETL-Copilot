"""Execution repository — data access for Execution and ExecutionLog models."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select, update

from app.models.execution import Execution, ExecutionLog, ExecutionStatus
from app.repositories.base import BaseRepository


class ExecutionRepository(BaseRepository[Execution]):
    model = Execution

    async def create(
        self,
        pipeline_id: uuid.UUID,
        triggered_by: uuid.UUID | None = None,
        airflow_run_id: str | None = None,
        airflow_dag_id: str | None = None,
        execution_context: dict | None = None,
    ) -> Execution:
        execution = Execution(
            pipeline_id=pipeline_id,
            triggered_by=triggered_by,
            airflow_run_id=airflow_run_id,
            airflow_dag_id=airflow_dag_id,
            execution_context=execution_context,
            status=ExecutionStatus.PENDING,
        )
        return await self.save(execution)

    async def get_by_pipeline(
        self, pipeline_id: uuid.UUID, skip: int = 0, limit: int = 20
    ) -> list[Execution]:
        result = await self._db.execute(
            select(Execution)
            .where(Execution.pipeline_id == pipeline_id)
            .order_by(Execution.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def update_status(
        self,
        execution_id: uuid.UUID,
        status: ExecutionStatus,
        error_message: str | None = None,
        error_traceback: str | None = None,
        records_read: int | None = None,
        records_written: int | None = None,
    ) -> Execution:
        values: dict = {"status": status}
        if status == ExecutionStatus.RUNNING:
            values["started_at"] = datetime.now(timezone.utc)
        if status in (ExecutionStatus.SUCCESS, ExecutionStatus.FAILED, ExecutionStatus.CANCELLED, ExecutionStatus.REJECTED):
            values["completed_at"] = datetime.now(timezone.utc)
        if error_message:
            values["error_message"] = error_message
        if error_traceback:
            values["error_traceback"] = error_traceback
        if records_read is not None:
            values["records_read"] = records_read
        if records_written is not None:
            values["records_written"] = records_written

        await self._db.execute(
            update(Execution).where(Execution.id == execution_id).values(**values)
        )
        await self._db.flush()
        return await self.get_by_id(execution_id)  # type: ignore[return-value]

    async def add_log(
        self,
        execution_id: uuid.UUID,
        message: str,
        level: str = "INFO",
        task_id: str | None = None,
        context: dict | None = None,
    ) -> ExecutionLog:
        log_entry = ExecutionLog(
            execution_id=execution_id,
            message=message,
            level=level,
            task_id=task_id,
            context=context,
        )
        self._db.add(log_entry)
        await self._db.flush()
        await self._db.refresh(log_entry)
        return log_entry

    async def get_logs(
        self, execution_id: uuid.UUID, skip: int = 0, limit: int = 500
    ) -> list[ExecutionLog]:
        result = await self._db.execute(
            select(ExecutionLog)
            .where(ExecutionLog.execution_id == execution_id)
            .order_by(ExecutionLog.created_at.asc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_all(self, skip: int = 0, limit: int = 50) -> list[Execution]:
        result = await self._db.execute(
            select(Execution).order_by(Execution.created_at.desc()).offset(skip).limit(limit)
        )
        return list(result.scalars().all())

    async def count(self) -> int:
        result = await self._db.execute(select(func.count()).select_from(Execution))
        return result.scalar_one()

    async def get_pending_approvals(self) -> list[Execution]:
        result = await self._db.execute(
            select(Execution)
            .where(Execution.status == ExecutionStatus.PENDING_APPROVAL)
            .order_by(Execution.created_at.asc())
        )
        return list(result.scalars().all())
