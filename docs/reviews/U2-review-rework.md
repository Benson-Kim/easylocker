# U2 rework review: kernel after the fixes

Reviewed: `feat/p05-p06-kernel` at `468b281` (`90edd6f`, `468b281` on `ac5f63c`). Date: 2026-12-24. Read-only; all runs were in a private copy.

Paths: `shared/` is `apps/api/app/shared/`, `worker/` is `apps/worker/worker/`, `sample/` is `apps/api/devdb/sample/`. **Ran** means I reproduced it; **read** means I did not.

## Verdict: merge after fixes

The rework answers the earlier reviews. Every High is really fixed except part of H6 (R7, R8), and each code fix has a test that fails when the fix is removed. The CI fix (H9) has not run on GitHub. Ordering per subject, lane separation, refusals that commit, database access in handlers and log redaction all held up under failure.

The merged tree also fails `make check` until `make contracts` is run (section 5).

Eleven new problems matter. The first four are small and should land before the merge. R5 and R6 must land before P07 and P16 respectively, and are cheapest now.

| # | Severity | Finding | When |
|---|---|---|---|
| R1 | High | Every write stores a fast, unkeyed hash of its body, so codes and passwords can be recovered from the database | Before merge |
| R2 | High | During a rolling deploy an old worker takes, and can bury, a topic it does not know | Before merge |
| R3 | Medium-high | Requeueing a dead message resets `attempt` to 1, so a payment handler can prompt twice | Before merge |
| R4 | Medium-high | Four kinds of query on organisation-owned rows pass the scope guard unscoped | Before merge |
| R5 | Medium-high | Sign-in or device checks that use `ReadSession` need two connections per request; the pool locks up | Before P07 |
| R6 | Medium-high | `Scope` and `update_versioned` fit 6 of the 23 versioned tables, and not parcels | Before P16 storage |
| R7 | Medium-high | Within a lane, slow retries go before new messages: a sign-in code waited 10 minutes | Before P07 sends codes |
| R8 | Medium | One stuck handler ends the process and holds up every lane for up to a minute | Before P32 |
| R9 | Medium | A scheduled message in an ordered consumer blocks the subject's later events | Before P28 |
| R10 | Medium | One event the database refuses stops a device's whole queue | Before P18 |
| R11 | Medium | A sign-in whose answer is lost cannot be retried | Before P07 |
| R12-R18 | Low | See below | As noted |

Rating by attribute: security 7/10, integrity 8/10, reliability 7/10, extensibility 7/10, operability 6/10, maintainability 8/10.

## Findings

### R1. High: stored request hashes reveal codes and passwords
`shared/idempotency.py:52-54, 88-91`

- `hash_request` is plain SHA-256 over method, path, query and body. Someone who reads the database can guess everything in it except the secret, then try secrets at full speed.
- **Ran:** a note was sealed with the six-digit passphrase `482913`. The seal itself uses scrypt. A Python loop recovered the passphrase from `idempotency_record.request_hash` in 24 seconds.
- P07 passwords and one-time codes go through `PublicWrites`, which uses this hash. That undoes Argon2id for anyone holding a backup, for 30 days per write. `Replay.withheld` does not help: it drops the response, not the hash.

Fix: HMAC-SHA-256 with a required server-side key from the settings, plus a key version so it can rotate.
Test: `test_the_request_hash_needs_the_server_key`: the unkeyed hash of a known body is not in the table, and two keys give different values.

### R2. High: an old worker claims a topic it does not handle
`worker/delivery.py:108-116`

- The claim filters by consumer name only. If a release adds a topic to an existing consumer, the new API writes rows that the old worker claims and passes to the old handler.
- **Ran:** the old worker claimed the new topic, its handler raised `PermanentFailure`, and the message was dead at once. A handler that does not check the topic would treat it as another event and mark it done.
- The runbook says "either half may be released first". That is true for a new consumer, not for a new topic.
- The existing test, `test_a_consumer_this_worker_lacks_waits_for_one_that_has_it`, covers only the first case.

