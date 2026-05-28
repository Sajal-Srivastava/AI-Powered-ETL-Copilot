"""Pipelines API — CRUD + execution trigger endpoints."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.dependencies import get_current_active_user, require_engineer, require_admin
from app.orchestration.airflow_client import AirflowClient
from app.orchestration.kafka_producer import KafkaProducer
from app.repositories.pipeline_repository import PipelineRepository
from app.schemas.pipeline import (
    PipelineCreateRequest,
    PipelineListResponse,
    PipelineResponse,
    PipelineUpdateRequest,
)

router = APIRouter()


def get_pipeline_repo(db: AsyncSession = Depends(get_db)) -> PipelineRepository:
    return PipelineRepository(db)


@router.get("", response_model=PipelineListResponse, summary="List all pipelines")
async def list_pipelines(
    current_user: Annotated[dict, Depends(get_current_active_user)],
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    repo: PipelineRepository = Depends(get_pipeline_repo),
) -> PipelineListResponse:
    pipelines = await repo.get_by_owner(
        uuid.UUID(current_user["sub"]), skip=skip, limit=limit
    )
    total = await repo.count()
    return PipelineListResponse(
        items=[PipelineResponse.model_validate(p) for p in pipelines],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/all", response_model=PipelineListResponse, summary="[Admin] List all pipelines across all users")
async def list_all_pipelines(
    current_user: Annotated[dict, Depends(require_admin)],
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    repo: PipelineRepository = Depends(get_pipeline_repo),
) -> PipelineListResponse:
    pipelines = await repo.get_all(skip=skip, limit=limit)
    total = await repo.count()
    return PipelineListResponse(
        items=[PipelineResponse.model_validate(p) for p in pipelines],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post(
    "",
    response_model=PipelineResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a pipeline manually",
)
async def create_pipeline(
    body: PipelineCreateRequest,
    current_user: Annotated[dict, Depends(require_engineer)],
    repo: PipelineRepository = Depends(get_pipeline_repo),
) -> PipelineResponse:
    pipeline = await repo.create(
        name=body.name,
        description=body.description,
        owner_id=uuid.UUID(current_user["sub"]),
        pipeline_type=body.pipeline_type,
        schedule_interval=body.schedule_interval,
        source_config=body.source_config,
        target_config=body.target_config,
    )
    return PipelineResponse.model_validate(pipeline)


@router.get("/{pipeline_id}", response_model=PipelineResponse, summary="Get pipeline details")
async def get_pipeline(
    pipeline_id: uuid.UUID,
    current_user: Annotated[dict, Depends(get_current_active_user)],
    repo: PipelineRepository = Depends(get_pipeline_repo),
) -> PipelineResponse:
    from app.core.exceptions import PipelineNotFoundError
    pipeline = await repo.get_by_id(pipeline_id)
    if not pipeline:
        raise PipelineNotFoundError(str(pipeline_id))
    return PipelineResponse.model_validate(pipeline)


@router.patch("/{pipeline_id}", response_model=PipelineResponse, summary="Update pipeline")
async def update_pipeline(
    pipeline_id: uuid.UUID,
    body: PipelineUpdateRequest,
    current_user: Annotated[dict, Depends(require_engineer)],
    repo: PipelineRepository = Depends(get_pipeline_repo),
) -> PipelineResponse:
    from app.core.exceptions import PipelineNotFoundError
    pipeline = await repo.get_by_id(pipeline_id)
    if not pipeline:
        raise PipelineNotFoundError(str(pipeline_id))
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(pipeline, field, value)
    await repo.save(pipeline)
    return PipelineResponse.model_validate(pipeline)


@router.delete(
    "/{pipeline_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a pipeline",
)
async def delete_pipeline(
    pipeline_id: uuid.UUID,
    current_user: Annotated[dict, Depends(require_engineer)],
    repo: PipelineRepository = Depends(get_pipeline_repo),
) -> None:
    from app.core.exceptions import PipelineNotFoundError
    deleted = await repo.delete(pipeline_id)
    if not deleted:
        raise PipelineNotFoundError(str(pipeline_id))


@router.post(
    "/{pipeline_id}/activate",
    response_model=PipelineResponse,
    summary="Activate pipeline (deploy DAG to Airflow)",
)
async def activate_pipeline(
    pipeline_id: uuid.UUID,
    current_user: Annotated[dict, Depends(require_engineer)],
    db: AsyncSession = Depends(get_db),
) -> PipelineResponse:
    from app.ai.llm_client import LLMClient
    from app.services.pipeline_service import PipelineService

    service = PipelineService(
        pipeline_repo=PipelineRepository(db),
        llm_client=LLMClient(),
        airflow_client=AirflowClient(),
        kafka_producer=KafkaProducer(),
    )
    pipeline = await service.activate_pipeline(pipeline_id)
    return PipelineResponse.model_validate(pipeline)


@router.post(
    "/{pipeline_id}/execute",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger pipeline execution",
)
async def trigger_execution(
    pipeline_id: uuid.UUID,
    current_user: Annotated[dict, Depends(require_engineer)],
    db: AsyncSession = Depends(get_db),
) -> dict:
    from app.ai.llm_client import LLMClient
    from app.services.pipeline_service import PipelineService

    service = PipelineService(
        pipeline_repo=PipelineRepository(db),
        llm_client=LLMClient(),
        airflow_client=AirflowClient(),
        kafka_producer=KafkaProducer(),
    )
    try:
        run = await service.trigger_execution(
            pipeline_id=pipeline_id,
            triggered_by=uuid.UUID(current_user["sub"]),
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))
    return {"message": "Execution triggered", "run": run}


@router.get(
    "/{pipeline_id}/lineage",
    summary="Get data lineage graph for pipeline",
)
async def get_pipeline_lineage(
    pipeline_id: uuid.UUID,
    current_user: Annotated[dict, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
) -> dict:
    from sqlalchemy import select
    from app.models.lineage import LineageNode, LineageEdge

    nodes_result = await db.execute(
        select(LineageNode).where(LineageNode.pipeline_id == pipeline_id)
    )
    nodes = nodes_result.scalars().all()

    if not nodes:
        return {"nodes": [], "edges": [], "pipeline_id": str(pipeline_id)}

    node_ids = [n.id for n in nodes]
    edges_result = await db.execute(
        select(LineageEdge).where(LineageEdge.source_node_id.in_(node_ids))
    )
    edges = edges_result.scalars().all()

    return {
        "pipeline_id": str(pipeline_id),
        "nodes": [
            {
                "id": str(n.id),
                "type": n.node_type,
                "name": n.node_name,
                "label": n.node_label,
                "metadata": n.metadata,
            }
            for n in nodes
        ],
        "edges": [
            {
                "id": str(e.id),
                "source": str(e.source_node_id),
                "target": str(e.target_node_id),
                "label": e.transformation_description,
            }
            for e in edges
        ],
    }


# ── Collaborator endpoints (admin only) ─────────────────────────────────────

@router.get(
    "/{pipeline_id}/collaborators",
    summary="[Admin] List users assigned to a pipeline",
)
async def list_collaborators(
    pipeline_id: uuid.UUID,
    current_user: Annotated[dict, Depends(require_admin)],
    repo: PipelineRepository = Depends(get_pipeline_repo),
) -> list[dict]:
    collabs = await repo.get_collaborators(pipeline_id)
    return [
        {
            "id": str(c.id),
            "pipeline_id": str(c.pipeline_id),
            "user_id": str(c.user_id),
            "assigned_by": str(c.assigned_by) if c.assigned_by else None,
            "created_at": c.created_at.isoformat(),
        }
        for c in collabs
    ]


@router.post(
    "/{pipeline_id}/collaborators",
    status_code=status.HTTP_201_CREATED,
    summary="[Admin] Assign a user to a pipeline",
)
async def add_collaborator(
    pipeline_id: uuid.UUID,
    body: dict,
    current_user: Annotated[dict, Depends(require_admin)],
    repo: PipelineRepository = Depends(get_pipeline_repo),
) -> dict:
    user_id_str = body.get("user_id")
    if not user_id_str:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="user_id is required")
    try:
        user_id = uuid.UUID(user_id_str)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid user_id format")
    try:
        collab = await repo.add_collaborator(
            pipeline_id=pipeline_id,
            user_id=user_id,
            assigned_by=uuid.UUID(current_user["sub"]),
        )
    except Exception as exc:
        if "unique" in str(exc).lower():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User is already a collaborator on this pipeline")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))
    return {
        "id": str(collab.id),
        "pipeline_id": str(collab.pipeline_id),
        "user_id": str(collab.user_id),
        "assigned_by": str(collab.assigned_by) if collab.assigned_by else None,
    }


@router.delete(
    "/{pipeline_id}/collaborators/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="[Admin] Remove a user from a pipeline",
)
async def remove_collaborator(
    pipeline_id: uuid.UUID,
    user_id: uuid.UUID,
    current_user: Annotated[dict, Depends(require_admin)],
    repo: PipelineRepository = Depends(get_pipeline_repo),
) -> None:
    removed = await repo.remove_collaborator(pipeline_id=pipeline_id, user_id=user_id)
    if not removed:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Collaborator not found")
