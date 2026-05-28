"""Authentication service — user registration, login, token management."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

import structlog

from app.core.exceptions import ETLCopilotError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.repositories.user_repository import UserRepository

log = structlog.get_logger(__name__)


class AuthenticationError(ETLCopilotError):
    def __init__(self, message: str = "Invalid credentials") -> None:
        super().__init__(message, 401)


class AuthService:
    def __init__(self, user_repo: UserRepository) -> None:
        self._repo = user_repo

    async def register(
        self,
        username: str,
        email: str,
        password: str,
        full_name: str | None = None,
        role: str = "analyst",
    ) -> User:
        """Register a new user."""
        if await self._repo.get_by_username(username):
            raise ETLCopilotError(f"Username '{username}' already taken.", 409)
        if await self._repo.get_by_email(email):
            raise ETLCopilotError(f"Email '{email}' already registered.", 409)

        user = await self._repo.create(
            username=username,
            email=email,
            hashed_password=hash_password(password),
            full_name=full_name,
            role=role,
        )
        log.info("user_registered", user_id=str(user.id), username=username)
        return user

    async def login(self, username_or_email: str, password: str) -> dict:
        """Authenticate user and return tokens."""
        user = await self._repo.get_by_username(username_or_email)
        if not user:
            user = await self._repo.get_by_email(username_or_email)

        if not user or not verify_password(password, user.hashed_password):
            log.warning("login_failed", username_or_email=username_or_email)
            raise AuthenticationError()

        if not user.is_active:
            raise ETLCopilotError("Account is disabled. Contact support.", 403)

        token_data = {
            "sub": str(user.id),
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "is_active": user.is_active,
        }
        await self._repo.update_last_login(user.id)

        log.info("user_logged_in", user_id=str(user.id))
        return {
            "access_token": create_access_token(token_data),
            "refresh_token": create_refresh_token(token_data),
            "token_type": "bearer",
        }

    async def refresh_tokens(self, refresh_token: str) -> dict:
        """Issue new token pair using refresh token."""
        payload = decode_refresh_token(refresh_token)
        if not payload:
            raise AuthenticationError("Invalid or expired refresh token.")

        user_id = uuid.UUID(payload["sub"])
        user = await self._repo.get_by_id(user_id)
        if not user or not user.is_active:
            raise AuthenticationError("User not found or disabled.")

        token_data = {
            "sub": str(user.id),
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "is_active": user.is_active,
        }
        return {
            "access_token": create_access_token(token_data),
            "refresh_token": create_refresh_token(token_data),
            "token_type": "bearer",
        }
