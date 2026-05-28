"""AI-powered schema mapper for source-to-target field mapping."""
from __future__ import annotations

import structlog

from app.ai.llm_client import LLMClient
from app.ai.prompt_templates import SCHEMA_MAPPING_SYSTEM, SCHEMA_MAPPING_HUMAN

log = structlog.get_logger(__name__)


class SchemaMapper:
    """Generates intelligent schema mappings using LLM and heuristics."""

    def __init__(self, llm_client: LLMClient) -> None:
        self._llm = llm_client

    async def generate_mapping(
        self,
        source_schema: dict,
        target_schema: dict,
        instructions: str = "",
        use_cache: bool = True,
    ) -> dict:
        """Generate field mappings between source and target schemas."""
        import json
        log.info("schema_mapping_started")

        human_prompt = SCHEMA_MAPPING_HUMAN.format(
            source_schema=json.dumps(source_schema, indent=2),
            target_schema=json.dumps(target_schema, indent=2),
            instructions=instructions or "Map semantically equivalent fields automatically.",
        )

        result = await self._llm.generate_structured(
            system_prompt=SCHEMA_MAPPING_SYSTEM,
            human_prompt=human_prompt,
            use_cache=use_cache,
        )

        log.info(
            "schema_mapping_completed",
            mapped_count=len(result.get("mappings", [])),
            unmapped_source=len(result.get("unmapped_source_fields", [])),
        )
        return result

    def infer_simple_mapping(
        self, source_columns: list[str], target_columns: list[str]
    ) -> list[dict]:
        """
        Fast heuristic mapping without LLM — normalizes names and fuzzy-matches.
        Used as fallback or for simple cases.
        """
        def normalize(name: str) -> str:
            return name.lower().replace("-", "_").replace(" ", "_").strip()

        target_normalized = {normalize(c): c for c in target_columns}
        mappings = []

        for src_col in source_columns:
            norm = normalize(src_col)
            if norm in target_normalized:
                mappings.append({
                    "source_field": src_col,
                    "target_field": target_normalized[norm],
                    "transformation": "direct",
                    "transformation_logic": None,
                    "confidence": 1.0,
                    "notes": "Exact name match after normalization",
                })
            else:
                # Try common alias patterns
                aliases = self._get_aliases(norm)
                matched = False
                for alias in aliases:
                    if alias in target_normalized:
                        mappings.append({
                            "source_field": src_col,
                            "target_field": target_normalized[alias],
                            "transformation": "direct",
                            "transformation_logic": None,
                            "confidence": 0.85,
                            "notes": f"Alias match: {norm} → {alias}",
                        })
                        matched = True
                        break
                if not matched:
                    mappings.append({
                        "source_field": src_col,
                        "target_field": None,
                        "transformation": "unmapped",
                        "transformation_logic": None,
                        "confidence": 0.0,
                        "notes": "No matching target field found",
                    })
        return mappings

    def detect_schema_drift(
        self, old_schema: dict, new_schema: dict
    ) -> dict:
        """Detect schema changes between two versions."""
        old_cols = set(old_schema.keys())
        new_cols = set(new_schema.keys())

        added = new_cols - old_cols
        removed = old_cols - new_cols
        changed = {}

        for col in old_cols & new_cols:
            old_type = old_schema[col].get("type") if isinstance(old_schema[col], dict) else old_schema[col]
            new_type = new_schema[col].get("type") if isinstance(new_schema[col], dict) else new_schema[col]
            if old_type != new_type:
                changed[col] = {"old_type": old_type, "new_type": new_type}

        has_breaking = bool(removed or changed)
        return {
            "has_drift": bool(added or removed or changed),
            "has_breaking_changes": has_breaking,
            "added_columns": list(added),
            "removed_columns": list(removed),
            "type_changes": changed,
        }

    def _get_aliases(self, name: str) -> list[str]:
        """Common field name aliases in data engineering."""
        alias_map: dict[str, list[str]] = {
            "cust_id": ["customer_id", "id"],
            "customer_id": ["cust_id", "id"],
            "fname": ["first_name", "given_name"],
            "lname": ["last_name", "surname", "family_name"],
            "ph_no": ["phone", "phone_number", "telephone"],
            "phone": ["ph_no", "phone_number", "telephone", "tel"],
            "dob": ["date_of_birth", "birth_date", "birthdate"],
            "addr": ["address", "street_address"],
            "zip": ["postal_code", "zipcode", "postcode"],
            "qty": ["quantity", "amount"],
            "amt": ["amount", "total", "value"],
            "ts": ["timestamp", "created_at", "event_time"],
        }
        return alias_map.get(name, [])
