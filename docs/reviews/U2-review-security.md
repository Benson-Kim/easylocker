# U2 security review: database baseline and shared kernel

Branch `feat/p05-p06-kernel` (commits `9b8d878`, `ac5f63c`) against `docs/implementation-plan`. Reviewer: security session. Date: 2026-12-24.

## Verdict: merge after fixes

I found nothing Critical or High. Every attack I tried on the database roles, the cross-organisation note checks and mass assignment failed. The same goes for the idempotency key scoping, optimistic versioning, SQL construction and error mapping.

Six Medium findings need work, and I would fix four before merge:

- **F1** and **F2**: the log redaction filter can freeze or crash a process, and it leaks several plausible shapes.
- **F5**: there is no body size limit.
- **F6**: a missing `ENVIRONMENT` variable leaves the stub-actor guard open.

**F3** (replay skips authorisation) and **F4** (full content stored in clear for 30 days) are design decisions. They can be pinned by a test now and fixed in P07, but they must not be forgotten. Nothing exploitable exists today, because there are no roles yet and the note holds no secrets. Several of these problems become real the moment a feature logs free text, returns a pickup code or adds roles.

All probes ran against the app in-process (`TestClient`) and against throwaway clusters on a unix socket made by the unit's own fixture. Nothing touched ports 5432, 5433 or 5434. No tracked file changed and nothing was committed. Probe scripts are in `/tmp/claude-1000/s/435716469937/scratchpad/probes/`; they use the unit's own fixtures through a `conftest.py` copy.

## Findings

### Medium

**F1. The redaction filter can be frozen or made to crash.** `apps/api/app/shared/redaction.py:33-36` and `apps/api/app/shared/logs.py:18-27`

- **Slow regex.** The `_LABELLED` regex starts with `(?:[a-z]+[_-])*` and is tried from every word boundary. A string of the form `a-a-a-a-…` makes it roughly cubic. I ran `redact_text("a-"*2000)` (4,000 characters) and it took 1.4 s. `"a-"*8000` (16,000 characters) did not finish in 20 s.
- **Unbounded filter errors.** `RedactionFilter.filter` has no `try/except`. A dict that contains itself, or nesting about 900 levels deep, raises `RecursionError` out of `logger.info(...)`. I reproduced both with `log_event(..., x=cyc)`. In a request this becomes a 500. In `OutboxWorker.run` only `SQLAlchemyError` is caught, so the worker process dies.
- **Why it is not exploitable today.** Nothing user-controlled and long reaches a log line. The request id is capped at 64 characters before it is redacted, and the idempotency key at 128. It becomes exploitable when a feature logs a name, an address, a provider error body or any exception message that embeds user text. The filter also runs inside the event loop, because `RequestEnvelope` is async.
- **Fix.**
  - Bound the prefix to something like `(?:[a-z]{1,20}[_-]){0,4}`.
  - Truncate any string to about 4 KB before running the regexes.
  - Wrap the whole filter in `try/except Exception` and fail closed (`msg = "[unredactable]"`, `fields = {}`, `exc_text` replaced by the exception class name).
  - Add a depth and cycle guard to `redact`.
- **Tests that should pin it.**
  - `test_redaction_time_is_linear`: `redact_text("a-"*50_000)` finishes in under 0.2 s.
  - `test_logging_never_raises_on_cycle_or_depth`.
  - `test_worker_survives_unredactable_field`.

**F2. Redaction misses several plausible shapes.** `apps/api/app/shared/redaction.py:7-44`

I fed `redact_text` and `redact` a sample of realistic strings and keys. These leaked:

- **Codes and numbers:**
  - A grouped code: `123 456`, `1234-5678`.
  - Any unlabelled alphanumeric code such as `XK39PQ7M`; no value-only pattern can catch these.
  - 16 or more digit runs.
  - `Authorization: Basic …`.
- **Phone and tax id shapes:**
  - Dotted or bracketed phones: `+254.712.345.678` leaks entirely; `(0712) 345 678` redacts only the first group.
  - A tax id with dashes: `A-123456789-Z`.
- **Labelled values:**
  - `{"pickup_code":   "XK39PQ7M"}` with three spaces after the colon. The separator is only allowed up to four characters, so the output is the malformed `{"pickup_code"[redacted]   "XK39PQ7M"}` and the value is still readable.
  - `pickupCode=XK39PQ7M` and `pickupcode=XK39PQ7M` in free text, because the labelled-text regex needs word boundaries and the camel-case split only exists for dict keys.
  - `api_key=…`, `apikey: …` and `sk_live_…` secrets.
