"""Pydantic schemas for prompt generation endpoints."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class GeneratePipelineRequest(BaseModel):
    prompt: str = Field(min_length=10, max_length=4000)
    source_schema: dict[str, Any] | None = None
    target_schema: dict[str, Any] | None = None


class GenerateSQLRequest(BaseModel):
    prompt: str = Field(min_length=10, max_length=4000)
    source_schema: dict[str, Any] | None = None
    target_table: str | None = None
    target_schema: dict[str, Any] | None = None


class GenerateSQLResponse(BaseModel):
    sql: str
    prompt: str


class GenerateSchemaMapRequest(BaseModel):
    source_schema: dict[str, Any]
    target_schema: dict[str, Any]
    instructions: str | None = None


class GenerateSchemaMapResponse(BaseModel):
    mappings: list[dict[str, Any]]
    unmapped_source_fields: list[str] = []
    unmapped_target_fields: list[str] = []
    warnings: list[str] = []


class AnalyzePromptRequest(BaseModel):
    prompt: str = Field(min_length=10, max_length=4000)


class AnalyzePromptResponse(BaseModel):
    spec: dict[str, Any]
    prompt: str
