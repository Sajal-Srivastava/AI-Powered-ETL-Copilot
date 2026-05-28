# AI-Powered ETL Copilot — Installation Guide

> Step-by-step instructions to install and run on any machine from scratch.

---

## Prerequisites

Before you begin, install these tools:

| Tool | Version | Download |
|---|---|---|
| Docker Desktop | Latest | https://www.docker.com/products/docker-desktop |
| Git | Any | https://git-scm.com/downloads |
| Google Gemini API key | Free | https://aistudio.google.com/apikey |

**System requirements:**
- RAM: 8 GB minimum, 16 GB recommended
- Disk: 10 GB free space (Docker images)
- OS: Windows 10/11, macOS 12+, Ubuntu 20.04+
- Ports must be free: 8501, 8000, 8080, 5432, 6379, 29092, 3000, 9090, 8090

---

## Step 1 — Clone the Repository

```bash
git clone https://github.com/Sajal-Srivastava/AI-Powered-ETL-Copilot.git
cd AI-Powered-ETL-Copilot
```

---

## Step 2 — Configure Environment

Copy the template and edit it:

```bash
# Linux / macOS
cp .env.example .env

# Windows PowerShell
Copy-Item .env.example .env
```

Open `.env` in any text editor and set these **required** values:

```env
# Your Google Gemini API key (free at https://aistudio.google.com/apikey)
GEMINI_API_KEY=AIzaSy...your-key-here

# Any random 32+ character string for JWT signing
JWT_SECRET_KEY=change-this-to-any-random-32-character-string

# Keep these as-is for local development
GEMINI_MODEL=gemini-2.5-flash
CORS_ORIGINS=["http://localhost:8501","http://localhost:3000"]
```

> All other values have working defaults. You do not need to change them for local development.

---

## Step 3 — Start All Services

```bash
docker compose up -d --build
```

This command:
- Downloads all Docker images (PostgreSQL, Redis, Kafka, Airflow, etc.)
- Builds the backend (Python/FastAPI) container
- Builds the frontend (React/Vite) container
- Starts all 12 services in the correct dependency order

**First run takes 5–10 minutes.** Subsequent starts take under 30 seconds.

To watch progress:
```bash
docker compose logs -f backend
```

---

## Step 4 — Verify All Services are Running

```bash
docker compose ps
```

Expected output (all should show "running" or "healthy"):

```
NAME                     STATUS
etl_copilot_postgres     Up (healthy)
etl_copilot_redis        Up (healthy)
etl_copilot_backend      Up (healthy)
etl_copilot_frontend     Up
etl_copilot_kafka        Up
etl_copilot_zookeeper    Up
etl_copilot_airflow      Up
...
```

You can also verify the backend API:
```bash
# Should return {"status": "healthy"}
curl http://localhost:8000/api/v1/health
```

---

## Step 5 — Seed Demo Data

Create the demo admin and engineer accounts:

```bash
docker exec etl_copilot_backend python scripts/seed_data.py
```

This creates:
- **admin** user (password: `AdminPass123!`)
- **engineer** user (password: `EngineerPass123!`)
- 2 sample pipelines in the database

---

## Step 6 — Open the App

Navigate to: **http://localhost:8501**

Login with:
- Admin account: `admin` / `AdminPass123!`
- Engineer account: `engineer` / `EngineerPass123!`

---

## All Service URLs

| Service | URL | Credentials |
|---|---|---|
| Main App | http://localhost:8501 | admin / AdminPass123! |
| API Docs (Swagger) | http://localhost:8000/docs | — |
| Apache Airflow | http://localhost:8080 | airflow / airflow |
| Kafka UI | http://localhost:8090 | — |
| Grafana | http://localhost:3000 | admin / admin |
| Prometheus | http://localhost:9090 | — |

---

## Stopping and Starting

```bash
# Stop all containers (data is preserved)
docker compose down

# Start again (fast — no rebuild needed)
docker compose up -d

# Stop AND delete all data (full reset)
docker compose down -v
```

---

## Troubleshooting

### Port already in use

Find and kill the process using the port:

```bash
# Windows
netstat -ano | findstr :8501
taskkill /PID <pid> /F

# Linux / macOS
lsof -i :8501
kill -9 <pid>
```

### Backend fails to start

Check logs:
```bash
docker logs etl_copilot_backend --tail 50
```

Most common causes:
- `GEMINI_API_KEY` not set in `.env`
- `CORS_ORIGINS` not in JSON array format
- PostgreSQL not healthy yet — wait 10 seconds and run `docker compose up -d` again

### LLM returns 429 quota error

Your Gemini free-tier quota is exhausted. Either:
1. Wait a few minutes and try again
2. Get a new API key at https://aistudio.google.com/apikey
3. Switch model in `.env`: `GEMINI_MODEL=gemini-1.5-flash`

### Frontend shows blank page

Rebuild the frontend container:
```bash
docker compose build --no-cache frontend
docker compose up -d frontend
```

### Database connection error

Wait for PostgreSQL to become healthy:
```bash
docker compose ps postgres
# Wait until it shows "healthy" then restart backend:
docker compose restart backend
```

---

## Updating to the Latest Version

```bash
git pull origin main
docker compose build --no-cache backend frontend
docker compose up -d
```

---

## Running on a Remote Server (Linux VPS)

1. SSH into your server
2. Install Docker: https://docs.docker.com/engine/install/ubuntu/
3. Follow Steps 1-6 above
4. Open firewall ports: `ufw allow 8501 8000 8080 3000`
5. Access via your server IP: `http://<server-ip>:8501`

> For production, use a reverse proxy (Nginx) with HTTPS (Let's Encrypt).

---

## Getting a Gemini API Key (Free)

1. Go to https://aistudio.google.com/apikey
2. Sign in with your Google account
3. Click **Create API Key**
4. Copy the key starting with `AIzaSy...`
5. Paste it as `GEMINI_API_KEY` in your `.env` file

Free tier limits:
- 15 requests per minute
- 1 million tokens per day
- No credit card required

---

*For more details, see the full README.md in the repository.*