Fix: claim only the (consumer, topic) pairs this worker has.
Test: `test_a_topic_this_worker_lacks_waits_for_one_that_has_it`.

Related (read): a renamed or removed consumer leaves its rows waiting for ever with no log line. Log a count of rows for unknown pairs each minute.

### R3. Medium-high: a requeued message says it is the first attempt
`shared/dead_letters.py:46`, `worker/delivery.py:266`

- **Ran:** a handler that failed until its message died saw attempts 1, 2, 3, then **1** again after `requeue`.
- `attempt` is the only sign the kernel gives that the provider may already hold the request, and the deep review relied on it ("a handler can query first", its section 2b). A payment handler that trusts it would send a second prompt after a requeue. One that checks its own payment row is safe.
- The runbook warns the operator to check first (`docs/runbooks/outbox.md`, "Requeue"). The code should not depend on that.

Fix: never reset `attempts`. Count the retry window in a second column (`window_attempts`) used by `RetryPolicy`, or give `Message` a `redelivered` flag that a requeue keeps true.
Test: `test_a_requeued_message_is_not_a_first_attempt`.

### R4. Medium-high: the scope guard has gaps
`shared/tenancy.py:30-37`

`refuse_unscoped` looks at `all_mappers`, which lists what a statement returns, not what it reads. **Ran:**

| Statement without a scope | Result |
|---|---|
| `select(NoteRow)`, `select(NoteRow.title)`, `max(NoteRow.title)`, `session.get` | Refused |
| `select(count()).select_from(NoteRow)` | **Allowed** |
| Another table joined to `NoteRow` | **Allowed** |
| `select(exists().where(NoteRow...))` | **Allowed** |
| `select(NoteRow.__table__)` | **Allowed** |

- Counts and joins are what dashboards and lists use. The class says "every ORM statement on them must go through within", so authors will trust it.
- Also (read): `within` sets one flag for the whole statement, so scoping one table silences the check for a second one.

Fix: walk the statement (`sqlalchemy.sql.visitors.iterate`) for tables owned by `OrganisationOwned` mappers, and have `within` record which table it scoped.
Test: extend `test_a_statement_without_a_scope_is_refused` with the four rows above and a join where only one table is scoped.

### R5. Medium-high: authentication plus a write needs two connections
`shared/http/dependencies.py:30-35`, `shared/http/writes.py:111, 179`

- `ReadSession` keeps its connection until the response is finished. Real sign-in and device checks must read the database, and this is the only tool offered. The write then takes a second connection from the same pool of 15.
- **Ran** with an authenticating dependency that reads through `ReadSession`:

| Parallel requests | 200 | 503 | Time |
|---|---|---|---|
| 5 | 5 | 0 | 0.6 s |
| 15 | 14 | 1 | 6.6 s |
| 30 | 8 | 22 | 7.2 s |

- A long device batch adds a second risk (read): the idle read transaction is ended by the server after 15 seconds.

Fix: give authentication its own short read that closes before the endpoint runs, for example `kernel.read(lambda session: ...)`, and use it in the sample's device check.
Test: 30 parallel authenticated writes on a pool of 15 all succeed.

### R6. Medium-high: scope and versioning fit few of the real tables
`shared/scope.py:5-25`, `shared/versioning.py:13-43`

- `update_versioned` accepts only `VersionedRecord`, which must have a column named `organisation_id`. In `docs/domain/model.md`, 23 tables are versioned and 6 have one. User, device, payment, access grant, job, case and **parcel** (`seller_organisation_id`) do not.
- `Scope` is one organisation or everything. A carrier or a point host must see parcels that belong to a seller. The only scope that lets them is `all_organisations()`, which turns the filter off.
- The deep review asked for an "assigned" scope (M11). It was not built.
- The version always moves by one. U6 needs several commands in one transaction and says so in its hand-over, item 2.

Fix: let `update_versioned` take any versioned table, an optional condition and the new version from the aggregate. Let a feature supply its own reach as a SQL condition (`Reach`), with `Scope` as the common case.
Test: a second sample table owned through another column, visible to two organisations and hidden from a third, saved two versions ahead.

