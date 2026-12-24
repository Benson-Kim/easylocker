# State machines

Every status in the system changes only through the commands listed here. Each command is a method on its aggregate, called by one command handler. "Who" names the role or mechanism allowed to issue it; the policy object of the feature enforces it.

Events in the last column are domain events written to the outbox in the same transaction.

## 1. Parcel

Terminal: `DELIVERED`, `RETURNED`, `CANCELLED`, `LOST`, `DAMAGED`, `DISPOSED`.

| From | Command | Guard | To | Who | Events |
|---|---|---|---|---|---|
| — | `book` | Quote valid; fits the chosen option; contents declared and prohibited-items accepted; recipient phone confirmed | `BOOKED` | Seller, carrier desk (walk-in) | `ParcelBooked` |
| `BOOKED` | `confirm_fee` | Platform fee `PAID`, or seller's fee balance covers it | `READY` | Payment applier | `ParcelReady` |
| `BOOKED`, `READY` | `cancel` | No custody event applied yet | `CANCELLED` | Seller, operations | `ParcelCancelled` |
| `BOOKED`, `READY` | `recipient_refuse` | Before first custody event | `CANCELLED` | Recipient (link, USSD) | `ParcelRefusedBeforeDispatch` |
| `READY` | apply `COLLECT` | Custody checks pass | `IN_TRANSIT` | Custody applier | `ParcelCollected` |
| `IN_TRANSIT` | apply `TRANSFER` to hub or desk that is not the destination | Custody checks | `AT_HUB` | Custody applier | `ParcelAtHub` |
| `AT_HUB` | apply `TRANSFER` out | Custody checks | `IN_TRANSIT` | Custody applier | `ParcelInTransit` |
| `IN_TRANSIT` | `start_final_leg` (door) | Rider accepted the delivery job; recipient not refused | `OUT_FOR_DELIVERY` | Rider | `ParcelOutForDelivery` |
| `IN_TRANSIT` | apply `TRANSFER` to destination point | Capacity hold exists at that location | `AT_POINT` | Custody applier | `ParcelAtPoint`, sets `pickup_deadline` |
| `IN_TRANSIT` | apply `DEPOSIT` | Reserved compartment; door events present | `IN_LOCKER` | Custody applier | `ParcelInLocker`, sets `pickup_deadline` |
| `OUT_FOR_DELIVERY` | `record_failed_attempt` | Reason given | `IN_TRANSIT` | Rider | `DeliveryAttemptFailed` |
| `IN_TRANSIT` | `redirect` | Recipient consent recorded; new destination has capacity | `IN_TRANSIT` (final leg replaced) | Recipient, support with consent | `ParcelRedirected` |
| `OUT_FOR_DELIVERY`, `AT_POINT`, `IN_LOCKER` | apply `HANDOVER` | Custody checks; if a fee or pay-on-delivery is due, it is confirmed | `DELIVERED` | Custody applier | `ParcelDelivered` |
| `DELIVERED` | apply `PUT_BACK` | Inside dispute window; same device | `DISPUTED` | Custody applier | `ParcelDisputed` |
| `AT_POINT`, `IN_LOCKER`, `OUT_FOR_DELIVERY` | `open_dispute` | Case opened at handover ("wrong, empty, damaged") | `DISPUTED` | Recipient via device, support | `ParcelDisputed` |
| `DISPUTED` | `resolve_dispute` | Case decided | previous holding state, `DELIVERED`, or `RETURNING` | Support | `DisputeResolved` |
| `AT_POINT`, `IN_LOCKER` | `expire` | `pickup_deadline` passed, net of paused time; no handover attempt in its grace period | `EXPIRED` | Expiry job | `ParcelExpired` |
| `AT_POINT`, `IN_LOCKER` | `extend_deadline` | Location has space; within the extension limit | same | Recipient (USSD), support | `DeadlineExtended` |
| `EXPIRED`, `DISPUTED`, `IN_TRANSIT` (attempts exhausted) | apply `RETURN` | Return leg exists | `RETURNING` | Custody applier | `ParcelReturning` |
| `RETURNING` | apply `RETURN_HANDOVER` | Custody checks | `RETURNED` | Custody applier | `ParcelReturned` |
| `RETURNING`, `EXPIRED` | apply `TAKE_CUSTODY` | Return failed or seller unreachable; two approvers | `IN_CUSTODY` | Operations | `ParcelInCustody` |
| `IN_CUSTODY` | `dispose` | Storage period for the country elapsed; approval; rule configured | `DISPOSED` | Operations, second approver | `ParcelDisposed` |
| any non-terminal | `decide_claim` | Claim approved as lost or damaged | `LOST` or `DAMAGED` | Claim approvers | `ParcelLost`, `ParcelDamaged` |

