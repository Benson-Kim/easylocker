# U2 review: correctness and reliability (by running it)

Reviewed commit `ac5f63c` on `feat/p05-p06-kernel` (the branch tip when I started and when I last checked). All runs were done in a scratch copy made with `git archive`. I changed no tracked file in the worktree and made no commits.

## Verdict: merge after fixes

The kernel does what it claims on the paths the tests cover. The transaction, outbox, idempotency, versioning and migration behaviour all held up when I broke it and when I probed it. The fixes below are gaps in proof and in operations, not data-integrity bugs. Two of them (H1, H2) should land before the worker is used for anything real.

## What I ran

| Step | Command | Result |
|---|---|---|
| 1 | `make install` | OK, 5m12s. npm warns `hookified@3.3.1` wants Node >=22.18; this machine has 22.14. |
| 1 | `make check`, twice | Both passed. 192 Python tests plus 4 JS tests. 2:31 then 1:37 wall time. 7 import-linter contracts kept. One DeprecationWarning from FastAPI/opentelemetry, not from this code. |
| 1 | Order dependence: whole suite reversed, and shuffled with two seeds | All passed. No order dependence found. |
| 1 | Flakiness | Not reproduced on a clean tree. Under 3 parallel suites plus other sessions, 3 worker tests (`exhausted_budget`, `parallel_workers`, a note test) failed once, in one mutation run only. I did not capture the cause. A later single run of the worker and API tests on a clean tree, with nothing else of mine running, had no failures other than the sigterm test, which my harness breaks (it starts `python -m worker` with an empty environment). So the failures look load-related, not logic. Treat as unproven; a CI run on a busy runner would settle it. |
| 1 | Real clock and fixed port | Tests use `FrozenClock`. The only real-clock test is the worker SIGTERM test, which runs a subprocess with `SystemClock` and a 2020 `available_at`. The test cluster uses port 54390 only as a socket file name inside a temp dir; `listen_addresses` is empty, so there is no TCP port to clash. |
| 1 | Cluster cleanup | Normal end and SIGINT: cluster stopped, temp dir removed. SIGTERM and SIGKILL of pytest: **the Postgres server and its temp dir are left behind** (see M3). I stopped the ones I created. |
| 4 | Migrations: empty to head, `downgrade -1`, upgrade, `alembic check`, downgrade to base, double upgrade | All OK. `alembic check` reports no drift. |
| 4 | `make db-start` twice, `make migrate`, `make db-stop` twice | Idempotent. Nothing left running afterwards. `make migrate` runs as `easylocker_owner`; `DATABASE_URL` is `easylocker_app`. Tables are owned by the owner role. |
| 4 | App role abilities | Refused: create/alter/drop table, create function/schema/temp table, update/delete/truncate on `audit_entry`, drop trigger, disable trigger, write to `alembic_version`. Allowed: read and write on `outbox`, `idempotency_record`, `note`. |
| 8 | Clock use | Only `shared/clock.py` calls `datetime.now`. `middleware.py` uses `perf_counter` for durations only. All timestamps are timezone-aware UTC and columns are `timestamptz`. Cursors without a timezone are refused. |
| 10 | Planted imports | See table below. All 6 plants were caught. |

### Import-linter plants (copy, all caught)

| Planted | Contract that failed |
|---|---|
| `import sqlalchemy` in a feature's domain | domain/policy/ports/commands have no infrastructure |
| domain imports its own adapters | layer rule and the no-infrastructure contract |
| `app.shared.outbox` imports a feature | shared kernel does not import features |
| router imports adapters | routers go through wiring |
| queries import fastapi | queries and adapters know no HTTP |
| worker imports `app.main` | worker does not import the web app |

## Mutation table

Each mutation was applied to a copy and the full suite run. The sigterm worker test fails in every row in my harness because it starts `python -m worker` with an empty environment and needs the editable install; I ignore it in the "caught by" column.

| Mutation | Caught? | By |
|---|---|---|
| Outbox row committed outside the unit of work | Yes | `test_rollback_sends_nothing`, `test_nothing_is_visible_before_the_commit`, and 40+ others |
| Audit row committed outside the unit of work | Yes | 43 tests |
| Unit of work does not commit | Yes | 46 tests |
| Claim without `SKIP LOCKED` | **No** | Nothing. See H1. |
| No lease expiry (no redelivery after kill) | Yes | `test_a_worker_killed_mid_delivery_redelivers`, `..._outlived_its_lease...`, `..._keeps_killing_workers_is_buried` |
| Settle ignores attempt number | Yes | `test_a_worker_that_outlived_its_lease_changes_nothing` |
| Backoff cap removed | Yes | two `test_retry` cases |
| Idempotency body comparison removed | Yes | `test_a_reused_key_with_a_different_body_is_refused` and 2 more |
| Version check removed in the domain only | No (equivalent) | The SQL `WHERE version = ...` still returns 409. Defence in depth. |
| Version check removed in SQL only | Yes | the two parallel-edit tests |
| Version check removed in both | Not run separately; each half is covered alone | |
| Redaction filter removed | Yes | `test_a_planted_code_is_redacted_from_logs` and 2 more |
| Organisation filter removed from find-by-id only | No (equivalent) | `NotePolicy` still returns not-found. |
| Organisation filter and the policy check both removed | Yes | four `test_other_organisation_is_refused_by_id` cases |
| Organisation filter removed from the list query | Yes | two tests |
| Cursor tie-break on id removed | Yes | `test_pages_cover_every_note_once_newest_first` |
| Page limit unbounded | Yes | `test_page_size_is_bounded[101]` |
| `/health/ready` always OK | Yes | two tests |
| Startup runs a migration (visible, error not hidden) | Yes | `test_app_start_does_not_migrate` and 2 readiness tests |
| Startup runs a migration inside `try/except: pass`, imported as `from alembic import command` | **No** | See M2. |

