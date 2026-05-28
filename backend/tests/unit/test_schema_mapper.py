"""Unit tests for schema mapper."""
from __future__ import annotations

import pytest

from app.ai.schema_mapper import SchemaMapper


class TestSchemaMapper:
    def test_infer_simple_mapping_exact_match(self):
        mapper = SchemaMapper(llm_client=None)  # type: ignore[arg-type]
        result = mapper.infer_simple_mapping(
            source_columns=["customer_id", "email", "phone"],
            target_columns=["customer_id", "email", "phone_number"],
        )
        direct_maps = [r for r in result if r["transformation"] == "direct"]
        assert any(r["source_field"] == "customer_id" and r["target_field"] == "customer_id" for r in direct_maps)
        assert any(r["source_field"] == "email" and r["target_field"] == "email" for r in direct_maps)

    def test_infer_simple_mapping_alias_match(self):
        mapper = SchemaMapper(llm_client=None)  # type: ignore[arg-type]
        result = mapper.infer_simple_mapping(
            source_columns=["fname", "lname"],
            target_columns=["first_name", "last_name"],
        )
        alias_maps = [r for r in result if r["confidence"] >= 0.8]
        assert len(alias_maps) == 2

    def test_infer_simple_mapping_unmapped(self):
        mapper = SchemaMapper(llm_client=None)  # type: ignore[arg-type]
        result = mapper.infer_simple_mapping(
            source_columns=["xyz_field"],
            target_columns=["target_column"],
        )
        unmapped = [r for r in result if r["transformation"] == "unmapped"]
        assert len(unmapped) == 1

    def test_detect_schema_drift_no_changes(self):
        mapper = SchemaMapper(llm_client=None)  # type: ignore[arg-type]
        schema = {"id": {"type": "bigint"}, "email": {"type": "text"}}
        result = mapper.detect_schema_drift(schema, schema)
        assert result["has_drift"] is False
        assert result["has_breaking_changes"] is False

    def test_detect_schema_drift_added_column(self):
        mapper = SchemaMapper(llm_client=None)  # type: ignore[arg-type]
        old = {"id": {"type": "bigint"}}
        new = {"id": {"type": "bigint"}, "email": {"type": "text"}}
        result = mapper.detect_schema_drift(old, new)
        assert result["has_drift"] is True
        assert "email" in result["added_columns"]
        assert result["has_breaking_changes"] is False

    def test_detect_schema_drift_removed_column(self):
        mapper = SchemaMapper(llm_client=None)  # type: ignore[arg-type]
        old = {"id": {"type": "bigint"}, "email": {"type": "text"}}
        new = {"id": {"type": "bigint"}}
        result = mapper.detect_schema_drift(old, new)
        assert result["has_breaking_changes"] is True
        assert "email" in result["removed_columns"]

    def test_detect_schema_drift_type_change(self):
        mapper = SchemaMapper(llm_client=None)  # type: ignore[arg-type]
        old = {"amount": {"type": "integer"}}
        new = {"amount": {"type": "double precision"}}
        result = mapper.detect_schema_drift(old, new)
        assert result["has_breaking_changes"] is True
        assert "amount" in result["type_changes"]
