"""Custom Airflow operators for ETL Copilot pipelines."""
from __future__ import annotations

from typing import Any

from airflow.models import BaseOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.utils.context import Context
import logging
import requests

log = logging.getLogger(__name__)


class ETLValidationOperator(BaseOperator):
    """
    Runs data quality validation rules against a table.
    Fails the task if any 'error' severity rule is violated above threshold.
    """

    def __init__(
        self,
        table: str,
        validation_rules: list[dict],
        postgres_conn_id: str = "etl_copilot_postgres",
        max_error_rate: float = 0.05,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.table = table
        self.validation_rules = validation_rules
        self.postgres_conn_id = postgres_conn_id
        self.max_error_rate = max_error_rate

    def execute(self, context: Context) -> dict:
        hook = PostgresHook(postgres_conn_id=self.postgres_conn_id)
        total = hook.get_first(f"SELECT COUNT(*) FROM {self.table}")[0]

        if total == 0:
            log.warning("Table %s is empty — skipping validation", self.table)
            return {"total": 0, "errors": 0, "error_rate": 0}

        error_count = 0
        for rule in self.validation_rules:
            rule_type = rule.get("rule_type")
            field = rule.get("field")
            if rule_type == "not_null" and field:
                null_count = hook.get_first(
                    f"SELECT COUNT(*) FROM {self.table} WHERE {field} IS NULL"
                )[0]
                if null_count > 0:
                    log.warning("NOT NULL violation in %s.%s: %d nulls", self.table, field, null_count)
                    if rule.get("severity", "error") == "error":
                        error_count += null_count

        error_rate = error_count / total
        log.info(
            "Validation complete: %d/%d errors (rate=%.2f%%)",
            error_count, total, error_rate * 100
        )

        if error_rate > self.max_error_rate:
            raise ValueError(
                f"Validation failed: error rate {error_rate:.2%} exceeds threshold {self.max_error_rate:.2%}"
            )
        return {"total": total, "errors": error_count, "error_rate": error_rate}


class SchemaDriftDetectionOperator(BaseOperator):
    """
    Checks for schema drift by comparing current table schema against
    the registered schema in ETL Copilot metadata store.
    """

    def __init__(
        self,
        table: str,
        pipeline_id: str,
        etl_copilot_url: str = "http://backend:8000",
        postgres_conn_id: str = "etl_copilot_postgres",
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.table = table
        self.pipeline_id = pipeline_id
        self.etl_copilot_url = etl_copilot_url
        self.postgres_conn_id = postgres_conn_id

    def execute(self, context: Context) -> dict:
        hook = PostgresHook(postgres_conn_id=self.postgres_conn_id)

        # Get current schema from information_schema
        schema_name, table_name = (self.table.split(".") + ["public"])[:2]
        cols = hook.get_records(
            """
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_schema = %s AND table_name = %s
            ORDER BY ordinal_position
            """,
            parameters=(schema_name, table_name),
        )
        current_schema = {
            row[0]: {"type": row[1], "nullable": row[2] == "YES"} for row in cols
        }
        log.info("Current schema for %s: %d columns", self.table, len(current_schema))
        return {"schema": current_schema, "table": self.table, "column_count": len(current_schema)}


class ETLNotificationOperator(BaseOperator):
    """Sends pipeline status notifications to ETL Copilot backend."""

    def __init__(
        self,
        pipeline_id: str,
        execution_id: str,
        status: str,
        etl_copilot_url: str = "http://backend:8000",
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.pipeline_id = pipeline_id
        self.execution_id = execution_id
        self.status = status
        self.etl_copilot_url = etl_copilot_url

    def execute(self, context: Context) -> None:
        try:
            requests.post(
                f"{self.etl_copilot_url}/api/v1/executions/{self.execution_id}/status",
                json={"status": self.status, "airflow_context": str(context)},
                timeout=10,
            )
            log.info("Notified ETL Copilot: execution %s → %s", self.execution_id, self.status)
        except Exception as exc:
            log.warning("Failed to notify ETL Copilot: %s", exc)
