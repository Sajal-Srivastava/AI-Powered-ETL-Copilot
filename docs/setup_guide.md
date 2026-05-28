# Setup Guide — AI-Powered ETL Copilot

## Prerequisites

| Requirement | Version | Check |
|-------------|---------|-------|
| Docker Desktop | ≥ 24.0 | `docker --version` |
| Docker Compose | ≥ 2.20 | `docker compose version` |
| Python | ≥ 3.11 | `python --version` |
| Make (optional) | any | `make --version` |
| OpenAI API Key | — | [platform.openai.com](https://platform.openai.com) |

---

## Quick Start (Docker)

### 1. Clone and configure

```bash
git clone https://github.com/your-org/ai-etl-copilot.git
cd ai-etl-copilot

# Copy environment template and fill in values
cp .env.example .env
```

### 2. Required `.env` values

Open `.env` and set at minimum:

```bash
OPENAI_API_KEY=sk-proj-...       # Required for AI generation
JWT_SECRET_KEY=your-random-32-char-secret  # Change this!
```

All other values have sensible defaults for local Docker development.

### 3. Start all services

```bash
docker compose up -d
```

This starts:
- **backend** on http://localhost:8000
- **frontend** on http://localhost:8501
- **PostgreSQL** on localhost:5432
- **Redis** on localhost:6379
- **Kafka** on localhost:9092
- **Kafka UI** on http://localhost:8080
- **Airflow** on http://localhost:8090 (admin/admin)
- **Prometheus** on http://localhost:9090
- **Grafana** on http://localhost:3000 (admin/admin)

### 4. Initialize the database

```bash
docker compose exec backend alembic upgrade head
# or with Make:
make db-migrate
```

### 5. Create admin user and seed data

```bash
docker compose exec backend python scripts/seed_data.py
# or:
make seed
```

### 6. Open the dashboard

Navigate to http://localhost:8501 and log in with:
- Username: `admin`
- Password: `AdminPass123!`

---

## Local Development Setup (without Docker)

### 1. Python virtual environment

```bash
cd backend
python -m venv .venv
source .venv/bin/activate     # Linux/macOS
.venv\Scripts\activate        # Windows

pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### 2. External services

For local dev you still need PostgreSQL, Redis, and Kafka. Start just the infrastructure:

```bash
docker compose up -d postgres redis zookeeper kafka
```

### 3. Configure environment

```bash
export DATABASE_URL=postgresql+asyncpg://etl_user:etl_password@localhost:5432/etl_copilot
export REDIS_URL=redis://localhost:6379/0
export KAFKA_BOOTSTRAP_SERVERS=localhost:9092
export JWT_SECRET_KEY=dev-secret-key-change-in-prod
export OPENAI_API_KEY=sk-proj-...
export ENVIRONMENT=development
```

### 4. Run migrations

```bash
alembic upgrade head
```

### 5. Start backend

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 6. Start frontend (separate terminal)

```bash
cd ../frontend
pip install -r requirements.txt
streamlit run streamlit_app/app.py
```

---

## Running Tests

```bash
cd backend

# Unit tests only (fast, no external services)
pytest tests/unit/ -v

# Integration tests (requires postgres + redis running)
pytest tests/integration/ -v

# All tests with coverage
pytest --cov=app --cov-report=html

# With Make
make test
```

---

## Linting and Type Checking

```bash
# Lint
ruff check backend/app/

# Format
ruff format backend/app/

# Type check
mypy backend/app/ --ignore-missing-imports

# With Make
make lint
```

---

## Common Commands

| Command | Description |
|---------|-------------|
| `make up` | Start all Docker services |
| `make down` | Stop all services |
| `make logs` | Follow backend logs |
| `make test` | Run all tests |
| `make lint` | Run ruff linter |
| `make db-migrate` | Run Alembic migrations |
| `make seed` | Create admin user + sample data |
| `make shell` | Open Python shell in backend container |

---

## Service URLs

| Service | URL | Credentials |
|---------|-----|-------------|
| API Docs (Swagger) | http://localhost:8000/docs | — |
| API Docs (Redoc) | http://localhost:8000/redoc | — |
| Frontend Dashboard | http://localhost:8501 | admin/AdminPass123! |
| Airflow UI | http://localhost:8090 | admin/admin |
| Kafka UI | http://localhost:8080 | — |
| Grafana | http://localhost:3000 | admin/admin |
| Prometheus | http://localhost:9090 | — |

---

## Troubleshooting

### Services fail to start
```bash
docker compose down -v   # Remove volumes
docker compose up -d     # Fresh start
```

### Database connection errors
```bash
docker compose exec postgres psql -U etl_user -d etl_copilot -c "\l"
```

### Kafka topics not created
```bash
docker compose exec kafka kafka-topics.sh \
  --bootstrap-server localhost:9092 --list
```

### LLM API errors
- Verify your `OPENAI_API_KEY` is valid and has quota
- Check rate limits at platform.openai.com
- The system will fall back to template-based generation for DAGs

### Airflow DAG not appearing
- DAGs are stored in `airflow/dags/generated/`
- Airflow scans every 30 seconds by default
- Check: `docker compose logs airflow-scheduler`
