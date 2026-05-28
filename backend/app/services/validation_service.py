"""Validation service — data quality checks on ETL pipelines."""
from __future__ import annotations

import re
from typing import Any

import structlog

from app.ai.llm_client import LLMClient
from app.ai.prompt_templates import VALIDATION_RULES_SYSTEM, VALIDATION_RULES_HUMAN

log = structlog.get_logger(__name__)

# Common regex patterns
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")
PHONE_E164_REGEX = re.compile(r"^\+[1-9]\d{1,14}$")
US_PHONE_REGEX = re.compile(r"^[\+]?[(]?[0-9]{3}[)]?[-\s\.]?[0-9]{3}[-\s\.]?[0-9]{4,6}$")


class ValidationService:
    """Generates and evaluates data quality validation rules."""

    def __init__(self, llm_client: LLMClient) -> None:
        self._llm = llm_client

    async def generate_rules(
        self,
        schema: dict,
        pipeline_type: str = "full_load",
        instructions: str = "",
    ) -> list[dict]:
        """Use LLM to generate data quality rules for a schema."""
        import json
        human_prompt = VALIDATION_RULES_HUMAN.format(
            schema=json.dumps(schema, indent=2),
            pipeline_type=pipeline_type,
            instructions=instructions or "Generate comprehensive data quality rules.",
        )
        rules = await self._llm.generate_structured(
            system_prompt=VALIDATION_RULES_SYSTEM,
            human_prompt=human_prompt,
        )
        return rules if isinstance(rules, list) else rules.get("rules", [])

    def validate_record(self, record: dict[str, Any], rules: list[dict]) -> dict:
        """
        Evaluate a single record against validation rules.
        Returns {'valid': bool, 'errors': [...], 'warnings': [...]}.
        """
        errors = []
        warnings = []

        for rule in rules:
            field = rule.get("field")
            rule_type = rule.get("rule_type", "")
            severity = rule.get("severity", "error")
            value = record.get(field) if field else None
            msg = rule.get("error_message", f"Validation failed: {rule.get('rule_name')}")

            failed = False
            if rule_type == "not_null":
                failed = value is None or (isinstance(value, str) and value.strip() == "")
            elif rule_type == "regex" and value is not None:
                pattern = rule.get("value", "")
                failed = not re.match(pattern, str(value))
            elif rule_type == "range" and value is not None:
                bounds = rule.get("value", {})
                if isinstance(bounds, dict):
                    if "min" in bounds and float(value) < float(bounds["min"]):
                        failed = True
                    if "max" in bounds and float(value) > float(bounds["max"]):
                        failed = True
            elif rule_type == "unique":
                # Unique checks require batch-level validation (skip per-record)
                continue

            if failed:
                issue = {"field": field, "rule": rule.get("rule_name"), "message": msg}
                if severity == "error":
                    errors.append(issue)
                else:
                    warnings.append(issue)

        return {"valid": len(errors) == 0, "errors": errors, "warnings": warnings}

    def validate_email(self, email: str | None) -> bool:
        if not email:
            return False
        return bool(EMAIL_REGEX.match(email.strip()))

    def validate_phone(self, phone: str | None) -> bool:
        if not phone:
            return False
        return bool(US_PHONE_REGEX.match(phone.strip()))

    def standardize_phone_to_e164(self, phone: str | None, country_code: str = "1") -> str | None:
        """Attempt to normalize a phone number to E.164 format."""
        if not phone:
            return None
        digits = re.sub(r"\D", "", phone)
        if len(digits) == 10:
            return f"+{country_code}{digits}"
        if len(digits) == 11 and digits.startswith(country_code):
            return f"+{digits}"
        return None

    def generate_sql_validation_query(self, table: str, rules: list[dict]) -> str:
        """Generate a SQL query that reports validation failures."""
        conditions = []
        for rule in rules:
            field = rule.get("field")
            rule_type = rule.get("rule_type", "")
            if rule_type == "not_null" and field:
                conditions.append(f"SUM(CASE WHEN {field} IS NULL THEN 1 ELSE 0 END) AS {field}_nulls")
            elif rule_type == "regex" and field:
                pattern = rule.get("value", "")
                conditions.append(
                    f"SUM(CASE WHEN {field} !~ '{pattern}' THEN 1 ELSE 0 END) AS {field}_invalid_format"
                )

        if not conditions:
            return f"SELECT COUNT(*) AS total_records FROM {table};"

        return f"SELECT COUNT(*) AS total_records, {', '.join(conditions)} FROM {table};"
