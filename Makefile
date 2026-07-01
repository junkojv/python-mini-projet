.PHONY: install up down logs test lint build integration-test dev

VENV ?= /tmp/devops-monitor-venv
PYTHON ?= $(VENV)/bin/python

install:
	python3 -m venv $(VENV)
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements.txt

up:
	DOCKER_BUILDKIT=0 docker compose up --build -d

down:
	docker compose down -v

logs:
	docker compose logs -f

test:
	$(PYTHON) -m pytest tests/ -v --cov=api --cov-fail-under=75

lint:
	$(PYTHON) -m flake8 api/ dashboard/ tests/

build:
	DOCKER_BUILDKIT=0 docker compose build

integration-test:
	set -e; \
	trap 'docker compose down -v' EXIT; \
	cp .env.example .env; \
	docker compose up -d; \
	$(PYTHON) tests/integration_check.py

dev:
	API_KEY=$${API_KEY:-dev-secret-change-in-prod} $(PYTHON) -m uvicorn api.main:app --reload --port 8000 & \
	API_BASE_URL=$${API_BASE_URL:-http://localhost:8000} $(PYTHON) -m streamlit run dashboard/app.py