- **Dict keys (`is_sensitive_name`):** these keys are not redacted:
  - Concatenated names: `pickupcode`, `otpcode`, `accesstoken`, `apikey`, `taxid`.
  - Missing words: `key`, `x-api-key`, `session`, `session_id`, `jwt`, `refresh`, `mobile`, `tel`, `whatsapp`, `id_number`, `national_id`, `passport`, `private_key`, `passwd`, `pwd`, `verification`, `dsn`, `database_url`.
- **Names and emails:** `email`, `name`, `address` and `recipient` also leak. That may be a decision rather than a bug, but if personal data is meant to be covered it is not.

Held up: nested dicts, lists, tuples and sets; objects and dataclasses (via `str`); bytes; JSON text inside a string with one space after the colon; exception messages and cause chains; stack info; the `fields=` and `extra=` path; extra `LogRecord` attributes (never emitted); newline and field forging (`json.dumps` escapes, and a field named `event` or `level` is overridden by the formatter).

- **Fix.**
  - Match key names on substrings (`pickupcode`, `token`, `secret`, `pass`, `key`, `session`, `jwt`, `otp`) after lower-casing and stripping separators.
  - Allow `\s*` and any quote or bracket mix in the label separator.
  - Strip `[ .()-]` between digits before applying the digit-run rules.
  - Add `Basic`, `sk_`, `ey` and long digit runs.
  - Add a `Secret` wrapper type whose `repr` and `str` are `[redacted]`. Features must wrap codes and tokens in it, because an unlabelled alphanumeric code cannot be found by pattern at all.
- **Tests that should pin it.** One parametrised `test_redaction_shapes` that contains every sample above, including the leaking ones.

**F3. A replayed idempotency key is served before any permission check.** `apps/api/app/shared/idempotency.py:61-71`, `apps/api/app/shared/http/dependencies.py:64-73`

`run_once` returns the stored response before `work()` runs, and `work()` is where `NotePolicy.ensure_may_access` runs. I reproduced it: I patched the policy to raise `Forbidden`. A fresh PATCH then returned 403, but replaying an earlier key returned 200 with the old note body.

- **Why it matters.** Once P07 adds roles, a user whose access was revoked can replay any key from the last 30 days and read what the first call returned. For a request that issues a pickup code, that means the code.
- **Today.** The scope is `organisation:user`, so a user moved to another organisation does not match the old row. I tested that: same user in a new organisation with the same key got a fresh, independent write.
- **Fix.** Make authorisation a step the gate runs before `run_once`: a policy check as a dependency of the route, or a `permits(context)` callable passed to `WriteGate.run`. Alternatively store the actor's permission version with the row and refuse replay when it differs. Also shorten the retention (see F4).
- **Test that should pin it.** `test_replay_after_revocation_is_refused`, the same shape as my probe.

**F4. Full request content is kept in clear, with no allow-list, for 30 days.** `apps/api/app/shared/idempotency.py:16,26`, `apps/api/app/shared/audit.py:48`, `apps/api/migrations/versions/0002_kernel_tables.py`

- **What I saw.** I wrote a note whose body held `+254712345678, KRA A123456789Z, OTP 482913`. It appeared verbatim in `audit_entry.snapshot`, and the whole response sat in `idempotency_record.response` with a 30-day expiry. The outbox payload is clean: only `note_id` and `version`, and `last_error` holds a class name only.
- **Why it matters.** The audit table is append-only forever (I07), so a secret that reaches a snapshot cannot be removed. The note is throwaway, but its pattern is what P08 onwards will copy. A "create parcel" response will hold a pickup code and a "register device" response will hold a token. The idempotency table also gets purged only by the worker; if the worker is down the table keeps growing.
- **Fix.**
  - Reduce retention to 24 to 72 hours.
  - Let a route declare which response fields may be stored (an allow-list), or store only the resource id and status code and rebuild the body on replay.
  - Give `AuditRecord` and `Outbox.enqueue` a guard that rejects keys for which `is_sensitive_name` is true (reuse the same list).
  - Add a purge that does not depend on the worker, or an alert on the row count.
- **Tests that should pin it.**
  - `test_audit_snapshot_refuses_sensitive_keys`.
  - `test_outbox_payload_refuses_sensitive_keys`.
  - `test_idempotency_response_not_stored_for_flagged_routes`.

