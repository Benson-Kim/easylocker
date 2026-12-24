# Progress

One line per finished prompt.

- P01 (2026-12-24): decisions recorded as ADRs 0001 to 0017.
- P02 (2026-12-24): domain documents written in `docs/domain/`.
- P03 (2026-12-24): monorepo scaffold; `make check` runs format, lint, types and tests for every app.
- P08, rules half (2026-12-24): shared rules in Python and TypeScript with 49 vector files in `packages/rules`; contract generation still to do.
- P08, contracts half (2026-12-24): `packages/contracts` generated from the API with `make contracts`; `make check` fails when it is stale.
- P04 (2026-12-24): CI workflow, secret scan, dependency audit with dated exceptions, pinned-action and stable-version guards, and `docs/runbooks/repo.md`; not yet run on GitHub.
- P05 and P06 (2026-12-24): database roles, migrations and private Postgres; shared kernel with keyed idempotency, scope guard, versioned saves, audit, outbox worker with lanes, and runbooks in `docs/runbooks/`; not yet run on GitHub.
- P17, P28 and P32, domain part (2026-12-24): payment, access grant and unlock command state machines with a scripted payment gateway, after deep review; storage, routes and adapters still to do.
- P07 (2026-12-24): sign-in by password or phone code, sessions, ten roles with a permission registry, organisations and members, sign-in limits that hold without Redis, and `docs/runbooks/identity.md`; a message provider for codes still to do.
