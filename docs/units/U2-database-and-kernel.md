# U2: Database baseline and shared kernel (plan P05, then P06)

Branch `feat/p05-p06-kernel`. Owns: `apps/api/`, `apps/worker/`, `docs/runbooks/migrations.md`, `requirements/` (additions), Makefile targets it adds (`db-start`, `db-stop`, `migrate`).

Read first: `docs/IMPLEMENTATION_PLAN.md` prompts P05 and P06 and section 3.6; `docs/domain/invariants.md` rows I07, I43, I61, I70, I71, I74; `docs/domain/model.md` section 10.

Part A (P05):
- Alembic with a constraint naming convention; a declarative base in `app/shared`.
- A pytest fixture that starts a private Postgres 19 cluster (see `docs/units/README.md` rule 4), and `make db-start` / `make db-stop` for a project-local one under `.local/` (git-ignored) so `make migrate` has a target.
- A migration-owner role and an application role with no DDL rights and no `UPDATE` or `DELETE` on append-only tables; a `refuse_mutation` trigger function for those tables.
- Tests: upgrade from empty to head and back one step; models and migrations agree; the app role cannot alter a table; starting the app does not migrate (I74).
- `docs/runbooks/migrations.md`: expand-then-contract rules.

Part B (P06), in `apps/api/app/shared` and `apps/worker`:
- Request context (actor, organisation, request id, clock); injected `Clock`.
- Unit of work that commits state, audit entries and outbox rows together.
- Outbox table and a worker loop that claims with `FOR UPDATE SKIP LOCKED`, retries with capped backoff and jitter under a retry budget, and dead-letters after N attempts.
- Audit envelope; domain and application errors with one HTTP mapping that returns a quotable reference.
- Optimistic versioning with 409; idempotency-key handling for write endpoints; cursor pagination.
- Structured JSON logging with a redaction filter for codes, tokens, phone numbers and tax ids.
- `/health/live` and `/health/ready`.
- A throwaway `note` feature in `app/features/note` that exercises all of it (it is deleted later).
- Tests: outbox row not delivered when the transaction rolls back; a worker killed mid-delivery redelivers; a repeated idempotency key returns the first response and a reused key with a different body is refused; stale version returns 409; a planted code is redacted from logs; cross-organisation read of a note by id is refused; PUT rejects missing fields and PATCH keeps unspecified ones.
- import-linter contracts for the layer rule inside a feature.

Consult: `testing-api-security-with-owasp-top-10`, `testing-api-for-broken-object-level-authorization`, `exploiting-mass-assignment-in-rest-apis`, `exploiting-race-condition-vulnerabilities`, `exploiting-sql-injection-vulnerabilities`.

Not in scope: sign-in, users, roles (P07). Use a stub actor dependency clearly marked as replaced by P07.
