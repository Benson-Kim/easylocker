# U11 identity, organisations and roles: independent security review

Reviewed: the identity feature as merged in `0640f69` (branch `docs/implementation-plan`), read in the working tree at `06eb326`. The only later changes to it are new permissions for places, prices and parcels. Date: 2026-12-24.

Paths are under `apps/api/app/` unless they start with `apps/`, `docs/` or `tests/` (`apps/api/tests/`). **Reproduced** means a scratch probe, run against unmodified code on a throwaway local database, gave the stated result. Everything else comes from reading.

## 1. Executive Summary

### Security rating: **7/10 - careful secrets, sessions and tenancy, but staff can give themselves seller powers and strangers can lock people out**

Security here means:

- only the right person gets a session, and it ends when it should;
- a role gives its own permissions and nothing more;
- one organisation cannot see or change another;
- a stranger learns nothing about who has an account;
- secrets and tax numbers stay out of storage, logs and errors.

The basics are done well. Tokens are random and stored only as hashes, codes are keyed and single use even under concurrent requests, roles are read again on every request, and organisation checks hold on every route. The invitation-withdrawal name leak is fixed and tested.

The main weakness is who may be invited where. An operations clerk can make themselves administrator of any seller and then remove the real owner. The other gaps are about abuse at volume: cheap lockouts, a guessing allowance that never runs out, and no limits on signed-in writes.

### Verdict

**Fix before anything depends on it: SEC-01.** The merge can stay. Parcels, recipients and seller money already rely on the separation it breaks. Fix SEC-02 to SEC-07 before real users or a real SMS provider. The rest can follow.

## Highest-priority findings

| ID | Severity | Finding | Reproduced |
|---|---|---|---|
| SEC-01 | High, depending on business requirements | Operations staff can make themselves administrator of any seller and remove its owner | Yes |
| SEC-02 | High | Ten requests every 15 minutes keep a person locked out for good | Yes |
| SEC-03 | Medium-high | Staff with power over every organisation can sign in with an SMS code alone, and the guessing allowance renews every hour | Arithmetic |
| SEC-04 | Medium | Parallel sign-ins take longer for an account that exists | Yes |
| SEC-05 | Medium | A tax number can be tested for registration, and claimed without proof | Yes |
| SEC-06 | Medium | Invitations and code messages have no overall limit | Yes, invitations |
| SEC-07 | Medium | Setting a password tests emails without any limit | Yes |
| SEC-08 | Medium-low | The first inviter names the account for good | Yes |
| SEC-09 | Medium-low | A waiting code survives sign-out-everywhere and a password change | Yes |
| SEC-10 | Medium-low | Failed sign-ins leave almost no trace | Yes |
| SEC-11 | Medium-low | A system actor without an organisation reaches everything | By design, tested |
| SEC-12 | Medium-low | The route matrix does not cover the whole application | Reading |
| SEC-13 | Low | A former member's current name and phone stay readable | Yes |
| SEC-14 | Low | Smaller points | Reading |

# 2. Scope and Threat Model

**Scope.** `features/identity`, migration `0003_identity.py`, `seed_admin.py`, `docs/runbooks/identity.md`, their tests, and the kernel additions: `access.py`, `keys.py`, `network.py`, `http/access.py`, `http/actor.py`, `http/client_address.py`, `reload=`, `Consumer.prepare`, `allow_read` and the `REFERENCE` mark.

**Assets.** Sessions, password hashes, one-time codes, memberships and roles, tax numbers, phone numbers, seller data.

**Actors.** A stranger who knows a phone number or email; a signed-in member trying to gain more; a seller looking at another seller; an operator employee going beyond their job; someone with a stolen session or a copy of the database or logs.

**Trust boundaries.** Client to API, proxy to API (address), API to PostgreSQL and Redis, API to worker (outbox), worker to message provider, operator staff to seller organisations.

### Review by component