**F5. No request body size limit, and the whole body is read before anything is validated.** `apps/api/app/shared/http/dependencies.py:85`

- **What I saw.** A signed-in client sent 5 MB and 40 MB bodies. The server read, hashed, parsed and validated all of it (1.9 s for 40 MB) and only then answered 422. The field limits (200 and 10,000 characters) apply after the body is in memory. I did not measure an unauthenticated caller, but FastAPI reads the body before it resolves dependencies, so it is likely the same.
- **Held up.** Very deep nesting (5,000 levels or more), a 5,000-digit integer and a huge `version` number all returned a clean 400 or 422 without a crash. A repeat of the nested array (500 levels) gave 422.
- **Fix.** An ASGI middleware that rejects a `Content-Length` above a small cap (for example 64 KB for JSON routes) and counts streamed bytes when the header is missing. Also set the limit at the proxy.
- **Test that should pin it.** `test_oversize_body_is_refused_before_reading` (413 and the body iterator not exhausted).

**F6. A missing `ENVIRONMENT` is treated as `local`, so the stub-actor guard fails open.** `apps/api/app/shared/settings.py:18,27`, `.env.example:1`

- **What I ran.** `Settings(ENVIRONMENT missing, STUB_ACTOR_ENABLED=true)` is accepted with `environment='local'`. The check does refuse `production`, `Local` and an empty string, and accepts `test`. With the stub off, every header combination I tried gave 401 (`X-Stub-*`, `X-User-Id`, `X-Forwarded-User`, a bearer token, a cookie), so headers cannot choose the actor when it is off. The default is off, so two mistakes are needed to open it: the stub flag on and the environment name missing. The example env file also ships `ENVIRONMENT=local`, so copying it to a production host is the likely route.
- **Why it matters.** If it opens, any caller can be any user in any organisation.
- **Fix.**
  - Make `environment` required with no default.
  - Log a WARNING on start when the stub is on.
  - Make the example file say `ENVIRONMENT=CHANGE_ME`.
  - Optionally also require the database host to be loopback or a socket when the stub is on.
- **Tests that should pin it.**
  - `test_settings_refuse_stub_without_explicit_environment`.
  - `test_env_example_has_no_development_environment`.

### Low

**L1. API docs are public.** `apps/api/app/main.py:37-41`. `/docs`, `/redoc` and `/openapi.json` return 200, and the schema names the stub headers. Set `docs_url=None`, `redoc_url=None` and `openapi_url=None` outside local and test. Test: `test_docs_disabled_in_production`.

**L2. Readiness is unauthenticated, uses the shared pool and names the failure.** `apps/api/app/shared/http/health.py:16-22`. Each call takes a pool connection and runs two queries. I measured: 41 ms baseline; 60 concurrent calls took at most 0.37 s and note calls stayed at 10 to 70 ms, so a small flood does not hurt. With the pool fully held, `/health/ready` waits 5 s and then returns `503 {"database":"unreachable"}`, and the note routes behave the same, so readiness shares the pool with real traffic. The body also says `behind` or `unreachable`. Cache the answer for about 1 s, return only `{"status":"not_ready"}` and bind the route to the internal listener or proxy rule. Test: `test_ready_body_has_no_detail`.

**L3. The client chooses the "quotable reference".** `apps/api/app/shared/http/middleware.py:21-25`. Any 8 to 64 character `[A-Za-z0-9_-]` `X-Request-Id` is accepted and becomes the error reference, the audit `request_id` and the outbox `request_id`. I sent `victim-request-id-0001` and it came back as the response header. Another caller can reuse a real reference, which muddles support lookups and log correlation. Digit-only and CRLF values were replaced, so there is no header or log injection. Always generate the reference on the server; keep the client id as a separate `client_request_id` field. Test: `test_error_reference_is_server_generated`.

**L4. `version` accepts loose types.** `apps/api/app/features/note/router.py:16`. `"version": "2"` was accepted and applied (the note moved to version 3), and `true` was read as 1. Use `StrictInt` for `Version`. There is no `If-Match` support: a version sent in a header or the query string is ignored and the body field is then reported missing (422), which is safe. Test: `test_version_must_be_an_integer`.

