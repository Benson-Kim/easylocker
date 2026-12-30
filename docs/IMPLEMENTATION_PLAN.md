# Implementation plan: parcel management and delivery platform

Revision 2, 2026-12-24. Replaces the locker-only plan. Sources: `README.md` (the original locker spec), `docs/BUSINESS_MODEL.md`, research files 01 to 10 in `docs/research/`, `sim/RESULTS.md`, and the locker bench in `prototype/locker-bench/`.

The README's ten process areas remain in scope. What changed: the parcel journey now runs sender to recipient through any mix of rider, courier, staffed point, bus desk and locker; every device must work offline; the first market is Kenya; and the platform holds nobody's money.

Parts:

1. [Decisions](#1-decisions)
2. [Holes](#2-holes) in the spec and in the widened scope
3. [Target design](#3-target-design)
4. [Service objectives and degraded modes](#4-service-objectives-and-degraded-modes)
5. [Chaos register](#5-chaos-register)
6. [Build sequence with prompts](#6-build-sequence-with-prompts): 47 prompts
7. [Pilot measurements](#7-pilot-measurements)

---

## 1. Decisions

Decided on 2026-12-24 and recorded in `docs/adr/`. D2, D10, D14 and H40 differ from the original defaults; the rows below show what was decided.

| # | Decision | Decided | Why | Changes |
|---|---|---|---|---|
| D1 | Market | Kenya, KES, English and Swahili, Data Protection Act 2019. Country rules (identifiers, tax, retention, message templates) are data, so Romania's CNP/CUI is one validator among several | Owner is in Kenya; research 06 | P08, P41 |
| D2 | Business model | Three lines launched together: a shipping layer for sellers, software for couriers and desks, and an operated network of points and locally built lockers. Research recommended the first alone; see ADR 0002 for the tripwires | Owner's decision | everything; adds P45 to P47 |
| D3 | Money | Prepaid by default. The platform collects only its own fee. Pay-on-delivery is paid by the recipient to the seller's own till and is recorded and reconciled, never held or carried. `refundable_value` in the README becomes `cod_expected` | 06 R4, 07 culprit 6 | P28 to P31 |
| D4 | Contracts | A contract is an agreement with a party in a role: site host, carrier, point host, seller plan. Every payment carries a direction. The README's purchase and lease details become two contract kinds among several | README ambiguity; D2 | P12, P37 |
| D5 | Hardware | One `LockerGateway` port with capability flags, a simulator first, and the RS-485 board build as the first real adapter. Keypad pickup works offline from pre-synced verifiers | 04 s2.3 | P32 to P34 |
| D6 | Proof of handover | A one-time code held by the receiving party, verified on the device without network. Photo, signature and location are supporting evidence | 07 req 9, 10 rule 7 | P17, P21 |
| D7 | Sync | Every device keeps an append-only, signed, numbered event log. The server applies events idempotently and is the judge. Conflicting custody claims go to an exception queue; nothing is resolved by last write | 07 req 6 | P06, P18 |
| D8 | Channels | Web, Android app, SMS, USSD and locker keypad all call the same commands. A printed manifest is the last resort. WhatsApp is a later adapter | 10 s4 | P19, P25 |
| D9 | Parties | One operator. Sellers, carriers, point hosts and site hosts are organisations with users; `organisation_id` on root records; business codes unique per organisation | 05 s7.1 | P09 |
| D10 | Riders | Four sources: sellers' own, partner couriers, freelance riders signed by the platform, and employed riders on shifts. Pay per job shown before acceptance for the first three | Owner's decision; research advised against employing | P22, P46 |
| D11 | Routing | Suggested stop order from an integrated engine behind a port; never enforced | 10 rule 11 | P23 |
| D12 | Stack | FastAPI, SQLAlchemy 2, Alembic, PostgreSQL; Next.js with a BFF; Expo for Android with a local SQLite event store; one monorepo | unchanged | P03 on |
| D13 | Providers | Ports for SMS (two providers), USSD, payments (M-Pesa STK and PayBill), object storage, routing, signing. Console or fake adapter for each | 07 req 12, 13 | P24, P28 |
| D14 | Licence | Launch through licensed carriers and apply for our own courier licence in parallel. Our own riders carry only once it is granted | Owner's decision | P41, P46 |
| D15 | Compliance records | Licence, data-protection registration, site permit and type approval are records that gate activation of a carrier, point or locker | 04 s9 | P41 |

Still needed from the owner: who the first sellers, supply partners and anchor sites are.

---

## 2. Holes

Severity: **B** blocks correctness or safety, **H** high, **M** medium. H01 to H45 are from the first plan; fixes are updated where research changed them. H46 onward are new.

### Data model (from the README)

| ID | Sev | Hole | Fix |
|---|---|---|---|
| H01 | B | Pickup code sits on the recipient, so two parcels share a code | Per-parcel, per-handover `access_grant` |
| H02 | B | A 6-digit code hash is reversed instantly if leaked, and a hash alone cannot be resent | Server keeps each code encrypted until collection for resend. Devices hold only an HMAC verifier under a per-device key. Attempt limits enforced on the device and the server |
| H03 | B | No user entity; RBAC is "metadata" | `user`, `role`, permission registry; recipients are not users |
| H04 | B | Client supplies its own shipping fee | Server computes from rate cards; client reads a quote |
| H05 | B | Weight only; fit needs three dimensions | Dimensions on parcels, compartment types and point limits |
| H06, H07 | H | Composite and business-code primary keys | UUID keys; business codes unique and immutable |
| H08, H09 | H | One timestamp reused; expiry job queries a null column | Separate `reserved_at`, `placed_at`, `pickup_deadline`; job queries the deadline |
| H10 | H | Payment lacks currency, direction, reference, idempotency; no invoice | Payment with direction, kind, provider reference, idempotency key; `invoice` |
| H11 | H | Notification has no status or dedupe | Status, attempts, provider reference, dedupe key, delivery report |
| H12 | H | Compartment status duplicates parcel status | Occupancy is the one active `capacity_hold`; partial unique index |
| H13 | M | "Recipient if new" merges strangers | Recipient snapshot on the parcel; address book per seller; phone confirmed before submit |
| H14 | M | Courier salary in an operations table | Employment status is recorded; salary and payroll stay outside the platform |
| H15 | M | Payment method, maintenance, pricing, settings have no entity | Defined in P02 |
| H16 | M | Vehicle or courier in two places at once | Exclusion constraints; fleet module is optional and late |

### Process

| ID | Sev | Hole | Fix |
|---|---|---|---|
| H20 | B | No parcel state machine | Section 3.3; custody events drive it |
| H21 | B | When to reserve locker space | At dispatch, from actual occupancy. A soft promise at booking against forecast. Overflow to next size, neighbour or staffed point only with the recipient's consent. Simulation: 0.7% without a locker at dispatch against 6.2% at creation, load 0.45 |
| H22 | B | Remote unlock with nobody present; static QR codes | No static printed codes. Phone unlock needs the rotating code on the locker screen |
| H23 | B | Manual override has no rules | Own permission, reason, second approver above a threshold, device-side log, alert, daily report. No "open all" command exists |
| H24 | B | Pay then unlock, or unlock then pay | Release only on provider-confirmed payment. A paid entitlement survives a failed door and is never charged twice (shown working in the bench) |
| H25 | H | Pickup races expiry | One aggregate method under a row lock; grace once an attempt starts |
| H26 | H | Contract or site ends with parcels inside | `DRAINING` for lockers and points |
| H27 | H | Returns have no flow | Return leg is a parcel leg with a price, a scan and a notification |
| H28 | H | Refunds with no approver or cap | Claim with evidence, declared-value cap, two approvers above a threshold |
| H29 | H | Courier confirms without placing | Deposit needs device events; evidence depends on hardware capability; photo where there is no sensor |
| H30 | M | Tracking number can be walked | Random part plus check digit; tracking needs a signed link or phone suffix; rate limited |
| H31 | M | Penalties and billing have no formulas | Settings with effective dates |
| H32 | M | Bulk import and export leak data and formulas | Dry run, per-row results, audited export, cell escaping |

### Missing requirements

| ID | Sev | Hole | Fix |
|---|---|---|---|
| H40 | H | No volumes or targets | Launch: 1,000 sellers, 200 points, 50 lockers, 5,000 parcels a day. Load-test ceiling 100,000 a day. Objectives in section 4 |
| H41 | H | Personal data rules absent | Tax ids encrypted with a blind index; no national ID for pickup; retention schedule; CCTV retention; access requests; erasure keeps the audit trail |
| H42 | H | Uploads unspecified | Private store, signed short-lived URLs, content-checked types, scan hook |
| H43 | M | Time zones | UTC stored; zone per location; injected clock |
| H44 | M | No build order | Section 6 |
| H45 | M | Branch flow | Feature branches into `develop`; `release` cut from it; `main` is deployed |

### New with the widened scope

| ID | Sev | Hole | Fix |
|---|---|---|---|
| H46 | B | A code revoked on the server still works on an offline device | Short expiry cap on every offline verifier; revocation pushed on next contact; the lag is a recorded, accepted risk with a ceiling in settings |
| H47 | B | Two offline devices claim the same parcel (double scan-in, or handover by two riders) | Custody is a chain: an event is valid only if the device held the parcel in the server's view when synced. The loser lands in an exception queue with both events kept |
| H48 | B | A fake payment message or screenshot is shown to a shop or rider | The app never accepts a typed or shown confirmation. Paid status comes only from the provider's callback or status query, and is pushed to the device |
| H49 | B | Riders carrying cash | No cash collection by riders. Pay-on-delivery is paid by M-Pesa to the seller's till; the rider's device shows "paid" only after the seller or provider confirms |
| H50 | B | A lost phone holds unsynced events and valid verifiers | Device registration with a revocable key; verifiers expire; unsynced queue is encrypted and ages out with an alert; remote disable |
| H51 | H | A full, closed or offline destination | Capacity and opening hours per location; booking shows only open capacity; redirect needs consent; deadline pauses while a location is shut |
| H52 | H | Unfindable door addresses | Address is free text, landmark, pin and phone. The platform stores the real handover coordinate from each code-verified delivery and offers it next time. Point delivery is the default offer |
| H53 | H | Fake and unordered parcels sent to recipients; fake orders luring riders | Recipient gets the seller name and contents summary before arrival and can refuse. Riders see a verified order and can choose a public handover point |
| H54 | H | Parcel contents risk for riders, points and bus desks | Declared contents and prohibited-items acceptance at booking; refusal reason at handover; seller identity on record |
| H55 | H | One SMS provider or one payment path stops everything | Two SMS providers with failover on delivery report; STK push plus PayBill reference; health tracked per path |
| H56 | H | USSD sessions drop mid-flow | Flows of three steps or fewer, state kept on the server, one commit at the end, SMS confirmation |
| H57 | H | Users who cannot read text menus, or who share a phone | A named proxy can collect with code plus ID at staffed points. A support operator can complete any critical step by voice call, logged |
| H58 | H | Point hosts overloaded or underpaid | Commission, space limit and hold limit per point in its terms; booking stops at the limit; ageing parcels alert the seller, not the shopkeeper |
| H59 | H | Riders penalised for system faults | Every failed handover carries a reason; faults attributed to the platform or the locker never count against a rider |
| H60 | H | A bad release reaches every device at once | Releases to device rings with a halt switch; devices keep working on the old version |
| H61 | H | Unclaimed goods | Custody record, storage period and disposal rule per country (Kenya: Cap 38, to be confirmed by a lawyer) |
| H62 | M | Reachable compartments and non-screen use | Accessibility flag on the recipient honoured at reservation; keypad with tactile marks and audio cues in the hardware requirements |
| H63 | M | Disputes at an unattended door | "Wrong, empty or damaged" before the door closes: put back, hold the compartment, open a case. No refund fires on a door event alone |
| H64 | M | Offline queues silently lost by logout or reinstall | Block logout while unsynced; warn before clearing; queue size and age caps with alerts |
| H65 | M | One malformed event blocks a device's whole queue | Quarantine the event, keep the queue moving, raise a case |

---

## 3. Target design

### 3.1 The idea that holds it together

**A parcel is a chain of custody.** At any moment exactly one party holds it: the seller, a rider, a point, a hub or desk, a locker compartment, or the recipient. A hand-off is one event, signed by the device that witnessed it, and accepted only against a credential the receiving or releasing party holds. Everything else (status, tracking, pay, claims, reconciliation) is derived from that chain.

This gives one mechanism for a locker door, a shop counter, a rider at a gate and a bus desk, and one sync protocol for every device.

### 3.2 Layout

```
easylocker/
  apps/
    api/        FastAPI. app/features/<feature>/{domain,policy,commands,queries,ports,adapters,router}.py
                app/shared/{uow,outbox,audit,clock,errors,request_context,settings,eventlog}.py
    worker/     outbox delivery, scheduled jobs, device-event applier
    web/        Next.js: seller portal, operations console, support console, public tracking
    field/      Expo Android: rider, point and desk roles; local SQLite event store
    ussd/       thin adapter from the USSD and SMS gateways to API commands
    device-sim/ simulators: locker controller, field device, payment provider, SMS provider
  packages/
    contracts/  types generated from the API's OpenAPI document
    rules/      pure rules + JSON test vectors (fit, tracking number, code verifier, custody chain, identifiers)
  firmware/     locker controller reference (later; the bench prototype is the behavioural spec)
  infra/        docker-compose, deploy scripts
  docs/         adr/, domain/, runbooks/, research/
```

- PostgreSQL is the store of record. Jobs and the outbox use `FOR UPDATE SKIP LOCKED`. No broker.
- Redis only for rate limits. Losing it degrades, never corrupts.
- Domain code imports no framework. Endpoints call command handlers.
- The custody-chain rule and the code verifier live in `packages/rules` with shared test vectors, because the server, the Android app and the locker firmware must all agree.

### 3.3 Entities

Every table: `id` UUID, `created_at`, `updated_at`, `version` where two people can edit it.

| Area | Entities |
|---|---|
| Identity | `user`, `role`, `user_role`, `session`, `organisation` (kinds: operator, seller, carrier, point host, site host), `organisation_member` |
| Parties | `seller_profile`, `carrier_profile`, `rider_profile`, `document` (KYC, licence), `compliance_record` (kind, status, expiry; gates activation) |
| Places | `location` (kind: point, desk, hub, locker; address, pin, time zone, opening hours, capacity limits, capabilities, status incl. `DRAINING`, `OFFLINE`), `locker_unit`, `compartment_type`, `compartment`, `delivery_place` (learned handover coordinate per recipient phone and area, with confidence) |
| Commercial | `rate_card`, `rate_rule` (zone, weight band, service, leg kind, price, payee), `contract` (party, kind, terms), `point_terms` (commission, space and hold limits) |
| Parcel | `parcel` (tracking number, seller, recipient snapshot, dimensions, weight, declared contents and value, service, `cod_expected`, price breakdown, status, deadlines), `parcel_leg` (ordered: from, to, carrier or rider, status), `parcel_event` (append-only) |
| Custody | `custody_event` (parcel, from holder, to holder, kind, device, device sequence, signature, occurred and received times, evidence refs), `custody_exception` (kind, events involved, state, resolver) |
| Capacity | `capacity_hold` (location or compartment, parcel, kind, expiry); partial unique index per compartment |
| Access | `access_grant` (parcel, leg, purpose, encrypted code, verifier, phone-suffix hash, not-before, expiry, attempts, consumed, revoked, pushed-to-device time), `grant_batch` (device, grants, acknowledged at), `access_log` (append-only) |
| Devices | `device` (kind: field phone, locker controller, desk; public key, status, app or firmware version, release ring, last contact, battery), `device_event` (device, sequence, payload, signature, applied state: applied, duplicate, quarantined) |
| Work | `job` (collect, deliver, return; offered pay; state), `manifest` (carrier or desk hand-off; lines; discrepancy list), `route_suggestion` |
| Money | `payment` (subject, direction, kind: platform fee, refund; amount, currency, provider reference, idempotency key, state incl. `UNKNOWN`), `payment_event`, `cod_record` (expected, payee till, confirmed by, confirmed at, state), `settlement_statement` (per seller, per period), `invoice`, `invoice_line` |
| Messaging | `notification` (channel, template version, provider, status, delivery report, dedupe key), `ussd_session` |
| Support | `case` (parcel, kind, state, owner, timeline), `claim` (evidence, cap, approvals), `dispute_hold` |
| Operations | `maintenance_ticket`, `setting` (typed, effective-dated), `release_ring`, `outbox`, `audit_entry`, `job_run` |

Dropped from the README: courier salary. Deferred behind ports: vehicles and fuel logs, e-signature provider.

### 3.4 State machines

**Parcel**

```
BOOKED ──paid or pay-later accepted──► READY ──collected──► IN_TRANSIT ⇄ AT_HUB
                                                              │
                             ┌────────────────────────────────┼──────────────────────────┐
                             ▼                                ▼                          ▼
                      OUT_FOR_DELIVERY               AT_POINT / IN_LOCKER          (next leg)
                             │                                │
                    handover │ code verified          handover│ code verified
                             ▼                                ▼
                         DELIVERED ◄──────────────────────────┘
OUT_FOR_DELIVERY: attempt failed (reason) ─► back to IN_TRANSIT or redirected with consent
AT_POINT / IN_LOCKER: deadline ─► EXPIRED ─► RETURNING ─► RETURNED
any holding state: dispute opened ─► DISPUTED ─► resolved to a prior or terminal state
any non-terminal: claim decided ─► LOST | DAMAGED;  BOOKED/READY: cancel ─► CANCELLED
unclaimed after return fails ─► IN_CUSTODY ─► DISPOSED (per country rule)
```

Status is derived from the custody chain and leg states; only the aggregate writes it.

**Custody event:** `RECEIVED (from device) → APPLIED | DUPLICATE | PENDING | CONFLICT`; `PENDING → APPLIED | CONFLICT` (an earlier hand-off from another device has not arrived yet; waits up to a set window); `CONFLICT → RESOLVED`. `QUARANTINED` for malformed events. Full rule in `docs/domain/custody.md`.

**Payment:** `PENDING → PAID | FAILED | CANCELLED | EXPIRED`; `PENDING → UNKNOWN → (status query) PAID | FAILED`. Only provider events or queries move it.

**COD record:** `EXPECTED → CLAIMED_PAID (recipient says so) → CONFIRMED (seller or provider confirms) | DISPUTED | WAIVED`. Release of a pay-on-delivery parcel needs `CONFIRMED`.

**Location:** `PLANNED → ACTIVE ⇄ OFFLINE` (pickups continue, no new parcels) `⇄ FAULT`; `ACTIVE → DRAINING → INACTIVE`. Activation needs current compliance records.

**Unlock command:** `REQUESTED → SENT → ACKED → DOOR_OPENED → DOOR_CLOSED`; any → `FAILED | TIMED_OUT | OUTCOME_UNKNOWN`.

**Device:** `REGISTERED → ACTIVE → SUSPENDED | REVOKED`.

### 3.5 Invariant matrix

| Invariant | Enforced by |
|---|---|
| A parcel has exactly one holder | Custody events applied in one transaction with a row lock; `holder` updated only by the applier |
| A custody event is applied once | Unique index on `(device_id, sequence)` |
| A hand-off is valid only from the current holder | Applier check; otherwise `CONFLICT`, never an overwrite |
| One active hold per compartment; holds never exceed a location's limit | Partial unique index; counted check under lock |
| A handover grant is consumed once | Conditional update on the server; used-code set on the device |
| No offline verifier outlives its cap | Expiry in the signed batch; device refuses expired entries |
| No parcel is dispatched to a locker that has not acknowledged its grant | Dispatch guard on `grant_batch.acknowledged_at` |
| A provider payment event is applied once | Unique index on the provider's transaction id |
| No release on an unconfirmed payment | Guard in the handover command; test walks every release path |
| The platform never records third-party funds as its own | `payment.kind` enum has no pay-on-delivery value; `cod_record` holds no balance |
| A refund never exceeds what was paid | Aggregate check and database check |
| Access log, parcel events and custody events are never changed | No update or delete grant; trigger refuses |
| A location or carrier is active only with valid compliance records | Activation guard; daily job suspends on expiry |
| Stale edits are refused | `version` column, 409 |
| Status changes only through the aggregate | Architecture test |

### 3.6 Cross-cutting rules

- Every write carries a client-generated idempotency key, stored with the pending record on the device.
- Notifications, provider calls and unlock commands leave through the outbox after commit.
- Every outbound call has a timeout. Retries happen at one layer only, with backoff, jitter and a budget.
- "Unknown" outcomes are states with an owner, a resolving query and a deadline.
- Device time is recorded, never trusted; the server orders by device sequence and its own receipt time.
- Messages never contain payment links. Codes, tokens and tax ids never reach logs.
- Every list is paged in SQL. Every request has an id and errors return a quotable reference.
- Authorisation is a policy object per feature; ownership checked on every read and write by id.
- Migrations are a deploy step, compatible with the previous release. Device releases go out in rings.

---

## 4. Service objectives and degraded modes

Targets are proposals from research 07 section 6. None is measured. The pilot replaces them.

| Function | Objective | Network gone | Cloud gone | Power gone | Provider gone |
|---|---|---|---|---|---|
| Accept a parcel | 99.9% recorded on the device before the sender leaves; 99% on the server within 15 minutes of reconnecting | Local record, receipt code shown | Same | Phone battery; paper manifest | Not needed |
| Hand over | 99% of valid codes release first time; 100% leave an event | Device verifies the code | Same | Locker battery 24 h, then staff release under dual control | Not needed |
| Prove handover | Every handover bound to a recipient-held code, place and time | Stored and synced | Same | Same | Not needed |
| Collect the platform fee | Every prompt settled within 5 minutes; every unknown within 24 hours; zero releases unconfirmed | "Payment pending", nothing released | Same | Same | Second path (PayBill reference); status query |
| Notify | Code reaches the recipient within 2 minutes for 95% | Queued | Queued | n/a | Second SMS provider; code retrievable by USSD |
| Track | Status visible within 2 minutes of reaching the server; age always shown | "As of" time | Static last status | n/a | n/a |
| Recover | Region loss recovered in 4 hours with no event lost; each fallback drilled every quarter | | | | |

Counted as failures against the budget: an unknown outcome past its deadline, a release without an event, a custody conflict, a code that never arrived.

---

## 5. Chaos register

Each row becomes an automated test in the prompt named and a game-day scenario in P43.

| ID | What goes wrong | Designed response | Proven in |
|---|---|---|---|
| C01 | Two parcels reserve the last compartment | Unique index; loser tries the next candidate | P33 |
| C02 | Hold expires while the courier is at the door | Deposit extends or reassigns in the same call | P33 |
| C03 | Unlock sent, no answer | Timeout to `OUTCOME_UNKNOWN`; door-state query; same entitlement | P32 |
| C04 | Door opened, acknowledgement lost | Device resends numbered events; server dedupes | P32 |
| C05 | Unlock command replayed, downgraded or forged | Signed, nonce, expiry, per-device key | P32 |
| C06 | Locker offline for a day | `OFFLINE`, not fault: pickups continue, no new parcels, deadlines pause | P34 |
| C07 | Door left open, or parcel not taken | Timer alert; compartment not reused until closed and confirmed empty | P34 |
| C08 | Fee paid, release fails | Entitlement stays; no second charge; refund if never released | P30 |
| C09 | Provider callback twice, late, out of order, forged | Dedupe on transaction id; state machine ignores backward moves; source check | P28 |
| C10 | Callback never arrives | Status query after 90 s; `UNKNOWN` until settled | P28 |
| C11 | Double tap on pay | Idempotency key; no new prompt before the old one settles | P28 |
| C12 | SMS provider down or silently dropping | Failover on missing delivery report; same code valid on both | P24 |
| C13 | Worker dies mid-send | At-least-once with dedupe key | P06 |
| C14 | Expiry job runs twice | `SKIP LOCKED`; idempotent transition | P35 |
| C15 | Pickup one second before the deadline | Row lock; grace for a started attempt | P35 |
| C16 | Code guessing | Limits on the device surviving power loss; per-grant, per-location, per-source on the server | P17 |
| C17 | Field phone offline all day | Local event store; replay in order; server judges | P18, P20 |
| C18 | Right parcel, wrong place | Refused with the right place named | P20 |
| C19 | Database failover mid-request | Clean failure; retry with the same key | P06 |
| C20 | Redis gone | In-process conservative limits | P07 |
| C21 | Deploy mid-traffic | Expand-then-contract migrations | P05 |
| C22 | Device clock wrong or reset | Sequence orders events; skew window on codes; alert on jumps | P18 |
| C23 | Seller A reads seller B's parcel | Policy ownership check; route matrix test | every feature |
| C24 | Staff open doors or release parcels without cause | Override rules; immutable log; daily report | P36 |
| C25 | Location closes with parcels inside | `DRAINING` | P14 |
| C26 | Bulk import half-fails | Dry run; per-row results; idempotent rerun | P10 |
| C27 | Statement or invoice run twice | Unique per period | P31 |
| C28 | Object store down | Evidence queued on the device | P20 |
| C29 | Two devices claim the same parcel offline | Custody conflict to the exception queue; both events kept | P18 |
| C30 | Fake payment message shown to a shopkeeper or rider | No manual "mark paid"; device shows only provider-confirmed state | P29 |
| C31 | Lost or stolen field phone | Revoke device key; verifiers expire; unsynced events flagged | P18 |
| C32 | Revoked code used at an offline device | Bounded by the expiry cap; logged as a known-risk event | P17 |
| C33 | One malformed event in a device queue | Quarantined; rest applied | P18 |
| C34 | Bad app or firmware release | Ring rollout; halt switch; old version keeps working | P44 |
| C35 | M-Pesa down for hours | Paid-on-pickup parcels wait as "payment pending"; deadlines pause; prepaid handovers unaffected | P30 |
| C36 | Grid and mobile network down together across a city | All handovers continue from device state; events sync on return; no parcel expires meanwhile | P43 |
| C37 | USSD session drops at step two | Server-side state; resume or restart safely; one commit | P25 |
| C38 | Point reaches its space limit | Booking stops offering it; inbound parcels redirect with consent | P15 |
| C39 | Recipient unreachable, address not found | Attempt recorded with reason; one more attempt or redirect to a point by consent; never "delivered" | P21 |
| C40 | Seller claims pay-on-delivery was not received after release | `cod_record` shows who confirmed and when; release needed `CONFIRMED` | P29 |
| C41 | Compromised provider or operator account sends mass open commands | Per-device rate cap; alarm; no bulk-open command exists | P32 |
| C42 | Smishing wave using the platform's name | Link-free templates; stated sender; verify by USSD; takedown runbook | P24 |
| C43 | Peak doubles volume for two weeks | Booking caps per location; pause low-priority work; documented shedding order | P42 |
| C44 | Manifest count differs from what arrived | Discrepancy list blocks closing the manifest; ageing alert | P26 |

---

## 6. Build sequence with prompts

### How to use the prompts

- One prompt per session, in order. Each assumes the earlier ones are merged into `develop`.
- Start each on `feat/pNN-<slug>` from `develop`. The prompts do not commit; add "commit and open a PR into develop" when you want that.
- From P03 on, the repo's `CLAUDE.md` carries the conventions.
- **Close-out**, referenced by every prompt: *run `make check` and paste the result; list the invariants (3.5) and chaos rows (5) this change now tests; state which engineering-standards attributes and secure-coding checks were applied and any gap left on purpose; update `docs/PROGRESS.md` with one line.*
- Security testing in any prompt runs against localhost or a throwaway environment only.

### Milestones

| Milestone | After | You can demonstrate |
|---|---|---|
| M0 Foundations | P08 | Sign in, CI green, an audited write with an outbox event, shared rules with vectors |
| M1 Walking skeleton | P21 | A seller books a prepaid parcel to a shop; the shop scans it in on a phone with data off; the recipient collects with a code; everything syncs |
| M2 Any device | P27 | Rider delivery to a door, SMS and USSD for recipients, two SMS providers, manifests for a carrier hand-off |
| M3 Money | P31 | Platform fee by M-Pesa with a lost callback, pay-on-delivery reconciliation without holding funds, statements |
| M4 Lockers | P35 | Locker as a destination against the simulator: offline pickup, pay before open, dispute hold |
| M5 Operations | P41 | Support cases, claims, contracts and billing, dashboards, compliance gates |
| M6 Release candidate | P44 | Security pass, load test, game day with the network off, runbooks, ring release and rollback |
| M7 Launch scope | P47 | A locally built locker running production firmware, the fleet module for employed riders, and a self-serve courier workspace |

Build order: P45 follows P34, P46 follows P22 and P47 follows P26; they are numbered last because they were added by ADR 0002 and 0010. P42 to P44 run after all three. The single launch needs M7. A measurement pilot with sellers, riders and staffed points can still run from M3 while the rest is built.

---

### Phase 0: Decisions and foundations

**P01 — Decision records** (done 2026-12-24; ADRs 0001 to 0017 in `docs/adr/`)

```text
Read README.md, docs/BUSINESS_MODEL.md and docs/IMPLEMENTATION_PLAN.md sections 1, 2 and 4. Interview me on decisions D1–D15 and holes H31, H40 and H61, one topic at a time, offering the default each time. Then write one ADR per decision in docs/adr/ (context, decision, consequences, what would make us revisit) and update the plan wherever an answer differs from the default, including which later prompts change. Do not write code. Done when every D-row has an accepted ADR and no default stands that I did not confirm.
```

**P02 — Domain model, custody chain and invariants** (done 2026-12-24; `docs/domain/`)

```text
Using the ADRs and plan section 3, write docs/domain/: model.md (every entity in 3.3 with fields, types, nullability, constraints and indexes, plus a Mermaid ERD), custody.md (the chain-of-custody rule in full: holders, event kinds, what makes an event valid, what counts as a conflict, worked examples including two offline devices claiming one parcel), state-machines.md (every machine in 3.4 as a table: from, command, guard, to, events emitted, who may do it), invariants.md (3.5 expanded so each row names the exact constraint or method and the test that will prove it), degraded-modes.md (section 4 expanded per function and dependency), glossary.md, and traceability.md mapping every README work item to an entity, a command and a prompt, flagging anything dropped. No code. Done when I can trace any README mapping to model.md or to a recorded decision to drop it.
```

**P03 — Monorepo scaffold and conventions**

```text
Scaffold the layout in plan section 3.2: apps/api (FastAPI, SQLAlchemy 2, Alembic, pytest), apps/worker, apps/web (Next.js App Router, TypeScript strict), apps/field (Expo, Android target, TypeScript strict), apps/ussd and apps/device-sim (empty Python packages), packages/contracts and packages/rules, infra/docker-compose with postgres, redis, minio and mailpit. Makefile with `make up`, `make check` (format, lint, types, tests for every app) and `make migrate`. Write the repo CLAUDE.md: the layout, the layer rule, the cross-cutting rules from plan 3.6, the branch flow from H45, the Close-out block, and "read docs/domain before changing a feature". Add .env.example with no real values and pin every dependency with lockfiles. Done when a fresh clone runs `make up && make check` green with one trivial test per app.
```

**P04 — CI and supply chain**

```text
Add GitHub Actions for pull requests into develop, release and main: run `make check`, build each app, run gitleaks, audit Python and Node dependencies, and fail on unpinned actions. Pin every action to a commit SHA, give each job least-privilege permissions, and keep secrets out of workflows triggered from forks. Add pre-commit with gitleaks and the formatters. Put branch-protection guidance in docs/runbooks/repo.md (I will apply it). Done when a pull request with a planted fake secret fails and a clean one passes.
```

**P05 — Database baseline and migration discipline**

```text
Set up Alembic with a constraint naming convention, a test that upgrades from empty to head and back one step, and a CI check that fails when models and migrations disagree. Create a migration-owner role and an application role without DDL rights and without update or delete on append-only tables. Document expand-then-contract rules in docs/runbooks/migrations.md (C21). Migrations run only through `make migrate`. Done when CI proves upgrade, downgrade-one and model agreement.
```

**P06 — Shared kernel**

```text
Build apps/api/app/shared: request context (actor, organisation, request id, clock), an injected Clock, a unit of work that commits state, audit entries and outbox rows together, the outbox and a worker loop that claims rows with FOR UPDATE SKIP LOCKED, retries with capped backoff and jitter under a retry budget, and dead-letters after N attempts; the audit envelope; domain and application errors with one HTTP mapping that returns a quotable reference; optimistic versioning with 409; idempotency-key handling for every write endpoint; cursor pagination; structured JSON logging with a redaction filter for codes, tokens, phone numbers and tax ids; /health/live and /health/ready. Prove it with a throwaway "note" feature deleted at the end of P07. Tests: outbox row not delivered when the transaction rolls back; worker killed mid-delivery redelivers (C13); a repeated idempotency key returns the first response (C19); stale version returns 409; a planted code is redacted. Close-out.
```

**P07 — Identity, organisations and RBAC**

```text
Build features/identity: user, organisation (operator, seller, carrier, point host, site host), membership, role, a permission registry in code, and server-side revocable sessions. Argon2id passwords; phone-number sign-in with a one-time code as an alternative for field users; login throttling and lockout with Redis and an in-process fallback (C20); session rotation; password and device reset with single-use expiring tokens; no user enumeration. Roles: system admin, operations, support, finance, maintenance, seller admin, seller staff, carrier dispatcher, rider, point staff. Authorisation is a policy object per feature fed by the registry; every read and write by id checks the actor's organisation. Seed a first admin from an environment credential that is never printed. Consult the auth rows of the secure-coding gate. Tests: lockout, reset-token reuse refused, session revoked on credential change, and a matrix test that walks every route and fails if a route has no policy. Remove the "note" feature. Close-out.
```

**P08 — Contracts pipeline and shared rules**

```text
Generate packages/contracts from the API's OpenAPI document as a `make` target and fail CI when it is stale. In packages/rules implement, with JSON test vectors run by both pytest and the TypeScript runner: the parcel-fits rule on sorted dimensions and weight; the tracking-number format with a random part and check digit; the handover-code verifier (HMAC-SHA-256 over code, grant id and phone suffix under a device key, with expiry and a used-code set); the custody-chain validity rule from docs/domain/custody.md; phone normalisation for Kenya with a registry for other countries; and an identifier validator registry keyed by country and party type (Kenya KRA PIN and business registration number; Romania CNP and CUI kept as a second entry to prove the registry). Done when changing one vector breaks both suites. Milestone M0. Close-out.
```

### Phase 1: Parties, places and prices

**P09 — Sellers and organisations**

```text
Design note first (aggregate, commands, invariant rows, policy, ports, failure modes, tests), then build features/parties: register a seller organisation by phone number with the least data needed to ship a first parcel, then progressive KYC for higher limits; individual and business sellers; update, suspend and reactivate as commands with audit entries. Tax id encrypted with an environment key plus a blind index unique per organisation kind, shown masked. Duplicate checks return a neutral message. Documents through an ObjectStore port with a MinIO adapter: private bucket, signed short-lived URLs, size limit, content-sniffed type allow-list, scan hook port (H42). Explicit PUT and PATCH semantics. Confirmation goes out as an outbox event only. Tests: uniqueness under concurrent registration, cross-organisation access refused on every route (C23), mass assignment of status or codes refused, a disguised executable refused. Close-out.
```

**P10 — Address book, preferences, bulk import and export**

```text
Add to features/parties: saved recipients as a per-seller address book, notification preferences per event and channel, and a bulk parcel-booking import for sellers plus an admin import and export of organisations. Imports are CSV with a dry run that returns per-row errors, then a real run that is idempotent on a row key and writes a result file (C26). Exports are background jobs with their own permission, audited with who and how many rows, with cells starting = + - @ escaped, delivered by signed URL (H32). Paged in SQL throughout. Tests: rerun changes nothing, formula cell escaped, export without permission refused. Close-out.
```

**P11 — Web shell and seller onboarding screens**

```text
Build apps/web: the BFF proxy (origin check, cookie session forwarding, timeouts, request id, logging), the generated API client, one error parser, sign-in by password or phone code, an app shell with role-based navigation, and the seller screens: sign-up, profile, documents, address book, preferences. Follow features/<feature>/{use<Feature>.ts, <Feature>View.tsx, model.ts}. Strict Content-Security-Policy, SameSite cookies and CSRF protection on BFF mutations. English and Swahili strings from day one. Pages must be usable on a low-end Android browser on a slow connection: set and test a page-weight budget. Playwright tests for sign-up, sign-in and a seller refused another seller's page. Close-out.
```

**P12 — Carriers, riders and contracts (core)**

```text
Design note, then features/carriers and features/contracts. A carrier organisation has dispatchers and riders; a rider may also belong to a seller (their own rider). Contracts are agreements with a party in a role (site host, carrier, point host, seller plan) with a kind-specific detail row tied by constraint, a status machine (draft, pending signature, active, termination scheduled, terminated, void), and signing as upload of the signed PDF with signer, time and file hash behind a SigningProvider port. Termination is refused or scheduled while any linked location still holds parcels (H26). Compliance records (licence, registration, permit) with expiry gate activation of a carrier (D15). Tests: wrong detail type refused by the database, illegal transitions refused, an expired licence suspends a carrier, two editors get a 409. Close-out.
```

**P13 — Locations: points, desks, hubs**

```text
Design note, then features/locations: register a location of kind point, desk or hub (lockers come in P32) with address, pin, landmark, time zone, opening hours with exceptions, size and weight limits, capacity limits from point_terms, capabilities (can take payment at counter, can check ID, has printer), and the status machine including OFFLINE and DRAINING. Activation needs current compliance records and an active contract. A "nearest open locations that can take this parcel" query: bounding box plus distance in SQL, filtered by hours, limits and free capacity, paged. Web screens with a map picker. Tests: a draining or full location is never offered (C38), opening-hour exceptions respected with an injected clock, activation blocked without compliance records. Close-out.
```

**P14 — Capacity holds and draining**

```text
Build the capacity model shared by points and lockers: capacity_hold with kind (promised, reserved, occupied), expiry and release; counted limits per location and size class enforced under lock; a job that releases expired holds. A soft promise at booking is a forecast check, not a hold; a reservation is taken at dispatch (H21). DRAINING stops new holds and exposes what is still inside; the location goes inactive when empty (C25). Deadlines pause while a location is closed, offline or in fault (H51). Tests: 50 concurrent reservations against a limit of 10 give exactly 10; an expired hold frees capacity; a closed day does not count toward a pickup deadline. Close-out.
```

**P15 — Settings, rate cards and quotes**

```text
Build features/settings: a typed registry of known keys in code (pickup windows per location kind, hold timeouts, code length and tries, offline verifier cap, deadline grace, liability cap, payment timeouts), values with effective-from dates, change audit and an admin screen. Unknown keys are refused; every exposed key is enforced by the server. Build features/pricing: rate cards per carrier, rider group and location, with rules by zone, weight band, service and leg kind; point commission from point_terms; the platform markup as a rule. A quote composes legs into options (door, point, locker; same day or next day) and returns the price breakdown and payees; the parcel stores the chosen option and rule versions (H04). Rate cards are published read-only to sellers. Tests with an injected clock for effective dates; a client cannot alter a price; a full or closed location never appears in a quote (C38). Close-out.
```

### Phase 2: Parcel core and offline handover (walking skeleton)

**P16 — Booking and the parcel aggregate**

```text
Design note, then features/parcels: the Parcel aggregate with the state machine from docs/domain, ordered parcel_legs, append-only parcel_event history, tracking-number generation, recipient snapshot with phone normalisation and a confirm-the-number step (H13), dimensions and weight, declared contents with prohibited-items acceptance and declared value (H54), the chosen quote option, optional photos. Booking works from the web portal and by a share link a seller sends to a buyer to fill in their own details. Cancel before collection. The seller can correct the recipient phone until the final leg starts. The recipient is told who the seller is and what is coming, and can refuse before dispatch (H53). Sellers see only their own parcels. Tests: a client cannot set price, status or tracking number; cross-seller read refused; refusal before dispatch cancels cleanly. Close-out.
```

**P17 — Access grants and offline code verification**

```text
Design note, then features/access: access_grant per parcel leg and purpose (collect, deposit, handover, return, service). Codes come from a CSPRNG. The server keeps each code encrypted with an environment key until the grant is consumed, so it can be resent; devices receive only the verifier from packages/rules, in a signed grant_batch carrying an expiry no later than the offline cap in settings (H02, H46). The recipient proves themselves with the last four digits of their phone plus the code. Validation is constant-time, consumes with a conditional update on the server and a used-code set on the device, counts failures per grant, per location and per source with lockout and alert, and persists counters across restarts (C16). Regenerating a code revokes the old grant and queues the revocation for every device holding it; use of a revoked code while offline is accepted within the cap and recorded as a known-risk event (C32). Append-only access_log. Write a short threat model for the offline design in docs/domain/offline-codes.md covering replay, cloning, clock rollback and device theft. Tests: brute force locks out, reuse refused, expired refused, two simultaneous validations give one success, a verifier past its cap is refused by the rule vectors. Close-out.
```

**P18 — Device registry and the event-log sync**

```text
Design note, then features/devices: register a device (field phone, desk, locker controller) with a public key shown-once pairing, status, version and release ring; revoke and suspend (C31). Define the sync protocol: each device appends numbered, signed events to a local log and uploads batches; the server stores every event, applies each exactly once keyed on (device, sequence), and answers with acknowledgements, new grant batches, revocations and manifest updates. Build the applier in apps/worker using the custody rule from packages/rules: an event from a non-holder becomes a custody_exception with both events kept, never an overwrite (H47, C29); a malformed event is quarantined and the rest applied (H65, C33); device time is recorded but ordering uses sequence and server receipt time, with an alert on clock jumps (C22). Build the field-device simulator in apps/device-sim with switches for offline periods, duplicates, reordering, clock skew and tampered signatures. Tests drive the simulator through C17, C22, C29, C31 and C33, and a property test that any interleaving of two devices' events yields one holder and no lost event. Close-out.
```

**P19 — Command surface for every channel**

```text
Make every parcel and handover command callable the same way from web, field app, USSD/SMS and devices: one command handler per intention, thin adapters per channel, the same policy and idempotency rules. Write docs/domain/channels.md listing each command, which channels expose it, and what a feature-phone user does instead when a channel cannot (D8). Add a support-operator path that can perform any recipient-side step on a caller's behalf with identity questions, a reason and a full log (H57). Architecture test: no channel adapter contains business rules or touches a repository. Close-out.
```

**P20 — Field app: point and desk role, offline first**

```text
Build apps/field for Android with the features/ split and small modules for secure storage, network and the local event store (SQLite, encrypted). Point and desk role: sign in by phone code, pair the device, see expected parcels, scan or type a tracking number to receive a parcel, shelf label, hand over by entering the recipient's phone suffix and code, verified on the device, with optional ID check for a named proxy; record refusals with a reason; queue photos when the object store is unreachable (C28). Everything works with data off and shows per-record sync state; logout and clearing data are blocked or warned while events are unsynced; queue age and size caps raise alerts (H64). Right parcel at the wrong place is refused with the right place named (C18). No "mark paid" control exists anywhere (H48). Target a 2 GB RAM phone on Android 11; set an app-size and cold-start budget and test it. Session and device keys only in the platform keystore. Consult the mobile rows of the secure-coding gate. Tests: workflow hooks unit-tested without a device; a full day offline then replay (C17); a refused replay surfaced, not retried forever. Close-out.
```

**P21 — Recipient handover and the end-to-end test**

```text
Build the recipient side without an app: SMS with the code and a link-free message naming the sender and location; a public tracking page that needs the tracking number plus a signed link or phone suffix and is rate limited (H30); status always shown with its age. Handover at a point is the P20 flow; the server marks DELIVERED only from a code-verified custody event, never from a tap (D6). A failed attempt records a reason and never reads as delivered (C39). "Wrong, empty or damaged" at handover opens a case and holds the parcel (H63). Then write one end-to-end test that runs api, worker and the field simulator: register a seller, book a prepaid parcel to a point, receive it at the point with the network off, hand it over with a code while still offline, reconnect, and assert every table's final state and that the tracking page agrees. Record a demo script in docs/runbooks/demo.md. Milestone M1. Close-out.
```

### Phase 3: Riders, doors, messaging, carriers

**P22 — Jobs and the rider role**

```text
Design note, then features/jobs: collect, deliver and return jobs created from parcel legs, offered to a seller's own riders or a partner carrier's riders with the pay shown before acceptance (D10, H59), accept, decline, reassign and timeout. Add the rider role to apps/field: job list, collect from the seller with a code the seller holds, deliver to a door with the recipient's code verified offline, hand in at a point or desk with the point's device co-signing, attempt-failed reasons (not found, not answering, refused, unsafe), masked call to the recipient through a telephony port, and a choice of public handover point where the rider judges a place unsafe (H53). The recipient is shown the rider's name and photo before arrival. No cash handling of any kind (H49). Faults attributed to the platform or a location never count in rider statistics. Record arrival and handover timestamps for every stop. Tests: a job accepted by two riders goes to one; a delivery without a code never becomes DELIVERED; offline delivery syncs and settles custody. Close-out.
```

**P23 — Addressing and learned delivery places**

```text
Build features/addressing: a door address is free text, landmark, a customer-confirmed pin and a phone number, with an optional Plus Code (H52). At booking the recipient can be sent a link or USSD prompt to confirm or drop a pin. Every code-verified door handover stores its coordinate as a delivery_place keyed by recipient phone and area, with a confidence that grows with repeats; taps without a code never train it. The next booking for that recipient offers the learned place. Never block a handover on a geofence: record distance as evidence with a reason-coded override. Add a RoutePlanner port with a naive nearest-next adapter and one external adapter chosen by ADR; the app shows a suggested order the rider can ignore, and deviations are logged as data (D11). Tests: learned place improves with repeats and ignores unverified taps; a handover far from the pin succeeds with a recorded distance. Close-out.
```

**P24 — Notification engine with provider failover**

```text
Design note, then features/notifications: subscribe to domain events from the outbox, route by event and recipient preference, render versioned templates in English and Swahili, and send through SmsSender, EmailSender and PushSender ports with console adapters and two real SMS adapters. Rows carry status, attempts, provider reference, delivery report and a dedupe key on (event, recipient, channel). Fail over to the second provider when a delivery report is missing or failed after a deadline, not on HTTP success; the same code is valid whichever message arrives (H55, C12). Delivery reports arrive by signed webhook and are handled idempotently. Templates never contain links to payment, always name the sender, and state how to verify a message by USSD (C42). Per-recipient send limits. Resending a code sends the stored code or rotates it by setting. Tests: duplicate event sends once, silent provider triggers failover, a code never appears in logs or stored payloads. Close-out.
```

**P25 — USSD and SMS channel**

```text
Build apps/ussd behind a UssdGateway port with a simulator adapter and one aggregator adapter chosen by ADR. Flows, each three steps or fewer with state kept in ussd_session on the server and one commit at the end (H56, C37): recipient fetches their code; recipient confirms or changes the delivery option; recipient verifies that a message is genuine; seller books a parcel to a saved recipient; anyone checks a parcel's status. Inbound SMS keywords for the same reads. Every flow ends with an SMS confirmation. A dropped session resumes or restarts without double effect. Tests with the simulator: drop at each step, repeated final step, concurrent sessions for one phone. Close-out.
```

**P26 — Carrier and desk hand-offs: manifests**

```text
Build features/manifests: a manifest groups parcels handed from one holder to another (seller to carrier, carrier to bus desk, desk to desk, hub to rider). Scan to build, close with a count, receive by scanning at the other end; the discrepancy list (missing, extra, damaged) must be resolved or escalated before the receiving manifest closes (C44). Each line produces custody events. A printable manifest with a code per parcel is the paper fallback: a desk with no working device can receive and release against it, and the paper is keyed in later as back-dated events flagged as manual. Daily inbound-versus-outbound reconciliation per location and per carrier with ageing alerts. Add the desk and dispatcher views to apps/field and apps/web. Tests: a missing parcel blocks close; manual back-dated events are flagged and still obey the custody rule. Close-out.
```

**P27 — Seller portal: shipping, tracking, share links**

```text
Build the seller's daily screens on apps/web, usable on a phone browser: book one parcel in under a minute with a live quote and fit check from packages/rules; choose door, point or locker with open capacity shown; bulk upload; a booking link to send to a buyer on WhatsApp or Instagram; parcel list with filters, each parcel's custody timeline, proofs and messages; an in-app notification list, paged; published rate cards; reprint labels and manifests. Playwright tests for booking each option, the buyer-completes-details link, and a seller refused another seller's parcel. Milestone M2. Close-out.
```

### Phase 4: Money without holding it

**P28 — Payment model and the M-Pesa adapter**

```text
Design note, then features/payments: the payment table and state machine including UNKNOWN, payment_event for raw provider events, amounts as numeric with currency, direction and kind, an idempotency key per intent created with the intent and stored with it. A PaymentGateway port with a fake adapter that can succeed, fail, time out, lose the callback, and send duplicate, late or out-of-order events. Then the M-Pesa adapter in sandbox: STK push and a PayBill reference path for the same intent, callback endpoint with source checks, dedupe on the transaction id, a status query fired when no callback arrives within the setting, and no new prompt while one is unresolved (C09, C10, C11). State changes only from provider events or queries. Keys only from the environment. Record in an ADR which behaviours were confirmed against the provider's own documentation and sandbox, and which remain assumptions. Tests with recorded fixtures: forged callback refused, duplicate applied once, lost callback settled by query, a late callback after the query is a no-op. Close-out.
```

**P29 — Platform fee and pay-on-delivery reconciliation**

```text
Wire money into the flows under ADR D3. The seller pays the platform fee at booking or from a prepaid balance of fees only; an unpaid booking does not dispatch. Pay-on-delivery: the parcel carries cod_expected and the seller's own till as payee; at handover the recipient pays the seller directly; the cod_record moves to CONFIRMED only when the seller confirms in the portal or by USSD, or when a provider notification for the seller's till is available through an integration the seller has authorised; the releasing device shows "paid" only then (H48, H49, C30). Pay-on-delivery parcels are offered only to staffed points and riders, never unattended lockers, and inspection before paying is a point capability. Repeat refusers can be required to prepay. No command exists that marks a payment or a cod_record paid from a field device. Tests: release refused on CLAIMED_PAID; a typed confirmation path does not exist in the route matrix; a seller's later dispute shows who confirmed and when (C40). Close-out.
```

**P30 — Pay before release, entitlements and outages**

```text
Build pay-before-release for fees due at handover (storage extension, recipient-pays service): the code is accepted, the door or parcel stays held, a prompt is sent, and release happens only on provider-confirmed payment; the paid entitlement survives a failed door or lost network and is never charged again; an entitlement never used is refunded automatically (H24, C08). The device learns paid status from the server and keeps it, so a paid release still works if the network then drops. When the provider is down, parcels wait as "payment pending", deadlines pause and prepaid handovers are unaffected (C35). Mirror the behaviour of prototype/locker-bench and port its payment test paths (cancel, wrong PIN, low balance, timeout, late and lost callback, paid then jam, paid then offline). Property test: for any event sequence, money in equals refunds plus recognised fees. Close-out.
```

**P31 — Statements, refunds and finance views**

```text
Build settlement_statement per seller per period: parcels shipped, fees charged, refunds, pay-on-delivery expected against confirmed, and shortfalls flagged, idempotent on (seller, period) (C27). Carrier and point statements of what they are owed under their rate cards and terms, for payment outside the platform until a licensed partner exists. Refunds are payments with direction out, idempotent, possibly partial, never above what was paid, enforced in the aggregate and by a check constraint. Finance read models paged in SQL; exports through the audited export job. Tests: over-refund refused under concurrency, rerun creates nothing new, statement totals reconcile to payment and custody events. Milestone M3. Close-out.
```

### Phase 5: Lockers

**P32 — Locker gateway, signed commands and the simulator**

```text
Define the LockerGateway port with capability flags (door sensor, occupancy sensor, camera, keypad, screen, offline codes, battery report) and the device-facing API on top of the P18 sync. Add locker locations, locker_unit, compartment types and compartments with (unit, number) unique and a physical state. Build the locker simulator in apps/device-sim from the behaviour in prototype/locker-bench: heartbeats, numbered door events, signed unlock commands with nonce and expiry, switches to drop acks, delay, duplicate, go offline, jam a lock, fail a sensor, open a door uncommanded, lose power and reboot. Server side: unlock_command machine with OUTCOME_UNKNOWN resolved by a door-state query, event dedupe, a per-device command rate cap with an alarm, and no bulk-open command anywhere (C41). Tests drive C03, C04, C05 and C41. Close-out.
```

**P33 — Locker reservation and deposit**

```text
Wire lockers into quotes, capacity and legs: a soft promise at booking from forecast occupancy; a compartment reservation at dispatch from actual occupancy with upsizing; no dispatch to a locker that has not acknowledged the parcel's grant batch; overflow to a neighbour or a staffed point only with the recipient's consent; an accessibility flag on the recipient restricts the reservation to reachable compartments (H21, H62). Deposit: the courier's code opens the reserved door; placement needs door events, plus occupancy or a photo by capability; a jam takes the door out of service and relocates in the same visit; extending or reassigning an expired hold happens in the same call (C01, C02, H29). Tests for each, including 50 concurrent reservations for 10 compartments. Close-out.
```

**P34 — Offline locker pickup, disputes and door alarms**

```text
Build pickup at the keypad from pre-synced verifiers: phone suffix plus code, checked on the controller with the network down; events queue and sync in order; a locker out of contact is OFFLINE, keeps serving pickups, takes no new parcels and pauses deadlines (C06). Phone-initiated unlock needs the rotating code shown on the locker, never a static printed one (H22). A door left open raises an alert; a compartment is not reused until closed and confirmed empty by capability (C07). "Wrong, empty or damaged" before the door closes: put back, hold the compartment as evidence, open a case; no refund fires on a door event (H63). An uncommanded opening raises an alarm. Tests against the simulator for C06 and C07, a full day offline with pickups, and a revoked code used inside the cap (C32). Close-out.
```

**P35 — Expiry, reminders, returns and custody of unclaimed goods**

```text
Add the expiry job for points and lockers: claims held parcels past their deadline with SKIP LOCKED, moves them through the aggregate, revokes grants, creates a return leg and job, and notifies the seller; safe on two workers (C14) and loses cleanly to a handover in progress (C15). Staged reminders before the deadline from settings, with a free extension by USSD where the location has space. Pickup windows are settings per location kind, with the simulation's finding recorded in the ADR. Return leg priced by rate card (H27). Unclaimed after a failed return moves to IN_CUSTODY with a custody record, storage period and disposal rule per country, behind a manual approval (H61). All time logic uses the injected clock. Tests for each chaos row named. Milestone M4. Close-out.
```

### Phase 6: Operations

**P36 — Overrides and audit views**

```text
Add manual release and manual unlock overrides: own permission, mandatory reason, time-boxed elevation, a second approver above a threshold from settings, an immediate alert, a device-side log entry, and a daily override report (H23, C24). A keyed or service-code path for lockers when the platform is unreachable, under dual control and reconciled afterwards. Audit screens: custody chain, access log and parcel history with filters by location, device, actor, parcel and time, paged in SQL, exportable through the audited job. Tests: override without permission or reason refused; self-approval refused; every override appears in the report. Close-out.
```

**P37 — Support cases, claims and disputes**

```text
Build features/support: a case view that shows one parcel's custody events, codes issued and used (never the code values), door events, messages with delivery reports, payments and cod_record on a single timeline; case kinds for not received, wrong or empty, damaged, cannot collect, payment query; ownership, status and a written reference the customer is given in one step. Custody exceptions from P18 land here with both conflicting events. Claims for lost and damaged parcels with evidence, the declared-value cap from the rate card, and two approvers above a threshold; LOST and DAMAGED happen only through a decided claim (H28). The operator-assisted path from P19 is launched from a case. Tests: a claim cannot be self-approved; resolving a custody exception writes a corrective event, never edits history. Close-out.
```

**P38 — Contract screens, point terms and billing**

```text
Build the web contract flows on P12: kind-specific forms, review, signed-file upload, activation, termination with the consequence and any computed penalty shown first. Point terms: commission, space and hold limits, shown to the host and enforced by P14 (H58). Invoices for subscription plans and site agreements: a monthly job, one invoice per contract per period, proration, due dates, reminders, penalties from effective-dated settings (H31, C27). Playwright tests for each kind and a blocked termination; clock tests across month ends and time zones. Close-out.
```

**P39 — Maintenance and device health**

```text
Build features/maintenance: tickets for lockers, compartments and field devices; automatic tickets from door faults, missed heartbeats, low battery, stale unsynced queues and repeated code failures; taking a compartment or location out of service reassigns reservations and blocks new ones; technician service grants through the access feature with full logging. A device health view: last contact, battery, version, ring, queue age. Tests: an out-of-service compartment is never assigned; a service unlock is logged with its ticket. Close-out.
```

**P40 — Monitoring, objectives and reports**

```text
Build read models, not live-table queries: occupancy and fullness per location and size class, parcels by state and age, turns per compartment and per point, dwell percentiles, redirect and refusal rates, expiring soon, failed first attempts by reason, stops per hour and minutes per stop from rider timestamps, code-delivery latency, payment unknowns, custody exceptions, sync lag per device. Compute the section 4 objectives and their error budgets from these and show them on an operations dashboard (polling or server-sent events). Reports: financial, operational, utilisation, per seller and per carrier, in the viewer's time zone, paged, exportable. Run EXPLAIN on data seeded at the ADR H40 ceiling and add missing indexes. Close-out.
```

**P41 — Administration and compliance**

```text
Finish the admin area: user and role management with last-admin protection and session revocation on role change; settings screens with history; integration status per adapter with last success and last error and a test-connection action, never showing a secret. Compliance: rule tables per country for identifiers, retention and unclaimed goods; a retention job; data-subject access and erasure that anonymises a person while keeping custody and audit rows; consent records for messaging; no national ID stored for pickup; CCTV reference retention where a site has cameras; an e-invoicing hook port (H41, D15). Tests: removing the last admin refused; erasure leaves the custody chain intact and unlinkable. Milestone M5. Close-out.
```

### Phase 7: Hardening and release

**P42 — Security, privacy and load**

```text
Run a quality-review for security, then integrity, then safety, across the repo and write findings to docs/reviews/. Against localhost only, walk every route for object-level and function-level authorisation, mass assignment, injection, CSRF, CORS and rate limits, using the secure-coding gate's skills as checklists; review the offline code threat model from P17 against the implementation; and turn every finding into a permanent test. Then seed data at the ADR H40 ceiling and write k6 scenarios for booking, reservation contention, sync floods from many devices reconnecting at once, handover bursts, the expiry job on a backlog and callback floods. Record p50, p95, p99 and error rates in docs/reviews/load.md. Write the load-shedding order (reports and tracking before handover and payment) and prove it under overload (C43). Fix blocker and high findings; list the rest with owners. Close-out.
```

**P43 — Game day with the lights off**

```text
On the local stack only, run every row of plan section 5: kill the worker, stop postgres mid-request, stop redis, take every simulator offline for a simulated day, drop acks, duplicate and reorder events, skew clocks, lose and delay payment callbacks, silence one SMS provider, and run C36 (network and power gone across all devices while handovers continue). For each, record expected against observed and whether the section 4 objective held. Every surprise becomes a test and a runbook entry. Schedule the three recurring drills (offline day, SMS provider kill, payment-pending) as documented procedures. Do not point any of this at a shared or production host. Close-out.
```

**P44 — Operability, ring releases and rollback**

```text
Make it deployable: container images with pinned bases and non-root users; one configuration reference generated from the settings code; startup that validates configuration and fails fast; migrations as an explicit deploy step with a rollback rule; structured logs, metrics and alerts for outbox lag, sync lag, custody exceptions, payment unknowns, failed unlocks, heartbeat loss and job failures; backup and a tested restore; a documented region-loss recovery with its time measured. Device releases: rings with a halt switch, version pinning per device, and old versions that keep working against the new API (H60, C34). Runbooks in docs/runbooks/ for deploy, rollback, location offline, provider outage, stuck payment, stuck door, custody conflict, lost device, suspected code guessing and a smishing wave. Rehearse deploy, ring release and rollback on a throwaway environment and record it. Milestone M6. Close-out.
```

### Phase 8: Launch scope added by the decisions

**P45 — Locker controller firmware (after P34)**

```text
Design note first, then build firmware/ for the locally built locker of ADR 0005: a controller on a small Linux board driving RS-485 lock boards, a keypad and a screen, with a battery monitor and two SIMs. Implement exactly the behaviour of the P32 simulator and prototype/locker-bench, and prove it by running the simulator's test suite and the packages/rules vectors against the firmware through a hardware-abstraction layer with a fake bus. Requirements: verify handover codes offline from signed grant batches; append-only signed event log that survives power loss mid-write; attempt counters and used-code set persisted; fail-secure on power loss; boot polls every door; a monotonic clock with drift and rollback detection; signed, ring-based updates with automatic rollback on a failed health check (C34); a per-device key in secure storage; no remote shell, no bulk-open command; a service mode under dual control. Write the real lock-board frame format from the chosen board's documentation into docs/domain/lock-bus.md and replace the bench's invented one. Document the bill of materials and wiring. Tests: power cut at every step of a deposit and a pickup leaves a consistent log; a tampered update is refused; a replayed command is refused. Close-out.
```

**P46 — Employed and freelance riders, fleet (after P22)**

```text
Extend features/carriers for ADR 0010: freelance riders signed by the platform (identity and licence documents, registration and insurance as compliance records, one-day onboarding) and employed riders (employment status, shifts, no salary data in operations tables; payroll is exported, not computed). Riders signed or employed by the platform cannot be assigned until the platform's own courier licence record is active (ADR 0014). Add features/fleet from the README: vehicles with service scheduling and reminders, vehicle usage start and end from the field app with odometer and fuel, derived distance and consumption with sanity bounds, and exclusion constraints against overlapping use per vehicle and per rider (H16). A monthly read model of deliveries per employed rider against the break-even in ADR 0010. Tests: overlapping usage refused by the database; a suspended or unlicensed rider cannot be assigned or issued grants. Close-out.
```

**P47 — Courier workspace (after P26)**

```text
Package the carrier-side features as a product a courier, rider group or bus desk can sign up for themselves: self-serve onboarding with compliance records, their own riders and desks, their own customers and walk-in bookings by phone number, their own rate cards and waybill numbers, dispatch board, manifests, proof of handover and daily reconciliation, with a subscription or per-parcel plan billed through P38. A carrier chooses whether to accept jobs from the shipping layer. Isolation between carriers is by policy on every read and write (ADR 0009), proven by a cross-organisation matrix test. Tests: a walk-in booking end to end on the field app with data off; one carrier cannot read another's customers, parcels or rates. Milestone M7. Close-out.
```

---

## 7. Pilot measurements

A measurement pilot with sellers, riders and staffed points can run from M3 while lockers, firmware and the courier workspace are built. These numbers do not exist in any source found and the platform's own logs are the only way to get them.

| Unknown | Measured by | Decides |
|---|---|---|
| Parcels per point and per locker door per day | Turns read models (P40) | Whether to add points or any lockers |
| Motorcycle stops per hour, minutes per stop, minutes finding the recipient | Rider timestamps (P22) | Rider pay per job, same-day promises |
| First-attempt failure by reason, prepaid against pay-on-delivery | Attempt reasons (P22) | Prepay incentives, deposit rules |
| Dwell time at points and lockers | Custody events | Pickup window settings; rerun `sim/locker_sim.py` with local data |
| Code delivery latency and failure by provider | Delivery reports (P24) | Provider mix |
| USSD drop rate by step | Session log (P25) | Flow length |
| Sync conflicts and queue ages on real phones | Device events (P18) | Whether the offline design holds |
| Sellers who pay a markup; margin after support and payment cost | Statements (P31) | The business model itself |
| Network and mains outages per site | Two-week logger from research 06 R7 | Battery sizing, second SIM |

## Out of scope for now (on purpose)

- Holding, remitting or advancing sellers' money
- Financing riders; computing payroll
- Building a route optimiser
- Cross-border parcels and customs (hand-off fields are kept)
- WhatsApp as a channel; a separate interface for AI agents
- Solar or mobile lockers, drones, robots, sorting machines
- A real e-signature provider

Each sits behind a port, a party role or a state that already exists.