| Component | Assessment |
|---|---|
| Sign-in answers | Body, status, headers and SQL statements match for unknown and wrong. Timing differs under parallel requests (SEC-04) |
| One-time codes | 6 digits, 10 minutes, 5 tries, one live code, HMAC bound to row and person. Eight concurrent uses gave one session. SEC-03, SEC-09 |
| Sessions | 256 random bits, SHA-256 stored, fixed 7 days, revocable. Sign-out-everywhere ends every stored session. SEC-09 |
| Lockout and limits | Limits hold with Redis down. The lock is a weapon (SEC-02). Signed-in writes have none (SEC-06, SEC-07) |
| Function-level access | Every feature route has one rule. SEC-12 |
| Object-level access | Scope comes from the policy and is applied in SQL. Outside it is always 404 |
| Roles | Staff cannot raise themselves inside the operator. They can through a seller (SEC-01) |
| Mass assignment | Unknown fields are refused on every model, and tests cover it |
| Tax number | Encryption and index are sound. Uniqueness holds under concurrency. SEC-05 |
| First administrator | Runs once, enforced by a unique index. The password is never printed |
| Logs, audit, outbox | No code, token, password, phone or tax number found in any of them. SEC-10 |
| Web and mobile | Not part of this unit |

# 3. Detailed Findings

## SEC-01 - High, depending on business requirements: operations staff can make themselves administrator of any seller

### Evidence

`features/identity/policy.py:24-28` protects only the operator's own organisation:

```python
if kind is OrganisationKind.OPERATOR:
    actor.scope_for(Permission.STAFF_MANAGE)
```

`features/identity/commands/members.py:65-93` never compares the invited person with the inviter. Operations holds `users.manage` everywhere (`domain/roles.py:91`), but not `recipients.*`, `seller_money.read` or `parcels.book`, which belong to seller roles (`domain/roles.py:117-131`).

Probe: a clerk with only `operations` invited their own number as `seller_admin` of a seller, accepted, and switched to it.

- They gained `parcels.book`, `parcels.cancel`, `parcels.return`, `recipients.manage`, `recipients.read` and `seller_money.read`.
- `GET /recipients` answered 200.
- They removed the real owner (200), whose next request got 403. The last-administrator rule did not help, because the clerk was now an administrator.

A system administrator can do the same.

### Why it matters

One clerk can read a seller's recipients and money, book parcels in its name and shut the owner out, without the seller agreeing or being told. The role table says operations cannot do this, so anyone relying on it is misled. The audit trail records the invitation and acceptance, so it can be found afterwards but is not prevented.

### Recommended remediation

Decide what staff may do for a seller, then put it in the policy. A safe default:

```python
def invite_into(self, actor: Actor, organisation: Organisation, *, invited: UUID, has_admin: bool) -> None:
    self.manage_members_of(actor, organisation.kind)
    outsider = actor.organisation_id != organisation.id
    if outsider and (invited == actor.id or has_admin):
        raise Forbidden("An administrator of this organisation can add people.", code="not_yours_to_staff")
```

- Staff may invite the first administrator of an organisation that has none, and nobody else.
- Refuse people who hold an active operator role, so two colleagues cannot invite each other.
- Staff removal of a seller's administrator should be a separate support action that tells the seller.

### Tests

Operations and system administrators cannot invite themselves or a colleague into a seller, cannot add a second administrator, and can still invite the first one. Note that `tests/features/identity/test_members.py:209-210` currently asserts that staff may invite into a seller with an administrator.

## SEC-02 - High: ten requests every 15 minutes keep a person locked out for good

### Evidence

- `domain/user.py:9-10`: ten failures lock the account for 15 minutes, for both ways of signing in.
- `commands/sign_in.py:103-116`: a wrong code counts even when no code was ever requested, so there is nothing to guess.
- `commands/codes.py:33`: a locked account is sent no code.
- `domain/limits.py:20-24`: the per-account limits have the same effect on their own, because they count by what was typed, whoever typed it.

Probe with the full limits: ten wrong codes at the start of each 15-minute window. The owner's **correct password was refused in 8 of 8 windows** and no code was sent. The same probe with the halved limits used when Redis is down did not lock the account, because only five codes are allowed.

