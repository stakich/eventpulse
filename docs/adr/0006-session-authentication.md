# ADR-0006: Session authentication for people

- Status: Accepted
- Date: 2026-12-21

## Context

People need to log in to manage organizations, projects and API keys. The
dashboard (Phase 7) will be served by the same Django application, on the same
domain, and will use WebSockets through Django Channels. The options were
Django sessions and JWT (djangorestframework-simplejwt).

## Decision

Use Django's session authentication with CSRF protection.

- `register`, `login`, `logout`, `me` and `csrf` endpoints under `/api/v1/auth/`.
- The session cookie is `HttpOnly`; JavaScript cannot read it.
- Clients fetch a CSRF cookie and send it back in the `X-CSRFToken` header.
- `register` and `login` are explicitly `csrf_protect`ed, because DRF only
  enforces CSRF for already authenticated users (login CSRF).
- Programs (SDKs, servers) never use sessions; they use API keys (ADR-0008).

## Consequences

- No new dependency; logout and account deactivation take effect immediately.
- An XSS bug cannot steal the session, unlike a JWT stored in `localStorage`.
- Channels' `AuthMiddlewareStack` authenticates WebSockets with the same cookie.
- Every unsafe request needs a CSRF token; clients on another domain or mobile
  apps would need JWT added as a second authentication class.
- `SESSION_COOKIE_SECURE`/`CSRF_COOKIE_SECURE` must be enabled with HTTPS
  (Phase 10).
- Login and registration are not rate limited yet (Phase 3, together with
  API rate limits). Email confirmation is deferred.
