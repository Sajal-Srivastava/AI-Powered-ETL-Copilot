"""Schemas API — schema registry and drift detection."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.dependencies import get_current_active_user
from app.ai.schema_mapper import SchemaMapper

router = APIRouter()


@router.post("/drift-check", summary="Check schema drift between two schema versions")
async def check_schema_drift(
    old_schema: dict,
    new_schema: dict,
    current_user: Annotated[dict, Depends(get_current_active_user)],
) -> dict:
    """Detect breaking and non-breaking schema changes."""
    mapper = SchemaMapper(llm_client=None)  # type: ignore[arg-type]
    result = mapper.detect_schema_drift(old_schema, new_schema)
    return result


@router.post("/infer-mapping", summary="Infer schema mapping using heuristics (no LLM)")
async def infer_mapping(
    source_columns: list[str],
    target_columns: list[str],
    current_user: Annotated[dict, Depends(get_current_active_user)],
) -> list[dict]:
    """Fast heuristic schema mapping without LLM (for simple cases)."""
    mapper = SchemaMapper(llm_client=None)  # type: ignore[arg-type]
    return mapper.infer_simple_mapping(source_columns, target_columns)