### Why it matters

The attacker needs only a phone number and about one request every 90 seconds, far below any address limit. A new deployment has one system administrator, so the whole operation can be kept out of its own system. Riders and point staff cannot work.

The runbook says the lock ends by itself after 15 minutes. That is true once, but the attacker can start the next one at once.

A stranger can also use up someone's five code requests an hour, and each new code cancels the one they are typing (`commands/codes.py:37-40`).

### Recommended remediation

1. Do not count a wrong code when no live code exists.
2. Count failures separately for passwords and codes, so attacking one leaves the other open.
3. Replace the hard lock with limits on the pair of account and address neighbourhood, plus a higher account-wide limit for spread-out guessing.
4. Let a device that signed in before use an allowance of its own.

Removing the lock alone is not enough, because the account limits also refuse the owner. Keep a firm total for code guesses (SEC-03).

### Tests

Wrong codes without a live code never lock. Failures on one method leave the other working. Guesses from address A do not refuse the owner at address B. The account-wide limit still stops guesses from many addresses.

## SEC-03 - Medium-high: staff can sign in with an SMS code alone, and the guessing allowance never runs out

### Evidence

`commands/sign_in.py:103-109` treats every account alike, and `domain/session.py:69-71` lets that session replace the password. A `system_admin` therefore has one factor: a 6-digit code to a phone. Sessions last 7 days for every role (`domain/session.py:8`).

Guesses are limited per hour, not in total. Five code requests an hour with five tries each give about 25 guesses an hour, even with the locks between them:

| Attack | Guesses | Chance of success |
|---|---|---|
| One account, one day | 600 | 0.06% |
| One account, one year | 219,000 | about 20% |
| 1,000 accounts, one day | 600,000 | about 45% that at least one falls |

The last row needs roughly 35 addresses at 60 sign-ins in 5 minutes.

### Why it matters

A SIM swap, or patient guessing, against one staff member gives power over every organisation. Only the victim's flood of messages would reveal the guessing.

### Recommended remediation

- Require a second factor for roles whose rule has `spans=True`: password and code now, a passkey or authenticator later.
- Add a daily limit on wrong codes for each account, after which only another method works.
- Shorten staff sessions and add an idle limit.
- Alert on the total rate of wrong codes.

### Tests

A code alone does not open a session with spanning permissions. Wrong codes over 24 hours stop at the daily limit even as hourly windows pass.

## SEC-04 - Medium: parallel sign-ins take longer for an account that exists

### Evidence

`commands/sign_in.py:97-98` takes the user's row lock and then runs Argon2 while holding it:

```python
user = self._users.by_email_locked(command.email) or User.decoy(uuid4(), now)
right = self._passwords.matches(user.password_hash, command.password)
```

Requests for a real account queue behind each other. Requests for an unknown one run side by side.

Probe, 8 parallel wrong passwords, 8 rounds, on a busy machine and without a network: median **519 ms for a known email, 326 ms for an unknown one**. No unknown round (at most 450 ms) was slower than any known one (at least 458 ms). A real network adds noise, so expect to need more rounds.

One request at a time does the same statements and the same hash, which `tests/features/identity/test_sign_in.py:44` checks. That test cannot see this.

### Why it matters

It undoes the careful decoy. Eight requests fit inside the account limit of ten. The lock also holds a database connection during the slow hash.

### Recommended remediation

Read the hash without a lock and verify it with no transaction open. Then lock the row, check that the hash is unchanged, and record the result. Alternatively take `pg_advisory_xact_lock` on a hash of the typed email or phone, known or not, so both queue alike.

### Tests

With the hasher replaced by one that waits on a barrier, two parallel attempts on a known account must both reach it, as they do for an unknown one.

## SEC-05 - Medium: a tax number can be tested for registration, and claimed without proof

### Evidence