## Findings

### High

**H1. Nothing proves `FOR UPDATE SKIP LOCKED`, and the brief names it.** `apps/worker/worker/delivery.py:114`. I replaced `.with_for_update(skip_locked=True)` with `.with_for_update()` and the whole suite still passed. The lease (`claimed_until`) already keeps workers off each other's rows, so correctness is not lost, but without `SKIP LOCKED` a worker waits on any row another transaction has locked (an operator's `SELECT ... FOR UPDATE`, a long settle) and then hits the 2-second `lock_timeout`. `test_parallel_workers_share_rows_without_overlap` only checks that nothing is delivered twice. Fix: add a test that holds `SELECT ... FOR UPDATE` on the oldest due row in an open transaction and asserts `deliver_next()` delivers the second row at once.

**H2. The handler timeout is only a hint, and there is no operator path for dead rows.** `delivery.py:133`. The timeout is passed to the handler and never enforced. I ran a handler that sleeps 6s with a 1s timeout and a 2s lease: it kept running, a second worker took the row at 3s and delivered it, then the first worker's settle was ignored (`outbox.claim_lost`). That outcome is safe, but a hung handler holds its worker forever, and the duplicate is real. Separately, a dead-lettered row (`dead = true`) has no documented way back. There is no runbook, no make target and no query that lists dead rows. The brief asks how an operator replays. Fix: run handlers under an enforced deadline (thread plus abandon, or require handlers to use the timeout and test it with a hanging fake); add a short `docs/runbooks/outbox.md` with the list query, the replay statement (`UPDATE outbox SET dead=false, attempts=0, available_at=now(), last_error=NULL WHERE id=...`) and a test that runs that statement and sees the row delivered.

### Medium

**M1. The delivery contract is one docstring.** The contract is "at least once, handler passes `Message.id` as the dedupe key" (`delivery.py:24`). It is not in any runbook or ADR. Probes: two workers draining 300 rows delivered each exactly once with no duplicates; if the handler succeeds and marking the row done then fails (I forced an `OperationalError` in settle), the row is delivered a second time after the lease. That is the documented at-least-once behaviour, but consumers need to be told. Fix: put it in the outbox runbook.

**M2. The "startup never migrates" proof can be bypassed.** `apps/api/tests/test_migrations.py:185` greps for the text `alembic.command`, so `from alembic import command` passes it. The behavioural test only fails if the migration attempt raises as the app role. A startup that tries the migration inside `try/except` passes both (mutation above). In production, where `MIGRATION_DATABASE_URL` might be present, a real attempt would succeed. Fix: parse imports with `ast` and refuse any `alembic` import under `app/`, and refuse `MigrationSettings` use under `app/`.

**M3. A killed test run leaves a Postgres server and a temp dir behind.** `devdb/fixtures.py:30`. Cleanup relies on the fixture's `finally`. SIGINT is fine; SIGTERM and SIGKILL of pytest (CI timeout, `kill`, the app being shut down) leave a running cluster with a random temp dir each time. I reproduced both. Fix: start the server with a watchdog (a small parent-death check, or `pg_ctl` plus a `trap`-style wrapper), and add a startup sweep that stops stale `el-pg-*` clusters whose owning pid is gone.

**M4. Retry window can dead-letter rows that a newer worker would handle.** `retry.py` plus `delivery.py:129`. An unknown topic counts attempts. With 8 attempts and 2s base the row is buried in roughly 3 to 4 minutes (delays 2, 4, 8, 16, 32, 64, 128 seconds, half of each randomised). During a rolling deploy where only old workers run, a new topic could be dead-lettered. The test `test_an_unknown_topic_is_retried_so_a_newer_worker_can_take_it` only checks the first retry. Fix: do not count attempts for `NoHandler`, or hold such rows for a longer fixed delay.

**M5. Nested `unit_of_work` breaks "commit together".** `uow.py:20`. Opening a second unit of work inside the first makes a second session and transaction. I enqueued `outer`, opened an inner unit of work that enqueued `inner`, then raised in the outer: `inner` was committed, `outer` rolled back. Nothing prevents this. Fix: make the unit of work non-reentrant (a contextvar guard that raises) and test it.