Notes:
- `pickup_deadline` is set from the location kind's window in settings, in the location's time zone. Time while the location is closed, `OFFLINE` or in `FAULT` does not count.
- A handover attempt that has started (code accepted) holds off `expire` for the grace period (C15).
- Nothing sets `DELIVERED` except an applied `HANDOVER` custody event.

## 2. Parcel leg

| From | Command | Guard | To | Who |
|---|---|---|---|---|
| — | `plan` | Created with the booking, or by `redirect` or return | `PLANNED` | Parcel aggregate |
| `PLANNED` | `assign` | Job accepted, or carrier manifest opened | `ASSIGNED` | Job handler |
| `ASSIGNED` | `start` | Custody event puts the parcel with this leg's carrier | `IN_PROGRESS` | Custody applier |
| `IN_PROGRESS` | `complete` | Custody event to this leg's destination | `DONE` | Custody applier |
| `PLANNED`, `ASSIGNED`, `IN_PROGRESS` | `fail` | Reason | `FAILED` | Rider, dispatcher |
| `PLANNED`, `ASSIGNED` | `replace` | Redirect or reassignment | `SUPERSEDED` | Parcel aggregate |

## 3. Custody event (server side)

| From | Trigger | To |
|---|---|---|
| — | Batch received and stored | `RECEIVED` |
| `RECEIVED` | Checks 1 or 2 fail (custody.md section 5) | `QUARANTINED` |
| `RECEIVED` | Check 3 or 9 fails | `DUPLICATE` |
| `RECEIVED` | Checks 4 to 8 fail | `CONFLICT` |
| `RECEIVED` | Check 10 fails | `PENDING` |
| `RECEIVED`, `PENDING` | All checks pass | `APPLIED` |
| `PENDING` | Pending window elapsed | `CONFLICT` |
| `CONFLICT`, `QUARANTINED` | Corrective event written by support | `RESOLVED` |

## 4. Custody exception

`OPEN → IN_REVIEW → RESOLVED`; `OPEN → IN_REVIEW → ESCALATED → RESOLVED`. Opened by the applier. Resolved only by a support user with the exception permission, who is not a party to either event.

## 5. Job

| From | Command | Guard | To | Who |
|---|---|---|---|---|
| — | `offer` | Leg planned; pay computed from rate card and shown | `OFFERED` | Dispatcher, automatic |
| `OFFERED` | `accept` | Rider active, compliant; conditional update | `ACCEPTED` | Rider |
| `OFFERED` | `decline`, timeout | — | `OFFERED` to next, or `UNFILLED` | Rider, job timer |
| `ACCEPTED` | `start` | Custody of the parcel | `IN_PROGRESS` | Custody applier |
| `IN_PROGRESS` | `complete` | Leg done | `DONE` | Custody applier |
| `ACCEPTED`, `IN_PROGRESS` | `release` | Reason; parcel handed to a location or another rider if held | `OFFERED` | Rider, dispatcher |
| any open | `cancel` | Parcel cancelled or redirected | `CANCELLED` | Parcel aggregate |

Employed riders (ADR 0010) are assigned jobs within a shift; `accept` is implicit and `decline` needs a reason.

