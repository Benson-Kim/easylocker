# U2 database baseline and shared kernel: deep design review

Reviewed: branch `feat/p05-p06-kernel`, commits 9b8d878 and ac5f63c, against `docs/implementation-plan`. Date: 2026-12-24.

Paths: "shared/" is `apps/api/app/shared/`, "note/" is `apps/api/app/features/note/`, "devdb/" is `apps/api/devdb/`, "worker/" is `apps/worker/worker/`. "Reproduced" means I ran it in a throwaway copy. "By reading" means I did not.

## Verdict

**Merge after fixes.** What is built is careful, small and well tested, and nearly every line of the brief is met. The gaps are in the shapes. The kernel fits one case very well: a signed-in person edits one record over JSON. The features that matter most here (sign-in, device sync, provider callbacks, provider calls from the worker) do not fit that case, and each would have to work round the kernel.

The main problems:

1. Only a signed-in person can write (H1).
2. A refused command cannot keep anything, so wrong-code counters are lost (H2).
3. An outbox handler has no way to use the database, and a topic has only one handler (H3).
4. A provider outage of about four minutes turns waiting messages into dead letters, and nothing can revive them (H4).
5. Events for one parcel can be delivered out of order (H5).
6. One slow provider blocks every other message (H6).
7. The worker cannot run a feature's commands (H7).
8. Constraint errors write whole rows, with names and addresses, to the log (H8).

Suggested path: fix H8 and the small items M1 to M4 on this branch. H1 to H7 may land on this branch or as a second kernel unit, but P07 should not start before they do. There is no production data yet, so column changes are cheap now.

## Checks run

| Check | Result |
|---|---|
| `make check-py` on the unit | Pass: format, lint, mypy strict, 7 import contracts, 192 tests |
| U2 + `feat/p04-ci` + `feat/p08-rules` merged in a copy, same Python checks | Pass after one `Makefile` conflict: 162 API, 27 worker, 270 other tests |
| CI's secret scan (gitleaks, U1 configuration) on the merged copy | Pass: no leaks in commits or files |
| JavaScript checks | Not run; the unit changes no JavaScript |

## Ratings

| Attribute | Rating | Why |
|---|---|---|
| Integrity | 7/10 | Append-only, versioning and schema agreement are enforced by the database and tested. No event ordering, no tenant rule beyond discipline |
| Reliability | 5/10 | Claim, lease and crash recovery are right. Short retry window, one lane, no timeout enforcement |
| Extensibility | 5/10 | New HTTP edit features are easy. New actors, consumers and channels are not |
| Operability | 5/10 | Good logs and readiness. No queue lag, no worker health, no dead-letter tool |
| Scalability | 6/10 | Paged queries and good indexes. Outbox never shrinks; the idempotency purge has a low ceiling |
| Maintainability | 8/10 | Clear, small modules and strong tests. The kernel's proof is tied to a feature about to be deleted |
| SOLID and layers | 7/10 | Clean slice. Composition is tied to HTTP |
| DRY | 8/10 | One error map, one write path, one grant helper |
| Tell-Don't-Ask | 8/10 | The aggregate owns its transitions. The policy is not really the decision maker |
| Safety | 6/10 | Conservative defaults. Dead messages have no recovery path |
| Security (design only) | 6/10 | Strong role split. Row values in logs; stored bodies unguarded |

## 1. Requirements

### Part A, P05

| Item | Status | Evidence |
|---|---|---|
| Naming convention, declarative base | Met | `shared/database.py:8-24`; names compared to the letter in `test_constraints_and_indexes_agree_to_the_letter` |
| Private Postgres 19 fixture | Met | `devdb/fixtures.py:29-45`; socket only, random passwords |
| `make db-start`, `db-stop` | Met | `devdb/local.py`; refuses ports 5432 to 5434 |
| Owner and application roles | Met | `provision/roles.sql`; ten forbidden statements tested |
| No update or delete on append-only tables, plus trigger | Met | `shared/table_access.py:10-15`. The helper cannot serve `device_event` (M5) |
| Upgrade, back one step, agreement | Met | `test_migrations.py`; also goes back to base |
| Startup never migrates (I74) | Met | `test_app_start_does_not_migrate` |
| Runbook | Met, with gaps | Section 8 |
| CI proves all of it | Not met yet | The CI job lacks the binaries the fixture needs (H9) |