### R7. Medium-high: slow retries go before new messages in the same lane
`worker/delivery.py:121`, `worker/retry.py:5-7`

- Rows are taken by `available_at`, so an overdue retry beats a new message. The budget allows 60 retries a minute, but a thread waiting 10 seconds a time makes only 6, so the budget never limits a hanging provider. The class comment says a failing provider "cannot starve new work"; that holds only when it fails fast.
- **Ran** (one thread, simulated clock): with 15 hanging SMS already tried once, a new sign-in code waited 2 min 30 s. With 60 it waited 10 minutes. Four threads carry four times that backlog.
- `degraded-modes.md` wants 95% of codes delivered within 2 minutes.

Fix: take first attempts before retries, and give codes a lane of their own. Limit how many threads one consumer may hold.
Test: `test_a_new_message_goes_before_slow_retries`.

### R8. Medium: a stuck handler holds up every lane
`worker/runner.py:92-95`

- The watchdog calls `os._exit`, which also kills healthy deliveries in other lanes. Their leases stay for the rest of the 60 seconds.
- **Ran** with a hanging `bulk` handler and a healthy 4-second unlock: exit code 70, the unlock was cut off and still leased for 56 seconds, and a restarted worker could not deliver it.
- Running `unlock` in its own process avoids this, but the default is one process for all lanes and the runbook presents the split as optional.

Fix: stop claiming when a handler is stuck, let healthy threads finish for up to 8 seconds, then exit. Say in the runbook that `unlock` and `payment` run apart from `bulk` in production.
Test: a healthy delivery in another lane is recorded before the abort.

### R9. Medium: a delayed message blocks an ordered subject
`worker/delivery.py:143-156`, `shared/ports.py:44-48`

- An earlier row holds back later ones even when it is not due. **Ran:** a status query scheduled for 90 seconds later kept a callback event for the same payment waiting for the full 90 seconds.
- The contract mentions neither this nor the way round it (a separate unordered consumer).

Fix: refuse `available_at` for an ordered consumer, with a message that says what to do.
Test: `test_an_ordered_event_cannot_be_scheduled`.

### R10. Medium: one refused event blocks a device's queue
`shared/http/writes.py:176-180`

- `apply` commits one event at a time, which is right. An exception still leaves the loop, and nothing records the bad event. **Ran:** a batch of six with a NUL character in event 3 answered 422 and stored two events. Three syncs later it was still two: events 4 to 6 never arrive.
- I06 and P18 require the rest to be applied and the bad one quarantined. Every device route would have to write that loop itself.
- The body limit is fixed at 256 KB for every route (`shared/http/middleware.py:19`). **Ran:** 400 events of about 750 bytes got a 413. A phone that was offline all day must know the limit and split.

Fix: `intake.apply_each(events, work, quarantine)`, which catches `AppError` and `DataError`, runs `quarantine` in a new transaction and returns one result per event. Publish the batch limit in the contract.
Test: event 3 of 6 is unstorable; five are applied and one is quarantined.

### R11. Medium: a lost sign-in answer cannot be recovered
`shared/http/writes.py:126-130`

- With `Replay.withheld`, a repeat gets 409 `response_not_kept` (**ran**). For sign-in, the code is already used and the token is lost, so the person must request another code. On poor mobile networks this will be common.
- `stored` refuses tokens, correctly. `rebuilt` could work, but only by issuing a new token on replay, which nobody has written down.

Fix: document the pattern for P07: `rebuilt` keeps the session id, and `load` replaces that session's token if it has not been used yet.
Test: in P07, a repeated sign-in returns a working token and leaves one live session.

### Low