`tables.py:84` makes the index unique, and the violation becomes a 409 (`shared/http/errors.py:164-170`). Probe: a pending seller sent `PATCH /organisations/{own}` with a registered KRA PIN and got **409**. A free one gave **200**. Neither route has a rate limit.

The test at `tests/features/identity/test_organisations.py:149-155` checks that the message does not mention tax, but the status alone answers the question.

### Why it matters

Anyone running an unapproved seller can check who is a customer. They can also claim a competitor's number before it registers. The real owner then gets an unexplained conflict, and I42 works against them.

### Recommended remediation

Accept the number as a claim while `kyc_level` is 0, and enforce uniqueness when it is verified. Until then, limit attempts per person (for example 5 a day), and log conflicts so support can act.

This changes I42, so amend `docs/domain/invariants.md` with it.

### Tests

An unverified duplicate gets the same answer as a free number. Two concurrent verifications of one number leave one winner. The attempt limit holds.

## SEC-06 - Medium: invitations and code messages have no overall limit

### Evidence

`identity.throttle` is called only in `router/sign_in.py:78,93,108` and `router/account.py:149`. `router/members.py:81-93` and `router/organisations.py:107-132` have no limit. Probe with limits active: 60 invitations in a row, all 201.

Each invitation creates an account for the typed number (`commands/members.py:71-73`). From then on anyone can have codes sent to it. `domain/limits.py:22-24` limits codes by phone and address, but not in total.

### Why it matters

One pending seller can enrol thousands of numbers, then request codes from many addresses. The operator pays for the messages, and strangers receive codes they never asked for. It also stores personal data of people who never agreed. There is no provider yet, so no money is at risk today.

### Recommended remediation

- Limit invitations and registrations per person and per organisation, with a lower limit while the organisation is pending.
- Add a daily total for codes sent, checked in the worker, with an alert.
- Delete accounts whose invitations were never accepted after a set time.

### Tests

The limit applies per organisation and survives Redis being down. Reaching the total stops sending and raises the alert.

## SEC-07 - Medium: setting a password tests emails without any limit

### Evidence

`router/account.py:148-149` counts attempts only when a current password is sent. After a code sign-in none is needed, so nothing is counted. An email in use fails at `commands/account.py:90` with 409, and everything rolls back.

Probe with limits active: 40 attempts with the administrator's email, all 409, and the session still worked.

### Why it matters

Any member can test which emails have accounts, as fast as the server answers, for 15 minutes after each sign-in. Each try also costs an Argon2 hash (`commands/account.py:88`). A free email ends the test by succeeding, but the person can sign in and start again.

Emails are also never verified, so someone can take an address that is not theirs and block its owner.

### Recommended remediation

Always count, by person. Send a confirmation to the address and answer the same way whether or not it is taken. Set it only when confirmed.

### Tests

The limit applies without a current password. A taken and a free email give the same answer.

## SEC-08 - Medium-low: the first inviter names the account for good

### Evidence

`commands/members.py:71-73` creates the account with the name the inviter typed, and no route changes it. Probe: someone invited as "Rude Name" saw it as their own name before accepting anything. Once they join any organisation, its administrators see it too (`queries.py:281`).

### Why it matters

A stranger decides how a person appears to every later employer. A name such as "EasyLocker Support" could mislead colleagues.

### Recommended remediation

Leave `full_name` empty until the person signs in, and ask them for it. Add a route to change it.

### Tests

Two inviters with different names leave the account without a name until its owner sets one.

## SEC-09 - Medium-low: a waiting code survives sign-out-everywhere and a password change

### Evidence

`commands/account.py:63-67` and `:91` end sessions but leave `login_code` alone. Probe: a code issued before each action still signed in afterwards (200 both times).

### Why it matters

Both actions are what a worried person does to push an intruder out. An intruder who has seen a code gets back in for up to 10 minutes, and may then replace the password.

### Recommended remediation

Retire the live code in both commands, in the same transaction. In `sign_out_everywhere`, lock the user row first, so a sign-in in progress cannot finish just afterwards. `set_password_sign_in` already does this.

