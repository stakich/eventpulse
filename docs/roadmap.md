# Roadmap

EventPulse is built in phases. Each phase is split into small tasks, and each
task is one pull request.

| Phase | Goal | Status |
|-------|------|--------|
| 1 | Project foundation | ✅ Done |
| 2 | Authentication and multi-tenancy | Next |
| 3 | Event ingestion API (PostgreSQL storage) + baseline load test | Planned |
| 4 | Apache Kafka integration | Planned |
| 5 | ClickHouse integration | Planned |
| 6 | Analytics API | Planned |
| 7 | Real-time dashboard (Django Channels) | Planned |
| 8 | Reliability and observability | Planned |
| 9 | Performance and scalability | Planned |
| 10 | Deployment (AWS, Terraform) | Planned |

## Phase 1 – Project foundation ✅

| Task | Result |
|------|--------|
| 1.1 | Git, `.gitignore`, uv, `pyproject.toml`, Ruff |
| 1.2 | Django skeleton with environment-based settings |
| 1.3 | PostgreSQL 17, Dockerfile and Docker Compose |
| 1.4 | pytest and pytest-django against real PostgreSQL |
| 1.5 | Custom email-based `User` model, created before the first migration |
| 1.6 | Django REST Framework with deny-by-default, JSON-only settings |
| 1.7 | `/health/live` and `/health/ready` |
| 1.8 | **Moved to the start of Phase 3** (see below) |
| 1.9 | GitHub Actions CI and protected `main` branch (**done before 1.6**) |
| 1.10 | README, architecture documentation, roadmap and ADRs |

Changes to the original plan:

- **CI moved earlier.** Branch protection is only meaningful with required
  checks, so CI (1.9) was built before 1.6. Every later task went through it.
- **Structured logging and request IDs moved to Phase 3.** With a single local
  server and no traffic they solve no visible problem yet. They become valuable
  with concurrent event ingestion (Phase 3) and multi-process pipelines
  (Phase 4).

## Next phases

- **Phase 2:** organizations, memberships and roles, projects, project API keys
  (public tracking, server ingestion, analytics read) with revocation, a
  permission matrix and tenant isolation tests. Decide the management API
  authentication method (session or JWT) and record it as an ADR.
- **Phase 3:** structured logging and request IDs; single and batch event
  ingestion with validation, schema versioning, database-enforced idempotency on
  `(project_id, event_id)`, rate limiting, project quotas and payload limits;
  then a baseline load test (V1: Django → PostgreSQL).
- **Phases 4–5:** Kafka and ClickHouse, measured against the baseline
  (V2: Django → Kafka → PostgreSQL, V3: Django → Kafka → ClickHouse,
  V4: horizontally scaled). Benchmarks are recorded only from real measurements.
