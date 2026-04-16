
# Ticket Booking Backend

This is a FastAPI backend for a ticket booking system.

It includes:
- JWT based auth and Google OAuth flow
- Movie and event management
- Show, seat, and booking APIs
- Payment-related APIs
- Search support through Elasticsearch
- Background jobs using Celery + Redis

## Tech stack

- Python 3.11+
- FastAPI
- SQLAlchemy + Alembic
- PostgreSQL
- Redis
- Celery (worker + beat scheduler)
- Elasticsearch (+ Kibana in docker setup)

## Project structure (high level)

- app/api: API routes
- app/services: business logic
- app/repositories: data access layer
- app/models: database models
- app/queue: Celery config and tasks
- migrations: Alembic migrations
- tests: pytest test suite

## Prerequisites

For local development:
- Python 3.11+
- PostgreSQL
- Redis
- Elasticsearch

Or use Docker Compose to run everything together.

## Environment setup

1. Create a .env file in project root.
2. You can copy values from test.example and adjust them for your machine.

Minimum important values:
- DB_URL
- SECRET_KEY
- REFRESH_KEY
- REDIS_URL
- ELASTICSEARCH_URL

Note:
- Do not commit real secrets.
- test.example should be treated as sample values only.

## Local run (without Docker)

This project uses uv in commands and Docker build.

1. Install dependencies

```bash
uv sync
```

2. Run migrations

```bash
alembic upgrade head
```

3. Start API server

```bash
uv run uvicorn app.main:app --reload
```

4. Start Celery worker (separate terminal)

```bash
uv run celery -A app.queue.celery worker --loglevel=info
```

5. Start Celery beat scheduler (optional, separate terminal)

```bash
uv run celery -A app.queue.celery beat --loglevel=info
```

## Run with Docker Compose

```bash
docker compose up --build
```

This starts:
- FastAPI app on port 8000
- Postgres on port 5433 (container 5432)
- Redis
- Elasticsearch on port 9200
- Kibana on port 5601
- Celery worker
- Celery beat scheduler

The container entrypoint runs:

```bash
alembic upgrade head
```

before starting app/worker commands.

## API docs

When the app is running, open:
- http://localhost:8000/docs

## Seed data

To insert sample data:

```bash
uv run python seed.py
```

Seed script clears and recreates sample records for movies, theaters, and related entities.

## Run tests

```bash
uv run pytest
```

Tests use SQLite in-memory/file-based setup through test fixtures and override application DB dependencies.

## Notes

- If you only need API service, you can skip worker/beat.
- Search features depend on Elasticsearch availability.
- Booking and reminder flows rely on Redis/Celery.
