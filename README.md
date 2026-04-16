
# Ticket Booking Backend

Production backend for a movie and event ticketing platform built with FastAPI, PostgreSQL, Redis, Elasticsearch, and Celery.

The design goal is straightforward: keep the request path fast, make seat allocation safe, and move all non-critical work into background processing.

## Platform Overview

The system is split into six primary domains:

1. Authentication and identity
2. Content management
3. Seat locking and booking
4. Payments and checkout
5. Search and discovery
6. Background reminders and cleanup

Each domain is implemented as a separate route family backed by service and repository layers.

## Architecture Summary

- FastAPI exposes the HTTP API.
- Middleware handles logging, rate limiting, sessions, and CORS.
- Services contain business rules and orchestration.
- Repositories isolate database queries.
- PostgreSQL is the source of truth for users, roles, permissions, shows, bookings, and related entities.
- Redis handles seat locks, temporary payment sessions, idempotency keys, and reminder deduplication.
- Elasticsearch powers search.
- Celery schedules and executes reminders and email tasks.

## Runtime Topology

```mermaid
flowchart LR
	Client[Client / Browser] --> API[FastAPI]
	API --> Middleware[Middleware stack]

	Middleware --> Auth[Auth and identity]
	Middleware --> Catalog[Management APIs]
	Middleware --> Search[Search API]
	Middleware --> Booking[Seat locking and booking]
	Middleware --> Payment[Payment flow]
	Middleware --> RBAC[Roles and permissions]
	Middleware --> Events[Event booking]

	Auth --> PostgreSQL[(PostgreSQL)]
	Catalog --> PostgreSQL
	Booking --> PostgreSQL
	Booking --> Redis[(Redis)]
	Payment --> PostgreSQL
	Payment --> Redis
	RBAC --> PostgreSQL
	Events --> PostgreSQL
	Events --> Redis
	Search --> Elasticsearch[(Elasticsearch)]

	API --> CeleryBeat[Celery beat]
	CeleryBeat --> CeleryWorker[Celery worker]
	CeleryWorker --> Mail[Email backend]
	CeleryWorker --> PostgreSQL
	CeleryWorker --> Redis

	Redis --> SeatExpiry[Expired seat-lock monitor]
	SeatExpiry --> Redis
	SeatExpiry --> PostgreSQL
```

## Request Flow By Subsystem

### Authentication And Identity Flow

Auth is split across standard JWT endpoints and Google OAuth.

```mermaid
flowchart LR
	User[User] --> Register[/POST /api/v1/auth/register/]
	User --> Login[/POST /api/v1/auth/login/]
	User --> Google[/GET /auth/google/]

	Register --> Verify[/GET /api/v1/auth/verify/{token}/]
	Login --> Tokens[Access token + refresh token]
	Google --> GoogleCallback[/GET /auth/google/callback/]
	GoogleCallback --> Tokens
	Tokens --> Me[/GET /api/v1/auth/user/]
	User --> Refresh[/POST /api/v1/auth/refresh/]
	User --> Logout[/POST /api/v1/auth/logout/]
	User --> Reset[/POST /api/v1/auth/reset/password/]
	Reset --> ResetVerify[/POST /api/v1/auth/reset/password/{token}/verify/]
```

Flow details:

1. A user registers with email and password.
2. The account is verified through a token-based email link.
3. Login issues access and refresh tokens.
4. Refresh rotates credentials without forcing a full sign-in.
5. Logout clears the session and refresh cookie.
6. Password reset is handled as a two-step token flow.
7. Google OAuth provides an alternate login path through the external identity provider.

### Content Management Flow

Admin or privileged users manage the supply side of the platform.

```mermaid
flowchart LR
	Admin[Admin / Venue staff] --> Movies[/api/v1/movies/]
	Admin --> Theaters[/api/v1/theaters/]
	Admin --> Screens[/api/v1/screens/]
	Admin --> Seats[/api/v1/seats/]
	Admin --> Shows[/api/v1/shows/]
	Admin --> Events[/api/v1/events/]

	Movies --> PostgreSQL[(PostgreSQL)]
	Theaters --> PostgreSQL
	Screens --> PostgreSQL
	Seats --> PostgreSQL
	Shows --> PostgreSQL
	Events --> PostgreSQL
```