### Tests

An earlier code is refused after each action. A sign-in running at the same moment leaves no live session.

## SEC-10 - Medium-low: failed sign-ins leave almost no trace

### Evidence

`commands/sign_in.py:111-120` records an entry only when the account locks. The refusal is returned rather than raised, so the `request.refused` log line (`shared/http/errors.py:150`) is never written for it. Probe: a wrong password and an unknown account added no audit entry. Only the general request line with status 401 remains, without address or account.

`docs/runbooks/identity.md`, "Support questions", says `audit_entry` tells the four causes apart. It shows only locks.

### Why it matters

Password spraying across many accounts stays under every lock and cannot be traced. Support cannot answer why someone's sign-in fails.

### Recommended remediation

Log `sign_in.failed` with the method, a keyed hash of the account and of the address, and the cause. Add counters by cause and alert on them. Correct the runbook.

### Tests

Each of the four causes logs its own reason, with no readable contact.

## SEC-11 - Medium-low: a system actor without an organisation reaches everything

### Evidence

`shared/request_context.py:77-80` gives such an actor `Scope.all_organisations()` for any permission. `apps/worker/worker/delivery.py:206` builds one from whoever caused the event:

```python
actor = Actor.system(claim.message.actor.organisation_id)
```

Anonymous and provider actors have no organisation, so their events run with unlimited scope. No consumer calls a policy today, because identity's only one loads by id.

### Why it matters

This is the one kernel addition that weakens the scope guard for others. The first payment or message consumer that calls a policy will have every organisation in reach, and nothing will warn its author. A missing value should give less access, not more.

### Recommended remediation

Give `Actor.system` no scope by default. Add `Actor.system_for(organisation_id)` and an explicit `Actor.platform()` for the seed, dead letters and jobs. Have the worker pass an actor without scope when the event names no organisation. `tests/test_access_and_keys.py:52-55` asserts today's behaviour and must change.

### Tests

A consumer handling a provider's event cannot obtain a scope without naming an organisation.

## SEC-12 - Medium-low: the route matrix does not cover the whole application

### Evidence

`tests/features/identity/test_access.py:102` walks `FEATURE_ROUTERS`, not the application. `main.py:91` also mounts the health router, and a line added there would be missed. The walks of `app.routes` in `tests/test_http_kernel.py` look for a read or write entry, not an access rule, and use the sample application. A public route with a proper read or write entry would pass both.

No route is missing a rule today. The matrix does find every feature route, refuses two rules on one route, and compares each rule with a written list.

### Why it matters

I40 promises that an unprotected route fails the build. That holds only for routes added in the usual place.

### Recommended remediation

Walk `create_app().routes`, list the health routes as public, and fail on any mounted route that is not an `APIRoute`. Better, make `create_app` refuse to start when a route has no rule, as `refuse_unstorable_views` does for stored fields.

### Tests

An application with one extra router and no rule does not start.

## SEC-13 - Low: a former member's current name and phone stay readable

### Evidence

Removal keeps no invitee for someone who had accepted, so `queries.py:267-282` reads their live account. The list hides removed members, but a stale removal answers with the record (`router/members.py:149-154`).

Probe: after removal, the person's name and phone were changed in the database. Repeating the removal with version 1 returned 409 with the **new** name and phone.

### Why it matters

A former employer can keep reading someone's current number. No route changes a phone or name yet, so today it shows only what was already known.

### Recommended remediation

Do not load the account for a removed membership. Show the role and status only.

### Tests

The probe above, once a phone can be changed.

## SEC-14 - Low: smaller points

