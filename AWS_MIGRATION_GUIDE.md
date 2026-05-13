# AWS Migration Guide for Ticket Booking Backend

This document is the migration blueprint for moving this project from a local/Docker-compose setup to an AWS-based stack.

The current direction is:
- Keep the FastAPI API on ECS.
- Decouple infrastructure-dependent background work.
- Move stateful services to managed AWS services wherever possible.
- Avoid coupling startup logic, workers, and scheduler behavior directly into the API container.

## Current State

The repository currently bundles these concerns together:
- FastAPI API server
- PostgreSQL database
- Redis cache / message broker / lock store
- Elasticsearch search engine
- Celery worker
- Celery beat scheduler
- Startup-time Elasticsearch initialization
- In-process Redis pub/sub seat-lock monitor
- Session middleware with a hardcoded secret in `app/main.py`

That is fine for local development, but it is too tightly coupled for a production AWS setup.

## Recommended AWS Target Architecture

### Keep on ECS

Run the FastAPI application as an ECS service behind an Application Load Balancer.

This service should be responsible for:
- HTTP API traffic
- auth endpoints
- booking requests
- validation and orchestration
- calling DB, Redis, search, mail, and external APIs

### Move to managed AWS services

Use managed services for the rest:
- PostgreSQL -> Amazon RDS for PostgreSQL
- Redis -> Amazon ElastiCache for Redis
- Elasticsearch -> Amazon OpenSearch Service
- Secrets -> AWS Secrets Manager or SSM Parameter Store
- Logs/metrics -> CloudWatch
- File assets if needed later -> S3
- Email delivery -> Amazon SES if you want to replace SMTP later

### Keep as separate compute units

Do not fold these into the API container:
- Celery worker
- Celery beat / scheduler
- one-off maintenance jobs such as index initialization or data syncs

Those should become separate ECS tasks/services or be replaced with native AWS scheduling when possible.

## What Needs To Change

### 1. Configuration and secrets

Right now a lot of settings are loaded from `.env`, and some values are effectively local-only assumptions.

Change this so the app reads production values from AWS injected env vars or secrets.

Focus on these keys in `app/settings.py` and `test.example`:
- `DB_URL`
- `REDIS_URL`
- `ELASTICSEARCH_URL`
- `SECRET_KEY`
- `REFRESH_KEY`
- `MAIL_*`
- `GOOGLE_*`
- `DOMAIN`
- `beat_dburi`

Best practice:
- Remove hardcoded secrets from code.
- Keep only safe defaults for local development.
- Load production secrets from Secrets Manager or ECS task definitions.
- Split local settings from production settings if needed.

### 2. Remove startup side effects from the API lifespan

`app/main.py` currently does more than start the API. It also:
- creates a Redis client
- starts `monitor_seat_locks()` inside the web process
- pings Elasticsearch
- creates the search index at boot
- closes these resources at shutdown

That design makes the API container responsible for background infrastructure work.

Change this so the API boot path is minimal:
- initialize the app
- register middleware and routers
- connect only to what the request path actually needs
- avoid background loops in the API process

Recommended direction:
- move seat-lock monitoring into a dedicated worker or scheduled process
- move search index creation into a deployment job or a one-time migration/init task
- keep shutdown cleanup limited to request-scoped or app-scoped resources

### 3. Decouple seat-lock monitoring

`app/worker.py` currently listens for Redis key expiration events and updates seat state.

This is the biggest architectural coupling in the codebase.

Options, in order of preference:
- Replace the pub/sub listener with an explicit lock-expiry job or command in a dedicated worker.
- Run a separate ECS service for the seat-lock worker if the Redis expiration approach is kept.
- Long term, consider a more explicit booking-lock table or reservation table in PostgreSQL if Redis expiry semantics become fragile.

Why this matters:
- keyspace notifications are runtime-sensitive
- expired-event handling is easy to lose during restarts
- the web API should not own this loop

### 4. Separate Celery worker and scheduler from the API

`app/queue/celery.py` and the Docker Compose file show that the app currently expects:
- Celery worker
- Celery beat scheduler
- Redis broker/backend

For AWS, treat them as separate deployable processes.

Recommended deployment split:
- ECS service 1: API
- ECS service 2: Celery worker
- ECS service 3: scheduler or scheduled task

If the scheduled tasks are limited, EventBridge scheduled ECS tasks may be cleaner than running beat forever.

### 5. Replace local Elasticsearch bootstrapping with deployment-time setup

`app/core/esclient.py` defines the index schema, and `app/main.py` creates the index if missing.