**M6. No request body size limit.** `dependencies.py:191`. `write_gate` reads and hashes the whole body before validation. A 50 MB POST was fully buffered and then refused with 422 after 2.1s, not 413. Fix: cap body size in the middleware (or require the proxy to) and return 413.

### Low

- **L1. Slow first request turns its duplicate into 503.** With work that takes 3s, two parallel requests with one key gave one 201 and one 503 `unavailable` (the second waits on the unique index and hits `lock_timeout=2s`). Safe, since a retry with the same key replays. For work under 2s the second request waited and replayed (`Idempotency-Replayed: true`). Document it.
- **L2. `/health/ready` reports `unreachable` when the pool is exhausted, after 5s.** With all 15 connections held, ready answered 503 after 5.01s, and `GET /notes` also took 5s to return 503. With the database down it answers 503 in 0.01s; `/health/live` stays 200; writes return 503 with `Retry-After: 2`; after restart ready returns 200. Redis is configured in `Settings` but `/health/ready` never checks it, so it cannot report Redis down. A probe with a 1s timeout will flap under load.
- **L3. `REQUIRED_REVISION` is a hard-coded `3`** (`schema_revision.py:5`) and `int(revision)` throws on a non-numeric id. A test pins the value to the newest migration, which covers the first part.
- **L4. Worker outage logging:** during an 8-second database outage the worker logged one full-traceback error per second and recovered 1.1s after the database returned. No backoff on the outage loop. SIGTERM exit took 0.55s and returned 0.
- **L5. Done outbox rows are never purged;** the table grows without bound.
- **L6. No lint rule bans real clocks.** `ruff.toml` selects no `DTZ` rules, and there is no architecture test for it. Nothing breaks today (see step 8).
- **L7. SIGTERM test can hang:** `readline()` in `test_delivery.py` has no timeout if the worker prints nothing.
- **L8. NOT NULL constraints have Postgres default names** (`note_title_not_null`) and are outside the naming convention. Everything else (pk, uq, ck, ix) follows it, checked in the catalogue.
- **L9. `.local/db.env` URLs use `postgresql+psycopg://`,** which `psql` rejects. Not a bug, but worth a note in the runbook.
- **L10. Redaction** removes any standalone 4 to 8 digit string from text logs, so it over-redacts; that is the safe direction.

## Verified working (no finding)

- Rollback sends nothing; nothing is visible before commit; state, audit and outbox commit together in one unit of work.
- Idempotency: the claim and the stored response are in the caller's transaction, so a crash after commit and before the response replays the first answer (checked: stored row has status 201 and replay returned the same body). A different caller, route, or body with the same key is refused. A failed write leaves the key usable.
- Versioning returns 409; PUT needs every field; PATCH keeps the rest.
- Pagination: ties broken by id; a note inserted after page 1 with the same timestamp does not duplicate or break later pages; `limit` 0 and 101 and non-numeric give 422; bad cursors give 422 `invalid_cursor`; 201-character cursors refused.
- Worker: two workers, no duplicates; a poison or unknown-topic row does not block good rows; killed worker redelivers after the lease; a row that keeps killing workers is buried as `LeaseExpired`; stale worker cannot settle a newer claim.
- Backoff values: base 2s, doubling, capped at 5 minutes, half fixed and half random jitter, 8 attempts, retry budget 60 per minute per process with first attempts free. Ordering is by `available_at, id`; there is no ordering guarantee across workers or after a retry.
- Serialisation failures, deadlocks and lock timeouts map to 503 with `Retry-After`.

## What I could not check

- Whether SQLSTATE 40001 or 40P01 actually occur here: the default isolation level is READ COMMITTED and I did not force a deadlock.
- A true crash between handler success and the settle commit in a separate process (I simulated the settle failing in-process).
- Redis behaviour, because nothing in U2 uses it.
- `make check` on the later branch work; I reviewed `ac5f63c` only. The worktree now has uncommitted edits from other sessions that I did not review.
- The flake I saw once under load (see step 1).
- The `npm` side beyond `make check`'s JS tests passing.

## Process note, to be fair about the rules

While checking `make migrate`, I ran `psql` with a `postgresql+psycopg://` URL it could not parse. It fell back to the default socket and tried to connect to the **system cluster on port 5432** as the OS user. The server rejected the login (`role "shelly" does not exist`), so no data was read or changed, but it was a connection attempt to a forbidden cluster. I did not repeat it; every later database call used my own scratch clusters.

I also lost my first set of results and probe scripts when the app restarted mid-run (the scratch folder was wiped). I redid the install-independent work (mutations, import plants) against a fresh `git archive` of `ac5f63c`. The probe scripts for steps 3 to 9 were not re-created, so the probe numbers above are from the first run and not reproducible from files.
