# ADR-0001: Modular monolith

- **Status:** Accepted
- **Date:** 2026-12-20

## Context

EventPulse will eventually stream events through Kafka into ClickHouse, which
suggests separate services. The project is built by one developer, the domain
boundaries are not proven yet, and every network boundary adds deployment,
testing and failure-handling cost.

## Decision

Build a single Django application split into apps under `apps/`. Modules call
each other in-process. Work that must run outside the request cycle (Kafka
consumers, Celery workers) runs as separate processes started from the same
codebase.

## Consequences

- One repository, one test suite, one deployment; refactoring across modules is
  cheap.
- Module boundaries are enforced by convention, not by the network, so they need
  discipline in code review.
- A module can be extracted into a service later if a concrete scaling or
  ownership need appears.
