# Architecture — AI-Powered ETL Copilot

## System Overview

The platform follows a **microservices-based clean architecture** with clear separation of concerns across distinct layers.

## Architectural Principles

1. **Clean Architecture** — Dependencies point inward. Domain logic is independent of infrastructure.
2. **Async First** — All I/O operations use `async/await` for maximum throughput.
3. **Event-Driven** — Pipeline lifecycle events flow through Kafka, enabling loose coupling and auditability.
4. **Immutable Infrastructure** — All services run as Docker containers with externalized configuration.
5. **Observability by Design** — Metrics, structured logs, and correlation IDs from day one.

---

## Component Architecture

```
                          ┌──────────────────────────────────┐
                          │       Streamlit Frontend          │
                          │  (Pipeline Builder, Monitor,      │
                          │   Lineage Graph, Dataset Manager) │
                          └───────────────┬──────────────────┘
                                          │ HTTPS / REST
                          ┌───────────────▼──────────────────┐
                          │          FastAPI Backend          │
                          │                                   │
                          │  ┌──────────┐  ┌──────────────┐  │
                          │  │   Auth   │  │ Rate Limiter │  │
                          │  │  (JWT)   │  │   (Redis)    │  │
                          │  └────┬─────┘  └──────┬───────┘  │
                          │       │                │          │
                          │  ┌────▼────────────────▼──────┐  │
                          │  │         API Router          │  │
                          │  │  /prompts /pipelines        │  │
                          │  │  /executions /datasets      │  │
                          │  └────────────┬───────────────┘  │
                          │               │                   │
                          │  ┌────────────▼───────────────┐  │
                          │  │       Service Layer         │  │
                          │  │  PipelineService            │  │
                          │  │  AuthService                │  │
                          │  │  IngestionService           │  │
                          │  │  ValidationService          │  │
                          │  └──┬─────────────┬──────┬────┘  │
                          │     │             │      │        │
                     ┌────▼──┐  │     ┌───────▼─┐   │        │
                     │  LLM  │  │     │ Airflow │   │        │
                     │ Layer │  │     │ Client  │   │        │
                     │       │  │     └───────┬─┘   │        │
                     │OpenAI │  │             │     │        │
                     │ Lang  │  │     ┌───────▼─┐   │        │
                     │ Chain │  │     │  Kafka  │   │        │
                     └───────┘  │     │Producer │   │        │
                                │     └─────────┘   │        │
                          │  ┌──▼──────────────────▼──┐     │
                          │  │     Repository Layer     │     │
                          │  │  (SQLAlchemy async)      │     │
                          │  └──────────┬──────────────┘     │
                          │             │                     │
                          └─────────────┼─────────────────────┘
                                        │
              ┌─────────────────────────┼──────────────────────────┐
              │                         │                          │
    ┌─────────▼──────┐     ┌────────────▼───────┐    ┌────────────▼───────┐
    │   PostgreSQL    │     │      Redis          │    │    Apache Kafka     │
    │  Metadata Store │     │  Cache + Rate Limit │    │    Event Bus        │
    │  (Users,        │     │  (LLM responses,    │    │  (Pipeline events,  │
    │   Pipelines,    │     │   Session data)     │    │   Schema changes,   │
    │   Executions,   │     └────────────────────┘    │   DLQ)             │
    │   Lineage)      │                                └────────────────────┘
    └────────────────┘

    ┌──────────────────────────────────────────────────────┐
    │                Apache Airflow                         │
    │  Webserver │ Scheduler │ Worker │ DAG file watcher   │
    │  Auto-imported generated DAGs from /dags/generated/  │
    └──────────────────────────────────────────────────────┘

    ┌──────────────────────────────────────────────────────┐
    │           Observability Stack                         │
    │  Prometheus (metrics scraping)                       │
    │  Grafana (dashboards + alerting)                     │
    │  Structlog (JSON structured logs)                    │
    └──────────────────────────────────────────────────────┘
```

---

## Data Flow: Prompt → Executing Pipeline

```
User Input (natural language)
        │
        ▼
POST /api/v1/prompts/generate
        │
        ▼
Rate Limit Check (Redis)
        │
        ▼
Prompt Analysis (LangChain → GPT-4)
        │  Extracts: pipeline_type, source, target,
        │  transformations, schedule, validation_rules
        ▼
SQL Generation (LLM + SQL templates)
        │  Generates: CTEs, dedup, cleaning, upsert logic
        ▼
DAG Generation (Template + optional LLM)
        │  Creates: Airflow 2.7 TaskFlow DAG Python file
        ▼
Metadata Storage (PostgreSQL)
        │  Persists: Pipeline record + all artifacts
        ▼
Kafka Event: pipeline.created
        │
        ▼
Response to Client
        │  Returns: Pipeline ID + SQL + DAG code

User triggers execution:
        │
        ▼
POST /api/v1/pipelines/{id}/execute
        │
        ▼
DAG deployed to Airflow /dags/generated/
        │
        ▼
Airflow Scheduler picks up DAG
        │
        ▼
DAG Run: extract → validate → transform → load → notify
        │
        ▼
Kafka Events: execution.started, execution.completed
        │
        ▼
Execution record updated in PostgreSQL
```