### Part B, P06

| Item | Status | Evidence |
|---|---|---|
| Request context and clock | Partly | Present, but only a user in an organisation can be an actor (H1) |
| Unit of work | Met | `shared/uow.py`; `test_rollback_sends_nothing` |
| Outbox and worker loop | Partly | `SKIP LOCKED`, backoff, jitter, budget and dead letters exist. See H3 to H6 |
| Audit envelope | Partly | Present; no actor kind, no request index (M6) |
| One error mapping with a reference | Met | `shared/http/errors.py`; every constraint error becomes a 409 (M4) |
| Versioning with 409 | Met | Domain check and conditional update; `test_parallel_edits_have_one_winner` |
| Idempotency for write endpoints | Partly | Correct under races. Not usable without a signed-in person, or for uploads (H1, M7) |
| Cursor pagination | Met | `shared/pagination.py` |
| JSON logs with redaction | Partly | Row values pass through (H8) |
| Live and ready | Met for the API | None for the worker (M8) |
| Throwaway `note` feature | Met | Its removal takes the kernel's tests with it (M9) |
| All listed tests | Met | Each one found and passing |
| Import contracts | Met, with holes | M10 |

Invariants: I43, I61, I70, I71 and I74 have their named tests. I07 is proved for a sample table and `audit_entry`.

## 2. Three features walked through the kernel

### (a) The custody applier

| Need | What the kernel gives | Result |
|---|---|---|
| State, history and outbox in one transaction | `unit_of_work` | Fits |
| Row lock on the parcel | The adapter can use `with_for_update` through the session | Fits, but the sample only shows unlocked reads |
| Once per `(device_id, sequence)` | A unique index in the feature's own table | Fits. The idempotency store is the wrong tool and is not needed (section 5) |
| One bad event does not lose the batch | One `unit_of_work` per event | Fits, if the upload route avoids `WriteGate`, which today's route test forbids (H1) |
| The acting party is a device | `Actor` needs a user and an organisation | Does not fit (H1) |
| Applier in `apps/worker` runs the parcel's commands | Import contract refuses the feature's wiring | Does not fit (H7) |
| Store a refused event and answer "refused" | Any error rolls everything back | Must be worked round (H2) |
| Update `applied_state` on an append-only table | The trigger refuses, even through a dedicated function | Does not fit (M5) |
| Re-judge `PENDING` events, 48-hour window | `available_at` can schedule a check; there is no job runner | Partly |
| Effects in custody order | None | Does not fit (H5) |

### (b) An M-Pesa payment

| Need | What the kernel gives | Result |
|---|---|---|
| Intent and prompt request committed together | Unit of work and outbox | Fits |
| Callback from the provider | No idempotency header and no person | Does not fit (H1) |
| Callback applied once | Unique index on the provider event | Fits |
| Handler records `UNKNOWN` after a timeout | Handler gets a message and a timeout, nothing else | Does not fit (H3) |
| No second prompt after a crash | Redelivery with `attempt` above 1, so a handler can query first | Fits as a contract, once the handler can read the payment |
| Status query later | `enqueue(..., available_at=...)` | Fits, but only from a request |
| Deadline opens a case for an owner | No scheduled jobs, no hook when a message dies | Missing (H3) |
| Query keeps trying for hours | Gives up after two to four minutes | Does not fit (H4) |

### (c) A notification with a fallback channel

| Need | What the kernel gives | Result |
|---|---|---|
| Send only after commit | Outbox | Fits |
| Several features react to one event (P24: "subscribe to domain events") | One handler per topic | Does not fit (H3) |
| Provider duplicate protection | `Message.id` stays the same across retries | Fits |
| Switch provider when no delivery report arrives | A delayed second message | Fits, if the handler can enqueue. It cannot (H3) |
| Codes within two minutes while a provider is slow | One queue, one message at a time | Does not fit (H6) |
| Code never in a stored payload (P24) | Nothing refuses it | Unguarded (M2) |

The clock works for all three. Error mapping works for HTTP only; the worker treats every error, including `NotFound`, as worth eight attempts.

## 3. Findings

### High

