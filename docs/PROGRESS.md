# Progress

One line per finished prompt.

- P01 (2026-12-24): decisions recorded as ADRs 0001 to 0017.
- P02 (2026-12-24): domain documents written in `docs/domain/`.
- P03 (2026-12-24): monorepo scaffold; `make check` runs format, lint, types and tests for every app.
- P08, rules half (2026-12-24): shared rules in Python and TypeScript with 49 vector files in `packages/rules`; contract generation still to do.
- P08, contracts half (2026-12-24): `packages/contracts` generated from the API with `make contracts`; `make check` fails when it is stale.
- P04 (2026-12-24): CI workflow, secret scan, dependency audit with dated exceptions, pinned-action and stable-version guards, and `docs/runbooks/repo.md`; not yet run on GitHub.
- P16, domain only (2026-12-24): parcel aggregate, legs, custody movements, events and proposed ports, with both reviews' findings fixed; commands, storage and routes wait for the kernel.
- P05 and P06 (2026-12-24): database roles, migrations and private Postgres; shared kernel with keyed idempotency, scope guard, versioned saves, audit, outbox worker with lanes, and runbooks in `docs/runbooks/`; not yet run on GitHub.
- P17, P28 and P32, domain part (2026-12-24): payment, access grant and unlock command state machines with a scripted payment gateway, after deep review; storage, routes and adapters still to do.
- P32 (2026-12-24): locker and device simulator with signed event format 1, shared vectors for Ed25519 and P-256, power-cut and fault scenarios and a reference server.
- Design (2026-12-24): seller and rider screen prompts; payment methods widened to M-Pesa, Airtel Money, bank or PesaLink, and crypto through a provider (ADR 0018).
- P20 (2026-12-24): field app offline event log in signed event format 1 with shared vectors, stop on conflict and resend after a lost answer; not yet run on a phone.
- P16, storage, commands and seller routes (2026-12-24): parcel tables with append-only history, booking, cancel, return request, saved recipients and addresses, paged search and custody timeline; quotes, capacity, locations and names come from stand-ins in local and test only, until the real adapters are connected; phone correction, refusal before dispatch, share link and photos still to do.
