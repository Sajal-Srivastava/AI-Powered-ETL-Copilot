"""API client for communicating with the ETL Copilot backend."""
from __future__ import annotations

from typing import Any

import httpx
import streamlit as st


class APIClient:
    """Typed HTTP client wrapping the FastAPI backend."""

    def __init__(self, base_url: str = "http://localhost:8000") -> None:
        self._base = base_url.rstrip("/")

    def _headers(self) -> dict[str, str]:
        token = st.session_state.get("token")
        if token:
            return {"Authorization": f"Bearer {token}"}
        return {}

    def _get(self, path: str, params: dict | None = None) -> dict | None:
        try:
            with httpx.Client(timeout=30) as client:
                r = client.get(f"{self._base}{path}", headers=self._headers(), params=params)
                r.raise_for_status()
                return r.json()
        except httpx.HTTPStatusError as exc:
            st.error(f"API error {exc.response.status_code}: {exc.response.text[:200]}")
        except Exception as exc:
            st.error(f"Connection error: {exc}")
        return None

    def _post(self, path: str, json: dict | None = None, files=None) -> dict | None:
        try:
            with httpx.Client(timeout=60) as client:
                if files:
                    r = client.post(f"{self._base}{path}", headers=self._headers(), files=files)
                else:
                    r = client.post(f"{self._base}{path}", headers=self._headers(), json=json)
                r.raise_for_status()
                return r.json()
        except httpx.HTTPStatusError as exc:
            st.error(f"API error {exc.response.status_code}: {exc.response.text[:200]}")
        except Exception as exc:
            st.error(f"Connection error: {exc}")
        return None

    # ── Auth ──────────────────────────────────────────────────
    def login(self, username_or_email: str, password: str) -> dict | None:
        return self._post("/api/v1/auth/login", {"username_or_email": username_or_email, "password": password})

    def register(self, username: str, email: str, password: str) -> dict | None:
        return self._post("/api/v1/auth/register", {"username": username, "email": email, "password": password})

    def get_me(self) -> dict | None:
        return self._get("/api/v1/auth/me")

    # ── Pipelines ─────────────────────────────────────────────
    def get_pipelines(self, skip: int = 0, limit: int = 20) -> dict | None:
        return self._get("/api/v1/pipelines", {"skip": skip, "limit": limit})

    def get_pipeline(self, pipeline_id: str) -> dict | None:
        return self._get(f"/api/v1/pipelines/{pipeline_id}")

    def generate_pipeline(self, prompt: str, source_schema: dict | None = None) -> dict | None:
        return self._post("/api/v1/prompts/generate", {"prompt": prompt, "source_schema": source_schema})

    def activate_pipeline(self, pipeline_id: str) -> dict | None:
        return self._post(f"/api/v1/pipelines/{pipeline_id}/activate")

    def execute_pipeline(self, pipeline_id: str) -> dict | None:
        return self._post(f"/api/v1/pipelines/{pipeline_id}/execute")

    def delete_pipeline(self, pipeline_id: str) -> bool:
        try:
            with httpx.Client(timeout=30) as c:
                r = c.delete(f"{self._base}/api/v1/pipelines/{pipeline_id}", headers=self._headers())
                r.raise_for_status()
                return True
        except Exception as exc:
            st.error(f"Delete failed: {exc}")
            return False

    def get_pipeline_lineage(self, pipeline_id: str) -> dict | None:
        return self._get(f"/api/v1/pipelines/{pipeline_id}/lineage")

    # ── Prompts ───────────────────────────────────────────────
    def generate_sql(self, prompt: str, source_schema: dict | None = None) -> dict | None:
        return self._post("/api/v1/prompts/sql", {"prompt": prompt, "source_schema": source_schema})

    def analyze_prompt(self, prompt: str) -> dict | None:
        return self._post("/api/v1/prompts/analyze", {"prompt": prompt})

    # ── Executions ────────────────────────────────────────────
    def get_executions(self, pipeline_id: str | None = None, skip: int = 0, limit: int = 20) -> dict | None:
        params: dict[str, Any] = {"skip": skip, "limit": limit}
        if pipeline_id:
            params["pipeline_id"] = pipeline_id
        return self._get("/api/v1/executions", params)

    def get_execution(self, execution_id: str) -> dict | None:
        return self._get(f"/api/v1/executions/{execution_id}")

    def get_execution_logs(self, execution_id: str, limit: int = 500) -> list | None:
        result = self._get(f"/api/v1/executions/{execution_id}/logs", {"limit": limit})
        return result if isinstance(result, list) else None

    # ── Datasets ──────────────────────────────────────────────
    def get_datasets(self, skip: int = 0, limit: int = 20) -> dict | None:
        return self._get("/api/v1/datasets", {"skip": skip, "limit": limit})

    def upload_dataset(self, file_bytes: bytes, filename: str) -> dict | None:
        files = {"file": (filename, file_bytes)}
        return self._post("/api/v1/datasets/upload", files=files)

    def delete_dataset(self, dataset_id: str) -> bool:
        try:
            with httpx.Client(timeout=30) as client:
                r = client.delete(
                    f"{self._base}/api/v1/datasets/{dataset_id}",
                    headers=self._headers(),
                )
                return r.status_code == 204
        except Exception:
            return False

    # ── Health ────────────────────────────────────────────────
    def health_check(self) -> dict | None:
        return self._get("/api/v1/health")
