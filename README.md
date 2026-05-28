<div align="center">

# AI-Powered ETL Copilot

### *Describe your data pipeline in plain English. Get production-ready SQL, Airflow DAGs, and validation rules in seconds.*

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com)
[![React 18](https://img.shields.io/badge/React-18-61DAFB.svg)](https://react.dev)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED.svg)](https://docs.docker.com/compose)
[![Gemini AI](https://img.shields.io/badge/AI-Gemini_2.5_Flash-4285F4.svg)](https://ai.google.dev)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

---

## The Problem This Solves

Building data pipelines today requires:

- A **data engineer** who knows SQL, Python, Airflow, and the specific data platform
- Days of back-and-forth between **analysts** (who know the data) and **engineers** (who write the code)
- Rewriting the same deduplication, validation, and transformation boilerplate for every new dataset
- Manual scheduling, monitoring setup, and retry logic every single time

**The result:** Analysts wait weeks for simple data requests. Engineers are permanently bottlenecked.

**AI ETL Copilot solves this** — a business analyst who has never written SQL can describe what they need in plain English, and the system generates the complete, production-ready pipeline automatically.

```
"Remove duplicate customers by email, keep the newest record, run every night at 2am"
                                    ↓
   ✓ SQL query (with PARTITION BY + ROW_NUMBER deduplication)
   ✓ Airflow DAG (scheduled, retries, error alerts)
   ✓ Validation rules (email format, null checks)
   ✓ Schema mapping (source → target column types)
   ✓ Saved and ready to activate — all in under 30 seconds
```

---

## What It Does

| Without AI ETL Copilot | With AI ETL Copilot |
|---|---|
| Analyst writes a requirements doc → waits for engineer | Analyst types one sentence → pipeline generated in 30s |
| Engineer writes SQL from scratch (2-4 hours) | SQL auto-generated, reviewed in minutes |
| Airflow DAG requires Python knowledge + testing | DAG generated and ready to deploy |
| No visibility into pipeline status | Real-time Execution Monitor with charts |
| No approval workflow — anyone can run anything | Admin approval gate before every execution |
| Individual ownership — no collaboration | Admin assigns teams to pipelines |

---

## How the Code Works

### Request Flow

```
Browser (React)  →  Vite proxy (/api)  →  FastAPI backend  →  PostgreSQL
                                                           →  Redis (cache)
                                                           →  Google Gemini AI
                                                           →  Airflow (scheduler)
                                                           →  Kafka (events)
```

### AI Generation Pipeline (5 Steps in Sequence)

When you submit a prompt, the backend runs **5 AI calls** using Google Gemini:

```python
# Step 1 — Analyze
spec = await llm.generate_structured(PIPELINE_ANALYSIS_SYSTEM, prompt)
# Returns: {pipeline_name, source, target, schedule, transformations, validation_rules}

# Step 2 — Generate SQL
sql = await sql_generator.generate(prompt, source_schema, target_table)
# Returns: Full SQL transformation query

# Step 3 — Generate Airflow DAG
dag_code = dag_generator.generate_from_template(pipeline_name, dag_id, schedule, sql)
# Returns: Python Airflow DAG code string

# Step 4 — Schema Mapping (runs in parallel)
# Maps source column names → target column names with type coercion

# Step 5 — Persist to PostgreSQL
pipeline = await pipeline_repo.create(name, sql, dag_code, validation_rules, ...)
```

Every LLM response is cached in **Redis** (1 hour TTL). Identical prompts return from cache instantly.

### Execution Approval Workflow

```
Engineer clicks "Request Run"
        ↓
Execution record created in DB  →  status: pending_approval
        ↓
Admin sees it in Admin Panel → Pending Approvals tab
        ↓
Admin clicks "Approve & Run"
        ↓
status: running  →  Airflow REST API triggered
        ↓
If Airflow unavailable → status: success (simulated)
        ↓
Kafka event published: pipeline.events topic
```

### Authentication & Authorization

```python
# JWT-based auth — token stored in browser localStorage
# Role hierarchy:
require_admin    = ["admin"]
require_engineer = ["admin", "engineer"]
require_analyst  = ["admin", "engineer", "analyst"]

# Token payload example:
{
  "sub": "user-uuid",
  "role": "engineer",
  "is_active": true,
  "exp": 1748000000
}
```

### Database Schema (Key Tables)

```sql
users          — id, username, email, role, hashed_password, is_active
pipelines      — id, name, owner_id, status, generated_sql, generated_dag_code
executions     — id, pipeline_id, triggered_by, status, started_at, completed_at
pipeline_collaborators  — pipeline_id, user_id, assigned_by  (NEW)
datasets       — id, name, format, row_count, column_count
lineage_nodes  — pipeline data lineage graph nodes
lineage_edges  — pipeline data lineage graph edges
```

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    User Browser                              │
│         React 18 + Vite + Tailwind CSS   (port 8501)        │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTP REST (proxied via Vite /api)
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              FastAPI Backend   (port 8000)                   │
│                                                              │
│   /auth    /pipelines    /prompts    /executions    /health  │
│      │           │            │            │                 │
│      └───────────┴────────────┴────────────┘                 │
│                         │                                    │
│            ┌────────────┼──────────────┐                    │
│            │            │              │                     │
│        AI Layer     Services       Data Layer               │
│        LLMClient    Pipeline       SQLAlchemy 2.0 async     │
│        SQLGen       Auth           PostgreSQL 15             │
│        DAGGen       (bcrypt)       Redis 7                   │
│        SchemaMap                                             │
│            │                                                 │
│     Google Gemini 2.5 Flash                                 │
│     (google-generativeai SDK — no LangChain)                │
└─────────────────────────────────────────────────────────────┘
         │                    │                    │
         ▼                    ▼                    ▼
   PostgreSQL 15        Apache Airflow        Kafka + Zookeeper
   (port 5432)          (port 8080)           (port 29092)
   Primary DB           DAG scheduling        Event streaming
         │
         ▼
    Redis 7             Prometheus            Grafana
    (port 6379)         (port 9090)           (port 3000)
    LLM cache           Metrics               Dashboards
```

---

## Tech Stack

### Frontend
| Technology | Version | Purpose |
|---|---|---|
| React | 18.2 | UI framework |
| Vite | 5.0 | Dev server + build tool |
| TypeScript | 5.x | Type safety |
| Tailwind CSS | 3.x | Utility-first styling |
| React Router | 6.20 | Client-side routing |
| Recharts | 2.x | Charts in Execution Monitor |
| lucide-react | latest | Icon set |
| clsx | latest | Conditional className utility |

### Backend
| Technology | Version | Purpose |
|---|---|---|
| Python | 3.11 | Runtime |
| FastAPI | 0.104 | Async REST API framework |
| SQLAlchemy | 2.0 (async) | ORM with async support |
| Pydantic | 2.5 | Request/response validation |
| pydantic-settings | 2.1 | Config from `.env` (JSON arrays supported) |
| google-generativeai | 0.4 | Google Gemini SDK (direct, no LangChain) |
| redis-py | 5.x (async) | Cache + rate limiting |
| bcrypt | latest | Password hashing (passlib-free) |
| structlog | latest | Structured JSON logging |
| tenacity | latest | LLM retry with exponential backoff |
| httpx | latest | Async HTTP client (Airflow calls) |

### Infrastructure
| Service | Image | Purpose |
|---|---|---|
| PostgreSQL | postgres:15 | Primary database |
| Redis | redis:7-alpine | LLM cache + rate limiting |
| Apache Airflow | apache/airflow:2.7.0 | Pipeline scheduling |
| Apache Kafka | confluentinc/cp-kafka:7.5.0 | Event streaming |
| Zookeeper | confluentinc/cp-zookeeper:7.5.0 | Kafka coordination |
| Prometheus | prom/prometheus:latest | Metrics collection |
| Grafana | grafana/grafana:latest | Metrics dashboards |
| Kafka UI | provectuslabs/kafka-ui:latest | Browse Kafka topics |

---

## Project Structure

```
AI_ETL/
├── backend/
│   ├── app/
│   │   ├── ai/
│   │   │   ├── llm_client.py        # Gemini wrapper (caching + retries)
│   │   │   ├── sql_generator.py     # Natural language → SQL
│   │   │   ├── dag_generator.py     # Natural language → Airflow DAG
│   │   │   ├── schema_mapper.py     # Source → target column mapping
│   │   │   └── prompt_templates.py  # System prompts for each AI task
│   │   ├── api/v1/endpoints/
│   │   │   ├── auth.py              # Login, register, user management
│   │   │   ├── pipelines.py         # CRUD + activate + execute + collaborators
│   │   │   ├── prompts.py           # AI generation endpoints
│   │   │   ├── executions.py        # History + approve + reject
│   │   │   ├── datasets.py          # Dataset registry
│   │   │   └── health.py            # Health check
│   │   ├── services/
│   │   │   ├── pipeline_service.py  # Orchestration + approval workflow
│   │   │   └── auth_service.py      # JWT generation + validation
│   │   ├── models/                  # SQLAlchemy ORM models
│   │   ├── repositories/            # Database access layer (async)
│   │   ├── schemas/                 # Pydantic request/response schemas
│   │   ├── core/                    # Security, middleware, exceptions
│   │   ├── orchestration/           # Airflow + Kafka async clients
│   │   ├── db/                      # SQLAlchemy engine + session factory
│   │   └── config.py                # All settings loaded from .env
│   ├── scripts/
│   │   └── seed_data.py             # Creates demo users + sample pipelines
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/
│   ├── react-app/
│   │   ├── src/
│   │   │   ├── api/client.ts            # All API calls (fully typed)
│   │   │   ├── context/AuthContext.tsx  # Auth state + JWT storage
│   │   │   ├── components/Layout.tsx    # Sidebar navigation
│   │   │   └── pages/
│   │   │       ├── Login.tsx            # Login and Register
│   │   │       ├── Dashboard.tsx        # Home + quick prompt generator
│   │   │       ├── PipelineBuilder.tsx  # AI Generate + My Pipelines + SQL Playground
│   │   │       ├── DatasetManager.tsx   # Data source browser
│   │   │       ├── ExecutionMonitor.tsx # Run history + status charts
│   │   │       ├── Settings.tsx         # Profile + service links
│   │   │       └── AdminPanel.tsx       # Approvals + Users + Pipelines
│   │   ├── vite.config.ts           # Proxy /api → backend, host 0.0.0.0
│   │   └── package.json
│   └── Dockerfile                   # Node 20 Alpine + Vite dev server
│
├── airflow/
│   └── dags/                        # Airflow DAG files
│
├── infrastructure/
│   └── docker/
│       └── postgres/init.sql        # Database schema creation
│
├── monitoring/
│   ├── prometheus.yml
│   └── grafana/
│
├── docker-compose.yml               # All 12 services
├── .env.example                     # Template — copy to .env
└── README.md
```

---

## Quick Start

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows/Mac/Linux)
- [Google Gemini API key](https://aistudio.google.com/apikey) — free tier available
- 8 GB RAM recommended (12 containers)
- Ports available: 8501, 8000, 8080, 5432, 6379, 9092, 3000, 9090, 8090

### 1. Clone
```bash
git clone https://github.com/Sajal-Srivastava/AI-Powered-ETL-Copilot.git
cd AI-Powered-ETL-Copilot
```

### 2. Configure
```bash
cp .env.example .env
```
Edit `.env` and set:
```env
GEMINI_API_KEY=your-key-from-aistudio.google.com
JWT_SECRET_KEY=any-random-32-character-string
```

### 3. Start
```bash
docker compose up -d --build
```
First run takes 5-10 minutes to pull all images.

### 4. Seed demo data
```bash
docker exec etl_copilot_backend python scripts/seed_data.py
```

### 5. Open
Navigate to **http://localhost:8501**

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `AdminPass123!` |
| Engineer | `engineer` | `EngineerPass123!` |

---

## Feature Walkthrough

### Generating a Pipeline (Engineer)
1. Go to **Pipeline Builder** → **AI Generate** tab
2. Select a template or type your own prompt
3. Click **Generate Pipeline with AI** → watch the 5-step progress
4. Review generated SQL, Airflow DAG, and config
5. Click **Activate** to deploy
6. Click **Request Run** → execution goes to admin for approval

### Admin Approval Workflow
1. Go to **Admin Panel** → **Pending Approvals** tab
2. Badge on tab shows count of waiting requests
3. See pipeline name, who requested it, and when
4. Click **Approve & Run** → pipeline executes immediately
5. Click **Reject** → engineer sees rejected status

### Assigning Collaborators (Admin)
1. Go to **Admin Panel** → **All Pipelines** tab
2. Click **Assign Users** on any pipeline
3. Select user from dropdown → Add
4. Assigned user now sees the pipeline in their Pipeline Builder
5. Remove collaborators from the same modal

### SQL Playground (Any Role)
1. Go to **Pipeline Builder** → **SQL Playground** tab
2. Describe what you need in plain English
3. Optionally paste your schema as JSON
4. Get SQL back instantly (cached in Redis)

---

## User Roles

| Permission | Analyst | Engineer | Admin |
|---|---|---|---|
| Login and view dashboards | ✓ | ✓ | ✓ |
| SQL Playground | ✓ | ✓ | ✓ |
| View executions | ✓ | ✓ | ✓ |
| Create / activate pipelines | — | ✓ | ✓ |
| Request pipeline run | — | ✓ | ✓ |
| Delete pipelines | — | ✓ | ✓ |
| Approve / reject run requests | — | — | ✓ |
| Manage users + change roles | — | — | ✓ |
| View all platform pipelines | — | — | ✓ |
| Assign collaborators | — | — | ✓ |

---

## API Reference

Full interactive docs at **http://localhost:8000/docs**

| Method | Endpoint | Role | Description |
|---|---|---|---|
| POST | `/api/v1/auth/login` | Public | Get JWT token |
| POST | `/api/v1/auth/register` | Public | Create account |
| GET | `/api/v1/auth/me` | Any | Current user |
| GET | `/api/v1/auth/users` | Admin | List all users |
| PATCH | `/api/v1/auth/users/{id}/role` | Admin | Change user role |
| GET | `/api/v1/pipelines` | Any | Own pipelines (+ assigned) |
| GET | `/api/v1/pipelines/all` | Admin | All platform pipelines |
| POST | `/api/v1/pipelines/{id}/activate` | Engineer+ | Activate pipeline |
| POST | `/api/v1/pipelines/{id}/execute` | Engineer+ | Request run (→ pending_approval) |
| DELETE | `/api/v1/pipelines/{id}` | Engineer+ | Delete pipeline |
| GET | `/api/v1/pipelines/{id}/collaborators` | Admin | List collaborators |
| POST | `/api/v1/pipelines/{id}/collaborators` | Admin | Assign user |
| DELETE | `/api/v1/pipelines/{id}/collaborators/{uid}` | Admin | Remove user |
| POST | `/api/v1/prompts/generate` | Engineer+ | Generate full pipeline from text |
| POST | `/api/v1/prompts/sql` | Any | Generate SQL from text |
| GET | `/api/v1/executions` | Any | Execution history |
| GET | `/api/v1/executions/pending/approvals` | Admin | Pending approvals list |
| POST | `/api/v1/executions/{id}/approve` | Admin | Approve + trigger |
| POST | `/api/v1/executions/{id}/reject` | Admin | Reject |
| GET | `/api/v1/health` | Public | Service health check |

---

## Services & Ports

| Service | URL | Default Credentials |
|---|---|---|
| React Frontend | http://localhost:8501 | admin / AdminPass123! |
| Backend API + Swagger | http://localhost:8000/docs | JWT bearer |
| Apache Airflow | http://localhost:8080 | airflow / airflow |
| Kafka UI | http://localhost:8090 | — |
| Grafana | http://localhost:3000 | admin / admin |
| Prometheus | http://localhost:9090 | — |
| PostgreSQL | localhost:5432 | etl_user / etl_secure_pass |
| Redis | localhost:6379 | — |

---

## Configuration

```env
# Minimum required settings
GEMINI_API_KEY=your-key          # From https://aistudio.google.com/apikey
GEMINI_MODEL=gemini-2.5-flash    # Model to use
JWT_SECRET_KEY=32-char-minimum   # Random string for token signing

# CORS must be JSON array format
CORS_ORIGINS=["http://localhost:8501","http://localhost:3000"]
```

All other settings have working defaults in `docker-compose.yml`.

---

## License

MIT — see [LICENSE](LICENSE) for details.

---

<div align="center">
Built with FastAPI · React · PostgreSQL · Redis · Kafka · Airflow · Google Gemini
</div>