That is convenient locally, but in AWS it is better to manage search resources intentionally.

Preferred patterns:
- create the index as part of an explicit deployment step
- use an idempotent migration/init script
- treat mapping changes as versioned infrastructure changes
- avoid creating indices during normal API startup

If search becomes optional later, isolate it behind a service interface so the API can degrade gracefully.

### 6. Make CORS and session settings production-safe

`app/main.py` currently uses:
- a hardcoded `SessionMiddleware` secret
- a CORS origin of `http://localhost:8000`

Change this before production:
- move the session secret into config
- allow only the real frontend/app origins
- use environment-based origins per deployment stage
- validate cookie/session settings for HTTPS behind ALB

### 7. Review rate limiting strategy

The current rate limiter is in-process and tied to the app instance.

That is acceptable for local testing, but it is not reliable in a horizontally scaled ECS service because each task has its own memory.

Options:
- move rate limiting to a shared store such as Redis
- or use AWS edge controls like AWS WAF / API Gateway if the architecture grows

### 8. Revisit payment and mail integrations

The code already includes payment and mail services, but those integrations should be reviewed for AWS deployment concerns:
- outbound network access from ECS tasks
- SMTP vs SES
- retries and idempotency
- secret storage
- callback/webhook URLs

This is mostly integration work, but it is important to avoid production-only failures.

### 9. Update container and runtime assumptions

The Docker Compose file is local-dev oriented.

For ECS, adjust the container/runtime behavior:
- no debugpy in production images
- no `--reload`
- configure real health checks
- use production logging to stdout/stderr
- ensure graceful shutdown for request draining
- ensure the image runs with the same entrypoint across environments

## What Should Stay The Same For Now

You do not need to rewrite the domain logic immediately.

These layers can stay mostly intact:
- routers
- services
- repositories
- schemas
- database models
- Alembic migrations

That is the right boundary to preserve while you move infrastructure.

The goal is to change deployment topology first, not the business logic itself.

## Best Thing To Do First

If your intention is to run only the FastAPI server on ECS, the cleanest sequence is:

1. Move configuration and secrets out of code.
2. Remove startup-time background loops from `app/main.py`.
3. Split the API from Celery worker and scheduler deployment units.
4. Move PostgreSQL, Redis, and search to managed AWS services.
5. Make search index creation an explicit deployment step.
6. Tighten CORS, sessions, logging, and health checks for AWS.
7. Then decide whether seat-lock handling should remain Redis-based or move to a more explicit reservation model.

## Suggested AWS Stack

A practical first version of the stack would be:
- ECS Fargate for the API
- RDS PostgreSQL for the database
- ElastiCache Redis for caching, queues, and lock state
- OpenSearch for search
- Secrets Manager for secrets
- CloudWatch for logs and metrics
- ALB in front of ECS
- EventBridge for scheduled tasks if Celery beat is not required

## Migration Phases

### Phase 1: Make the app deployment-ready
- remove hardcoded secrets
- move config to env/secret injection
- remove background startup work from the API
- make production CORS and session config dynamic
- remove debug-only container commands from production assumptions

### Phase 2: Split deployables
- ECS service for API
- ECS service for worker
- ECS scheduled task or separate scheduler service
- explicit task for search index initialization if needed

### Phase 3: Move managed services
- RDS for database
- ElastiCache for Redis
- OpenSearch for search
- CloudWatch for observability

### Phase 4: Harden production behavior
- health checks
- graceful shutdown
- retries and idempotency
- alarms and dashboards
- secrets rotation strategy

## Code Areas Most Likely To Change

These are the main files I would expect to touch next:
- `app/main.py`
- `app/settings.py`
- `app/core/esclient.py`
- `app/worker.py`
- `app/queue/celery.py`
- `docker-compose.yml`
- `Dockerfile` or `dockerfile`
- deployment manifests or ECS task definitions once added

## Open Decisions Before Coding

Before implementing code changes, decide these points:
- Do you want to keep Redis-based seat lock expiration, or replace it with a database-backed reservation model?
- Do you want Celery beat, or should scheduled work move to EventBridge?
- Do you want OpenSearch to remain mandatory at startup, or should search become optional during partial outages?
- Do you want SES to replace SMTP now, or later?

## Bottom Line

If the goal is "FastAPI on ECS only," then the API should become a thin request-serving service. Everything else that is stateful, background-oriented, or environment-specific should be externalized or run as its own process.

That will make the migration much easier, reduce startup coupling, and give you a cleaner path to production AWS operations.
