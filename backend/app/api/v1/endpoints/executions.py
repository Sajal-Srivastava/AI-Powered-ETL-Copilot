"""Executions API — execution monitoring, approval workflow, and log retrieval."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.dependencies import get_current_active_user, require_admin
from app.repositories.execution_repository import ExecutionRepository
from app.schemas.execution import ExecutionListResponse, ExecutionLogResponse, ExecutionResponse

router = APIRouter()


def get_execution_repo(db: AsyncSession = Depends(get_db)) -> ExecutionRepository:
    return ExecutionRepository(db)


@router.get("", response_model=ExecutionListResponse, summary="List recent executions")
async def list_executions(
    current_user: Annotated[dict, Depends(get_current_active_user)],
    pipeline_id: uuid.UUID | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    repo: ExecutionRepository = Depends(get_execution_repo),
) -> ExecutionListResponse:
    if pipeline_id:
        executions = await repo.get_by_pipeline(pipeline_id, skip=skip, limit=limit)
    else:
        executions = await repo.get_all(skip=skip, limit=limit)
    total = await repo.count()
    return ExecutionListResponse(
        items=[ExecutionResponse.model_validate(e) for e in executions],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{execution_id}", response_model=ExecutionResponse, summary="Get execution details"
)
async def get_execution(
    execution_id: uuid.UUID,
    current_user: Annotated[dict, Depends(get_current_active_user)],
    repo: ExecutionRepository = Depends(get_execution_repo),
) -> ExecutionResponse:
    from app.core.exceptions import ETLCopilotError
    execution = await repo.get_by_id(execution_id)
    if not execution:
        raise ETLCopilotError(f"Execution '{execution_id}' not found", 404)
    return ExecutionResponse.model_validate(execution)


@router.get(
    "/{execution_id}/logs",
    response_model=list[ExecutionLogResponse],
    summary="Get execution logs",
)
async def get_execution_logs(
    execution_id: uuid.UUID,
    current_user: Annotated[dict, Depends(get_current_active_user)],
    skip: int = Query(0, ge=0),
    limit: int = Query(500, ge=1, le=2000),
    repo: ExecutionRepository = Depends(get_execution_repo),
) -> list[ExecutionLogResponse]:
    logs = await repo.get_logs(execution_id, skip=skip, limit=limit)
    return [ExecutionLogResponse.model_validate(log) for log in logs]


@router.get(
    "/pending/approvals",
    response_model=list[ExecutionResponse],
    summary="[Admin] List executions pending approval",
)
async def list_pending_approvals(
    current_user: Annotated[dict, Depends(require_admin)],
    repo: ExecutionRepository = Depends(get_execution_repo),
) -> list[ExecutionResponse]:
    executions = await repo.get_pending_approvals()
    return [ExecutionResponse.model_validate(e) for e in executions]


@router.post(
    "/{execution_id}/approve",
    summary="[Admin] Approve a pending execution and trigger it",
)
async def approve_execution(
    execution_id: uuid.UUID,
    current_user: Annotated[dict, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
) -> dict:
    from app.ai.llm_client import LLMClient
    from app.orchestration.airflow_client import AirflowClient
    from app.orchestration.kafka_producer import KafkaProducer
    from app.repositories.pipeline_repository import PipelineRepository
    from app.services.pipeline_service import PipelineService

    service = PipelineService(
        pipeline_repo=PipelineRepository(db),
        llm_client=LLMClient(),
        airflow_client=AirflowClient(),
        kafka_producer=KafkaProducer(),
    )
    try:
        result = await service.approve_execution(
            execution_id=execution_id,
            approved_by=uuid.UUID(current_user["sub"]),
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return result


@router.post(
    "/{execution_id}/reject",
    summary="[Admin] Reject a pending execution",
)
async def reject_execution(
    execution_id: uuid.UUID,
    current_user: Annotated[dict, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
) -> dict:
    from app.ai.llm_client import LLMClient
    from app.orchestration.airflow_client import AirflowClient
    from app.orchestration.kafka_producer import KafkaProducer
    from app.repositories.pipeline_repository import PipelineRepository
    from app.services.pipeline_service import PipelineService

    service = PipelineService(
        pipeline_repo=PipelineRepository(db),
        llm_client=LLMClient(),
        airflow_client=AirflowClient(),
        kafka_producer=KafkaProducer(),
    )
    try:
        result = await service.reject_execution(
            execution_id=execution_id,
            rejected_by=uuid.UUID(current_user["sub"]),
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return result
