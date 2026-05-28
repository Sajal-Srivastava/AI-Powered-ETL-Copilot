"""API v1 router — aggregates all endpoint routers."""
from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    datasets,
    executions,
    health,
    pipelines,
    prompts,
    schemas,
)

api_router = APIRouter()

api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(pipelines.router, prefix="/pipelines", tags=["Pipelines"])
api_router.include_router(prompts.router, prefix="/prompts", tags=["AI Generation"])
api_router.include_router(executions.router, prefix="/executions", tags=["Executions"])
api_router.include_router(datasets.router, prefix="/datasets", tags=["Datasets"])
api_router.include_router(schemas.router, prefix="/schemas", tags=["Schemas"])
