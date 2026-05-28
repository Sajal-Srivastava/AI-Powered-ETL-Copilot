# ─────────────────────────────────────────
# AI-Powered ETL Copilot — Makefile
# ─────────────────────────────────────────

.PHONY: help up down build test lint format clean db-init db-migrate logs

DOCKER_COMPOSE = docker-compose
BACKEND_DIR = backend
PYTHON = python

# Colors
GREEN  := $(shell tput -Txterm setaf 2)
YELLOW := $(shell tput -Txterm setaf 3)
RESET  := $(shell tput -Txterm sgr0)

help: ## Show this help message
	@echo '$(GREEN)AI-Powered ETL Copilot$(RESET)'
	@echo ''
	@echo 'Usage: make $(YELLOW)<target>$(RESET)'
	@echo ''
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "$(YELLOW)%-20s$(RESET) %s\n", $$1, $$2}'

# ─────────────────────────────────────────
# Docker Commands
# ─────────────────────────────────────────

up: ## Start all services in detached mode
	$(DOCKER_COMPOSE) up -d
	@echo "$(GREEN)All services started. Access:$(RESET)"
	@echo "  Frontend:  http://localhost:8501"
	@echo "  API Docs:  http://localhost:8000/docs"
	@echo "  Airflow:   http://localhost:8080"
	@echo "  Grafana:   http://localhost:3000"
	@echo "  Kafka UI:  http://localhost:8090"

down: ## Stop all services
	$(DOCKER_COMPOSE) down

down-volumes: ## Stop all services and remove volumes (DESTRUCTIVE)
	@echo "$(YELLOW)WARNING: This will delete all data volumes!$(RESET)"
	$(DOCKER_COMPOSE) down -v

build: ## Build all Docker images
	$(DOCKER_COMPOSE) build --no-cache

rebuild: ## Rebuild and restart a specific service (usage: make rebuild SERVICE=backend)
	$(DOCKER_COMPOSE) up -d --build $(SERVICE)

logs: ## Tail logs for all services
	$(DOCKER_COMPOSE) logs -f

logs-backend: ## Tail backend logs
	$(DOCKER_COMPOSE) logs -f backend

logs-airflow: ## Tail Airflow logs
	$(DOCKER_COMPOSE) logs -f airflow-webserver airflow-scheduler

ps: ## Show running containers
	$(DOCKER_COMPOSE) ps

# ─────────────────────────────────────────
# Database Commands
# ─────────────────────────────────────────

db-init: ## Initialize database (run migrations + seed data)
	$(DOCKER_COMPOSE) exec backend alembic upgrade head
	$(DOCKER_COMPOSE) exec backend python scripts/seed_data.py
	@echo "$(GREEN)Database initialized successfully$(RESET)"

db-migrate: ## Create a new Alembic migration (usage: make db-migrate MSG="add column X")
	$(DOCKER_COMPOSE) exec backend alembic revision --autogenerate -m "$(MSG)"

db-upgrade: ## Apply pending migrations
	$(DOCKER_COMPOSE) exec backend alembic upgrade head

db-downgrade: ## Rollback one migration
	$(DOCKER_COMPOSE) exec backend alembic downgrade -1

db-shell: ## Open PostgreSQL shell
	$(DOCKER_COMPOSE) exec postgres psql -U etl_user -d etl_copilot

# ─────────────────────────────────────────
# Testing
# ─────────────────────────────────────────

test: ## Run all tests
	cd $(BACKEND_DIR) && pytest tests/ -v

test-unit: ## Run unit tests only
	cd $(BACKEND_DIR) && pytest tests/unit/ -v --tb=short

test-integration: ## Run integration tests (requires running services)
	cd $(BACKEND_DIR) && pytest tests/integration/ -v --tb=short

test-coverage: ## Run tests with coverage report
	cd $(BACKEND_DIR) && pytest tests/ --cov=app --cov-report=html --cov-report=term-missing
	@echo "$(GREEN)Coverage report generated in htmlcov/$(RESET)"

test-api: ## Run API tests
	cd $(BACKEND_DIR) && pytest tests/integration/ -v -k "api"

# ─────────────────────────────────────────
# Code Quality
# ─────────────────────────────────────────

lint: ## Run linting (ruff + mypy)
	cd $(BACKEND_DIR) && ruff check app/ tests/
	cd $(BACKEND_DIR) && mypy app/ --ignore-missing-imports

format: ## Auto-format code
	cd $(BACKEND_DIR) && ruff format app/ tests/
	cd $(BACKEND_DIR) && ruff check --fix app/ tests/

check: lint test ## Run lint + tests

# ─────────────────────────────────────────
# Development
# ─────────────────────────────────────────

dev-backend: ## Start backend in dev mode with hot reload
	cd $(BACKEND_DIR) && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-frontend: ## Start Streamlit frontend in dev mode
	cd frontend/streamlit_app && streamlit run app.py --server.port 8501

install: ## Install Python dependencies locally
	cd $(BACKEND_DIR) && pip install -r requirements.txt
	cd frontend && pip install -r requirements.txt

# ─────────────────────────────────────────
# Utilities
# ─────────────────────────────────────────

generate-dag: ## Generate a DAG from prompt (usage: make generate-dag PROMPT="load CSV daily")
	$(DOCKER_COMPOSE) exec backend python scripts/generate_dag.py "$(PROMPT)"

kafka-topics: ## List Kafka topics
	$(DOCKER_COMPOSE) exec kafka kafka-topics --bootstrap-server localhost:9092 --list

seed: ## Seed sample data
	$(DOCKER_COMPOSE) exec backend python scripts/seed_data.py

clean: ## Clean build artifacts
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name "htmlcov" -exec rm -rf {} +
	find . -type f -name ".coverage" -delete

# ─────────────────────────────────────────
# Production
# ─────────────────────────────────────────

prod-up: ## Start production stack
	$(DOCKER_COMPOSE) -f docker-compose.yml up -d

prod-down: ## Stop production stack
	$(DOCKER_COMPOSE) -f docker-compose.yml down

health: ## Check health of all services
	@curl -s http://localhost:8000/api/v1/health | python -m json.tool
	@curl -s http://localhost:8080/health
