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

## How many buyers staff may see

A normal day of one person of support, on the high side: 70 callers, for each a search that shows three buyers and one phone number, and eight fresh pages of 25 names. That is 480 in the day, and about 125 in an hour with twelve callers and three pages. The lines for telling others are above that, and the most is twice the line. Change them when your own notices say otherwise: two people, at `/setting-requests`.

Names are counted after they were read and before they are sent. What was refused is not remembered as seen. When Redis is away each server counts by itself, with half the numbers.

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
| Staff (operations, support, finance, maintenance, system administrator) | Password and code together | `domain/staff.py` |
| Everyone else | Password, or code | |
| Session length | Staff 12 hours. Sellers and dispatchers 7 days. Riders and point staff 30 days. Never extended by use. With several roles the shortest counts | `domain/session_length.py` |
| Rest of staff | A staff session also ends after `staff.idle_minutes` (60) without use. The last use is written once a minute, so it can end a minute early. Others keep theirs | `SessionAuthenticator` |
| Buyers one person of the staff sees: each name on a list, each parcel opened, each phone number shown | Colleagues are told after `staff.looks_told_after` (200) in an hour or `staff.day_looks_told_after` (600) in 24 hours. `staff.looks_at_most` (400) and `staff.day_looks_at_most` (1200) are the most (`too_many_parcels`). The same one again within the hour is free, an open parcel 30 times. A page for staff has at most 25 names | `commands/looks.py` |
| Fresh sign-in of staff | `staff.fresh_minutes` (15) for giving or changing a staff role, and for settings that take two people. Taking a role away does not need it. Else `proof_needed` | `shared/fresh.py` |
| Code | 6 digits, 10 minutes, 5 tries, one at a time | `domain/login_code.py` |
| Wrong codes for one account | 30 in 24 hours, and 10 more for someone who gave the password or signed in from that address before | `domain/login_code.py` |
| Password | 12 to 128 characters | `domain/user.py` |

**Staff.** They send their email and password first. If those are right, the answer is `code_needed` and a code goes to their phone. They then send all three. A code alone answers `password_needed`. A staff role gives no permissions in a session opened with one proof, so someone who accepts a staff role signs in again. A person without a password cannot be given a staff role.

**There is no lock.** Wrong tries slow down whoever makes them. They never stop the owner from using the password, or from signing in at an address they used in the last 90 days.

Limits are in `domain/limits.py`. "One place" means one account tried from one address:

| Counted | From one place | One account, all addresses new to it | One address, all accounts |
|---|---|---|---|
| Passwords tried | 5 in a minute, 10 in 15 minutes, 15 in an hour | 40 in an hour | 300 sign-ins in 5 minutes, both ways together |
| Codes tried | 5 in a minute, 10 in an hour, 15 in a day | the daily total above | |
| Codes asked for | 1 in 30 seconds, 3 in 5 minutes, 5 in an hour | 15 in an hour | 30 in 10 minutes |

After a right password, a staff member gets up to 5 codes an hour, counted apart from the codes strangers ask for.

| Signed-in action | Limit |
|---|---|
| Setting an email or password | 10 a day for each person |
| Inviting people | 50 a day for each person, 100 for each organisation, 10 for an organisation not yet approved |
| Registering a business | 5 a day for each person. Staff who register for others are not counted |

An IPv6 address counts as its /64. Many phones share one IPv4 address on mobile networks, so the sign-in limit is high and the limits for one account do the real work. Watch for 429 answers before lowering an address limit. Codes asked for still stop at 30 in 10 minutes from one address.

**Redis down.** Each server counts by itself and allows half. With several servers the total can be higher than usual. The log shows `rate_limit.redis_unreachable` every 5 seconds while requests arrive, and `rate_limit.redis_back` afterwards.

**Addresses.** Set `FORWARDED_ALLOW_IPS` to the proxies in front of the API. If it is missing, every request seems to come from the proxy and all users share one limit. If it is `*`, anyone can invent an address and avoid the limit.

## Forgotten password

The person signs in with a code to their phone and sets a new password within 15 minutes. Every session ends. There is no reset by email.

Staff cannot do this, because a code alone does not sign them in. Another system administrator removes their staff role. They then sign in with a code, set a password, and are invited again. **Keep two system administrators.** If the only one forgets the password, no route can bring it back.

## Email already in use

Setting an email and password always gives the same answer and ends every session, even if the email belongs to someone else. In that case nothing changes and the person's own phone gets a message saying so. `audit_entry` has `user.credentials_not_changed`.

## Who becomes staff

Two people give every role with the platform, except `rider`. A system administrator asks at `POST /staff-requests`, with a reason. Somebody else of operations, or another administrator, approves. A member gets the role at once, and anybody else is invited. One person can take a role away, so that it is quick.

| Rule | Refusal |
|---|---|
| Nobody gives themselves a role, and nobody approves their own | `not_for_yourself` |
| Whoever asked does not approve, and must still be an administrator then | `second_person_needed`, `asker_left` |
| One person is never both administrator and operations | `roles_kept_apart` |
| Both signed in within the last 15 minutes | `proof_needed` |

**Before you approve, know who it is.** The system sees two accounts, and only you can say that they are two people. See the person and their papers, and call them on the number in the request.

**An empty system.** `python -m app.seed_admin` makes the first administrator, who has nobody to ask. They bring in one person alone, for operations or as an administrator (`approver_first`), at `POST /organisations/{id}/members`. From then on every role takes two, also after that person has left. `GET /staff-requests` shows this one as `alone`.

**In an emergency**, when nobody is left who can ask or agree, or the only administrator cannot sign in:

```
EMERGENCY_ADMIN_PASSWORD=... python -m app.emergency_admin EMAIL "FULL NAME" PHONE "who decided this, and why"
```

It needs access to the server and the database. It makes that person a system administrator, or gives an administrator a new password and ends their sessions. It is recorded as `emergency` in `GET /staff-requests` and as `staff.emergency_admin` in the audit trail, and everyone who can approve a colleague is told on their phone. Unset the variable afterwards. Whoever can run it can do anything, so keep that access with as few people as possible and look at the list each month.

**Notices.** `GET /staff-notices` shows what somebody else has to know: an emergency administrator, a first colleague who came in alone, somebody new who can agree to things (`new_approver`), and somebody who saw very many buyers in an hour or in a day. Whoever it is about does not see it. It waits until a person who had no part in it marks it as seen (`can_put_away`): not the first colleague themselves, and not the two who gave the role. While there is no third person it stays. `new_approver` is also sent to the phones of the others. In the list, and `waiting` is the number for a home page. For very many parcels, ask the person which callers they helped, and compare with `parcels.disclosed` and `parcels.searched` in the audit trail.

**When somebody leaves.** Taking away the role stops their session at once. What they had open:

| What | Becomes |
|---|---|
| Tasks and exceptions they had taken up | Open again for the others, unless they still have a role that resolves them. The others were never theirs |
| Approvals they asked for or gave, not used yet | Count for nothing (`approval_needed`). Decline what is open, and ask again |
| Requests for settings, staff, places and terms that they asked for | Cannot be approved (`asker_left`). Decline and ask again |
| What was approved already, also a setting or terms for a later day | Stays |
| Their paired phones | Go on hold. The parcels on them become a task |

**Taking a role away.** One administrator does it at once, with a sign-in of the last `staff.fresh_minutes` for anybody of the platform (`proof_needed`).

**After the release that brings this.** Invitations older than seven days have ended. Ask again for those that are still wanted. A staff invitation that one person sent before is refused on accepting (`second_person_needed`). Ask for it at `/staff-requests`. Then the same invitation works.

## Staff and the people of other organisations

Staff never join a seller, carrier or host. They cannot invite themselves or other staff, accept an invitation to one, or register a business of their own.

Nobody in a seller, carrier or host becomes staff either. Accepting, a new role, a second role and joining again are all refused with 409 `leave_other_organisations_first`, and the message names the organisations. The person must be removed from each of them first. If they are the only administrator of a seller, somebody else needs that role before. Staff who want to join an organisation get 403 `staff_stay_outside`, and a system administrator must take away the staff role first. A rider of the operator is not staff, and may have a business.

People who were both before this rule keep both. `GET /staff-conflicts` lists them for system administrators, with those who are both administrator and operations. Look at it after the release that brings the rule, and end one of the two for each person:

- Take away the staff role, or change it to `rider`. A change to another staff role is refused.
- Or ask the organisation's administrator to remove them.

The list is empty when this is done, and it stays empty.

| The organisation | Staff who hold `users.manage` |
|---|---|
| Has an administrator | Cannot add, change or remove anyone |
| Has none | Can add, change and remove people who are not staff, and must give a reason |

`audit_entry` keeps the reason with who did it. Carriers and hosts have no administrator role today, so staff manage their people. A seller loses this access as soon as its first administrator accepts. The rule is `change_from_outside` in `policy.py`.

If a seller's only administrator cannot be reached, there is no route to replace them yet.

## Tax numbers

A tax number is a claim until the organisation is checked. Two organisations may give the same one, and the answer does not say so. `audit_entry` has `also_claimed` on the change. Approving a seller settles it: `kyc_level` becomes 1, and the database allows the number only once at that level for each kind, legal type and country. Approving or reinstating a second seller with it is refused with `tax_number_in_use`.

A pending claim by someone else does not stop an approval, or nobody could be approved. The first one approved gets the number, so check that it is theirs. Suspending or rejecting a seller frees the number.

A number given after approval stays a claim: `kyc_level` stays 0 until the seller is suspended and reinstated.

## Codes that do not arrive

There is no message provider yet. In `local` and `test` the worker prints codes, only when its output is a terminal. In every other environment a worker that serves the `code` lane does not start, and says `no message provider is set up`. To add one, implement `CodeSender` and `NoticeSender` and choose them in `consumers.py`. Notices tell someone that their password changed or that an email was not accepted.

## Support questions

The answer to a failed sign-in is the same for a wrong password, an unknown account and a disabled one. The log line `sign_in.refused` has the method and the cause, with the person's id when it is known:

| `cause` | Meaning |
|---|---|
| `wrong_password` | Wrong password or unknown email. They are not told apart, to keep the email out of the log |
| `password_just_changed` | The password changed while they were signing in |
| `wrong_code` | Wrong, used or expired code, or the daily total is used up. No id means an unknown phone |
| `disabled` | The account is disabled |

Someone who guesses for hours can still get in the way of an owner who has no password and is at an address they never used. That owner can be refused by a code for up to a day. Ask them to try from a place they signed in from before. Setting a password avoids the problem.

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
- No total for messages sent across all accounts, and no alert on many wrong codes.
- `user.failed_logins` and `user.locked_until` are no longer used. They stay for one release so the previous version can still run, and can then be dropped.
- No route to disable an account, change a phone number or edit a name.
- An invited person is not told. They see the invitation when they sign in.
- An invitation can be accepted for `invitations.valid_days` (7), and one for a staff role only while the two who agreed still may (`invitation_ended`). Asking again gives the same invitation a new week.