- **R12.** `Actor.provider()` has no identity (`shared/request_context.py:43-45`). **Ran:** the audit row says `provider` with a null id, so two payment providers look the same. Add a name.
- **R13.** There is no "too many requests" error. An unmapped `AppError` becomes 400 (**ran**), and a `Refused` cannot carry `Retry-After`. P07 needs both.
- **R14.** `on_behalf_of` is not stored in the outbox (`shared/outbox.py:97-119`), so a handler cannot see it (read).
- **R15.** Rows waiting behind a dead letter are scanned on every poll. **Ran:** with 20,000 waiting, one claim took 390 to 700 ms, against 40 to 260 ms with 1,000. Alert on dead letters before that builds up.
- **R16.** Stored responses refuse `tracking_code`, `recipient_phone` and `destination_address` (**ran**). That is right, but the author learns it from a 500. Check the view's field names when the route is declared.
- **R17.** `test_architecture_status_writers` accepts status writes only in `domain.py`. U6 and U7 use a `domain/` package, so U7's branch will fail it. **Ran** on a further trial merge with U6 and U7: that test fails on U7's three features, and `test_no_feature_file_is_outside_the_layer_rule` fails on `payments/fakes.py`. All seven kernel import contracts still pass. Both branches also conflict in `.importlinter`.
- **R18.** `0003` was removed and `0002` rewritten. A local database migrated from the old branch cannot upgrade. Recreate it (`.local/postgres`), and tell the other sessions (read).

## 1. Earlier findings: fixed or not

I removed each fix below in my copy and ran the tests meant to cover it. **32 of 32 removals were caught.**

| Earlier finding | Fixed? | Removed, and the test that failed | New problem |
|---|---|---|---|
| Deep H1 only people can write | Yes | Entry mark, sender check, anonymous actor: `test_every_write_route_has_exactly_one_write_entry`, `test_the_event_intake_refuses_a_person`, `test_someone_not_signed_in_can_write` | R5, R10, R12 |
| Deep H2 refusals keep nothing | Yes | `test_a_refusal_keeps_its_counter_and_audit` | R13 |
| Deep H3 handlers and consumers | Yes | `test_each_consumer_gets_its_own_row_and_retries_alone`, `test_a_death_is_reported_in_the_same_transaction` | R2, R14 |
| Deep H4 retry window, requeue | Yes | `test_a_message_survives_an_hour_of_provider_outage`, `test_a_requeued_message_gets_a_fresh_window...` | R3 |
| Deep H5 order per subject | Yes | `test_a_failed_event_holds_back_its_own_subject_only`; ordering by random id also caught | R9, R15 |
| Deep H6 one slow provider blocks all | Between lanes only | Lane filter, separate budgets, watchdog: `test_a_lane_takes_only...`, `test_a_failing_lane...`, `test_an_overrunning_handler...` | R7, R8 |
| Deep H7 composition tied to HTTP | Yes | Import contract breaks | None |
| Deep H8 row values in logs | Yes | `test_a_programming_error_is_a_500_and_logs_no_row_values`, `test_secrets_in_free_text_are_removed` | None |
| Deep H9 database tests in CI | Yes, by `c4c2d72` | Its steps ran here (section 5); GitHub not checked | None |
| Correctness H1 `SKIP LOCKED` unproved | Yes | `test_a_row_someone_else_has_locked_is_passed_over` | None |
| Correctness H2 deadline, dead rows | Yes | As deep H4 and H6 | R3, R8 |
| Security: no Highs | | | |

Mediums, each also removed and caught unless marked:

- **Fixed:** security F1 (slow or crashing redaction), F3 (replay re-authorises), F4 (sensitive fields), F5 (body cap), F6 (`ENVIRONMENT` required); deep M1 (purge), M3 (UTC), M4 (409 only for real conflicts); correctness M3 (killed test runs), M4 (unknown consumer), M5 (nested unit of work).
- **Fixed, by reading only:** security F2 (shapes are in the tests), deep M6 (actor kind, indexes), M9 (test-only sample), M10 (import rules), M12 (`allow_delete` apart); correctness M1 (contract in the runbook), M2 (startup check).
- **Partly:** deep M11 (R4, R6). Deep M8: no queue depth, oldest age, heartbeat or purge of delivered rows; the runbook says so.
- **Open:** deep M5, `model.md` still has the applier update `applied_state`, which the trigger refuses. Deep M7, uploads still cannot use a write entry.

