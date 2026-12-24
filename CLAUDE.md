# EasyLocker

Parcel booking, custody and delivery for sellers, carriers, pickup points and lockers. Kenya first.

Read `docs/domain/` before changing a feature: `model.md`, `custody.md`, `state-machines.md`, `invariants.md`, `degraded-modes.md`, `glossary.md`. Decisions are in `docs/adr/`. The build sequence is `docs/IMPLEMENTATION_PLAN.md`.

## Layout

```
apps/api          FastAPI, SQLAlchemy 2, Alembic. Vertical slices in app/features, shared kernel in app/shared
apps/worker       Outbox delivery and scheduled jobs
apps/web          Next.js App Router. Ant Design, customised through theme tokens
apps/field        Expo, Android. Offline-first event log
apps/ussd         USSD gateway adapter
apps/device-sim   Locker and field-device simulator
packages/contracts  Types generated from the API's OpenAPI document
packages/rules      Pure rules in Python and TypeScript, proved by shared JSON vectors in vectors/
infra             Compose file and service checks
firmware          Locker controller
```

## Commands

- `make install` installs from the lockfiles.
- `make up` checks that Postgres and Redis from `.env` are reachable. Services run natively on development machines; `make up-docker` is the container alternative.
- `make db-start` and `make db-stop` run a private local Postgres for development and tests.
- `make check` runs format, lint, types, import rules and tests for every app. It must pass before work is called done.
- `make migrate` is the only way migrations run. Startup never migrates.

## Layer rule

Inside a feature: `router → commands/queries → domain`, and `adapters` implement `ports`. Domain imports no framework and no infrastructure. `app.shared` never imports a feature. Features do not import each other's internals; they talk through commands, queries or outbox events. Status changes only through aggregate methods. import-linter enforces this in `make check`; add a contract when you add a boundary.

Channels (web, field app, SMS, USSD, locker keypad) are adapters over the same commands and hold no business rules.

## Cross-cutting rules

- Every write carries a client-generated idempotency key, stored with the pending record on the device.
- Notifications, provider calls and unlock commands leave through the outbox after commit.
- Every outbound call has a timeout. Retries happen at one layer only, with backoff, jitter and a budget.
- "Unknown" outcomes are states with an owner, a resolving query and a deadline.
- Device time is recorded, never trusted; the server orders by device sequence and its own receipt time.
- Messages never contain payment links. Codes, tokens and tax ids never reach logs.
- Every list is paged in SQL. Every request has an id and errors return a quotable reference.
- Authorisation is a policy object per feature; ownership is checked on every read and write by id.
- Migrations are a deploy step, compatible with the previous release. Device releases go out in rings.
- A rule shared by more than one runtime lives in `packages/rules` with vectors. Never reimplement one locally.

## Dependencies

- Latest stable releases only; no alpha, beta, release-candidate or nightly versions.
- Everything is pinned: `requirements/dev.txt` with hashes, `package-lock.json` with exact versions.
- npm install scripts are off (`.npmrc`). Workspace packages resolve from local paths, never from a registry.
- TypeScript is held at 6.0.x until typescript-eslint supports 7.

## Code style

- No comments unless the code cannot say it. Never plan ids in code or comments.
- Clocks are injected. No test depends on the real date.

## Branches

Feature branches `feat/pNN-<slug>` from `develop`; `release` is cut from `develop`; `main` is what is deployed. No commits or pushes unless the owner asks, and no AI attribution trailers.

## Security testing

Offensive checks run against localhost or a throwaway environment only.

## Close-out

At the end of every prompt: run `make check` and paste the result; list the invariants and chaos rows the change now tests; state which engineering-standards attributes and secure-coding checks were applied and any gap left on purpose; add one line to `docs/PROGRESS.md`.
