# API Specification — AI-Powered ETL Copilot

Base URL: `http://localhost:8000/api/v1`

All authenticated endpoints require:
```
Authorization: Bearer <access_token>
```

---

## Authentication

### POST /auth/register
Register a new user.

**Request:**
```json
{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "SecurePass123!",
  "role": "engineer"
}
```
Password must be ≥ 8 chars with uppercase, lowercase, and a digit.

**Response 201:**
```json
{
  "id": "uuid",
  "username": "john_doe",
  "email": "john@example.com",
  "role": "engineer",
  "is_active": true,
  "created_at": "2024-01-01T00:00:00Z"
}
```

---

### POST /auth/login
**Request:**
```json
{ "username": "john_doe", "password": "SecurePass123!" }
```
**Response 200:**
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer"
}
```

---

### POST /auth/refresh
**Request:**
```json
{ "refresh_token": "eyJ..." }
```
**Response 200:** Same as `/auth/login`

---

### GET /auth/me
Returns the current authenticated user. Requires auth.

---

## Prompts (AI Generation)

### POST /prompts/generate
Generate a complete pipeline (SQL + DAG) from natural language.

**Request:**
```json
{
  "prompt": "Load customer CSV, deduplicate by email, schedule daily",
  "source_schema": {
    "id": "integer",
    "email": "string",
    "phone": "string",
    "created_at": "timestamp"
  },
  "target_schema": null,
  "options": {
    "max_tokens": 2000,
    "include_validation_rules": true,
    "include_dag": true
  }
}
```

**Response 200:**
```json
{
  "pipeline_id": "uuid",
  "name": "customer_etl_pipeline",
  "generated_sql": "WITH deduped AS (...) INSERT INTO ...",
  "generated_dag_code": "from airflow import DAG ...",
  "pipeline_spec": {
    "pipeline_type": "full_load",
    "source": { "type": "csv", "table": "customers.csv" },
    "target": { "type": "postgresql", "table": "public.customers" },
    "transformations": [...],
    "schedule": "@daily"
  },
  "validation_rules": [...],
  "tokens_used": 850,
  "generation_time_ms": 2340,
  "cached": false
}
```

---

### POST /prompts/sql
Generate only SQL transformation.

**Request:**
```json
{
  "prompt": "Deduplicate customers by email, keeping the most recent record",
  "source_schema": { "id": "integer", "email": "string", "created_at": "timestamp" },
  "target_table": "customers_clean",
  "dialect": "postgresql"
}
```

**Response 200:**
```json
{
  "sql": "WITH ranked AS (\n  SELECT *, ROW_NUMBER() OVER...\n) INSERT INTO customers_clean ...",
  "explanation": "Uses a CTE with ROW_NUMBER() to rank duplicates...",
  "cached": false
}
```

---

### POST /prompts/schema-map
Generate schema mapping between source and target.

**Request:**
```json
{
  "source_schema": { "cust_no": "string", "f_name": "string", "email_addr": "string" },
  "target_schema": { "customer_id": "string", "first_name": "string", "email": "string" },
  "use_llm": true
}
```

**Response 200:**
```json
{
  "mappings": [
    { "source_field": "cust_no", "target_field": "customer_id", "transformation": null, "confidence": 0.95 },
    { "source_field": "f_name", "target_field": "first_name", "transformation": "TRIM(f_name)", "confidence": 0.88 },
    { "source_field": "email_addr", "target_field": "email", "transformation": null, "confidence": 0.98 }
  ],
  "unmapped_source": [],
  "unmapped_target": []
}
```

---

### POST /prompts/analyze
Analyze a prompt without generating artifacts.

**Request:**
```json
{ "prompt": "Load daily orders from S3 Parquet to Redshift using watermark" }
```

**Response 200:**
```json
{
  "pipeline_type": "incremental",
  "source_type": "s3_parquet",
  "target_type": "redshift",
  "estimated_complexity": "medium",
  "detected_transformations": ["incremental_load", "watermark"],
  "suggested_schedule": "@daily",
  "warnings": ["S3 source requires AWS credentials configuration"],
  "questions": ["What column should be used as the watermark?"]
}
```

---

## Pipelines

### GET /pipelines
List pipelines for the current user.

**Query Params:** `skip=0`, `limit=20`, `status=active`

**Response 200:**
```json
{
  "items": [{ "id": "uuid", "name": "...", "status": "active", ... }],
  "total": 42,
  "skip": 0,
  "limit": 20
}
```

---

### POST /pipelines
Create pipeline from spec (non-AI path).

---

### GET /pipelines/{id}
Get pipeline details including generated SQL and DAG.

---

### PATCH /pipelines/{id}
Update pipeline metadata (name, description, schedule, config).

---

### DELETE /pipelines/{id}
Soft-delete (archives) pipeline.

---

### POST /pipelines/{id}/activate
Deploy DAG to Airflow and set status to `active`.

**Response 200:**
```json
{ "dag_id": "etl_copilot_customer_pipeline_abc123", "status": "active" }
```

---

### POST /pipelines/{id}/execute
Trigger an immediate DAG run.

**Response 202:**
```json
{
  "execution_id": "uuid",
  "airflow_run_id": "manual__2024-01-01T00:00:00+00:00",
  "status": "pending"
}
```

---

### GET /pipelines/{id}/lineage
Get data lineage graph for a pipeline.

**Response 200:**
```json
{
  "nodes": [
    { "id": "uuid", "name": "customers.csv", "node_type": "source" },
    { "id": "uuid", "name": "dedup_transform", "node_type": "transform" },
    { "id": "uuid", "name": "public.customers", "node_type": "target" }
  ],
  "edges": [
    { "from_node_id": "uuid", "to_node_id": "uuid", "column_mappings": {...} }
  ]
}
```

---

## Executions

### GET /executions
List executions. Query params: `pipeline_id`, `status`, `skip`, `limit`.

### GET /executions/{id}
Get execution details with metrics.

### GET /executions/{id}/logs
Get execution log entries.

---

## Datasets

### POST /datasets/upload
Upload a file for ingestion.

**Request:** `multipart/form-data` with `file` field.

**Response 201:**
```json
{
  "id": "uuid",
  "name": "customers.csv",
  "format": "csv",
  "row_count": 10000,
  "column_count": 12,
  "file_size_bytes": 524288,
  "inferred_schema": { "id": "integer", "email": "string", ... }
}
```

**Constraints:** Max 100MB. Allowed formats: CSV, JSON, Parquet, XLSX.

### GET /datasets
List datasets owned by the current user.

### GET /datasets/{id}
Get dataset details including full inferred schema.

### DELETE /datasets/{id}
Delete dataset and underlying file.

---

## Schema Operations

### POST /schemas/drift-check
Detect schema drift between stored and new schema.

**Request:**
```json
{
  "dataset_id": "uuid",
  "new_schema": { "id": "integer", "email": "string", "new_field": "string" }
}
```

**Response 200:**
```json
{
  "has_drift": true,
  "added_columns": ["new_field"],
  "removed_columns": [],
  "type_changes": []
}
```

---

## Health

### GET /health
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "database": "connected",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

---

## Error Responses

All errors follow the same structure:
```json
{
  "error": "PipelineNotFoundError",
  "message": "Pipeline with ID abc123 not found",
  "status_code": 404,
  "correlation_id": "req-uuid"
}
```

| Status | Meaning |
|--------|---------|
| 400 | Bad request / validation error |
| 401 | Unauthenticated |
| 403 | Insufficient permissions |
| 404 | Resource not found |
| 422 | Pydantic validation error |
| 429 | Rate limit exceeded |
| 500 | Internal server error |
| 503 | LLM generation failed |