**H1. Only a signed-in person can write.** `shared/request_context.py:8-11`, `shared/http/dependencies.py:29-32, 76-94`, `apps/api/tests/test_http_kernel.py:156-161`

- `Actor` requires a user id and an organisation id. `write_gate` depends on `CurrentActor` and requires an `Idempotency-Key` header.
- `test_every_write_route_passes_through_the_write_gate` fails the build for any POST route that does not use the gate.
- Registration, sign-in, code requests, password reset, provider callbacks and device uploads have no such actor. Callbacks have no such header.
- By reading.

Fix:

```python
class ActorKind(str, Enum):
    USER = "user"; DEVICE = "device"; PROVIDER = "provider"; JOB = "job"; ANONYMOUS = "anonymous"

@dataclass(frozen=True)
class Actor:
    kind: ActorKind
    id: UUID | None
    organisation_id: UUID | None
    on_behalf_of: UUID | None = None
```

- Split the gate: `Writes` for signed-in callers, `PublicWrites` for anonymous ones (scope from the route plus a client-generated key), and `EventIntake` for devices and providers, which relies on a natural unique key.
- Change the route test to require exactly one of the three.

**H2. A refused command cannot keep anything.** `shared/uow.py:23-24`, `shared/http/dependencies.py:64-73`

- The only way to answer with an error is to raise, and raising rolls back the transaction.
- P17 must count wrong codes, lock the grant and write `access_log` while answering "wrong code". P07 needs the same for one-time codes.
- Reproduced: a command that enqueues a rejection event and then refuses leaves 0 rows.

Fix: let a command return a refusal that commits. `WriteGate.run` stores it under the idempotency key and maps it with the existing table. A resend of the same wrong attempt then counts once.

```python
result = work(uow)
if isinstance(result, Refused):
    return StoredResponse(status_of(result.error), error_body(result.error))
```

Test: a refusal keeps its counter and its log row; a raised error keeps nothing.

**H3. Outbox handlers cannot do database work, and each topic has one handler.** `worker/delivery.py:33-34, 61`, `worker/handlers.py:15-19`, `worker/__main__.py:24-26`

- A handler receives `(message, timeout)`. `HANDLERS` is a module constant, so sessions, clock and settings cannot be passed in. A handler that needs the database must build its own engine.
- `Message` carries no actor or organisation, so a handler cannot build a `RequestContext` for its own audit and outbox rows.
- `_bury` only logs. A payment or notification never learns that its message died.
- One handler per topic means "parcel delivered" cannot feed notifications, settlement and case handling separately. Combining them means one failure repeats the others.

Fix:

```python
@dataclass(frozen=True)
class Consumer:
    name: str
    topic: str
    handle: Callable[[Message, Work], None]
    lane: str = "default"
    retry: RetryPolicy = RetryPolicy()
    on_dead: Callable[[Message, Work], None] | None = None
```

- `Work` offers `unit_of_work()` with a job actor and the message's request id, plus the clock and the deadline.
- Write one outbox row per consumer when the event is enqueued, unique on `(event_id, consumer)`. Each then retries alone.
- Declare topics as typed constants beside the feature. Add a test that every declared topic has a consumer. Today a new event touches two places joined only by a string, and a misspelling shows up as a dead letter in production.

**H4. A short provider outage dead-letters everything, with no way back.** `worker/retry.py:9-20`

- Reproduced: with the default policy a message is dead 127 to 254 seconds after its first failure. The five-minute cap is never reached, because the last delay is 128 seconds at most.
- The same window applies to an unknown topic, so releasing the API five minutes before the worker loses those messages.
- Nothing requeues a dead row. An operator would have to write SQL.
- `degraded-modes.md` expects messages to wait in the outbox through an outage.

Fix: limit by age as well as attempts, per consumer (for example 24 hours for a receipt, 10 minutes for a sign-in code, never for an unknown topic). Add an audited `requeue` command, a listing of dead rows, and a runbook page.

**H5. Events for one subject can arrive out of order.** `shared/outbox.py:15-29`, `worker/delivery.py:112`

- The order is `(available_at, id)`, and `id` is random. Two events in one transaction share a time.
- Reproduced: two events written in one transaction were delivered in reverse for 20 of 40 pairs.
- Reproduced: when the first event fails once, the second is delivered before it.
- There is no column that names the subject, so nothing can order by it.

