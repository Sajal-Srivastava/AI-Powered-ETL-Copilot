"""Integration tests for authentication API endpoints."""
from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestAuthAPI:
    async def test_register_success(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "username": "testuser",
                "email": "testuser@example.com",
                "password": "TestPass123",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["username"] == "testuser"
        assert data["email"] == "testuser@example.com"
        assert "id" in data
        assert "hashed_password" not in data

    async def test_register_weak_password(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "username": "weakuser",
                "email": "weak@example.com",
                "password": "weakpass",
            },
        )
        assert response.status_code == 422

    async def test_register_invalid_email(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "username": "user2",
                "email": "not-an-email",
                "password": "TestPass123",
            },
        )
        assert response.status_code == 422

    async def test_login_success(self, client: AsyncClient):
        # Register first
        await client.post(
            "/api/v1/auth/register",
            json={"username": "loginuser", "email": "login@example.com", "password": "TestPass123"},
        )
        # Login
        response = await client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "loginuser", "password": "TestPass123"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    async def test_login_wrong_password(self, client: AsyncClient):
        await client.post(
            "/api/v1/auth/register",
            json={"username": "wrongpassuser", "email": "wrong@example.com", "password": "TestPass123"},
        )
        response = await client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "wrongpassuser", "password": "WrongPassword1"},
        )
        assert response.status_code == 401

    async def test_get_me_with_valid_token(self, client: AsyncClient):
        await client.post(
            "/api/v1/auth/register",
            json={"username": "meuser", "email": "me@example.com", "password": "TestPass123"},
        )
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "meuser", "password": "TestPass123"},
        )
        token = login_resp.json()["access_token"]

        response = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        assert response.json()["username"] == "meuser"

    async def test_get_me_without_token(self, client: AsyncClient):
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 403

    async def test_health_check(self, client: AsyncClient):
        response = await client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "uptime_seconds" in data
