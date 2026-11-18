# =============================================================================
# LeadPilot AI — Makefile
# =============================================================================
# Usage: make <target>
# All backend commands assume the virtual environment is active.

.PHONY: help dev-backend dev-frontend migrate migrate-down \
        test-backend test-frontend install-backend \
        lint-backend format-backend typecheck-backend \
        docker-up docker-down docker-logs

# Default target
help:
	@echo ""
	@echo "  LeadPilot AI — Available Targets"
	@echo "  ================================="
	@echo ""
	@echo "  Development"
	@echo "    make dev-backend        Start FastAPI dev server with hot reload"
	@echo "    make dev-frontend       Start Next.js dev server"
	@echo ""
	@echo "  Database"
	@echo "    make migrate            Run alembic upgrade head"
	@echo "    make migrate-down       Rollback one migration step"
	@echo ""
	@echo "  Testing"
	@echo "    make test-backend       Run pytest (backend)"
	@echo "    make test-frontend      Run vitest (frontend)"
	@echo ""
	@echo "  Code Quality"
	@echo "    make lint-backend       Run flake8 on app/"
	@echo "    make format-backend     Run black on app/"
	@echo "    make typecheck-backend  Run mypy on app/"
	@echo ""
	@echo "  Installation"
	@echo "    make install-backend    pip install -r requirements.txt"
	@echo ""
	@echo "  Docker"
	@echo "    make docker-up          docker compose up -d"
	@echo "    make docker-down        docker compose down"
	@echo "    make docker-logs        Tail backend logs"
	@echo ""

# -----------------------------------------------------------------------------
# Development servers
# -----------------------------------------------------------------------------
dev-backend:
	cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

dev-frontend:
	cd frontend && npm run dev

# -----------------------------------------------------------------------------
# Database migrations (Alembic) & Seeding
# -----------------------------------------------------------------------------
migrate:
	cd backend && alembic upgrade head

migrate-down:
	cd backend && alembic downgrade -1

migrate-new:
	@read -p "Migration message: " msg; \
	cd backend && alembic revision --autogenerate -m "$$msg"

seed:
	cd backend && python -m app.scripts.seed_data

# -----------------------------------------------------------------------------
# Testing
# -----------------------------------------------------------------------------
test-backend:
	cd backend && python -m pytest tests/ -v --tb=short

test-frontend:
	cd frontend && npm test

test-backend-cov:
	cd backend && python -m pytest tests/ -v --cov=app --cov-report=html --cov-report=term-missing

# -----------------------------------------------------------------------------
# Code quality
# -----------------------------------------------------------------------------
lint-backend:
	cd backend && python -m flake8 app/

format-backend:
	cd backend && python -m black app/ && python -m isort app/

typecheck-backend:
	cd backend && python -m mypy app/

# -----------------------------------------------------------------------------
# Installation
# -----------------------------------------------------------------------------
install-backend:
	pip install -r backend/requirements.txt

install-frontend:
	cd frontend && npm install

install: install-backend install-frontend

# -----------------------------------------------------------------------------
# Docker
# -----------------------------------------------------------------------------
docker-up:
	docker compose up -d

docker-down:
	docker compose down

docker-logs:
	docker compose logs -f backend

docker-build:
	docker compose build --no-cache