Fix: add `position bigint generated always as identity`, `subject_kind` and `subject_id`. Order by position. For consumers marked `ordered`, do not claim a row while an earlier unfinished row exists for the same subject and consumer. Decide what a dead row does; I suggest it blocks its own subject until requeued or skipped. Position matches commit order for one subject only if the event is written while that subject's row is locked, so write that into the contract.

Also state the consumer contract in one place: at least once, `Message.id` is the duplicate key, order only when declared.

**H6. One slow provider blocks everything.** `worker/delivery.py:76-98, 133`, `worker/retry.py:23-39`

- The loop delivers one message at a time from one queue.
- Reproduced: an unlock command behind 30 SMS that each time out waited 300 seconds.
- The retry budget is one bucket for all topics. Reproduced: a payment retry due within 2 seconds ran after 87 seconds while 200 SMS were failing.
- The timeout is only passed to the handler, not enforced. A handler that ignores it holds the worker for good (by reading).
- Rate: about 78 no-op messages a second for one worker, on a busy machine with `fsync` off. Treat it as an order of magnitude. Provider latency will be the real limit: at one second a call, one worker sends one message a second.

Fix: give each consumer a lane; run each lane with its own small thread count and its own budget; let a process be started for chosen lanes. Suggested lanes: `unlock`, `payment`, `message`, `bulk`. Alert when a handler passes its deadline, and stop the process before the lease ends.

**H7. The worker, and other features, cannot build a feature's commands.** `.importlinter` (`worker-uses-the-kernel-only`), `note/wiring.py:3-21`, `apps/api/tests/test_architecture.py:13`

- `wiring.py` builds commands and also holds the FastAPI dependency.
- Reproduced: a worker that imports `note_commands` breaks the import contract through `app.shared.http` and `fastapi`.
- Reproduced: a feature that imports another feature's `wiring` fails the architecture test. It may import `commands`, but has no permitted way to supply that feature's adapters.
- The applier, scheduled jobs and P19 ("one command handler per intention, thin adapters per channel") all need this.

Fix: split it. `wiring.py` holds pure composition from a `UnitOfWork`; the FastAPI dependency moves to `router.py` or `http.py`. Add `wiring` to the public modules, or publish one facade per feature. Add a contract that `wiring` imports no web framework.

**H8. Constraint errors log whole rows.** `shared/http/errors.py:110-113`, `shared/engine.py:15`

- `hide_parameters=True` hides SQLAlchemy's parameters, not PostgreSQL's `DETAIL: Failing row contains (...)`.
- Reproduced: a missing `status` logged `Wanjiku Kamau, Moi Avenue flat B, tax PIN [redacted] at desk`. Patterns catch numbers, not names and addresses.

Fix: in the log filter, replace the text of any `DETAIL:` line, and log the constraint, table and SQLSTATE from `error.orig.diag` as fields. Add a test with a planted name.

**H9. The database tests will fail in CI as both branches stand.** `devdb/cluster.py:10`, `.github/workflows/ci.yml` on `feat/p04-ci`

The CI job offers a service container and does not install `/usr/lib/postgresql/19/bin`. By reading; I cannot run a GitHub runner. The recommendation is in section 7.

### Medium

**M1. The idempotency purge has a ceiling.** `worker/delivery.py:192-199`, `shared/idempotency.py:97`. It removes 1,000 rows once an hour, so at most 24,000 a day per worker process. Reproduced: 2,500 expired rows, 1,500 left until the next hour. Fix: repeat batches until fewer than the limit are removed.

**M2. Secrets and personal data can settle in three tables.** Outbox payloads, idempotency responses and audit snapshots accept anything.
- P17 pairing and P07 sign-in return one-time secrets. The gate would store them in plain text for 30 days.
- The sample audits the full body (`note/domain.py:49`). Copied to parcels, that puts recipient names and phones in a table that can never be erased.
- Fix: refuse sensitive field names in payloads and snapshots, using the existing `is_sensitive_name`. Let a route mark its response "do not store the body". State the rule: payloads carry ids; snapshots carry changed field names and non-personal values.

