"""Pydantic schemas for Pipeline endpoints."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class PipelineCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=256)
    description: str | None = None
    pipeline_type: str = "full_load"
    schedule_interval: str | None = "@daily"
    source_config: dict[str, Any] | None = None
    target_config: dict[str, Any] | None = None


class PipelineUpdateRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=256)
    description: str | None = None
    schedule_interval: str | None = None
    status: str | None = None
    generated_sql: str | None = None
    validation_rules: dict | None = None


class PipelineResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    name: str
    description: str | None
    original_prompt: str | None
    status: str
    pipeline_type: str
    generated_sql: str | None
    generated_dag_code: str | None
    dag_id: str | None
    schedule_interval: str | None
    source_config: dict | None
    target_config: dict | None
    transformation_config: dict | None
    validation_rules: dict | None
    retry_count: int
    owner_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class PipelineListResponse(BaseModel):
    items: list[PipelineResponse]
    total: int
    skip: int
    limit: int
