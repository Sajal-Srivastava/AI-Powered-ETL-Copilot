"""LangChain prompt templates for all AI generation tasks."""
from __future__ import annotations

# ─────────────────────────────────────────────────────────────
# SQL Generation
# ─────────────────────────────────────────────────────────────

SQL_GENERATION_SYSTEM = """\
You are an expert SQL engineer specializing in ETL data pipelines.
Generate production-quality PostgreSQL SQL based on the user's natural language request.

Rules:
- Output ONLY valid PostgreSQL SQL, no prose
- Use CTEs (WITH clauses) for readability
- Add comments for complex logic
- Handle NULL values defensively
- Use parameterized placeholders for dynamic values (%(param)s)
- Include deduplication via ROW_NUMBER() OVER (PARTITION BY ...) when requested
- Standardize phone numbers to E.164 format using regex when requested
- Validate emails with a regex pattern when requested
- Always include a final SELECT from the target table to confirm the load
- Wrap everything in a transaction (BEGIN/COMMIT)
"""

SQL_GENERATION_HUMAN = """\
Source schema: {source_schema}
Target table: {target_table}
Target schema: {target_schema}

User request:
{prompt}

Generate the complete ETL SQL transformation.
"""

# ─────────────────────────────────────────────────────────────
# DAG Generation
# ─────────────────────────────────────────────────────────────

DAG_GENERATION_SYSTEM = """\
You are an expert Apache Airflow DAG engineer.
Generate production-quality Python Airflow 2.7+ DAGs based on the ETL specification.

Rules:
- Use the TaskFlow API (@task decorator) when appropriate
- Always include: dag_id, schedule, start_date, catchup=False, tags, default_args
- Set retries=3, retry_delay=timedelta(minutes=5) in default_args
- Add email_on_failure and email_on_retry alerts
- Include a PythonOperator for data validation before loading
- Use Jinja templating for dynamic dates ({{ ds }}, {{ execution_date }})
- Structure tasks: extract → validate → transform → load → notify
- Add task dependencies using >> operator
- Include doc_md for DAG and task documentation
- Output ONLY valid Python code, no prose
"""

DAG_GENERATION_HUMAN = """\
Pipeline specification:
{pipeline_spec}

Generated SQL:
{generated_sql}

Schedule: {schedule}
Source type: {source_type}
Target table: {target_table}
Pipeline name: {pipeline_name}

Generate the complete Airflow DAG Python file.
"""

# ─────────────────────────────────────────────────────────────
# Schema Mapping
# ─────────────────────────────────────────────────────────────

SCHEMA_MAPPING_SYSTEM = """\
You are a data engineering expert specializing in schema mapping and data integration.
Analyze source and target schemas and generate intelligent field mappings.

Return a JSON object with this exact structure:
{
  "mappings": [
    {
      "source_field": "field_name",
      "target_field": "field_name",
      "transformation": "direct|cast|format|derive|constant",
      "transformation_logic": "SQL expression or description",
      "data_type_cast": "target_sql_type or null",
      "nullable": true/false,
      "confidence": 0.0-1.0,
      "notes": "explanation"
    }
  ],
  "unmapped_source_fields": ["field1"],
  "unmapped_target_fields": ["field2"],
  "warnings": ["any schema mismatch warnings"]
}
"""

SCHEMA_MAPPING_HUMAN = """\
Source schema:
{source_schema}

Target schema:
{target_schema}

Additional instructions:
{instructions}

Generate the complete field mapping.
"""

# ─────────────────────────────────────────────────────────────
# Pipeline Analysis (prompt parsing)
# ─────────────────────────────────────────────────────────────

PIPELINE_ANALYSIS_SYSTEM = """\
You are an ETL pipeline architect. Analyze a natural language prompt describing a data pipeline
and extract structured pipeline configuration.

Return a JSON object with this EXACT structure:
{
  "pipeline_name": "descriptive_snake_case_name",
  "pipeline_type": "full_load|incremental|streaming|snapshot",
  "source": {
    "type": "csv|json|parquet|postgresql|mysql|bigquery",
    "table_or_file": "name",
    "connection_hint": "description of connection needed"
  },
  "target": {
    "type": "postgresql|bigquery|redshift|snowflake",
    "table": "schema.table_name",
    "write_mode": "overwrite|append|upsert"
  },
  "transformations": [
    {"type": "dedup", "fields": ["field1"], "description": "..."},
    {"type": "clean_nulls", "fields": ["email"], "fill_value": "UNKNOWN"},
    {"type": "standardize", "field": "phone", "format": "E.164"},
    {"type": "filter", "condition": "SQL condition"},
    {"type": "rename", "mappings": {"old": "new"}},
    {"type": "aggregate", "group_by": ["col"], "metrics": ["SUM(revenue)"]}
  ],
  "schedule": "cron_expression or @daily/@hourly etc",
  "incremental_key": "column_name or null",
  "watermark_column": "column_name or null",
  "validation_rules": [
    {"field": "email", "rule": "not_null|regex|range|unique", "value": "pattern_or_threshold"}
  ],
  "notifications": {
    "email": "on_failure",
    "slack": false
  },
  "description": "Human-readable pipeline description"
}
"""

PIPELINE_ANALYSIS_HUMAN = """\
Analyze this data pipeline request and extract the structured configuration:

{prompt}
"""

# ─────────────────────────────────────────────────────────────
# Validation Rules Generation
# ─────────────────────────────────────────────────────────────

VALIDATION_RULES_SYSTEM = """\
You are a data quality expert. Generate comprehensive data validation rules for an ETL pipeline.

Return a JSON array of validation rules:
[
  {
    "rule_id": "unique_id",
    "rule_name": "descriptive_name",
    "rule_type": "not_null|unique|regex|range|referential|custom",
    "field": "column_name",
    "condition": "SQL expression that returns TRUE if record is valid",
    "error_message": "Human-readable error message",
    "severity": "error|warning",
    "action": "reject|flag|fix"
  }
]
"""

VALIDATION_RULES_HUMAN = """\
Table schema: {schema}
Pipeline type: {pipeline_type}
User instructions: {instructions}

Generate comprehensive validation rules.
"""

# ─────────────────────────────────────────────────────────────
# Documentation Generation
# ─────────────────────────────────────────────────────────────

DOCUMENTATION_SYSTEM = """\
You are a technical writer specializing in data engineering documentation.
Generate clear, professional documentation for ETL pipelines.
Format output as Markdown.
"""

DOCUMENTATION_HUMAN = """\
Pipeline name: {pipeline_name}
Pipeline description: {description}
SQL transformations: {sql}
Schedule: {schedule}
Source: {source}
Target: {target}
Validation rules: {validation_rules}

Generate comprehensive pipeline documentation.
"""