**M3. Times change form with the server's time zone.** `shared/engine.py:3-5`. Reproduced on a database set to `Africa/Nairobi`: POST returned `09:00:00Z`, GET returned `12:00:00+03:00`. Tests hide it because the private cluster is set to UTC. Fix: add `-c timezone=UTC` to the connection options.

**M4. Programming errors look like user conflicts.** `shared/http/errors.py:110-113`. Reproduced: a missing `NOT NULL` value returned 409 "Reload and try again". Fix: map only unique (23505) and exclusion (23P01) violations to 409. Treat the rest as a 500, logged as an error.

**M5. The append-only helper cannot support `device_event`.** `shared/table_access.py:10-15`, `docs/domain/model.md:128`. The model has the applier update `applied_state` through a dedicated function. Reproduced: such a function, owned by the owner role, is refused by the trigger. The test for append-only models would reject it too. Fix: keep `device_event` strictly append-only and move the outcome to its own table (`device_event_outcome`, one row per event). Correct `model.md` before P18.

**M6. The audit envelope is too thin for support work.** `shared/audit.py:15-31`. There is no actor kind and no "on behalf of", which P19 needs. A support person starts from the quoted reference, but `request_id` is not indexed in `audit_entry` or `outbox`; nor is organisation with time. Fix: add both columns and both indexes.

**M7. File uploads cannot use the write gate.** `shared/http/dependencies.py:84-88`. Reproduced: a multipart request returns 422 "not valid JSON". P09 uploads documents. Fix: hash the raw bytes when the content type is not JSON, with a size limit.

**M8. The outbox cannot be watched, and never shrinks.**
- No lag, depth or dead count is published. The worker has no health signal and does not check the schema revision that API readiness checks.
- `outbox.delivered` logs no duration or age. `last_error` keeps only the class name, so a provider's reason is lost.
- Reproduced: 1,500 delivered rows all remain. Nothing deletes them.
- Fix: log a `outbox.status` line each minute per lane (due, oldest age, dead); add a heartbeat row; log age and duration; store a short provider code; delete delivered rows after 30 days in batches, and keep dead ones.

**M9. Deleting `note` deletes the proof of the kernel.** The idempotency, overlap and most HTTP tests go through `/notes`, as do `devdb/callers.py` and the worker process test. P07 is told to remove the feature. Fix: move it to a sample feature under the test folder, mounted only by a test application, with its own table created by a fixture. Then drop migration `0003_note` before anything is deployed.

**M10. Holes in the import rules.**

| Probe | Result |
|---|---|
| Command module imports `httpx2` and `smtplib` | Allowed. I61 says no provider call in a command |
| Router runs SQL through `uow.session` | Allowed |
| Feature with queries only, no `domain.py` | Refused, though read-only features are planned (dashboards) |
| Commands split into a package, `commands/book.py` | Refused by the file-name test. Large features would be pushed into one long file |
| Worker imports a feature's wiring | Refused (H7) |

Fix: forbid network libraries in `domain`, `policy`, `ports`, `commands` and `queries`; make `domain` optional; check the first module level instead of the file name; hand routers a write object that does not expose the session.

**M11. The policy is not the decision maker, and the tenant filter is a habit.** `note/adapters.py:32-36`, `note/policy.py:9-12`.
- The repository already filters by the actor's organisation, so the policy's comparison can never be the deciding check. Support staff could not read another organisation's record without changing the repository.
- Nothing fails when a query omits the filter.
- `update_versioned` matches on id and version only.
- Fix: the policy turns an actor into a scope (`own organisation`, `assigned`, `all`), and repositories require a scope argument. Mark tenant tables with a mixin. In P07's route matrix test, call every route with an id as an outsider. Row-level security does not suit parcels, which several organisations may see, but could back single-owner tables later.

**M12. `allow_read_write` is too generous.** `shared/table_access.py:6-7`. Every ordinary table gets `DELETE`, including future payments and parcels. A table that should be append-only but is given this helper and no mark passes every test. Fix: separate `allow_insert_update` from `allow_delete`, and keep a short list of required append-only tables in a test.

### Low

