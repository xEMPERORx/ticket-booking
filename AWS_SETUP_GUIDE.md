# AWS Setup Guide for Ticket Booking Backend

This document explains the AWS shape I would use for this codebase if you want to run the FastAPI API on ECS and keep the rest of the system manageable.

## Recommended High-Level Architecture

- FastAPI API on ECS Fargate
- Celery worker on ECS Fargate if you keep background jobs
- RDS PostgreSQL for the database
- ElastiCache Redis for cache, locks, and broker usage
- Secrets Manager or SSM Parameter Store for credentials
- CloudWatch for logs, metrics, and alarms
- ALB in front of the API
- EventBridge for scheduled jobs if you do not want Celery beat

I would not introduce API Gateway by default for this project.
Use it only if you need request-level API management features that ALB does not cover for you.

## VPC Layout

Use a single VPC with at least three subnet tiers.

### Public subnets

Put these here:
- Application Load Balancer
- NAT Gateway
- optional bastion or admin-only access points if you really need them

These subnets should have route tables to the Internet Gateway.

### Private application subnets

Put these here:
- ECS API service
- ECS worker service
- ECS scheduled task containers if you run them inside ECS

These should not be directly reachable from the internet.
They should route outbound traffic through NAT Gateway if they need to reach external services.

### Isolated data subnets

Put these here:
- RDS PostgreSQL
- ElastiCache Redis
- OpenSearch if you add it later

These should not have public IPs.
Only the app security group should be allowed to talk to them.

## ALB vs NLB

Use an Application Load Balancer for the API.

Why ALB fits better here:
- HTTP and HTTPS are native
- path-based routing is easy
- host-based routing is easy
- health checks are simple
- it is the normal choice for FastAPI behind ECS

Use an NLB only if you need one of these:
- static IPs
- non-HTTP TCP traffic
- extremely low-level network requirements
- a service that cannot sit behind HTTP routing

For this project, ALB is the default choice.

## Do You Need API Gateway?

Probably not at the start.

Do not add API Gateway unless you have a concrete reason such as:
- you need an external API management layer
- you want throttling, quotas, or usage plans at the edge
- you want a single front door for multiple backend services
- you need WebSocket or more advanced gateway behavior

For a single FastAPI service behind ECS, ALB is simpler and cheaper to operate.

## ECS Services

Split the application by runtime role.

### API service

Responsibilities:
- serve HTTP requests
- perform auth
- manage booking flow
- talk to DB and Redis
- call mail and payment integrations

Recommended settings:
- desired count at least 2 for availability
- autoscaling enabled
- health check endpoint behind ALB
- no `--reload`
- no debug tooling in production images

### Worker service

Responsibilities:
- send email jobs
- execute reminder scans
- process async tasks that should not block the API

If the task load is small and periodic, EventBridge plus ECS scheduled tasks can replace a long-running beat process.
If you keep Celery beat, run it as a separate single-instance service.

## What To Put In Each Subnet

### Public subnet
- ALB
- NAT Gateway

### Private app subnet
- ECS API tasks
- ECS worker tasks

### Isolated subnet
- RDS
- Redis
- future OpenSearch

## Security Groups

Keep security groups narrow.

- ALB security group: allow inbound 80/443 from the internet
- API security group: allow inbound only from the ALB security group
- Worker security group: no inbound rules needed in most cases
- RDS security group: allow inbound only from API and worker security groups
- Redis security group: allow inbound only from API and worker security groups

## Scaling Strategy

### API scaling

Scale the API service on:
- CPU utilization
- memory utilization
- ALB request count per target

Start with 2 tasks minimum if you care about availability.
Use bigger tasks rather than many tiny ones if your DB-heavy routes are expensive.

### Worker scaling

Scale workers on:
- queue depth if you are using a queue system
- CPU utilization
- memory utilization

If you keep Celery, use a fixed minimum of 1 and scale up based on load.
If you replace Celery with EventBridge-driven tasks, scaling is handled by ECS task launches.

### Database scaling

Start with one RDS instance.
Add read replicas only if you actually need them.
For booking systems, write contention is usually the real problem, so design around transactions and locks first.

### Redis scaling

Use a single primary with replicas unless you have a strong reason to do otherwise.
Keep Redis keys small and expiry-based logic explicit.

## What You Should Think About Early

- Where migrations run
- How secrets are injected into ECS tasks
- How you handle CORS in production
- How session cookies behave behind HTTPS
- How workers retry failed jobs
- How idempotency is enforced for booking flows
- How alarms will notify you when the API or worker degrades
- Whether seat-lock expiry should remain Redis-based or move into a database reservation model

## Deployment Order

1. Build separate Docker images for API and worker.
2. Push images to ECR.
3. Create the VPC, subnets, route tables, and NAT Gateway.
4. Create RDS and Redis in private or isolated subnets.
5. Create the ECS cluster and task definitions.
6. Put the ALB in public subnets.
7. Wire ALB to the API service.
8. Wire secrets and environment variables through ECS task definitions.
9. Add CloudWatch logs and alarms.
10. Add EventBridge schedules or worker autoscaling if needed.

## Build Commands

From the repository root:

```bash
docker build -f deploy/api/Dockerfile -t ticket-booking-api .
docker build -f deploy/worker/Dockerfile -t ticket-booking-worker .
```

For ECR, tag those images with your registry URL and push them separately.

## Notes On This Repository Right Now

- Elasticsearch has been removed for now.
- The API startup path should stay lean.
- Search should remain out of the critical path until you choose to add it back.
- The codebase should be organized around API, worker, and infrastructure boundaries, not around local Docker Compose assumptions.
