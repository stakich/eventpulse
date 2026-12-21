# ADR-0003: uv with a committed lock file

- **Status:** Accepted
- **Date:** 2026-12-20

## Context

Without a lock file, two installations of the same project can resolve different
versions of transitive dependencies, which causes "works on my machine" failures
in CI and production.

## Decision

Manage dependencies and the Python version with uv. Commit `uv.lock`. CI and the
Docker image install with `uv sync --locked`, which fails if the lock file is out
of date with `pyproject.toml`. Development tools live in the `dev` dependency
group.

## Consequences

- Identical dependency versions locally, in Docker and in CI, verified by hashes.
- Contributors must use uv (or export a requirements file) and must update the
  lock file with `uv add` / `uv lock` rather than editing it by hand.