**L5. The append-only trigger is bypassable by roles that should never be used by the app.** `apps/api/app/shared/table_access.py:13`. The trigger is a plain `ENABLE` (`tgenabled='O'`). I ran as the cluster superuser: `SET session_replication_role=replica` then `UPDATE audit_entry` changed the row. As the owner: `ALTER TABLE … DISABLE TRIGGER` then an update changed the row. Both roles are administrators by design, and the runbook already keeps the owner URL off the API and worker hosts. Create the trigger `ENABLE ALWAYS` so replica mode and logical replication do not skip it, and keep the owner credentials out of the app environment (the runbook line is right; a deploy test would pin it). Test: extend `test_append_only_tables_refuse_update` to assert `tgenabled = 'A'`.

**L6. A few small gaps on the app role.** `apps/api/provision/roles.sql:17-26`. Found by probing as `easylocker_app` in a throwaway cluster:
- `CONNECT` on `postgres` and `template1` is still granted to `PUBLIC`, and the role can read the catalogue (`pg_roles`).
- `lo_create(0)` works, so the role can store large objects.
- `ALTER ROLE easylocker_app SET statement_timeout=0` succeeds for itself. The engine's per-connection limits are in `app/shared/engine.py`, but the role can switch them off.

None gives write access to protected data. Revoke `CONNECT` on those two databases from `PUBLIC` when provisioning a cluster, set role-level timeouts and `CONNECTION LIMIT`, and revoke `EXECUTE` on the large-object functions from `PUBLIC`. Add a provisioning test that lists the app role's privileges so a change is noticed.

**L7. The settings object prints the database password.** `apps/api/app/shared/settings.py:16-29`. `repr(Settings(...))` and `str(...)` show `PostgresDsn('postgresql+psycopg://u:p@h/d')`, and the `Kernel` dataclass holds the settings. Nothing logs it today, and the redaction filter masks `://user:pass@`, but any debug print or error report that formats the kernel would show the password. Hold the URL as `SecretStr` or a small type with a masked `repr`. Test: `test_settings_repr_has_no_password`. (Validation errors do hide input; I fed a bad URL with a password and nothing leaked.)

**L8. Audit rows can be forged by the app role.** `apps/api/app/shared/audit.py`. As `easylocker_app` I inserted an `audit_entry` row with an invented action and subject. That is by design (the app needs `INSERT`), and I07 only promises that history is never edited, which held. Anyone who controls the app or finds an injection can add false entries, and the times come from the app clock. For later: a hash chain over rows or inserting through a `SECURITY DEFINER` function that stamps time and sequence. Record it as a known limit.

**L9. Writes return a plain response, so `response_model` does nothing on them.** `apps/api/app/shared/http/dependencies.py:73`. The note routes are safe because each `work()` returns the `NoteView` model (no `organisation_id` in any response I saw). A future route that returns a row model through `writes.run` would leak every field with no filter. Let `WriteGate.run` take the response model type and validate through it.

**L10. Smaller notes.**
- The cursor is unsigned and accepts a JSON object in place of a pair (`pagination.py:43` unpacks dict keys). It is harmless because every query filters by organisation. See "What held up".
- Nothing limits the rate of requests, and every write keeps a 30-day idempotency row. Out of scope for this unit, but it belongs on the plan before sign-in.
- The worker and API share one database role. Later, give the worker its own role.
- `request_id` tags and the redaction run only on the root handler; any logger given its own handler would skip redaction. Nothing does today.

## What held up

- **Cross-organisation notes.** A note from another organisation gave the same 404 body (`Note not found.`) as one that does not exist, for GET, PUT, PATCH and archive. This included a wrong version: 404, not 409, so a stale version is not an existence oracle. The list shows only the caller's organisation. A different user in the same organisation can read the note (intended for now). DELETE is 405. A note id in the body, or `organisation_id` on create, is refused (422).
- **Mass assignment.** All request models forbid extra fields. `organisation_id`, `version`, `id`, `created_at`, `updated_at` and `status` were each refused on create. PUT without `body` or `version` gave 422. PATCH with only a title kept the body. PATCH with no change, with `null`, or with a `status` field gave 422. Responses never include `organisation_id`.
- **Idempotency.**
  - Same key and body returned the first response with `Idempotency-Replayed: true`.
  - Same key with another body or another route gave 422 `idempotency_key_reused`; so did a different query string.
  - A different organisation, or a different user in the same organisation, got a separate row.
  - 8 concurrent requests with one key produced 1 note, 1 first response and 7 replays.
  - Failed requests are not stored, so a retry with a corrected body and the same key works.
  - Key length and character set are enforced (16 to 128, `[A-Za-z0-9_-]`).
  - Key order and whitespace in the JSON did not matter.