| Point | Evidence | Suggestion |
|---|---|---|
| A lost tax key makes the whole organisation unreadable. `UnreadableTaxId` is not an `AppError`, so reads and edits end in 500, and the bad value cannot be replaced | `queries.py:208`, `adapters/secrets.py:121-126` | Show the number as unavailable, log it, and let the edit go through |
| The message says operations can change a checked tax number. The rule refuses everyone | `domain/organisation.py:107-111` | Add the command or change the message |
| `FORWARDED_ALLOW_IPS=*` turns off address limits. Only the runbook says so | `docs/runbooks/identity.md:54` | Refuse to start with it outside development |
| Accepting an invitation sends no version, so the role can change between reading and accepting | `router/account.py:163-168` | Send the version that was shown |
| Two organisations inviting one number see the same `user_id` | `router/members.py:47` | Leave it out until the person accepts |
| The last-administrator count includes disabled people | `adapters/repositories.py:459-470` | Join the user's status before adding a route to disable accounts |
| The seed also reads its password from `.env`, where it may be forgotten | `seed_admin.py:25-26`, `shared/settings.py:17-18` | Read it from the process environment only |
| The plan asks for session rotation. Tokens stay the same for 7 days | `docs/IMPLEMENTATION_PLAN.md:388` | Build it with SEC-03 or record the decision |

# 4. Questions the review was asked

| Question | Answer |
|---|---|
| Unknown account and wrong secret alike? | Yes in body, status, headers and statements. Not in time under parallel load (SEC-04) |
| Can two concurrent verifications both succeed? | No. Eight at once gave one 200, seven 401 and one session. No test protects this |
| Is sign-out-everywhere complete? | For sessions, yes. A waiting code and a sign-in in progress escape it (SEC-09) |
| Limits with Redis down? | They hold, at half the count for each server |
| Any route without a rule? | None today. The test has a blind spot (SEC-12) |
| Is the withdrawal name leak fixed? | Yes, and tested, for withdrawn and declined invitations. A narrower leak remains (SEC-13) |
| Can the last administrator remove themselves? | No, by removal or by role change, and two cannot remove each other at once |
| Can staff grant themselves a role? | Not in the operator. Yes in any seller (SEC-01) |
| Can a member of one organisation act on another? | No. Reads, edits, invitations, role changes and removals all answer 404 |
| Is the tax number safe? | AES-256-GCM bound to its organisation, a separate index key, a unique index. Nothing in logs or errors. SEC-05 is about the answer, not the storage |
| Does the kernel weaken the scope guard? | `scope_for` for the system actor does (SEC-11). `reload=` runs `permit` first and is safe. `prepare`, `allow_read` and `REFERENCE` do not touch the guard |

`within` accepts any condition for a guarded table, even one that does not mention it. Identity uses this at `adapters/authentication.py:82-84`, correctly. It was possible before this unit, so reviewers must keep reading such conditions.

# 5. Strengths Worth Preserving

- `SignInCommands` runs a decoy through the same steps, and a test compares the SQL statements of both paths.
- `KeyedCodes` binds each code to its row and person. The code is made in the worker, so the outbox and request never hold it.
- `SessionAuthenticator` reads roles on every request, so removal works at once.
- `SignInThrottle` counts the address before the account, so a blocked address cannot use up someone's attempts.
- `SharedRateLimiter` counts in one step in Redis, hides contacts, and falls back to stricter local counting.
- `MemberCommands` locks the organisation, which settles the two-administrators race.
- The database refuses a role in the wrong kind of organisation through foreign keys, whatever the code does.
- `Invitee` keeps what the inviter typed separate from the account until the person agrees.
- Sign-in tokens are replaced, never stored, when a lost answer is repeated.
- Every request model refuses unknown fields.

# 6. Prioritized Roadmap

| When | Work | Findings |
|---|---|---|
| Now, before other features rely on it | Staff may not add themselves or colleagues to a seller | SEC-01 |
| Now, small | Retire codes on sign-out-everywhere and password change; count every password change; do not count codes when none is live; start-up check for route rules | SEC-09, SEC-07, SEC-02 (part), SEC-12 |
| Before real users | New lockout design; second factor for staff; hash outside the lock; failed sign-in log and alerts | SEC-02, SEC-03, SEC-04, SEC-10 |
| Before the SMS provider | Limits on invitations and on total messages | SEC-06 |
| Before the first payment consumer | No default scope for system actors | SEC-11 |
| With seller verification (P09) | Tax numbers unique when verified; names owned by the person | SEC-05, SEC-08 |
| Later | The low findings | SEC-13, SEC-14 |

