# ADR-0005: PostgreSQL first, infrastructure introduced incrementally

- **Status:** Accepted
- **Date:** 2026-12-20

## Context

The target architecture includes Kafka, ClickHouse, Redis and Celery. Adding them
before they solve a visible problem increases complexity and hides the reasons
they exist, which defeats the learning goal of the project.

## Decision

- The MVP (Phases 1–3) stores everything, including events, in PostgreSQL.
- Each additional technology is introduced in the phase where its problem is
  demonstrated and measured: Kafka (Phase 4), ClickHouse (Phase 5), Redis for
  shared rate limits and the Channels layer (Phase 3 / 7), Celery for auxiliary
  background jobs when one is needed. Celery is never the primary event
  ingestion pipeline.
- Each step is measured against the previous one with load tests
  (V1 → V4, see the roadmap).

## Consequences

- Early phases are simpler to build, run and test.
- Event storage in PostgreSQL is temporary and is not optimised (no
  partitioning); event writes go through a single service function so the
  storage backend can be replaced in one place.
- Some code will be rewritten when ClickHouse arrives; this is accepted as the
  cost of learning by comparison.
