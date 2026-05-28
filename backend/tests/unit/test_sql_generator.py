"""Unit tests for SQL generation."""
from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from app.ai.sql_generator import SQLGenerator


@pytest.mark.asyncio
class TestSQLGenerator:
    async def test_generate_returns_sql_string(self, mock_llm_client):
        generator = SQLGenerator(mock_llm_client)
        sql = await generator.generate(
            prompt="Remove duplicate customers by email",
            source_schema={"email": {"type": "text"}, "id": {"type": "bigint"}},
            target_table="public.customers",
        )
        assert isinstance(sql, str)
        assert len(sql) > 0
        mock_llm_client.generate.assert_awaited_once()

    async def test_generate_cleans_sql_code_fence(self, mock_llm_client):
        mock_llm_client.generate.return_value = "```sql\nSELECT 1;\n```"
        generator = SQLGenerator(mock_llm_client)
        sql = await generator.generate("test", {}, "test_table")
        assert not sql.startswith("```")
        assert not sql.endswith("```")
        assert "SELECT 1;" in sql

    async def test_generate_incremental_merge(self, mock_llm_client):
        generator = SQLGenerator(mock_llm_client)
        sql = await generator.generate_incremental_merge(
            table_name="orders",
            primary_key="order_id",
            watermark_column="updated_at",
            columns=["order_id", "customer_id", "total", "updated_at"],
        )
        assert "INSERT INTO orders" in sql
        assert "ON CONFLICT" in sql
        assert "updated_at" in sql

    async def test_generate_dedup_cte(self, mock_llm_client):
        generator = SQLGenerator(mock_llm_client)
        sql = await generator.generate_dedup_cte(
            source_table="customers_staging",
            partition_by=["email"],
        )
        assert "ROW_NUMBER()" in sql
        assert "PARTITION BY email" in sql
        assert "WHERE rn = 1" in sql

    def test_format_schema_dict(self, mock_llm_client):
        generator = SQLGenerator(mock_llm_client)
        schema = {
            "id": {"type": "bigint", "nullable": False},
            "email": {"type": "text", "nullable": True},
        }
        result = generator._format_schema(schema)
        assert "id" in result
        assert "email" in result
        assert "bigint" in result

    def test_clean_sql_strips_fences(self, mock_llm_client):
        generator = SQLGenerator(mock_llm_client)
        dirty = "```sql\nSELECT * FROM t;\n```"
        cleaned = generator._clean_sql(dirty)
        assert cleaned == "SELECT * FROM t;"