## 6. Manifest

`OPEN → CLOSED_BY_SENDER → RECEIVING → RECEIVED`; `RECEIVING → DISCREPANCY → RECEIVED` once every missing, extra or damaged line is resolved or escalated to a case. A manifest cannot reach `RECEIVED` with an open discrepancy (C44).

## 7. Access grant

| From | Command | Guard | To | Who |
|---|---|---|---|---|
| — | `issue` | Leg and purpose valid; expiry within the cap for its delivery mode | `ISSUED` | Parcel or job handler |
| `ISSUED` | `push` | Included in a signed grant batch | `PUSHED` | Sync |
| `PUSHED` | `acknowledge` | Device acknowledged the batch | `ARMED` | Sync |
| `ISSUED`, `PUSHED`, `ARMED` | `consume` | Conditional update where unconsumed; attempts under limit | `CONSUMED` | Custody applier, online validation |
| `ISSUED`, `PUSHED`, `ARMED` | `revoke` | Regenerated, parcel cancelled or redirected | `REVOKED` (revocation queued to every device holding it) | Seller, support, aggregate |
| `ISSUED`, `PUSHED`, `ARMED` | time passes | `expires_at` reached | `EXPIRED` | Clock |
| `ARMED` | `lock` | Failed attempts reached the limit | `LOCKED` | Device or server |

A locker parcel is not dispatched until its deposit and pickup grants are `ARMED` on that locker.

## 8. Payment (platform fee and refunds)

| From | Trigger | To |
|---|---|---|
| — | Intent created with idempotency key | `PENDING` |
| `PENDING` | Status query: success, with amount and currency matching the intent | `PAID` |
| `PENDING` | Provider: failed, wrong PIN, insufficient funds | `FAILED` |
| `PENDING` | Provider: cancelled by user | `CANCELLED` |
| `PENDING` | Provider: prompt timed out | `EXPIRED` |
| `PENDING` | No callback within `payment.callback_wait_seconds` | `UNKNOWN` |
| `PENDING` | The provider did not answer our request | `UNKNOWN` |
| `UNKNOWN` | Status query answers | `PAID`, `FAILED`, `CANCELLED` or `EXPIRED` |
| `UNKNOWN` | Unresolved at `payment.unknown_deadline_hours` | stays `UNKNOWN`, opens a finance case |
| `UNKNOWN` | Finance returned the held money | `FAILED` |
| `FAILED`, `CANCELLED`, `EXPIRED` | Finance accepts money the provider confirmed late | `PAID` |
| `PAID` | Refund payment(s) reach `PAID` | `PARTIALLY_REFUNDED`, `REFUNDED` |

A provider callback never settles a payment by itself. It is stored as evidence (amount, currency, provider receipt) and triggers an immediate status query; only the query's answer moves the state, and a query that disagrees with the callback's amount leaves the payment `UNKNOWN` with a finance case. Queries run within a budget per payment and per provider. No client or device call moves a payment. A late provider event for a settled payment is recorded and ignored.

## 9. Pay-on-delivery record

| From | Command | Guard | To | Who |
|---|---|---|---|---|
| — | created with the parcel | `cod_expected > 0`; payee till on file | `EXPECTED` | Booking |
| `EXPECTED` | `claim_paid` | — | `CLAIMED_PAID` | Recipient (tells the rider or point; device records the claim) |
| `EXPECTED`, `CLAIMED_PAID` | `confirm` | From the seller's authenticated session or USSD, or from an authorised till notification | `CONFIRMED` | Seller, integration |
| `CLAIMED_PAID` | `dispute` | Seller says not received | `DISPUTED` | Seller |
| `EXPECTED`, `CLAIMED_PAID`, `DISPUTED` | `waive` | Seller releases without payment; reason | `WAIVED` | Seller |

`HANDOVER` of a pay-on-delivery parcel requires `CONFIRMED` or `WAIVED`. No field device can issue `confirm`.

## 10. Location

