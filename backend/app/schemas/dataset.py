"""Pydantic schemas for Dataset endpoints."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class DatasetResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    name: str
    description: str | None
    format: str
    file_size_bytes: int | None
    row_count: int | None
    column_count: int | None
    inferred_schema: dict[str, Any] | None
    schema_hash: str | None
    owner_id: uuid.UUID | None
    created_at: datetime


class DatasetListResponse(BaseModel):
    items: list[DatasetResponse]
    total: int
    skip: int
    limit: int