## 2. Three features on paper

**(a) Sign-in with a one-time code.** Counting wrong codes, locking and resending the same wrong attempt all fit. What does not:
- The hash (R1), the lost answer (R11), throttling answers (R13), and connections once sessions are checked (R5).
- `RequestContext` carries no caller address, so per-address limits need their own dependency.
- Sending the code: payloads refuse it, and `login_code` keeps only an HMAC, so the handler cannot know it. The handler must create the code itself, and a retry then sends a second one. Decide this before P07 and show it in the sample.

**(b) Device batch.** One transaction per event, the natural key and `Refused` fit well. What does not:
- The loop and quarantine (R10), connections (R5), and the body cap.
- In the applier, any `NotFound` or `Forbidden` buries the message (`worker/delivery.py:249-252`). With `ordered=True` that stops every later event of the subject. The applier must turn refusals into stored outcomes. A `Refused` returned to a handler is easy to drop, because nothing looks at a handler's return value.

**(c) Provider callback, then a status query.** Callback dedupe, scheduling, two short transactions around the call, and `on_dead` for "unknown" all fit. What does not:
- Requeue (R3), a scheduled query in an ordered consumer (R9), and which provider called (R12).
- "Still pending" can only be said by raising `Unavailable`, which logs a warning with a traceback each time. A `RetryLater(after)` result would be clearer.
- Holding a transaction open during the call is forbidden only by a docstring.

## 3. Outbox under failure

| Scenario | Result |
|---|---|
| Order with retries: 6 threads, 8 subjects, 20 events each, 30% failures | **Ran:** all 8 in order, no overlap |
| Dead letter in the middle | Blocks its own subject only; requeue and skip release it (unit's tests). Cost in R15 |
| Lane starved by another | Not by slow calls (unit's test). Yes by a stuck one (R8), and inside a lane (R7) |
| Worker killed mid-handler | Redelivered after the lease with the same id (unit's test) |
| Two workers | No overlap (unit's test, and the first row above). I used threads, not two hosts, so clock differences are untested |
| Rolling deploy | Unknown consumer waits (unit's test). Unknown topic does not (R2) |

## 4. Over-built

Little. `RetryPolicy.max_attempts` has no user and overlaps `give_up_after`; drop it until a provider needs it. The retry budget does not do what it says for slow failures (R7). `Replay`, the five lanes and `on_behalf_of` have near-term users. The `Route` protocols only break an import cycle, which is reason enough.

## 5. Merge readiness: not green without one extra step

- `docs/implementation-plan` (`7a1d7bc`): one conflict, the `.PHONY` line in `Makefile`. Keep both lists. `c4c2d72` then merges cleanly.
- CI's own steps on the merged copy with `ENVIRONMENT=ci`: `make db-start` (on port 54397), `make migrate`, `make up`: all pass.
- `make check` on the merged copy, run once: **fails at its last step, `contracts-check`**. Format, lint, mypy, 7 import contracts, 1,170 Python tests and 676 JavaScript tests pass before it. The kernel adds an error body to every route, so `packages/contracts` is stale. `make contracts` rewrites two files (`openapi.json`, `types.gen.ts`); after that `contracts-check`, the contracts tests, formatting and types pass. **The integrator must commit that output in the merge.** I did not run the full `make check` a second time.
- Still to do at merge: `.env.example` needs `MIGRATION_DATABASE_URL` and `STUB_ACTOR_ENABLED=false`; `model.md` needs the new outbox and audit columns.

## What I ran, and what I did not check

- 32 fix removals, each against its own test files (not the whole suite); 24 probe cases of my own on private socket-only clusters; one trial merge with one `make check`; static checks with U6 and U7 merged.
- Not checked: GitHub runners, several worker hosts with different clocks, a real provider, load with `fsync` on, JavaScript beyond `make check`, and the proposed fixes, which are designs only.
