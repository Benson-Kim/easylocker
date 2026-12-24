# Sign-in, organisations and roles

The code is in `apps/api/app/features/identity`. How other features check permissions is in [kernel.md](kernel.md#who-may-call-a-route).

## The first administrator

Everyone else is invited by someone who can already sign in. On a new installation, after the migrations, run this from `apps/api` with the API's settings in the environment:

```bash
read -rs FIRST_ADMIN_PASSWORD && export FIRST_ADMIN_PASSWORD
```

```bash
python -m app.seed_admin EMAIL "FULL NAME" PHONE
```

It creates the operator's organisation and its first system administrator, once. A second run changes nothing. The password is never printed. Unset the variable afterwards.

## Keys

All use the format in [kernel.md](kernel.md#request-hash-key): `VERSION:KEY`, newest first.

| Setting | Used by | Rotate | Leaked |
|---|---|---|---|
| `LOGIN_CODE_KEYS` | API and worker, the same value | New key second everywhere, then first. Remove the old one after 10 minutes | Remove the old key at once. Codes on their way stop working and people ask for another |
| `TAX_ID_KEYS` | API | Put the new key first. **Keep the old ones**: rows written with a key can only be read with it, and nothing rewrites them yet | Rotate, then rewrite every row before removing the old key |
| `TAX_ID_INDEX_KEY` | API | Do not. Duplicates would no longer be found | Needs a new index for every row. There is no tool for it yet |

`LOGIN_CODE_KEYS` also hides phone numbers and email addresses in Redis. A new first key therefore starts the sign-in limits from zero.

Keep all of them apart from database backups. A lost `TAX_ID_KEYS` version means those tax numbers cannot be read again.

## Sign-in rules

| Rule | Value | Where |
|---|---|---|
| Session length | 7 days, not extended by use | `domain/session.py` |
| Code | 6 digits, 10 minutes, 5 tries, one at a time | `domain/login_code.py` |
| Lock | 10 wrong tries in a row, for 15 minutes, both ways of signing in | `domain/user.py` |
| Password | 12 to 128 characters | `domain/user.py` |

Limits are in `domain/limits.py`:

| Counted | By account | By address |
|---|---|---|
| Passwords tried | 10 in 15 minutes | 60 sign-ins in 5 minutes, both ways together |
| Codes tried | 10 in 15 minutes | |
| Codes asked for | 1 in 30 seconds, 5 in an hour | 30 in 10 minutes |

An IPv6 address counts as its /64. Many phones share one IPv4 address on mobile networks, so watch for 429 answers before lowering the address limits.

**Redis down.** Each server counts by itself and allows half. With several servers the total can be higher than usual. The log shows `rate_limit.redis_unreachable` every 5 seconds while requests arrive, and `rate_limit.redis_back` afterwards.

**Addresses.** Set `FORWARDED_ALLOW_IPS` to the proxies in front of the API. If it is missing, every request seems to come from the proxy and all users share one limit. If it is `*`, anyone can invent an address and avoid the limit.

## Forgotten password

The person signs in with a code to their phone and sets a new password within 15 minutes. Every session ends. There is no reset by email.

## Codes that do not arrive

There is no message provider yet. In `local` and `test` the worker prints codes, only when its output is a terminal. In every other environment a worker that serves the `code` lane does not start, and says `no message provider is set up`. To add one, implement `CodeSender` and choose it in `consumers.py`.

## Support questions

The answer to a failed sign-in is the same for a wrong password, an unknown account, a locked one and a disabled one. `audit_entry` tells them apart: look for `user.locked` with the person's id.

A person can be locked out by someone else who keeps guessing. The lock ends by itself after 15 minutes, and tries during it do not make it longer.

## Sellers

Only `operations` decides. A `system_admin` who needs to can give someone that role. `GET /sellers` lists those who wait, oldest first.

| Step | From | To |
|---|---|---|
| `approve` | pending | active |
| `reject` | pending | closed; the tax number can be registered again |
| `suspend` | active | suspended; no new bookings, existing parcels continue |
| `reinstate` | suspended | active |

Every step needs a reason and the version that was on the screen. Nobody can decide about an organisation they belong to. Reasons are kept in `organisation_decision` and not in the audit entry, so do not look for them there. The seller is not told: call them.

Documents can be listed and accepted or rejected. There is no way to upload one yet, and approval does not depend on them. Once a seller is approved, its tax number cannot be changed.

## Not built yet

- Old `session` and `login_code` rows are never deleted.
- No route to disable an account, change a phone number or edit a name.
- An invited person is not told. They see the invitation when they sign in.
