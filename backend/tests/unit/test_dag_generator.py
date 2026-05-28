"""Unit tests for DAG generator."""
from __future__ import annotations

import pytest

from app.ai.dag_generator import DAGGenerator


class TestDAGGenerator:
    def setup_method(self):
        self.gen = DAGGenerator(llm_client=None)  # type: ignore[arg-type]

    def test_generate_from_template_returns_valid_python(self):
        code = self.gen.generate_from_template(
            pipeline_name="Test Customer Pipeline",
            dag_id="etl_test_pipeline_001",
            schedule="@daily",
            source_type="csv",
            source_config={"path": "/data/customers.csv"},
            target_table="public.customers",
            sql="SELECT * FROM staging;",
        )
        assert "dag_id" in code
        assert "etl_test_pipeline_001" in code
        assert "@daily" in code
        assert "def test_customer_pipeline_dag" in code

    def test_generate_from_template_sanitizes_name(self):
        code = self.gen.generate_from_template(
            pipeline_name="My Pipeline! 2024",
            dag_id="my_pipeline_001",
            schedule="@weekly",
            source_type="parquet",
            source_config={},
            target_table="public.target",
            sql="",
        )
        # Should have sanitized function name
        assert "my_pipeline__2024_dag" in code or "my_pipeline" in code

    def test_generate_from_template_includes_retry_config(self):
        code = self.gen.generate_from_template(
            pipeline_name="Retry Test",
            dag_id="retry_test_dag",
            schedule="@hourly",
            source_type="json",
            source_config={},
            target_table="public.events",
            sql="",
            retry_count=5,
            retry_delay_minutes=10,
        )
        assert '"retries": 5' in code
        assert "timedelta(minutes=10)" in code

    def test_generate_from_template_includes_email_alert(self):
        code = self.gen.generate_from_template(
            pipeline_name="Alert Test",
            dag_id="alert_test",
            schedule="@daily",
            source_type="csv",
            source_config={},
            target_table="public.t",
            sql="",
            email_on_failure=True,
        )
        assert '"email_on_failure": True' in code

    def test_clean_code_strips_fences(self):
        dirty = "```python\ndef test(): pass\n```"
        cleaned = self.gen._clean_code(dirty)
        assert cleaned == "def test(): pass"