| From | Command | Guard | To | Who |
|---|---|---|---|---|
| — | `register` | — | `PLANNED` | Operations, carrier admin |
| `PLANNED`, `INACTIVE` | `activate` | Active contract; compliance records current; for lockers, device `ACTIVE` | `ACTIVE` | Operations |
| `ACTIVE` | missed heartbeats, or device reports no uplink | — | `OFFLINE` | Health monitor |
| `OFFLINE` | contact restored and events synced | — | `ACTIVE` | Health monitor |
| `ACTIVE`, `OFFLINE` | `report_fault` | Hardware fault, tamper, power lost beyond battery | `FAULT` | Device, maintenance |
| `FAULT` | `clear_fault` | Ticket closed | `ACTIVE` | Maintenance |
| `ACTIVE`, `OFFLINE` | `drain` | — | `DRAINING` | Operations, contract termination |
| `DRAINING` | last parcel leaves | — | `INACTIVE` | Automatic |
| `ACTIVE` | compliance record lapses | — | `SUSPENDED` (no new parcels) | Daily job |

`ACTIVE` accepts new parcels. `OFFLINE` and `DRAINING` release and return parcels but accept none. `FAULT` does neither and pauses deadlines.

## 11. Compartment (physical state only)

`IN_SERVICE ⇄ OUT_OF_SERVICE` (maintenance, jam); `IN_SERVICE → DOOR_FAULT → IN_SERVICE`. Occupancy is not a compartment state: it is the active `capacity_hold`.

## 12. Unlock command

| From | Trigger | To |
|---|---|---|
| — | Outbox sends a signed command | `REQUESTED → SENT` |
| `SENT` | Device acknowledges | `ACKED` |
| `ACKED` | Door-opened event | `DOOR_OPENED` |
| `DOOR_OPENED` | Door-closed event | `DOOR_CLOSED` |
| `SENT`, `ACKED` | Device reports lock did not move | `FAILED` |
| `SENT`, `ACKED` | No answer in time | `OUTCOME_UNKNOWN` |
| `OUTCOME_UNKNOWN` | Door-state query answers | `DOOR_OPENED`, `FAILED` or `TIMED_OUT` |

Offline keypad pickups produce device events without a server command; the command machine applies only to server-initiated opens.

## 13. Device

`REGISTERED → ACTIVE` (pairing completed) `→ SUSPENDED → ACTIVE`; `ACTIVE | SUSPENDED → REVOKED` (terminal; records the last sequence seen as the revocation point).

## 14. Contract

`DRAFT → PENDING_SIGNATURE → ACTIVE → TERMINATION_SCHEDULED → TERMINATED`; `DRAFT → VOID`. `TERMINATED` requires every linked location to be `INACTIVE`.

## 15. Organisation and rider

Organisation: `PENDING → ACTIVE ⇄ SUSPENDED → CLOSED`. A seller is `ACTIVE` on phone verification with low limits; limits rise with KYC review.

Rider: `APPLIED → VETTED → ACTIVE ⇄ SUSPENDED → LEFT`. Freelance and employed riders reach `ACTIVE` only while the platform's courier licence record is current (ADR 0014).

## 16. Case and claim

Case: `OPEN → IN_PROGRESS → WAITING_ON_CUSTOMER ⇄ IN_PROGRESS → RESOLVED → CLOSED`.

Claim: `SUBMITTED → UNDER_REVIEW → APPROVED | REJECTED → PAID` (if approved). Approval above the threshold needs two different users, neither the submitter.

## 17. Notification

`QUEUED → SENT → DELIVERED`; `SENT → FAILED`; `SENT → UNCONFIRMED` (no delivery report by the deadline) `→ QUEUED` on the second provider. `DELIVERED` comes only from a provider's delivery report.

## 18. Invoice and settlement statement

Invoice: `DRAFT → ISSUED → PAID | OVERDUE → PAID`; `ISSUED → VOID`.
Statement: `OPEN → CLOSED` at period end; unique on `(organisation, period)`.
