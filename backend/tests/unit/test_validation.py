"""Unit tests for validation service."""
from __future__ import annotations

import pytest

from app.services.validation_service import ValidationService


class TestValidationService:
    def setup_method(self):
        self.svc = ValidationService(llm_client=None)  # type: ignore[arg-type]

    # ── Email validation ──────────────────────────────────────
    def test_valid_email(self):
        assert self.svc.validate_email("user@example.com") is True

    def test_valid_email_subdomain(self):
        assert self.svc.validate_email("user@mail.example.co.uk") is True

    def test_invalid_email_no_at(self):
        assert self.svc.validate_email("userexample.com") is False

    def test_invalid_email_empty(self):
        assert self.svc.validate_email("") is False

    def test_invalid_email_none(self):
        assert self.svc.validate_email(None) is False

    # ── Phone validation ──────────────────────────────────────
    def test_valid_phone_10_digits(self):
        assert self.svc.validate_phone("5551234567") is True

    def test_valid_phone_formatted(self):
        assert self.svc.validate_phone("(555) 123-4567") is True

    def test_invalid_phone_too_short(self):
        assert self.svc.validate_phone("555") is False

    # ── Phone standardization ─────────────────────────────────
    def test_standardize_phone_10_digits(self):
        result = self.svc.standardize_phone_to_e164("5551234567")
        assert result == "+15551234567"

    def test_standardize_phone_with_formatting(self):
        result = self.svc.standardize_phone_to_e164("(555) 123-4567")
        assert result == "+15551234567"

    def test_standardize_phone_none(self):
        assert self.svc.standardize_phone_to_e164(None) is None

    # ── Record validation ─────────────────────────────────────
    def test_validate_record_passes(self):
        record = {"email": "test@example.com", "name": "Alice"}
        rules = [{"field": "email", "rule_type": "not_null", "severity": "error", "rule_name": "email_not_null", "error_message": "Email required"}]
        result = self.svc.validate_record(record, rules)
        assert result["valid"] is True
        assert len(result["errors"]) == 0

    def test_validate_record_null_fail(self):
        record = {"email": None, "name": "Alice"}
        rules = [{"field": "email", "rule_type": "not_null", "severity": "error", "rule_name": "email_not_null", "error_message": "Email required"}]
        result = self.svc.validate_record(record, rules)
        assert result["valid"] is False
        assert len(result["errors"]) == 1

    def test_validate_record_warning_severity(self):
        record = {"phone": None}
        rules = [{"field": "phone", "rule_type": "not_null", "severity": "warning", "rule_name": "phone_not_null", "error_message": "Phone missing"}]
        result = self.svc.validate_record(record, rules)
        assert result["valid"] is True  # warnings don't fail
        assert len(result["warnings"]) == 1

    def test_validate_record_regex_pass(self):
        record = {"email": "test@example.com"}
        rules = [{
            "field": "email",
            "rule_type": "regex",
            "value": r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$",
            "severity": "error",
            "rule_name": "email_format",
            "error_message": "Invalid email format",
        }]
        result = self.svc.validate_record(record, rules)
        assert result["valid"] is True

    # ── SQL validation query ───────────────────────────────────
    def test_generate_sql_validation_query(self):
        rules = [
            {"field": "email", "rule_type": "not_null", "rule_name": "email_null_check"},
        ]
        sql = self.svc.generate_sql_validation_query("customers", rules)
        assert "SELECT" in sql
        assert "email_nulls" in sql
        assert "customers" in sql
