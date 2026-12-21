# ADR-0002: Python 3.13 and Django 5.2 LTS

- **Status:** Accepted
- **Date:** 2026-12-20

## Context

In December 2026 the newest Django release was 6.1. Several libraries this
project depends on or plans to use (pytest-django 4.14, django-environ 0.14,
Channels 4.3) declared support up to Django 6.0 only. gunicorn declared support
up to Python 3.13.

## Decision

Use Python 3.13 and Django 5.2 LTS (supported until April 2028), with Django
REST Framework 3.18. Pin upper bounds in `pyproject.toml` (for example
`django>=5.2,<5.3`).

## Consequences

- Every planned dependency officially supports the chosen versions.
- Newer Django features are unavailable until an upgrade, planned for the next
  LTS (6.2) once the ecosystem supports it.
