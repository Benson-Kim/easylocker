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
- P09 (2026-12-24): web design system, app shell with permission-driven menus, English and Swahili, security headers and a clickable demo under `/demo` on sample data; not tested on a real phone or with a screen reader.
- P07 (2026-12-24): sign-in by password or phone code, sessions, ten roles with a permission registry, organisations and members, sign-in limits that hold without Redis, and `docs/runbooks/identity.md`; a message provider for codes still to do.
- P20, key safety (2026-12-24): the field app never replaces the key of an existing database, tells a lost pairing from none, sends what a lost key signed and pairs again as a new device, checks and retries signatures, and excludes its data from backup and transfer; not run on a phone, no Keystore module, no server side.
- P16, storage, commands and seller routes (2026-12-24): parcel tables with append-only history, booking, cancel, return request, saved recipients and addresses, paged search and custody timeline; permissions come from identity and only active sellers can book; quotes, capacity, locations and names come from stand-ins in local and test only, until the real adapters are connected; phone correction, refusal before dispatch, share link and photos still to do.
- P13 (2026-12-24): locations with opening hours, point terms, state machine, paged lists and destination search; activation stays closed until contract, compliance and device records exist.
- P14 (2026-12-24): capacity holds that never exceed a point's limit under concurrent reservations, draining, and a worker job that releases expired reservations.
- P15 (2026-12-24): settings registry with effective dates and scopes, rate cards and quotes with a breakdown by payee; admin screens and stored bookings still to do.
- P07, identity fixes (2026-12-24): staff sign in with password and code and never join a seller, wrong guesses slow the guesser instead of locking the account, invitations and registrations have limits, and answers no longer show whether a tax number or email is taken; approving a seller settles its tax number, so that two approved sellers never share one; no message provider, and no route to replace an unreachable seller administrator.
- P16, booking connected (2026-12-24): bookings use the real quotes, capacity and locations in one transaction; operations approve, reject, suspend and reinstate sellers with a reason; staff reads of a seller's data are audited; booking and must-prepay refusals are limited; tested end to end through HTTP. Returns, flagged recipients, rider names and document upload have no source yet, and no location can be activated in a running system.
- P18 (2026-12-25): device pairing and registry, signed event-log sync and the custody applier over the real parcel aggregate, with support decisions and alerts; all simulator scenarios and field recordings run through the real endpoint; custody events take up and free real places in the same transaction; no grants, paper codes, compartments or payments exist yet, so codes and unpaid parcels are refused; the simulator signs its requests and the field app still has to.