Flow details:

1. Movies and events are created first.
2. Theaters and screens define the physical inventory.
3. Seat masters define seat layout and availability.
4. Shows map movies onto screens and time slots.
5. Event bookings use the same persistence pattern but a separate route family.

### Seat Locking And Booking Flow

This is the critical business flow in the system.

```mermaid
flowchart LR
	Select[User selects seats] --> Lock[/POST seat lock operation/]
	Lock --> Redis[(Redis seat map + lock key)]
	Redis --> Confirm[User confirms checkout]
	Confirm --> Validate[Validate current lock ownership]
	Validate --> Finalize[Finalize booking]
	Finalize --> PostgreSQL[(PostgreSQL booking tables)]
	Finalize --> MarkBooked[Mark seat as booked in Redis]
	MarkBooked --> Done[Booking complete]
	Redis --> Expiry[TTL expiry]
	Expiry --> Restore[Seat restored to available]
```

Flow details:

1. Seats are locked atomically in Redis.
2. The lock is owned by the current user and expires automatically.
3. The payment or checkout step validates the lock before final booking.
4. The booking is committed to PostgreSQL only after the lock is verified.
5. Redis seat state is updated to booked, and the lock key is removed.
6. If the flow is abandoned, expiry restores the seat to available.

### Payment And Checkout Flow

The payment layer simulates checkout while preserving the real booking constraints.

```mermaid
flowchart LR
	User[User] --> Initiate[/POST /payment/initiate/]
	Initiate --> Session[Redis payment session]
	Session --> GUI[/GET /payment/mock-payment-gui/]
	GUI --> Submit[/POST /payment/submit/]
	Submit --> Callback[/GET /payment/callback/]
	Callback --> Booking[Finalize booking]
	Booking --> PostgreSQL[(PostgreSQL)]
	Booking --> Redis[(Redis)]
```

Flow details:

1. Payment initiation checks seat ownership and calculates the amount.
2. A short-lived payment session is stored in Redis.
3. The mock payment UI simulates a gateway checkout.
4. Submitted payment data is validated before success is accepted.
5. The callback finalizes the booking through the booking service.

### Search Flow

Search is intentionally read-optimized.

```mermaid
flowchart LR
	User[User] --> SearchAPI[/GET /api/v1/search/]
	SearchAPI --> Elasticsearch[(Elasticsearch)]
	Elasticsearch --> SearchAPI
	SearchAPI --> Results[Paginated search results]
```

Flow details:

1. The search endpoint accepts a query string, optional type filter, and pagination.
2. Elasticsearch executes the query against the indexed content.
3. The API normalizes hits into a typed response payload.

### Reminder And Notification Flow

Reminder delivery is fully asynchronous.

```mermaid
flowchart LR
	Beat[Celery beat] --> Check[trigger_reminder_checks]
	Check --> Worker[Celery worker]
	Worker --> DB[(PostgreSQL)]
	Worker --> Dedup[Redis dedup key]
	Worker --> Mail[Email backend]
	Mail --> User[User inbox]
```

Flow details:

1. Celery beat triggers reminder checks on a schedule.
2. The task selects bookings that are within the reminder window.
3. Each booking is queued to the worker.
4. The worker loads booking and show data from PostgreSQL.
5. Redis prevents duplicate reminder delivery.
6. The email backend sends the reminder.

### Roles And Permissions Flow

Authorization is enforced as a separate concern from authentication.

```mermaid
flowchart LR
	User[Authenticated user] --> RoleCheck[Role checks]
	RoleCheck --> PermissionCheck[Permission checks]
	PermissionCheck --> ProtectedRoutes[Protected management routes]
	ProtectedRoutes --> DB[(PostgreSQL role and permission tables)]
```

Flow details:

1. Authentication proves identity.
2. Roles define the high-level access profile.
3. Permissions gate management endpoints.
4. Route dependencies enforce access before the handler runs.

## API Route Map

### Auth Routes