- **L1.** `environment` defaults to `local` (`shared/settings.py:18`), so a server that forgets the setting is treated as a development machine. Make it required.
- **L2.** The redaction of 4 to 8 digit numbers also hides line numbers in stack traces (seen in my runs). Skip `line N` in formatted traces.
- **L3.** `configure_logging` sets everything to INFO, and the HTTP client logs each URL at that level (seen in test output). Provider URLs may carry keys. Set client loggers to WARNING.
- **L4.** Random UUID keys on append-heavy tables scatter index writes. PostgreSQL 19 has `uuidv7()`. Decide now for `audit_entry`, `outbox` and `device_event`.
- **L5.** `devdb` is packaged with the API (`pyproject.toml:11`). Make it a development-only package.
- **L6.** The status check only sees attributes called `status`. It misses `state`, `holder_kind` and `applied_state`.
- **L7.** Readiness waits on the shared connection pool, so a busy server can report itself not ready. Give it its own connection with a short timeout.
- **L8.** Nothing stops two deployments migrating at once. Take an advisory lock in `migrations/env.py`.
- **L9.** No page or guard says a contract step breaks the oldest running release; readiness accepts any newer revision.

### Is anything in the wrong place, or unnecessary?

- The split between `app/shared` and features is right. `shared/http` as a separate layer is a good choice.
- Nothing in the kernel is unneeded. The retry budget is the closest, and lanes give it a purpose.
- Outbox handlers belong beside their feature, not in `worker/handlers.py`; the worker should only collect them.

## 4. Can the sample be copied forty times?

Yes for web edits, once H7, M2, M10 and M11 are settled. The domain is pure, the ports are small, the aggregate owns its transitions, and the router only translates. It does not show, and should: a refusal that keeps a counter, a locked read, a handler that writes, and a command called from outside HTTP.

## 5. Idempotency store and device sync

- The store should serve HTTP only. Device events have a natural key, `(device_id, sequence)`, that never expires. A stored key lasts 30 days, and a batch resent with different contents would be refused.
- For HTTP the design is right: the key and the work commit together, a parallel copy waits, and a failed attempt leaves the key free.
- Its scope includes the user, so two staff can use the same key without meeting.
- A write replayed from a phone after 30 days would run again. Tie the retention to the queue age cap (H64 in the plan).
- Growth is one row per write, with the full response. See M1 and M2.

## 6. Database baseline

- **Roles:** right. The application role cannot create even a temporary table. Passwords are not on the command line.
- **Grants on new tables:** a forgotten grant fails closed and shows up in the first feature test, because tests run as the application role. Forgetting "append-only" does not (M12).
- **Names, time and ids:** names are enforced to the letter. Columns are all time-zone aware. See M3 and L4.
- **Organisation filter:** developer discipline only (M11).

## 7. Tests in CI

**Recommendation: install `postgresql-19` on the runner and use the same fixture.** One path everywhere means CI proves what developers run.

Do not let the fixture read `DATABASE_URL`. On development machines that variable can point at a system cluster, and the fixture creates roles, resets passwords and drops databases.

Steps for the `check` job, before `make check` (not run by me):

1. Add the PostgreSQL project's apt repository with its signing key.
2. Put `create_main_cluster = false` in `/etc/postgresql-common/createcluster.conf`, so the package does not start its own server.
3. Install `postgresql-19`. The binaries land in the fixture's default path. `POSTGRES_BIN` overrides it.
4. Run as the normal runner user. `initdb` refuses root, so do not move this job into a container that runs as root.
5. Keep the service container only for `make up`.

If the team prefers the container, the fixture needs a second mode behind a separate variable such as `TEST_POSTGRES_ADMIN_URL`, set only in CI. It must have:

- a superuser on PostgreSQL 19, because clean-up sets `session_replication_role`;
- the right to create databases from a template, create roles and drop databases by force;
- a `psql` client of version 15 or later, for `\getenv` in `roles.sql`;
- TCP host and port, and an exception to the refused port 5432 for that mode only;
- a unique database prefix, since the server would be shared.

Fixture behaviour:

