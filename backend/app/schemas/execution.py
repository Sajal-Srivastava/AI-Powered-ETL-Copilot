"""Pydantic schemas for Execution endpoints."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class ExecutionResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    pipeline_id: uuid.UUID
    status: str
    airflow_run_id: str | None
    started_at: datetime | None
    completed_at: datetime | None
    duration_seconds: float | None
    records_read: int
    records_written: int
    records_failed: int
    error_message: str | None
    attempt_number: int
    created_at: datetime


class ExecutionListResponse(BaseModel):
    items: list[ExecutionResponse]
    total: int
    skip: int
    limit: int


class ExecutionLogResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    execution_id: uuid.UUID
    level: str
    message: str
    task_id: str | None
    context: dict[str, Any] | None
    created_at: datetime
