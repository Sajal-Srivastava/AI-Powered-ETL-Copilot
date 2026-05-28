"""Integration tests for pipeline API endpoints."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient


async def get_auth_token(client: AsyncClient, suffix: str = "") -> str:
    """Helper: register and login, return access token."""
    username = f"pipelineuser{suffix}"
    await client.post(
        "/api/v1/auth/register",
        json={"username": username, "email": f"{username}@example.com", "password": "TestPass123"},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"username_or_email": username, "password": "TestPass123"},
    )
    return resp.json()["access_token"]


@pytest.mark.asyncio
class TestPipelineAPI:
    async def test_list_pipelines_authenticated(self, client: AsyncClient):
        token = await get_auth_token(client, "list")
        response = await client.get(
            "/api/v1/pipelines",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data

    async def test_list_pipelines_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/pipelines")
        assert response.status_code == 403

    async def test_create_pipeline(self, client: AsyncClient):
        token = await get_auth_token(client, "create")
        response = await client.post(
            "/api/v1/pipelines",
            json={
                "name": "Test Pipeline",
                "description": "A test pipeline",
                "pipeline_type": "full_load",
                "schedule_interval": "@daily",
            },
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Pipeline"
        assert data["status"] == "draft"
        assert "id" in data

    async def test_get_pipeline_by_id(self, client: AsyncClient):
        token = await get_auth_token(client, "get")
        create_resp = await client.post(
            "/api/v1/pipelines",
            json={"name": "Get Test Pipeline", "pipeline_type": "full_load"},
            headers={"Authorization": f"Bearer {token}"},
        )
        pipeline_id = create_resp.json()["id"]

        response = await client.get(
            f"/api/v1/pipelines/{pipeline_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        assert response.json()["id"] == pipeline_id

    async def test_get_nonexistent_pipeline(self, client: AsyncClient):
        token = await get_auth_token(client, "notfound")
        fake_id = str(uuid.uuid4())
        response = await client.get(
            f"/api/v1/pipelines/{fake_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 404

    async def test_delete_pipeline(self, client: AsyncClient):
        token = await get_auth_token(client, "delete")
        create_resp = await client.post(
            "/api/v1/pipelines",
            json={"name": "Delete Me Pipeline", "pipeline_type": "full_load"},
            headers={"Authorization": f"Bearer {token}"},
        )
        pipeline_id = create_resp.json()["id"]

        del_resp = await client.delete(
            f"/api/v1/pipelines/{pipeline_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert del_resp.status_code == 204

        # Confirm deleted
        get_resp = await client.get(
            f"/api/v1/pipelines/{pipeline_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert get_resp.status_code == 404
