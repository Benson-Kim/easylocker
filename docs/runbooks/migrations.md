# Database migrations

Migrations run only through `make migrate`. The API and the worker never change the schema: they sign in as `easylocker_app`, which has no right to.

## Roles

| Role | Used by | May |
|---|---|---|
| `easylocker_owner` | `make migrate`, through `MIGRATION_DATABASE_URL` | Create, alter and drop objects in `public` |
| `easylocker_app` | API and worker, through `DATABASE_URL` | Only what each migration grants it, table by table |

An administrator runs `apps/api/provision/roles.sql` once per database; its header shows the command. Passwords come from the environment, not the command line. Give the API and worker hosts `DATABASE_URL` only. `MIGRATION_DATABASE_URL` belongs to the deploy step.

## Local database

`make db-start` creates and starts a private Postgres under `.local/` on 127.0.0.1 port 54390 and writes both connection settings, `ENVIRONMENT=local` and keys of its own to `.local/db.env`. Variables set in the shell win over that file, which is how CI keeps `ENVIRONMENT=ci`. That file takes precedence over `.env` while it exists. `make db-stop` stops the server, removes `db.env` and keeps the data. Set `DB_PORT` to use another port, on both commands. The ports of this machine's system clusters are refused.

The addresses in `db.env` start with `postgresql+psycopg://`, which `psql` cannot read. It then falls back to the default server, which is not this one. Change the start to `postgresql://` before giving one to `psql`.

## Deploy order

1. Take a backup, and know how to restore it.
2. Run `make migrate` with the new release's code.
3. Roll out the new release.
4. Run the contract step in a later release, never in this one.

During step 3 the previous release runs against the new schema. Readiness allows for that: a release is ready when the database is at its own revision or a later one, and not ready when the database is behind it. The health answer says only `not_ready`; the reason is in the log line `readiness.failed`.

## Expand, then contract

Every migration must leave the previous release working.

| Change | Release N (expand) | Release N+1 or later (contract) |
|---|---|---|
| Add a column | Add it nullable or with a constant default | Make it `NOT NULL` once every row and writer fills it |
| Rename a column | Add the new one, write both, backfill, read the new one | Drop the old one when no running release uses it |
| Change a type | Add a new column of the new type, then as for a rename | Drop the old one |
| Drop a column or table | Stop using it in code | Drop it |
| Add a `CHECK` or foreign key | Add it `NOT VALID` | `VALIDATE CONSTRAINT` |
| Add an allowed value to a `CHECK` | Replace the constraint with the wider one | Start writing the value only after this is deployed |
| Remove an allowed value | Stop writing it and move existing rows | Replace the constraint with the narrower one |
| Add an index to a large table | `CREATE INDEX CONCURRENTLY` in its own migration, inside `op.get_context().autocommit_block()` | |

Backfills on large tables run in batches outside the migration transaction.

## Rules for writing one

- Revisions are numbered `0001`, `0002` and so on, in one line. Two branches that take the same number conflict at merge; renumber the later one. Readiness compares these numbers.
- Do not edit a migration that has been deployed. Write a new one.
- Grant access in the migration that creates the table, with `allow_insert_update` or `make_append_only` from `app/shared/table_access.py`. Add `allow_delete` only for rows that expire. A table without a grant is invisible to the application.
- Mark an append-only model with `info={"append_only": True}`. A test compares that mark with the actual grants and trigger. Add the table to the required list in `test_required_append_only_tables_are_marked` too, so a forgotten mark fails.
- The meaning of the helpers in `app/shared/table_access.py` is part of history. Add a new helper instead of changing one.
- Two deployments cannot migrate at once. The second waits up to 5 seconds for the first, then fails without changing anything.
- Migrations wait at most 5 seconds for a lock, then fail and roll back. Run again at a quieter moment instead of raising the limit.

## Going back

`alembic downgrade -1` is tested for the newest revision and is meant for development. In production, prefer rolling back the code: the previous release works on the new schema. A downgrade that drops a column or table loses its data.

## Failure

A migration runs in one transaction, so a failure leaves the schema as it was. The exception is `CREATE INDEX CONCURRENTLY`, which can leave an invalid index behind: drop it, then run again.

## Known limits

- A second request with the same idempotency key waits up to 2 seconds for the first, then gets a 503. Sending it again is safe and returns the first response.
- Readiness shares the connection pool with requests. When every connection is busy it answers 503 after 5 seconds, so give the probe a longer timeout than that. It does not check Redis, because the API works without it: sign-in limits are then counted by each server alone.
- Free text can hold anything. Audit snapshots, outbox payloads and stored responses refuse fields with a sensitive name (code, token, phone, address and so on) and anything wrapped in `Secret`. They cannot tell that a field called `reason` contains a phone number. `audit_entry` is append-only, so such text cannot be removed by the application. Put changed field names and non-personal values in snapshots, not what people typed.
- The application role can insert audit rows, so someone who controls the application could add false ones. It cannot change or remove existing rows.
- An administrator can still disable the append-only trigger. Keep `MIGRATION_DATABASE_URL` away from the API and worker hosts.