- **Sharing is safe.** Tests run one at a time, the shared database is emptied after each test, and schema tests get their own copy from a template. Parallel pytest processes each start their own cluster; I ran three at once without trouble.
- **Speed.** About 60 to 66 seconds for all Python tests on this busy machine. The API and worker folders each start a cluster, because both `conftest.py` files import the session fixture; the worker's first setup took 19 seconds in one run. Register the fixtures once as a plugin, and run the two suites side by side in CI.
- **Long temporary paths fail.** Reproduced: with a `TMPDIR` around 80 characters longer than usual, the server cannot start, because socket paths are limited to about 107 bytes. The error does not say so. Check the length and give a clear message.
- **A killed test run leaves its server running.** Reproduced with `kill -9`. Harmless in CI; on a development machine, note it in the runbook.

## 8. Operability and the runbook

Good today: one line per request with route, status and duration; no address or body; the reference in every error; the request id reaches the outbox row and the worker's log lines; a missing setting stops startup and is named without its value.

Missing:
- organisation and actor kind in log lines;
- the request id on work a handler enqueues (H3);
- lag, dead letters and worker health (M8).

The migration runbook should add:
- who runs `roles.sql` on a new server, and how to rotate the two passwords;
- where the backup and restore steps are;
- what to do when `make migrate` fails half way through a release;
- how to run and resume a batched backfill;
- extensions, which the owner role may not be able to create;
- how to tell that no old release is still running before a contract step.

## 9. The four items left for the integrator

| Item | Right? | Add |
|---|---|---|
| Run `make install` after merge | Yes. The editable install keeps a fixed list of packages, so `devdb` is not found without it | Every existing checkout and worktree needs it, not only the main one |
| `.env.example`: `MIGRATION_DATABASE_URL`, `STUB_ACTOR_ENABLED=false` | Yes | Name the roles in the examples (`easylocker_app`, `easylocker_owner`). Say that the migration setting belongs to the deploy step only. Mention `.local/db.env` |
| `model.md`: outbox `request_id`, `last_error` | Yes | Also the columns from H3, H5 and M6, and the `device_event` change (M5) |
| Progress line | Yes | None |

Not on the list: `CLAUDE.md` should mention `make db-start` and `db-stop`, and `.gitignore` should list `.local/` (today it relies on a file the tool writes there).

Merging: the only text conflict is the `.PHONY` line in `Makefile` with `feat/p04-ci`; take both lists. `feat/p08-rules` merges cleanly. The conflict that matters is H9: the merge looks clean and CI then fails.

Housekeeping: the U2 worktree holds two untracked folders, `easylocker/` and `worktrees/`, a copy of the repository made at 14:07 today. They are not from this review and not part of the commits. Check them and remove them before anyone runs `git add`.

## Must change before P07 builds on it

1. **Actor kinds and three kinds of write entry (H1).** P07's first routes have no signed-in person.
2. **Refusals that commit (H2).** Needed for one-time code attempts.
3. **Composition apart from HTTP (H7).** Otherwise forty `wiring.py` files copy the problem.
4. **Handlers with database access, one row per consumer (H3).** P07 sends its codes through the outbox.
5. **Outbox columns: position, subject, consumer, lane (H5, H6).** Cheap now, a data migration later. The lane runner itself can follow before P24.
6. **Retry window and requeue (H4).**
7. **No row values in logs (H8).**
8. **No secrets in stored responses, payloads or snapshots (M2).** P07 returns tokens.
9. **Policy scopes (M11), and actor kind in the audit entry (M6).**
10. **A test-only sample feature (M9),** before P07 deletes `note`.
11. **CI able to run the database tests (H9).**

Can wait: M5 until P18, M7 until P09, M8 before the first deployment.

## Strengths to keep

- A lost lease cannot overwrite a newer attempt (`worker/delivery.py:159-170`), and a message that keeps killing workers is buried.
- Idempotency is claimed in the same transaction as the work, with real race tests.
- The schema is compared to the models down to each constraint definition.
- Append-only is enforced twice, by grant and by trigger, and tested as the real role.
- Readiness accepts a newer schema, which makes expand-then-contract possible.
- The stub actor cannot be enabled outside development.

## What I did not check

- Any GitHub runner behaviour, including the installation steps in section 7.
- Security probing and line-by-line correctness, which two other reviewers cover. I did not read their reports.
- Behaviour under real load, with `fsync` on, or with a large outbox backlog.
- JavaScript checks, and a real production deployment or rollback.
- The proposed fixes are designs. I did not build or test them.
