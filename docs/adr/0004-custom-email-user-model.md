# ADR-0004: Custom user model with email login

- **Status:** Accepted
- **Date:** 2026-12-20

## Context

Users log in with their email address. Django's built-in `User` logs in with a
username and does not require unique emails. `AUTH_USER_MODEL` must be set
before the first migration; changing it later requires a complex manual data
migration. Emails differing only in letter case must not create two accounts.

## Decision

- Define `accounts.User` by subclassing `AbstractUser`, removing `username` and
  using a unique `email` as `USERNAME_FIELD`. `AbstractBaseUser` was rejected
  because it would re-implement fields and admin integration for no benefit.
- Store emails in lowercase: the manager and `clean()` normalise them, a
  database `CHECK (email = lower(email))` constraint rejects anything else, and
  login lowercases the input. Together with the unique constraint this gives
  case-insensitive uniqueness enforced by the database, using a single index.
- Set `AUTH_USER_MODEL` before running any migration.

## Consequences

- Case-insensitive uniqueness holds even for writes that bypass the model
  (for example `QuerySet.update()`).
- Local parts of emails are treated as case-insensitive, which matches common
  providers but not the strict RFC.
- Admin registration for the custom model is deferred until it is needed.
