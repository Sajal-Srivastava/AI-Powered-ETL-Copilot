"""Prompts API — natural language → ETL pipeline generation."""
from __future__ import annotations

import uuid
from typing import Annotated

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, HTTPException, status
from google.api_core.exceptions import ResourceExhausted
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.dag_generator import DAGGenerator
from app.ai.llm_client import LLMClient
from app.ai.schema_mapper import SchemaMapper
from app.ai.sql_generator import SQLGenerator
from app.config import settings
from app.core.rate_limiter import RateLimiter, get_client_identifier
from app.db.database import get_db
from app.dependencies import get_current_active_user, get_redis
from app.orchestration.airflow_client import AirflowClient
from app.orchestration.kafka_producer import KafkaProducer
from app.repositories.pipeline_repository import PipelineRepository
from app.schemas.pipeline import PipelineResponse
from app.schemas.prompts import (
    GeneratePipelineRequest,
    GenerateSQLRequest,
    GenerateSQLResponse,
    GenerateSchemaMapRequest,
    GenerateSchemaMapResponse,
    AnalyzePromptRequest,
    AnalyzePromptResponse,
)
from app.services.pipeline_service import PipelineService

router = APIRouter()


def get_llm_client(redis: aioredis.Redis = Depends(get_redis)) -> LLMClient:
    return LLMClient(redis_client=redis)


def get_pipeline_service(
    db: AsyncSession = Depends(get_db),
    llm: LLMClient = Depends(get_llm_client),
) -> PipelineService:
    return PipelineService(
        pipeline_repo=PipelineRepository(db),
        llm_client=llm,
        airflow_client=AirflowClient(),
        kafka_producer=KafkaProducer(),
    )


@router.post(
    "/generate",
    response_model=PipelineResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate complete ETL pipeline from natural language",
)
async def generate_pipeline(
    body: GeneratePipelineRequest,
    current_user: Annotated[dict, Depends(get_current_active_user)],
    service: PipelineService = Depends(get_pipeline_service),
    redis: aioredis.Redis = Depends(get_redis),
) -> PipelineResponse:
    """
    Analyze a natural language prompt and generate:
    - Pipeline specification
    - SQL transformations
    - Airflow DAG
    - Validation rules
    - Schema mappings
    """
    limiter = RateLimiter(redis, settings.RATE_LIMIT_LLM_REQUESTS_PER_MINUTE, 60, "llm_rate")
    await limiter.enforce(current_user["sub"])

    try:
        pipeline = await service.generate_from_prompt(
            prompt=body.prompt,
            owner_id=uuid.UUID(current_user["sub"]),
            source_schema=body.source_schema,
            target_schema=body.target_schema,
        )
    except ResourceExhausted:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Gemini API free-tier quota exceeded. Please wait a minute and try again, or try a simpler prompt.",
        )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))
    return PipelineResponse.model_validate(pipeline)


@router.post(
    "/sql",
    response_model=GenerateSQLResponse,
    summary="Generate SQL transformation from natural language",
)
async def generate_sql(
    body: GenerateSQLRequest,
    current_user: Annotated[dict, Depends(get_current_active_user)],
    llm: LLMClient = Depends(get_llm_client),
    redis: aioredis.Redis = Depends(get_redis),
) -> GenerateSQLResponse:
    """Generate a standalone SQL transformation without creating a full pipeline."""
    limiter = RateLimiter(redis, settings.RATE_LIMIT_LLM_REQUESTS_PER_MINUTE, 60, "llm_rate")
    await limiter.enforce(current_user["sub"])

    generator = SQLGenerator(llm)
    try:
        sql = await generator.generate(
            prompt=body.prompt,
            source_schema=body.source_schema or {},
            target_table=body.target_table or "public.target",
            target_schema=body.target_schema,
        )
    except ResourceExhausted:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Gemini API free-tier quota exceeded. Please wait a minute and try again.",
        )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))
    return GenerateSQLResponse(sql=sql, prompt=body.prompt)


@router.post(
    "/schema-map",
    response_model=GenerateSchemaMapResponse,
    summary="Generate schema mapping between source and target",
)
async def generate_schema_map(
    body: GenerateSchemaMapRequest,
    current_user: Annotated[dict, Depends(get_current_active_user)],
    llm: LLMClient = Depends(get_llm_client),
    redis: aioredis.Redis = Depends(get_redis),
) -> GenerateSchemaMapResponse:
    """Generate intelligent field mappings between source and target schemas."""
    limiter = RateLimiter(redis, settings.RATE_LIMIT_LLM_REQUESTS_PER_MINUTE, 60, "llm_rate")
    await limiter.enforce(current_user["sub"])

    mapper = SchemaMapper(llm)
    result = await mapper.generate_mapping(
        source_schema=body.source_schema,
        target_schema=body.target_schema,
        instructions=body.instructions or "",
    )
    return GenerateSchemaMapResponse(**result)


@router.post(
    "/analyze",
    response_model=AnalyzePromptResponse,
    summary="Analyze a prompt and extract pipeline specification",
)
async def analyze_prompt(
    body: AnalyzePromptRequest,
    current_user: Annotated[dict, Depends(get_current_active_user)],
    llm: LLMClient = Depends(get_llm_client),
    redis: aioredis.Redis = Depends(get_redis),
) -> AnalyzePromptResponse:
    """Parse a natural language prompt and return structured pipeline spec (no pipeline created)."""
    from app.ai.prompt_templates import PIPELINE_ANALYSIS_SYSTEM, PIPELINE_ANALYSIS_HUMAN
    limiter = RateLimiter(redis, settings.RATE_LIMIT_LLM_REQUESTS_PER_MINUTE, 60, "llm_rate")
    await limiter.enforce(current_user["sub"])

    spec = await llm.generate_structured(
        system_prompt=PIPELINE_ANALYSIS_SYSTEM,
        human_prompt=PIPELINE_ANALYSIS_HUMAN.format(prompt=body.prompt),
    )
    return AnalyzePromptResponse(spec=spec, prompt=body.prompt)
