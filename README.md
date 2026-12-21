# EventPulse

A multi-tenant, real-time product analytics platform, inspired by Mixpanel,
Amplitude and PostHog. Developers register projects, send application events
(`page_view`, `purchase_completed`, ...) and analyse user behaviour in near
real time.

> **Status:** Phase 1 (project foundation) is complete. See the
> [roadmap](docs/roadmap.md).

EventPulse is a learning project. It is built incrementally, one small feature
at a time, and every significant decision is documented with its reasoning in
[Architecture Decision Records](docs/adr/).

## Tech stack

| Area | Now | Planned |
|------|-----|---------|
| Language | Python 3.13 | |
| Web framework | Django 5.2 LTS, Django REST Framework 3.18 | Django Channels |
| Database | PostgreSQL 17 | ClickHouse (analytics) |
| Streaming | | Apache Kafka (KRaft) |
| Cache / background jobs | | Redis, Celery |
| Tooling | uv, Ruff, pytest, Docker Compose, GitHub Actions | Prometheus, Grafana, OpenTelemetry, Locust, Terraform, AWS |

Technologies are introduced only when they solve a demonstrated problem
([ADR-0005](docs/adr/0005-postgresql-first-incremental-infrastructure.md)).

## Getting started

Requirements: [uv](https://docs.astral.sh/uv/), Docker with Docker Compose.

```bash
git clone https://github.com/stakich/eventpulse.git
cd eventpulse
cp .env.example .env              # then set DJANGO_SECRET_KEY (command inside)
uv sync                           # installs Python 3.13 and all dependencies
docker compose up -d db           # PostgreSQL 17 on localhost:5436
uv run python manage.py migrate
uv run python manage.py runserver 8001
```

Check that it works:

```bash
curl localhost:8001/health/live    # {"status": "ok"}
curl localhost:8001/health/ready   # {"status": "ok", "checks": {"database": "ok"}}
```

To run everything in Docker instead: `docker compose up` (Django on
`localhost:8001`). Host ports are configurable in `.env`.

## Development

```bash
uv run pytest                     # tests (needs the database container)
uv run ruff check .               # lint
uv run ruff format .              # format
uv run python manage.py makemigrations --check --dry-run
```

Every pull request runs lint and tests in GitHub Actions. The `main` branch is
protected: changes arrive through pull requests only, and both checks must pass
before a squash merge.

## Project layout

```
config/            Django settings and root URL configuration
apps/core/         Health check endpoints
apps/accounts/     Custom user model (email login)
tests/             Project-wide infrastructure tests
docs/              Architecture, roadmap and decision records
```

## Documentation

- [Architecture](docs/architecture.md)
- [Roadmap](docs/roadmap.md)
- [Architecture Decision Records](docs/adr/)