- `POST /api/v1/auth/register`
- `GET /api/v1/auth/verify/{token}`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/logout`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/reset/password`
- `POST /api/v1/auth/reset/password/{token}/verify`
- `GET /api/v1/auth/user`
- `GET /auth/google`
- `GET /auth/google/callback`

### Management Routes

- `GET` and `POST` style routes for movies under `/api/v1/movies`
- `GET` and `POST` style routes for theaters under `/api/v1/theaters`
- `GET` and `POST` style routes for screens under `/api/v1/screens`
- `GET` and `POST` style routes for seat masters under `/api/v1/seats`
- `GET` and `POST` style routes for shows under `/api/v1/shows`
- `GET` and `POST` style routes for events under `/api/v1/events`

### Booking Routes

- Booking routes under `/api/v1/bookings`
- Show-seat routes under `/api/v1/show-seats`
- Event booking routes under `/api/v1/event-bookings`
- Event seat routes under `/api/v1/event-show-seats`

### Search, Payment, RBAC, And Utility Routes

- `GET /api/v1/search`
- `POST /payment/initiate`
- `POST /payment/submit`
- `GET /payment/mock-payment-gui`
- `GET /payment/callback`
- `/api/v1/role/*`
- `/api/v1/permission/*`
- `/api/v1/email/*`

## Project Structure

```text
app/
  main.py                 FastAPI app bootstrap, middleware, router wiring
  settings.py             Environment settings and shared configuration
  api/v1/routes/          HTTP route modules grouped by domain
  core/                   Dependency factories, Elasticsearch client, shared helpers
  database/               PostgreSQL and Redis connection helpers
  error/                  Custom exceptions and error registration
  middleware/             Logger and rate-limiter middleware
  models/                 SQLAlchemy models
  queue/                  Celery app and background tasks
  repositories/           Data access layer
  schema/                 Request and response schemas
  services/                Domain services and orchestration
migrations/               Alembic migration scripts
tests/                    Automated tests
seed.py                   Sample data loader
docker-compose.yml        Local multi-service runtime
```

## Tech Stack

- Python 3.11+
- FastAPI
- SQLAlchemy + Alembic
- PostgreSQL
- Redis
- Celery
- Elasticsearch
- Docker Compose

## Configuration

Create a `.env` file in the project root. Use `test.example` as the starting point and replace values for your environment.

Required or important values include:

- `DB_URL`
- `SECRET_KEY`
- `REFRESH_KEY`
- `ACCESS_TOKEN_EXPIRE_MINUTES`
- `REFRESH_TOKEN_EXPIRE`
- `ALGORITHM`
- `REDIS_URL`
- `REDIS_HOST`
- `REDIS_PORT`
- `ELASTICSEARCH_URL`
- Mail settings such as `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_FROM`, and `MAIL_SERVER`
- Google OAuth settings such as `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`

Do not commit real secrets.

## Local Development

Install dependencies:

```bash
uv sync
```

Apply database migrations:

```bash
alembic upgrade head
```

Run the API:

```bash
uv run uvicorn app.main:app --reload
```

Run the Celery worker:

```bash
uv run celery -A app.queue.celery worker --loglevel=info
```

Run Celery beat if you want reminder automation:

```bash
uv run celery -A app.queue.celery beat --loglevel=info
```

## Docker Compose

Start the full stack with:

```bash
docker compose up --build
```

This starts:

- FastAPI on port 8000
- PostgreSQL on port 5433 mapped to container port 5432
- Redis
- Elasticsearch on port 9200
- Kibana on port 5601
- Celery worker
- Celery beat scheduler

The container entrypoint runs migrations before the application process starts.

## API Docs

When the app is running, open:

- http://localhost:8000/docs

## Seed Data

Load sample data with:

```bash
uv run python seed.py
```

The seed script recreates sample records for movies, theaters, screens, and related entities.

## Testing

Run the test suite with:

```bash
uv run pytest
```

The test setup uses SQLite and overrides the production database dependencies.

## Operational Notes

- Search depends on Elasticsearch being available.
- Booking and seat expiry depend on Redis keyspace events.
- Reminder emails depend on Celery beat and worker processes.
- The API can run without the worker if you only need the synchronous endpoints.
