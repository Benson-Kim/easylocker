# Using the shared kernel

How a feature reads, writes and answers through `apps/api/app/shared`. `apps/api/devdb/sample` is a small working feature that does all of this, and the tests run it.

## Request hash key

`REQUEST_HASH_KEYS` is required by the API. Every keyed write stores a hash of its request, so that a reused key with another body is refused. The hash uses this key, because a plain hash would let anyone who can read the database guess the codes and passwords that were sent.

| | |
|---|---|
| Format | `VERSION:KEY`, separated by commas. The first signs, the others still verify |
| Make a key | `python3 -c "import secrets; print(secrets.token_urlsafe(32))"` |
| Rotate | Put the new key first with the next version: `2:new,1:old`. Remove the old one 30 days later |
| Leaked | Remove the old key at once. Repeats of its requests then get 409 `response_not_kept` and have no effect |

During a rollout, first add the new key in second place everywhere, then move it to the front. Otherwise an old server answers a repeat of a new request with that 409. `make db-start` makes a key for local work. Keep it apart from database backups.

## Reads

A route takes `SignedInReads` (or `AnonymousReads`) and answers with a view that extends `ReadView`. The kernel fills in `as_of`, the server time just before the data was read. For a list, date the page and not its items. The connection is returned before the response is sent.

Authentication that needs the database uses `kernel.read(...)`: one short read that is over before the endpoint starts. Never keep a session open in a dependency. The write would need a second connection, and a busy server would lock up.

## Who may call a route

Every route declares one rule from `app/shared/http/access.py`, on the route or on its router:

| Rule | For |
|---|---|
| `requires(Permission.X)` | Most routes. The refusal names the role that can give access |
| `for_anyone_signed_in()` | What a person does to their own account |
| `open_to_everyone()` | Sign-in |

Add the route to `ROUTES` in `apps/api/tests/features/identity/test_access.py`. That test fails when a route has no rule, two rules or another rule than the one listed.

The rule refuses early, and it is not enough by itself. The feature's policy calls `actor.scope_for(Permission.X)`, which returns the records the permission reaches: one organisation, or all of them for the operator's staff. Pass that scope to `within`. A record outside it is `NotFound`, never `Forbidden`.

A new permission goes in `app/shared/access.py`, and `domain/roles.py` in identity says which roles hold it.

## Who may reach a row

- A table with one owner extends `OrganisationOwned` and is read through `within(statement, Table, scope)`.
- Any other table that not everyone may see extends `Guarded`, and the feature builds the condition. See `reach_of_loans` in the sample.
- Every guarded table a statement touches must be named in `within`, including joins, counts, `exists` and aliases. A subquery or CTE in `FROM` states its own. The session refuses the rest.
- `update_versioned` takes the version that was read, the new version from the aggregate, and the reach.

The guard cannot see into SQL written as text, and relationships loaded lazily are only checked when they run. Use neither for guarded tables.

## Writes

| Entry | For | Repeats |
|---|---|---|
| `SignedInWrites` | People | One idempotency key, one effect |
| `AnonymousWrites` | Registering, asking for a code | The same |
| `event_intake_from(authenticate)` | Devices and providers | The event's own number is unique in the feature's table |

**Stale versions.** Pass `latest=` to any write that can raise `StaleVersion`. The 409 then carries `clash`: the current version, the record as this caller may see it, when it was saved, and the role and organisation of who saved it. It never carries a person's name or id. For the last two, give `version=` to `AuditRecord` on every change to a versioned record.

**Two windows.** A person who belongs to two organisations can switch in one window while another still shows the first. A page sends the organisation it shows as `X-Expected-Organisation` with every request. `requires(...)` answers 409 `organisation_changed` when the session is for another one, before anything is read and before the idempotency record, so the same key works after switching back. A request without the header goes on as before. An id that is not one gets 422. What people see or do in their own account, such as `GET /session`, and what devices send, is not checked.

**Throttling.** Return `Refused(TooManyRequests(wait))` to keep the counter, or raise it to keep nothing. Both answer 429 with `Retry-After`. The same idempotency key works again when the wait is over.

**Batches.** Declare the list as `EventBatch[...]`: at most 100 events, and 256 KB for the whole body. Both limits are in the OpenAPI document. `intake.apply_each(events, work, quarantine)` gives each event its own transaction and one result. `applied`, `refused` and `quarantined` are all final, so the device drops its copy. `quarantine` must store what arrived as bytes, because text the database refused once is refused again. If the service itself is unwell, the whole request fails, nothing is quarantined, and the device sends the batch again.

## Answers that must not be stored

By default a response is stored for 30 days and returned to a repeat. The application does not start if such a view has a field named like a code, token, phone number or address. Declare the route with `@replays(...)`:

- `Replay.withheld()` stores nothing. A repeat gets 409 `response_not_kept`.
- `Replay.rebuilt(keep, load)` stores what `keep` returns, such as an id, and `load` builds the answer again. When loading needs something built at startup or the caller's token, leave `load` out and pass `reload=` to `run`.

### Sign-in

A sign-in whose answer is lost has already used the code, and the token was never stored. Use `rebuilt`:

1. `keep` returns only the session's id. Name it `sign_in_id`, because names containing `session` are refused.
2. `load` finds that session. If its token has **not been used**, it replaces the token's hash with a new one and returns the new token. The lost token stops working, so one session stays live.
3. If the token has been used, the first answer did arrive. `load` raises `Conflict`, and the person signs in again.
4. `load` runs in the write's transaction and must lock the session row, so that two repeats cannot both issue a token.

Only the holder of the idempotency key and the same request body, code included, gets this far. Limit it further with a short window, such as ten minutes after sign-in.

### Sending a one-time code

The outbox refuses codes, and the database holds only a keyed hash of one. So the consumer creates the code: it stores the hash, commits, and then sends. A retry makes a new code and replaces the hash, so only the last message works. Use `Lane.CODE` and a retry window as long as the code is valid.

## Errors

Every error body has `reference`, such as `E9TR 4K7M`. The same value is in every log line of that request, and of the messages it caused. Search the logs for it as shown, with the space.
