# Architecture

## Current state (end of Phase 1)

```mermaid
flowchart LR
    Client[HTTP client] --> Django[Django + DRF<br/>modular monolith]
    Django --> PG[(PostgreSQL 17)]
    Probe[Monitoring / load balancer] -.-> Health["/health/live<br/>/health/ready"]
    Health -.-> Django
```

EventPulse is a **modular Django monolith** ([ADR-0001](adr/0001-modular-monolith.md)):
one codebase and one deployable application, split into apps under `apps/`.
Modules call each other as Python functions, not over the network.

| App | Responsibility |
|-----|----------------|
| `apps.core` | Health check endpoints; shared infrastructure code |
| `apps.accounts` | Custom `User` model authenticated by email ([ADR-0004](adr/0004-custom-email-user-model.md)) |

Planned apps: `organizations`, `projects` (Phase 2), `ingestion` (Phase 3),
`analytics` (Phases 5–6), `realtime` (Phase 7).

### Layering inside an app

- `views.py` handle HTTP only and stay thin.
- `serializers.py` validate external input.
- `services.py` hold business logic and transactions (introduced when an app
  has real business logic).
- `models.py` use the Django ORM directly; there is no repository layer.

## Target architecture

```mermaid
flowchart LR
    SDK[JS SDK / server SDKs] --> NGINX[Nginx]
    NGINX --> API[Django + DRF]
    API --> PG[(PostgreSQL<br/>tenants, keys, config)]
    API --> REDIS[(Redis<br/>rate limits, cache)]
    API --> KAFKA[[Kafka]]
    KAFKA --> CW[ClickHouse writer]
    KAFKA --> RT[Realtime consumer]
    KAFKA -.failures.-> DLQ[[Dead-letter topic]]
    CW --> CH[(ClickHouse<br/>events)]
    RT --> WS[Django Channels<br/>WebSockets]
    API --> CH
```

PostgreSQL remains the source of truth for users, organizations, projects and
configuration. Kafka, ClickHouse, Redis and Celery are added only when a phase
demonstrates the problem they solve
([ADR-0005](adr/0005-postgresql-first-incremental-infrastructure.md)).
Kafka consumers and Celery workers will be separate processes started from the
same codebase.

## Cross-cutting decisions

### Configuration

All environment-specific values come from environment variables (twelve-factor
style), read by `django-environ` in a single `config/settings.py`. A local
`.env` file is supported for development; real environment variables take
precedence. Defaults are production-safe: `DEBUG` is off and
`DJANGO_SECRET_KEY` and `DATABASE_URL` are required.

### API defaults

Django REST Framework is configured to deny by default: every endpoint requires
an authenticated user unless a view explicitly opts out. The API accepts and
returns JSON only. The authentication method for the management API (session or
JWT) will be decided in Phase 2.

### Health checks

| Endpoint | Checks | Failure means |
|----------|--------|---------------|
| `GET /health/live` | Nothing: the process answers | Restart the process |
| `GET /health/ready` | Database (`SELECT 1`) | Stop routing traffic; do not restart |

Liveness deliberately ignores dependencies: if it checked the database, a
database outage would restart every application instance at once. Responses
never include error details; they are logged instead.

### Time

All timestamps are stored and processed in UTC (`USE_TZ = True`).

### Quality gates

GitHub Actions runs two required checks on every pull request:

- **Lint**: `ruff check`, `ruff format --check`
- **Test**: Django system checks, a missing-migrations check, and pytest
  against a real PostgreSQL 17 service container

Dependencies are installed with `uv sync --locked`, and third-party actions are
pinned to commit SHAs. `main` accepts squash merges from pull requests only.

## Known limitations

- `manage.py check --deploy` reports HTTPS-related warnings (HSTS, SSL
  redirect, secure cookies). They will be addressed when HTTPS is introduced
  (Phase 10).
- The readiness check has no query timeout; a hanging database makes the check
  wait until the caller's own timeout. To be revisited in Phase 8.
- Load balancers that probe by IP address need that host in
  `DJANGO_ALLOWED_HOSTS` (Phase 10).
- Logs are plain text. Structured JSON logging and request IDs are planned for
  the start of Phase 3, when there is real traffic to trace.
- The development `Dockerfile` runs `runserver`; a production image (gunicorn,
  no dev dependencies) is planned for Phase 10.
