"""Authentication API endpoints."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.dependencies import get_current_active_user, require_admin
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import AuthService

router = APIRouter()


def get_auth_service(db: AsyncSession = Depends(get_db)) -> AuthService:
    return AuthService(UserRepository(db))


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
async def register(
    body: RegisterRequest,
    service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    user = await service.register(
        username=body.username,
        email=body.email,
        password=body.password,
        full_name=body.full_name,
    )
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenResponse, summary="Login and get tokens")
async def login(
    body: LoginRequest,
    service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    tokens = await service.login(body.username_or_email, body.password)
    return TokenResponse(**tokens)


@router.post("/refresh", response_model=TokenResponse, summary="Refresh access token")
async def refresh_tokens(
    body: RefreshTokenRequest,
    service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    tokens = await service.refresh_tokens(body.refresh_token)
    return TokenResponse(**tokens)


@router.get("/me", response_model=UserResponse, summary="Get current user profile")
async def get_me(
    current_user: Annotated[dict, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    repo = UserRepository(db)
    user = await repo.get_by_id(uuid.UUID(current_user["sub"]))
    return UserResponse.model_validate(user)


# ── Admin-only endpoints ──────────────────────────────────────────────────────

@router.get("/users", summary="[Admin] List all users")
async def list_users(
    current_user: Annotated[dict, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
) -> dict:
    repo = UserRepository(db)
    users = await repo.get_all()
    total = await repo.count()
    return {
        "items": [UserResponse.model_validate(u).model_dump() for u in users],
        "total": total,
    }


@router.patch("/users/{user_id}/role", summary="[Admin] Change a user's role")
async def change_user_role(
    user_id: uuid.UUID,
    body: dict,
    current_user: Annotated[dict, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    role = body.get("role")
    if role not in ("admin", "engineer", "analyst"):
        raise HTTPException(status_code=400, detail="Role must be admin, engineer, or analyst")
    repo = UserRepository(db)
    user = await repo.update_role(user_id, role)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserResponse.model_validate(user)