# 7. Recommended Tests

## Guards no test would notice being removed

I removed the first six together, in memory, and ran the identity test files. All of them still passed. The last four come from reading.

| Guard | Where | What its loss allows |
|---|---|---|
| Row locks on the user and the live code | `adapters/repositories.py:104-108`, `:231-235` | One code opens many sessions. With both gone, eight concurrent uses gave eight sessions |
| Address counted before account | `commands/throttle.py:22-28` | A blocked address uses up the victim's attempts |
| Audit of member changes and sign-outs | `commands/members.py:168-170`, `commands/account.py:120-121` | Role changes and sign-outs go unrecorded |
| Membership check when a registration is repeated | `queries.py:190-191` | A removed owner replays the request and reads the organisation |
| Live check when a sign-in is repeated | `domain/session.py:63-65` | An ended session is reissued. The authenticator still refuses it |
| Organisation in the path must match the member | `adapters/repositories.py:412-418` | Nothing by itself: the answer's own filter (`queries.py:257-258`) rolls the change back. If both went, operations could change operator staff through a seller's path |
| The limit values | `domain/limits.py:19-24` | Tests read the same constants, so raising the code limit to 1,000 still passes |
| Token hash condition when a session is first used | `adapters/authentication.py:97` | A replaced token could be accepted once |
| Access rule on a route mounted outside `FEATURE_ROUTERS` | `main.py:91` | See SEC-12 |
| Row lock against a password change at the same moment | `commands/account.py:74` | A sign-in with the old password outlives the change |

## Tests to add

**Concurrency**
- One code used eight times at once gives one session.
- A password change and a sign-in with the old password, in both orders, leave no live session.
- Two parallel attempts on a known account both reach the hasher (SEC-04).

**Authorisation**
- Staff cannot put themselves or a colleague into a seller (SEC-01).
- Operations cannot change an operator member through a seller's path, tested with staff, whose scope is everything.
- A removed owner cannot replay their registration.
- The whole application has a rule on every route (SEC-12).

**Abuse**
- The six limit values are written out in a test.
- A refused address does not use up an account's attempts.
- Lockout, invitation, message and email limits (SEC-02, SEC-06, SEC-07).

**Evidence**
- Each member change, sign-out and password change writes its audit entry, with the right actor.
- Each cause of a failed sign-in is logged without a readable contact (SEC-10).

# 8. Final Verdict

**Fix SEC-01 before anything depends on it. Keep the merge, and fix SEC-02 to SEC-07 soon.**

The foundation is good and does not need to be reworked: every fix fits the existing policy, command and limiter objects. Two decisions belong to the owner: what operations staff may do inside a seller (SEC-01), and which second factor staff will use (SEC-03).

**Release recommendation:** not ready for real users until SEC-01, SEC-02 and SEC-03 are closed. Fine for continued development.

## Review checks

| Check | Result |
|---|---|
| Read all of `features/identity`, its tests, migration, seed, runbook and the kernel diff `3c21460..1ff4811` | ✅ |
| Drift since the merge: `git diff --stat 6bb0ea6 HEAD` on the reviewed paths | ✅ only additions for other features |
| 14 scratch probes against a throwaway PostgreSQL, localhost only | ✅ results quoted above |
| Identity test files with guards removed in memory | ⚠️ all identity tests passed, which is the finding in section 7. One kernel test failed, only because an extra debug route I mounted had no read view (SEC-12) |
| Identity test files on unmodified code | ✅ 78 passed, 1 warning in 54.68s; 105 passed, 1 warning in 62.66s (0:01:02) (two halves) |
| Rate limiting against a real Redis | ✅ covered by the identity tests, which start their own `redis-server` |
| Full suite, types and lint | ⚠️ not run, as instructed (shared machine) |
| System PostgreSQL clusters | ✅ never contacted |