---

## Database Schema

```
users
├── id (UUID PK)
├── username (unique)
├── email (unique)
├── hashed_password
├── role (admin|engineer|analyst|viewer)
└── is_active

pipelines
├── id (UUID PK)
├── name
├── original_prompt
├── status (draft|active|paused|archived|error)
├── pipeline_type (full_load|incremental|streaming|snapshot)
├── generated_sql
├── generated_dag_code
├── dag_id (unique)
├── schedule_interval
├── source_config (JSONB)
├── target_config (JSONB)
├── transformation_config (JSONB)
├── validation_rules (JSONB)
└── owner_id (FK → users)

executions
├── id (UUID PK)
├── pipeline_id (FK → pipelines)
├── status (pending|running|success|failed|cancelled)
├── airflow_run_id
├── records_read / records_written / records_failed
├── duration_seconds
├── error_message
└── attempt_number

execution_logs
├── id (UUID PK)
├── execution_id (FK → executions)
├── level (INFO|WARNING|ERROR)
├── message
└── task_id

datasets
├── id (UUID PK)
├── name, format (csv|json|parquet|xlsx)
├── file_path, file_size_bytes
├── row_count, column_count
├── inferred_schema (JSONB)
└── owner_id (FK → users)

lineage_nodes + lineage_edges
├── Pipeline lineage graph stored as directed graph
└── Nodes: source, transform, target
    Edges: directed with column_mappings (JSONB)
```

---

## LLM Integration Architecture

```
User Prompt
    │
    ▼
LLMClient.generate_structured()
    │
    ├── Check Redis cache (sha256 of prompt)
    │       └── Cache HIT → return cached response
    │
    ├── Cache MISS → LangChain ChatOpenAI.apredict_messages()
    │       ├── System Prompt (from prompt_templates.py)
    │       └── Human Prompt (formatted with schema/spec)
    │
    ├── Retry logic (tenacity: 3 attempts, exponential backoff)
    │       └── Handles: RateLimitError, APIError
    │
    ├── JSON extraction from markdown code fences
    │
    └── Store in Redis cache (TTL: 1 hour)
```

---

## Security Architecture

- **Authentication**: JWT (HS256) with access + refresh tokens
- **Authorization**: Role-based (admin > engineer > analyst > viewer)
- **Rate Limiting**: Sliding window via Redis — 60 req/min (API), 10 req/min (LLM)
- **Password Security**: bcrypt hashing (cost factor 12)
- **CORS**: Allowlist-based origin validation
- **Input Validation**: Pydantic v2 models with strict constraints
- **SQL Injection**: Parameterized queries only (SQLAlchemy ORM)
- **File Upload Security**: Extension allowlist + size limits + content-type validation

---

## Scalability Considerations

| Dimension | Current Approach | Scale-up Path |
|-----------|-----------------|---------------|
| **API** | Single FastAPI instance | Horizontal scaling (multiple Uvicorn workers, load balancer) |
| **Database** | Single PostgreSQL | Read replicas + connection pooling (PgBouncer) |
| **LLM** | Single OpenAI API | Request queue + token bucket + multi-model fallback |
| **Airflow** | LocalExecutor | CeleryExecutor or KubernetesExecutor |
| **Kafka** | Single broker | Multi-broker cluster with replication |
| **Storage** | Local filesystem | Object store (S3, GCS) for pipeline artifacts |

---

## Design Tradeoffs

| Decision | Chosen | Alternative | Reason |
|----------|--------|-------------|--------|
| **SQL Generation** | LLM (GPT-4) + templates | Pure template engine | LLM handles arbitrary complexity; templates provide reliable baseline |
| **Metadata Store** | PostgreSQL | MongoDB | Strong consistency + ACID needed for pipeline metadata |
| **Cache** | Redis | Memcached | Redis supports sorted sets (needed for rate limiting) |
| **ORM** | SQLAlchemy async | Tortoise ORM | Mature ecosystem + Alembic migrations |
| **DAG Deployment** | File-based (NFS mount) | Airflow REST API sync | Simpler; Airflow natively watches DAGs directory |
| **Auth** | JWT | OAuth2/OIDC | Simpler to self-host; OAuth can be added as SSO layer |
