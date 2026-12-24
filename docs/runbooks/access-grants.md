# Runbook: hand-over codes

Design: `apps/api/app/features/access_grants/DESIGN.md`. Threats: `docs/domain/offline-codes.md`.

## Settings

`GRANT_CODE_KEYS` in the environment of the API and the worker, with the same value. `VERSION:KEY`, newest first, each key 32 random characters or more. The limits are in the settings registry under `grants.` and `custody.clock_skew_minutes`.

Outside development the worker does not start until a message provider is wired in `app/features/access_grants/consumers.py`: codes would be made and never arrive.

## Rotating the key

1. Put the new key first and keep the old: `2:new,1:old`. Restart the API and the worker together.
2. New codes use version 2. Old ones go on working.
3. When `SELECT count(*) FROM access_grant WHERE server_key_id = '1' AND status IN ('issued','pushed','armed')` is 0, wait as long as `custody.clock_skew_minutes`, then remove version 1.

If the key leaked, do the same and also replace the live codes: whoever has the key and the database can read them.

## "I did not get my code"

Open the parcel's codes, then **resend** (same code, same holder) with a reason. Nobody can choose another number: correct the recipient's phone on the parcel instead, which makes a new code. At most 5 sends an hour for one parcel and 30 for one member of staff.

## A locked code

Someone typed too many wrong codes. Look at `access_grant.refused` in the audit trail for the device or person. Check with the holder, then **replace**. It never happens by itself.

After `grants.max_codes` codes for one hand-off the answer is `too_many_codes`. Raising the setting is the only way on; decide with operations whether the parties are who they say.

## A device is lost

Revoking the device ends every live code it held, and the parcels get new codes. Until then the thief can use nothing without a code, but can guess offline up to the limit per grant.

## Events worth an alert

| Audit action | Meaning |
|---|---|
| `access_grant.used_after_closing` | An offline device accepted a code that was revoked or replaced (C32). Review the hand-off |
| `access_grant.guessing_stopped` | A window limit was reached |
| `access_grant.locked` | One grant reached its limit |
| `access_grant.limit_reached` | A hand-off needs a person |

The `access_grants.expire` job must run. If it stops, codes still refuse on time, but ciphertexts stay and no replacement is made.
