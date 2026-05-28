"""Datasets API — file upload, schema inference, management."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.dependencies import get_current_active_user
from app.models.dataset import Dataset, SchemaDefinition
from app.repositories.base import BaseRepository
from app.schemas.dataset import DatasetResponse, DatasetListResponse
from app.services.ingestion_service import IngestionService

router = APIRouter()


class DatasetRepository(BaseRepository[Dataset]):
    model = Dataset

    async def get_by_owner(self, owner_id: uuid.UUID, skip: int = 0, limit: int = 50):
        from sqlalchemy import select
        result = await self._db.execute(
            select(Dataset)
            .where(Dataset.owner_id == owner_id)
            .order_by(Dataset.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def create_from_upload(self, owner_id: uuid.UUID, upload_result: dict) -> Dataset:
        dataset = Dataset(
            name=upload_result["filename"],
            format=upload_result["format"],
            file_path=upload_result["file_path"],
            file_size_bytes=upload_result["file_size_bytes"],
            row_count=upload_result["row_count"],
            column_count=upload_result["column_count"],
            inferred_schema=upload_result["schema"],
            schema_hash=upload_result["schema_hash"],
            owner_id=owner_id,
        )
        return await self.save(dataset)


@router.post(
    "/upload",
    response_model=DatasetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a dataset file",
)
async def upload_dataset(
    file: UploadFile = File(...),
    current_user: Annotated[dict, Depends(get_current_active_user)] = None,
    db: AsyncSession = Depends(get_db),
) -> DatasetResponse:
    """Upload CSV, JSON, Parquet, or Excel file and infer schema."""
    content = await file.read()
    svc = IngestionService()
    upload_result = await svc.process_upload(
        file_content=content,
        filename=file.filename or "upload",
        owner_id=uuid.UUID(current_user["sub"]),
    )
    repo = DatasetRepository(db)
    dataset = await repo.create_from_upload(
        owner_id=uuid.UUID(current_user["sub"]),
        upload_result=upload_result,
    )
    return DatasetResponse.model_validate(dataset)


@router.get("", response_model=DatasetListResponse, summary="List all datasets")
async def list_datasets(
    current_user: Annotated[dict, Depends(get_current_active_user)],
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> DatasetListResponse:
    repo = DatasetRepository(db)
    datasets = await repo.get_by_owner(
        uuid.UUID(current_user["sub"]), skip=skip, limit=limit
    )
    total = await repo.count()
    return DatasetListResponse(
        items=[DatasetResponse.model_validate(d) for d in datasets],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{dataset_id}", response_model=DatasetResponse, summary="Get dataset details")
async def get_dataset(
    dataset_id: uuid.UUID,
    current_user: Annotated[dict, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
) -> DatasetResponse:
    from app.core.exceptions import DatasetNotFoundError
    repo = DatasetRepository(db)
    dataset = await repo.get_by_id(dataset_id)
    if not dataset:
        raise DatasetNotFoundError(str(dataset_id))
    return DatasetResponse.model_validate(dataset)


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT, response_model=None, summary="Delete dataset")
async def delete_dataset(
    dataset_id: uuid.UUID,
    current_user: Annotated[dict, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
) -> None:
    from app.core.exceptions import DatasetNotFoundError
    repo = DatasetRepository(db)
    deleted = await repo.delete(dataset_id)
    if not deleted:
        raise DatasetNotFoundError(str(dataset_id))
