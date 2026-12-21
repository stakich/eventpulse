# ADR-0007: Shared-schema multi-tenancy

- Status: Accepted
- Date: 2026-12-21

## Context

Many organizations (tenants) use one EventPulse installation. Their data must
never be visible to each other. Options: a database per tenant, a PostgreSQL
schema per tenant (django-tenants), or shared tables with an organization
foreign key.

## Decision

Use shared tables. Every tenant-owned row belongs to an `Organization`, directly
or through its parent (`Project.organization`, `ApiKey.project`). People get
access only through a `Membership` (user, organization, role).

- Organizations use UUID primary keys, so ids in URLs cannot be guessed.
- Every query for tenant data starts from the current user's memberships.
- Objects of another organization return 404, not 403, so their existence is
  not revealed.
- Every API endpoint has a tenant isolation test.

## Consequences

- One schema, one migration run, one connection pool; simple to operate.
- A forgotten filter leaks data across tenants; tests are the safety net.
- One large tenant can slow down others (noisy neighbour); per-tenant backup
  and deletion need explicit queries.
- A big tenant can later be moved to its own database if really needed.
