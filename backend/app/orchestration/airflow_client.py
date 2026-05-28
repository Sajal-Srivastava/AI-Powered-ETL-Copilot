"""Apache Airflow REST API client."""
from __future__ import annotations

import os
from pathlib import Path

import httpx
import structlog

from app.config import settings

log = structlog.get_logger(__name__)

AIRFLOW_DAGS_DIR = Path("/opt/airflow/dags/generated")


class AirflowClient:
    """Wraps the Airflow 2.x REST API for DAG management and execution triggering."""

    def __init__(self) -> None:
        self._base_url = settings.AIRFLOW_API_URL.rstrip("/")
        self._auth = (settings.AIRFLOW_USERNAME, settings.AIRFLOW_PASSWORD)

    async def trigger_dag(self, dag_id: str, conf: dict | None = None) -> dict:
        """Trigger a DAG run via Airflow REST API."""
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{self._base_url}/api/v1/dags/{dag_id}/dagRuns",
                json={"conf": conf or {}},
                auth=self._auth,
            )
            if response.status_code not in (200, 201):
                log.error(
                    "airflow_trigger_failed",
                    dag_id=dag_id,
                    status=response.status_code,
                    detail=response.text[:500],
                )
                raise RuntimeError(
                    f"Failed to trigger DAG '{dag_id}': HTTP {response.status_code}"
                )
            log.info("airflow_dag_triggered", dag_id=dag_id)
            return response.json()

    async def get_dag_run_status(self, dag_id: str, run_id: str) -> dict:
        """Get status of a specific DAG run."""
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{self._base_url}/api/v1/dags/{dag_id}/dagRuns/{run_id}",
                auth=self._auth,
            )
            response.raise_for_status()
            return response.json()

    async def get_dag_run_logs(self, dag_id: str, run_id: str, task_id: str) -> str:
        """Retrieve task logs from Airflow."""
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{self._base_url}/api/v1/dags/{dag_id}/dagRuns/{run_id}/taskInstances/{task_id}/logs/1",
                auth=self._auth,
            )
            if response.status_code == 200:
                return response.text
            return f"Log retrieval failed: HTTP {response.status_code}"

    async def deploy_dag(self, dag_id: str, dag_code: str) -> bool:
        """
        Write DAG code to the mounted Airflow DAGs directory.
        Airflow's file watcher will auto-import it.
        """
        try:
            AIRFLOW_DAGS_DIR.mkdir(parents=True, exist_ok=True)
            dag_file = AIRFLOW_DAGS_DIR / f"{dag_id}.py"
            dag_file.write_text(dag_code, encoding="utf-8")
            log.info("dag_deployed", dag_id=dag_id, path=str(dag_file))
            return True
        except OSError as exc:
            log.error("dag_deploy_failed", dag_id=dag_id, error=str(exc))
            return False

    async def pause_dag(self, dag_id: str, is_paused: bool = True) -> dict:
        """Pause or unpause a DAG."""
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.patch(
                f"{self._base_url}/api/v1/dags/{dag_id}",
                json={"is_paused": is_paused},
                auth=self._auth,
            )
            response.raise_for_status()
            return response.json()

    async def list_dag_runs(self, dag_id: str, limit: int = 10) -> list[dict]:
        """List recent DAG runs."""
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{self._base_url}/api/v1/dags/{dag_id}/dagRuns",
                params={"limit": limit, "order_by": "-execution_date"},
                auth=self._auth,
            )
            response.raise_for_status()
            return response.json().get("dag_runs", [])
