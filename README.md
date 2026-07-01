# DevOps Monitoring Dashboard

Local DevOps monitoring project built with Python, FastAPI, Streamlit, Docker,
and pytest.

The application has two services:

- `api`: FastAPI backend on port `8000`
- `dashboard`: Streamlit frontend on port `8501`

## Architecture

```text
api/                 # FastAPI backend
dashboard/           # Streamlit frontend
tests/               # pytest test suite
docker-compose.yml   # local two-service stack
.env.example         # environment variable template
.dockerignore
Makefile
requirements.txt
README.md
```

## Prerequisites

- Python 3.11
- Docker and Docker Compose
- Make

## Scope

This repository contains the local version of the Day 5 project. Azure Container
Registry, Azure Container Apps, and public Azure URLs are intentionally excluded
from this submission.

## Quick Start

Clone the repository and start the local stack in less than 5 minutes:

```bash
git clone https://github.com/junkojv/python-mini-projet.git
cd python-mini-projet
cp .env.example .env
make up
```

Open the local application:

```text
API docs:  http://localhost:8000/docs
API health: http://localhost:8000/health
Dashboard: http://localhost:8501
```

## Environment

Copy the template and keep `.env` local:

```bash
cp .env.example .env
```

Variables:

- `API_KEY`: API key required for protected write endpoints
- `API_BASE_URL`: API URL used by the dashboard inside Docker

`.env` must never be committed.

## Run With Docker

From this directory:

```bash
cp .env.example .env
make up
```

Open:

```text
API docs:  http://localhost:8000/docs
Dashboard: http://localhost:8501
```

Stop the stack:

```bash
make down
```

Follow logs:

```bash
make logs
```

## Run Locally Without Docker

The Makefile creates and uses a temporary virtual environment outside the
repository:

```text
/tmp/devops-monitor-venv
```

Install dependencies:

```bash
make install
```

Terminal 1:

```bash
API_KEY=dev-secret-change-in-prod \
  /tmp/devops-monitor-venv/bin/python -m uvicorn api.main:app --reload --port 8000
```

Terminal 2:

```bash
API_BASE_URL=http://localhost:8000 \
API_KEY=dev-secret-change-in-prod \
  /tmp/devops-monitor-venv/bin/python -m streamlit run dashboard/app.py
```

## Quality Checks

```bash
make install
make lint
make test
make build
make integration-test
```

The test command enforces the required coverage threshold:

```bash
pytest tests/ -v --cov=api --cov-fail-under=75
```

Current coverage is above the required `75%`.

## Local CI Commands

The GitHub Actions workflow runs the same commands as the local project:

```bash
make install
make lint
make test
make build
make integration-test
```

The Docker build only creates local images. It does not push to a registry and
there is no Azure deployment step in this local version.

The repository is tagged for submission as:

```text
v1.0.0
```

## API Endpoints

Public endpoints:

- `GET /health`
- `GET /metrics`
- `GET /servers`
- `GET /servers/{server_id}`
- `POST /servers/{server_id}/check`
- `WebSocket /ws/metrics`

Protected endpoints require `X-API-Key`:

- `POST /servers`
- `DELETE /servers/{server_id}`

Example:

```bash
curl -X POST http://localhost:8000/servers \
  -H "X-API-Key: dev-secret-change-in-prod" \
  -H "Content-Type: application/json" \
  -d '{"name": "api-local", "host": "localhost", "port": 8000}'
```