- **Versioning.** 8 concurrent writes with one version gave exactly one 200 and seven 409. A concurrent archive and revise gave one winner and one 409. Archived notes refuse edits (409 `note_archived`).
- **Stub actor.** When it is off, all header combinations I tried gave 401. It cannot be chosen by a client header, and `production` plus stub on is refused at start.
- **Database roles.** Run as `easylocker_app` in a fresh migrated database, all of these failed:
  - `CREATE TABLE`, `CREATE SCHEMA`, `CREATE FUNCTION`, `CREATE TEMP TABLE`, `ALTER TABLE`, `DROP TABLE`.
  - `DISABLE TRIGGER`, `DROP TRIGGER`.
  - `UPDATE`, `DELETE` and `TRUNCATE` on `audit_entry`, including `UPDATE … WHERE false` and `INSERT … ON CONFLICT DO UPDATE`.
  - `SET session_replication_role`, `SET ROLE easylocker_owner`, taking ownership, and `GRANT UPDATE` (a no-op; the ACL stayed `ar`).
  - `COPY … PROGRAM`, `pg_read_file`, `ALTER SYSTEM`, `CREATE EXTENSION`, `CREATE ROLE`, `CREATE DATABASE`, writing `alembic_version`.
  - `PUBLIC` has no `USAGE` on the schema, the app has `USAGE` without `CREATE`, `TEMP` is revoked, and there are no default privileges, so a future table is invisible until a migration grants it.
- **Trigger.** For the owner and the superuser, `UPDATE`, `DELETE` and `TRUNCATE` (also `TRUNCATE … CASCADE`), `MERGE` and `INSERT … ON CONFLICT DO UPDATE` were all refused with `restrict_violation`, even when no row matches. `refuse_mutation` fixes its `search_path`. Writing through a view is refused too.
- **SQL built from input.** Nothing takes user input into SQL text. The only `text()` calls are fixed strings in `schema_revision.py`, and the DDL helpers take constants from migrations. There are no sort or filter parameters (extra query parameters are ignored). `limit` is bounded 1 to 100. I sent injection strings in title, body, cursor timestamp and cursor id: all 422 or stored as data.
- **Cursor.** Tampered, naive, nested, too deep, NaN, NUL, ordinal-date, year 1 and year 9999 cursors never gave a 500. Another organisation's cursor only returns that caller's own rows (it carries a timestamp and an id, nothing else), and the organisation filter is always applied.
- **Errors.** No stack, SQL or table name in any response. A `RuntimeError` carrying a code, a password and a database URL gave the generic 500, and none of the three reached the log. A wrong database password gave 503 with no leak. A NUL character in a title gave a clean 422. Validation errors name the field and rule but never echo the value.
- **Settings.** Bad URLs do not echo the password in the validation error. Passwords for the local cluster are generated, stored `0600`, and the SYSTEM_CLUSTER_PORTS guard refuses 5432, 5433 and 5434. `roles.sql` reads passwords from the environment, not the command line.
- **Headers.** `nosniff` and `no-store` are set; a CORS preflight gets 405 with no `Access-Control-*`; TRACE is refused; the access log is off.

## What I did not check

- The real server process: `uvicorn` settings, TLS, proxy headers, `Host` header handling, and what the load balancer limits (F5 and L2 depend on these).
- Unauthenticated body consumption and a true concurrent flood (my load was 60 threads from one process).
- Worker behaviour under hostile input: poison messages, lease timing and handler timeouts (the handler timeout is passed but not enforced, a reliability matter).
- Sign-in, CSRF and session handling: they do not exist yet. When P07 adds cookies, the `Idempotency-Key` header is not CSRF protection.
- Dependency audit (`pip-audit`, lockfile review), secret scanning of the repository, and the web and mobile parts.
- A full run of the unit's own test suite; I ran only my own probes. Downgrades of migrations in a production-like database.
- Timing differences between a found and missing note (the 404 bodies are identical; I did not measure latency).

## Design-quality attributes applied

Security, integrity and safety got the main attention (the six skills' checklists above). Operability showed up in L2 and F5, and maintainability in the shape of the fixes: one place for authorisation, one `Secret` type, one list of sensitive names reused by logs, audit and outbox.
