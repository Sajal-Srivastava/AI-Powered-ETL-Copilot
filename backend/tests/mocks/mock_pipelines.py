"""Mock pipelines and scenarios for testing."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone


def make_mock_pipeline(
    name: str = "mock_pipeline",
    status: str = "active",
    pipeline_type: str = "full_load",
    dag_id: str | None = None,
) -> dict:
    return {
        "id": str(uuid.uuid4()),
        "name": name,
        "description": f"Mock {name} pipeline",
        "original_prompt": f"Load data for {name}",
        "status": status,
        "pipeline_type": pipeline_type,
        "generated_sql": f"INSERT INTO {name}_table SELECT * FROM {name}_staging;",
        "generated_dag_code": f"# Auto-generated DAG for {name}",
        "dag_id": dag_id or f"etl_copilot_{name}_{uuid.uuid4().hex[:8]}",
        "schedule_interval": "@daily",
        "source_config": {"type": "csv", "path": f"/data/{name}.csv"},
        "target_config": {"type": "postgresql", "table": f"public.{name}"},
        "transformation_config": {"transformations": [{"type": "dedup", "fields": ["id"]}]},
        "validation_rules": {"rules": [{"field": "email", "rule_type": "not_null"}]},
        "retry_count": 3,
        "owner_id": str(uuid.uuid4()),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


SAMPLE_PROMPTS = [
    {
        "name": "customer_dedup_daily",
        "prompt": "Load customer CSV, remove duplicate emails, clean nulls, schedule daily",
        "expected_type": "full_load",
        "expected_schedule": "@daily",
    },
    {
        "name": "orders_incremental",
        "prompt": "Incremental load from orders_staging using updated_at watermark to orders_warehouse",
        "expected_type": "incremental",
        "expected_schedule": "@daily",
    },
    {
        "name": "sales_aggregation",
        "prompt": "Create weekly sales summary by product category and region",
        "expected_type": "full_load",
        "expected_schedule": "@weekly",
    },
]

MOCK_LLM_PIPELINE_SPEC = {
    "pipeline_name": "customer_etl_pipeline",
    "pipeline_type": "full_load",
    "source": {
        "type": "csv",
        "table_or_file": "customers.csv",
        "connection_hint": "Local file upload",
    },
    "target": {
        "type": "postgresql",
        "table": "public.customers",
        "write_mode": "append",
    },
    "transformations": [
        {"type": "dedup", "fields": ["email"], "description": "Remove duplicate emails"},
        {"type": "clean_nulls", "fields": ["phone"], "fill_value": "UNKNOWN"},
        {"type": "standardize", "field": "phone", "format": "E.164"},
    ],
    "schedule": "@daily",
    "incremental_key": None,
    "watermark_column": None,
    "validation_rules": [
        {"field": "email", "rule": "not_null", "value": None},
        {"field": "email", "rule": "regex", "value": r"^[^@]+@[^@]+\.[^@]+$"},
    ],
    "notifications": {"email": "on_failure", "slack": False},
    "description": "Daily customer ETL pipeline with deduplication and cleaning",
}
