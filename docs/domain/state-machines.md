# State machines

Every status in the system changes only through the commands listed here. Each command is a method on its aggregate, called by one command handler. "Who" names the role or mechanism allowed to issue it; the policy object of the feature enforces it.

Events in the last column are domain events written to the outbox in the same transaction.

## 1. Parcel

Terminal: `DELIVERED`, `RETURNED`, `CANCELLED`, `LOST`, `DAMAGED`, `DISPOSED`, `SEIZED`.

| From | Command | Guard | To | Who | Events |
|---|---|---|---|---|---|
| — | `book` | Quote valid and from the area of the seller's collection address; fits the chosen option; contents and value declared; none of the refused goods; prohibited-items accepted; recipient phone confirmed; within the seller's limits; the first parcels pass a staffed point | `BOOKED`; `READY` at once when there is no platform fee | Seller, carrier desk (walk-in) | `ParcelBooked`; `ParcelReady` as well without a fee |
| `BOOKED` | `confirm_fee` | Platform fee `PAID`, or seller's fee balance covers it | `READY` | Payment applier | `ParcelReady` |
| `BOOKED`, `READY` | `cancel` | No custody event applied yet | `CANCELLED` | Seller, operations | `ParcelCancelled` |
| `BOOKED`, `READY` | `recipient_refuse` | Before first custody event; proved to hold the phone | `CANCELLED` | Recipient (page, USSD) | `ParcelRefusedBeforeDispatch` |
| `CANCELLED` | apply `COLLECT` | Custody checks; the event was refused only because the parcel had ended | `RETURNING` with a free return leg; the cancel reason stays | Custody applier | `CustodyChanged`, `ReturnPlanned`, `ParcelReturning` |
| `BOOKED`, `READY`, on the way (`IN_TRANSIT`, `AT_HUB`) | `correct_recipient_phone` | New number confirmed; final leg not started | same | Seller, support | `RecipientPhoneCorrected` |
| `READY`, or `BOOKED` once the fee is settled | apply `COLLECT` | Custody checks pass; platform fee settled; one of a seller's first parcels with a drop-off goes to that shop or the destination point | `IN_TRANSIT`; `AT_POINT` if dropped off at the destination point | Custody applier | `ParcelCollected`; `ParcelReady` first if it was `BOOKED` |
| `IN_TRANSIT` | apply `TRANSFER` to hub or desk that is not the destination | Custody checks | `AT_HUB` | Custody applier | `ParcelAtHub` |
| `AT_HUB` | apply `TRANSFER` out | Custody checks | `IN_TRANSIT` | Custody applier | `ParcelInTransit` |
| `IN_TRANSIT` | `start_final_leg` (door) | Rider holds the parcel and accepted the delivery job. After a refusal: only once the parcel is redirected or `accept_redelivery` is recorded | `OUT_FOR_DELIVERY` | Rider | `ParcelOutForDelivery` |
| `IN_TRANSIT` | apply `TRANSFER` to destination point | Capacity hold exists at that location | `AT_POINT`; `RETURNING` when a return leg is open, with no `pickup_deadline` | Custody applier | `ParcelAtPoint`, sets `pickup_deadline`; `ParcelReturning` |
| `IN_TRANSIT` | apply `DEPOSIT` | Reserved compartment; door events present | `IN_LOCKER` | Custody applier | `ParcelInLocker`, sets `pickup_deadline` |
| `OUT_FOR_DELIVERY`, `IN_TRANSIT` | `record_failed_attempt` | The destination is a door, a rider has the parcel, no return leg is open. Reason from the closed list below | `IN_TRANSIT` | Rider, through their device (`ATTEMPT_FAILED`) | `DeliveryAttemptFailed` |
| `OUT_FOR_DELIVERY`, `IN_TRANSIT`, `AT_HUB` | `record_late_visit` | A rider who had the parcel and has handed it on tells of a visit before that. The destination is a door, no return leg is open | same | The same, later than the next hand-off | `DeliveryAttemptFailed` |
| `OUT_FOR_DELIVERY`, `IN_TRANSIT`, `AT_HUB` | `give_a_try_back` | A failed visit used up a try, and support found out that nobody was at the door | same | Support (`POST /visits/{id}/decide`) | `TryGivenBack` |
| `IN_TRANSIT`, `AT_HUB`, `EXPIRED` | `accept_redelivery` | The recipient refused, and consented since or never refused; no return leg is open | same; `EXPIRED` becomes `AT_POINT` or `IN_LOCKER` while time to collect is left | Recipient, support with consent (`resumed`) | `RedeliveryAccepted` |
| `IN_TRANSIT` | `redirect` | Recipient consent recorded; new destination has capacity; no return leg open; a first parcel nobody has seen goes to a point | `IN_TRANSIT` (final leg replaced), or `AT_POINT` at once if that point already holds the parcel | Recipient, support with consent | `ParcelRedirected`; `ParcelAtPoint` on arrival |
| `AT_HUB` | `redirect` to the place that has the parcel | The same. That place is a point or a desk and is open for parcels | `AT_POINT` | Support, who asked the recipient (`POST /parcels/{id}/collect-here`) | `ParcelRedirected`, `ParcelAtPoint` |
| `OUT_FOR_DELIVERY`, `AT_POINT`, `IN_LOCKER`; `IN_TRANSIT`, `AT_HUB`, `EXPIRED` when the server lags behind an offline handover | apply `HANDOVER` | Custody checks; the recipient is this parcel's; if a fee or pay-on-delivery is due, it is confirmed; one of a seller's first parcels passed its staffed point | `DELIVERED` | Custody applier | `ParcelDelivered` |
| `DELIVERED` | apply `PUT_BACK` | Inside dispute window; same device; back to whoever handed it over, at a counter, a locker or a door | `DISPUTED` | Custody applier | `ParcelDisputed` |
| `AT_POINT`, `IN_LOCKER`, `OUT_FOR_DELIVERY` | `open_dispute` | Case opened at handover ("wrong, empty, damaged") | `DISPUTED` | Recipient via device, support | `ParcelDisputed` |
| `DISPUTED` | `attach_case` | The dispute has no case yet (it began with a `PUT_BACK`) | `DISPUTED` | Support | `DisputeCaseAttached` |
| `DISPUTED` | `resolve_dispute` | The attached case is decided. Resuming on the way needs an open leg or a new final leg | the state that matches where the parcel now is, or `RETURNING` with a new return leg | Support | `DisputeResolved`; `ParcelAtPoint` if it arrived during the dispute |
| `AT_POINT`, `IN_LOCKER` | `expire` | `pickup_deadline` passed, net of paused time; no handover attempt in its grace period; no claim of the recipient that they paid waits for its first answer (section 9); their code was not locked in the last `grants.locked_holds_hours` (72); the location is not `OFFLINE`, in `FAULT` or `SUSPENDED`, and its parcels were given back the time it was | `EXPIRED` | Expiry job | `ParcelExpired` |
| `AT_POINT`, `IN_LOCKER` | `refuse` | The recipient saw it, before they gave their code, and does not want it: `NOT_ORDERED`, `DAMAGED` or `CHANGED_MIND` | `EXPIRED` | Whoever holds it, from their device; the recipient, proved to hold the phone | `RecipientRefusedParcel` |
| `OUT_FOR_DELIVERY`, `IN_TRANSIT` to a door, with a rider | `refuse` | The same; no return leg is open | `IN_TRANSIT` | The rider's device | `RecipientRefusedParcel` |
| `IN_TRANSIT`, `AT_HUB` to a door | `refuse`, told late by the rider who had it before | The same | same | That rider's device | `RecipientRefusedParcel` |
| `EXPIRED` | `refuse`, by the recipient themselves | Not said by themselves before; no return leg is open | same | Recipient, after the phone check | `RecipientRefusedParcel` |
| `IN_TRANSIT`, `AT_HUB`, `EXPIRED` | `answer_refusal` | Refused, and no return leg is open. The recipient denies it (`DENIED`), could not be told (`NOT_TOLD`), or a person found that it is true (`TRUE`) | same; in doubt or not | Support, the recipient on their page, worker | `RefusalAnswered` |
| `AT_POINT`, `IN_LOCKER` | `extend_deadline` | The recipient asks for more time (`parcels.more_time`): at most `pickup.more_time_times` (2) for a parcel, each time `pickup.more_time_hours` (24) opening hours, counted from the last day, or from now when that is over and the job has not come yet. The place is in service and has room for one more; the parcel is not refused, does not go back and nobody looks for it; the time does not stand still. Asked twice with the same day on the screen it moves once | same | Recipient (page, USSD), support | `DeadlineExtended` |
| `AT_POINT`, `IN_LOCKER` | `leave_time_to_collect` | The seller confirmed or waived the payment, and less than `pay_on_delivery.collect_after_answer_hours` is left. It never shortens the time and is no extension | same | The seller's answer | `DeadlineExtended` |
| `AT_POINT`, `IN_LOCKER`, `DISPUTED` | `pause_deadline` | The recipient waits for the seller's answer about a payment; not paused yet | same; `expire` is refused | Worker | `DeadlinePaused` |
| any with a paused deadline | `resume_deadline` | — | same; `pickup_deadline` moves by the time it was paused | The seller's answer; the worker when the seller was not reached in time (section 9) | `DeadlineResumed` |
| `IN_TRANSIT`, `AT_HUB` | `plan_return` | Attempts exhausted, the destination point or locker is unavailable, or the recipient refuses. Our staff also when the door could not be tried `delivery.attempt_limit` times, and not while the seller is still asked about a claim (section 9) | same (return leg added) | Seller, support, operations | `ReturnPlanned` |
| `EXPIRED`, `RETURNING`, `IN_CUSTODY` | `plan_return` | Unclaimed, or refused; replanned; reclaimed by the seller (one reason per state) | same (return leg added) | Seller, support, operations | `ReturnPlanned` |
| any non-terminal state after collection | apply `RETURN` | A return leg is open. The event may name an earlier return leg that was replaced while the rider was offline; the open one moves | `RETURNING` | Custody applier | `ParcelReturning`; `DisputeOvertakenByReturn` from `DISPUTED` |
| `RETURNING`; `IN_TRANSIT`, `AT_HUB`, `AT_POINT`, `EXPIRED` | apply `RETURN_HANDOVER` | Custody checks; a return leg is open; the parcel's own seller | `RETURNED` | Custody applier | `ParcelReturned` |
| `RETURNING`, `EXPIRED` | apply `TAKE_CUSTODY` | Return failed or seller unreachable; an approval of two people (section 19), used once | `IN_CUSTODY` | Operations | `ParcelInCustody` |
| `IN_CUSTODY` | `dispose` | Storage period for the country elapsed; approval; rule configured | `DISPOSED` | Operations, second approver | `ParcelDisposed` |
| `OUT_FOR_DELIVERY`, `AT_POINT` | apply `TRANSFER` | Custody checks | `IN_TRANSIT` (rider), `AT_HUB` (other location) or `AT_POINT` (destination); the pickup deadline is cleared on leaving | Custody applier | as for the new state |
| `EXPIRED`, `DISPUTED`, `RETURNING` | apply `TRANSFER` | Custody checks | same; only the holder moves | Custody applier | `CustodyChanged` |
| `READY`, `IN_TRANSIT`, `AT_HUB`, `EXPIRED`, `RETURNING`, `IN_CUSTODY` | `assign_leg`, `reassign_leg`, `fail_leg` | See section 2 | same | Job handler, dispatcher | `LegAssigned`, `LegReplaced` |
| any non-terminal | `decide_claim` | Claim approved as lost or damaged | `LOST` or `DAMAGED` | Claim approvers | `ParcelLost`, `ParcelDamaged` |
| any state in which we have it, on hold | `seize` | Two people agreed to give it to an authority, or wrote down that it was taken (section 20) | `SEIZED` | Operations, second person | `ParcelSeized` |

A refusal is no failed visit. The parcel stays with whoever has it, and the wait ends at once. The seller is told, and so is the recipient, because one person wrote it down. For `delivery.refused_goes_back_minutes` (60) nothing else happens: the recipient's code goes on working, so they can change their mind, and a shop that made the refusal up stops nobody. Then the worker plans the way back (`parcels.send_refused_back`). These minutes count only while support answers (`messages.support_opens_hour` 8 to `support_closes_hour` 20, every day), from when the message went out, or from when it reached a phone that was off. At night it waits for the morning. The message names the moment, and somebody picks up at that moment. A message that failed, that nobody reported on, that could not leave in time or that went to an earlier number is no answer: the refusal is then in doubt (`NOT_TOLD`), and a person calls. It waits while the seller still has to say whether a payment came. Nobody plans the way back before that, not the seller and not our staff, because the recipient was promised the time: they hear `buyer_may_object` with the moment, or `refusal_in_doubt`. What the recipients refuse themselves, after they proved who they are, goes back at once, and nobody asks them whether it is true. A parcel nobody has a price for stands still and becomes a task.

It is the same whether a rider at a door or a shop writes it down. A rider also tells of the visit, which is paid like any other. A rider's refusal goes back by itself only when their phone shows that they were there: near the door, and they met the recipient or called them. Where the address is not on the map, nobody is asked to have been near it. Otherwise the refusal is in doubt: nothing goes back, the seller cannot ask for it, and support has a task (`refusal_in_doubt`). The same happens when the recipient tells support that they never refused it (`POST /parcels/{id}/refusal-denied`), or say so on their own page (`POST /my-parcel/not-refused`). Support ends the task with `sent_back` when it was true, or `resumed` when the recipient wants the parcel. Writing it down again never ends a doubt.

Every recipient may open the parcel in front of whoever holds it, before they pay and before they give the code. No place can switch that off. The exception is goods that nobody else can use once they were opened, from a closed list: cosmetics, underwear, food supplements, hygiene goods. The seller says so at booking (`sealed_goods`), and the recipient is told then, with the kind of goods, so that a false label is seen before the parcel is sent. They can still refuse it unopened.

A failed visit has a reason:

- `NOT_FOUND`, `NOT_ANSWERING` and `CLOSED` use up a try. An earlier app also sends `REFUSED` as a failed visit. It is read as a refusal, without a reason (`NOT_SAID`).
- `UNSAFE` does not.
- `PAYMENT_NOT_ANSWERED` does not, when the recipient said before that they paid. Else it does.
- `LEFT_EARLY` is a rider who broke the visit off: rain, the next parcel, no time. It uses up a try only while `delivery.left_early_counts` is on (off).

`delivery.attempt_limit` (3) tries are all. Visits less than `delivery.hours_between_attempts` (4) apart are one visit, in whatever order the server hears of them. Visits that used up no try are counted apart (`uncounted_visits`). After as many of them our staff may send the parcel back; the seller cannot, because nothing says that the recipient failed.

Our own staff give a reason when they send a parcel back. The grounds still come from the parcel. A route is not sold when nobody has a price for the way back from each of its two areas.

A parcel on hold (section 20) refuses every command but those that write down what was seen or said. What a device reports is applied.

Notes:
- A reservation runs out only while the seller still has the parcel. It changes nothing on the parcel, and the seller is told. The seller can take a place again, or hears `no_capacity` or `location_unavailable`. A drop-off or a collection takes one again as well; without room the parcel goes on and the seller is told. From then on the place is kept until the parcel arrives.
- `pickup_deadline` is set from the location kind's window in settings, in the location's time zone, and leaves the recipient at least `pickup.minimum_notice_hours` (24) of opening time from the moment the server hears of the arrival. A device clock can never shorten that. Time while the location is closed, `OFFLINE`, in `FAULT` or `SUSPENDED` does not count (section 10).
- A handover attempt that has started (code accepted) holds off `expire` for the grace period (C15).
- Nothing sets `DELIVERED` except an applied `HANDOVER` custody event. Resolving a dispute never does.
- Resolving a dispute moves the pickup deadline by the time the parcel waited there in dispute: from the later of the dispute opening and its arrival, less any pause that already counts.
- A pause and a dispute both stop the deadline. Time that falls into both counts once. The pause ends when the parcel leaves the place, and a parcel that arrives while the answer is overdue starts paused.
- Every applied custody event also emits `CustodyChanged`. Leg changes emit `LegStarted`, `LegCompleted`, `LegClosed` and `LegRiderChanged`.
- Events carry ids and reason codes from closed lists. Typed notes stay on the parcel or the case.
- Every amount on a parcel is in the currency of its quote.

## 2. Parcel leg

| From | Command | Guard | To | Who |
|---|---|---|---|---|
| — | `plan` | Created with the booking, or by `redirect` or return | `PLANNED` | Parcel aggregate |
| `PLANNED` | `assign` | Job accepted, or carrier manifest opened. Until jobs exist operations name the rider, who must ride for an active organisation | `ASSIGNED` | Job handler, operations |
| `ASSIGNED` | `start` | Custody event puts the parcel with this leg's carrier | `IN_PROGRESS` | Custody applier |
| `IN_PROGRESS` | `complete` | Custody event to this leg's destination | `DONE` | Custody applier |
| `PLANNED`, `ASSIGNED`, `IN_PROGRESS` | `fail` | Reason | `FAILED` | Rider, dispatcher |
| `PLANNED`, `ASSIGNED` | `replace` | Redirect, return, or the parcel ended | `SUPERSEDED` | Parcel aggregate |
| `ASSIGNED` | `reassign` | New carrier or rider given; who changed it is recorded. A new leg takes its place | `SUPERSEDED` | Dispatcher, operations |

## 3. Custody event (server side)

| From | Trigger | To |
|---|---|---|
| — | Batch received and stored | `RECEIVED` |
| `RECEIVED` | Checks 1 or 2 fail (custody.md section 5) | `QUARANTINED` |
| `RECEIVED` | Check 3 finds a resend, or check 8 a repeat | `DUPLICATE` |
| `RECEIVED` | Check 3 finds the same sequence with another hash | `QUARANTINED` |
| `RECEIVED` | Checks 4 to 6, 9 to 11 or 13 fail | `CONFLICT` |
| `RECEIVED` | Check 7 or 12 fails | `PENDING` |
| `RECEIVED`, `PENDING` | All checks pass | `APPLIED` |
| `PENDING` | Pending window elapsed | `CONFLICT` |
| `CONFLICT` (`NOT_HOLDER`) | The hand-off it waited for came, and nobody has decided yet | `APPLIED`, `DUPLICATE` |
| `CONFLICT`, `QUARANTINED` | Corrective event written by support | `RESOLVED` |

## 4. Custody exception

`OPEN → IN_REVIEW → RESOLVED`; `OPEN → IN_REVIEW → ESCALATED → RESOLVED`. Opened by the applier. Resolved only by a support user with the exception permission, who is not a party to either event, or by the server with the ruling `settled` when what was missing has come. Tasks about goods have a last day (`due_at`).

Two kinds are about a parcel and not about an event. `code_locked` is above. `standing_still` is raised by `custody.watch_parcels` when nothing has happened to a parcel for longer than its state allows:

| State | Setting | Hours |
|---|---|---|
| `IN_TRANSIT`, `OUT_FOR_DELIVERY` | `riders.expected_hand_off_hours` and then `watch.late_hours` | 6 + 4 |
| `AT_HUB` | `watch.at_hub_hours` | 24 |
| `EXPIRED` | `watch.expired_hours` | 72 |
| `RETURNING` | `watch.returning_hours` | 72 |
| `DISPUTED` | `watch.disputed_hours` | 24 |
| `IN_CUSTODY` | `watch.in_custody_hours` | 720 |

`BOOKED` and `READY` are still with their seller, and a parcel that waits for its recipient has a last day already. The number for goods in our care only says when somebody looks at them again. It is not how long they have to be kept. A task ends by itself when the parcel moved or the code was replaced. A third kind, `message_not_delivered`, comes when a message about the parcel reached nobody, and ends when a later one arrives. When somebody noted it and the parcel still stands there after the same time, it is raised again.

Two kinds are what the people of a shop said about a parcel: `not_found_at_shop`, during which it does not expire, and `shop_problem`. The first ends by itself when the parcel moves or turns up. See `apps/api/app/features/counter/DESIGN.md`.

Three kinds are about a person (`person_id`):

- `phone_on_hold`: a person's phone was put on hold. They are told at once and somebody hears them within `devices.hear_within_hours` (24), because it is their income. It ends when the phone works again.
- `left_with_parcels`: a person's work ended and they still have parcels by the record. Somebody fetches them. It ends when they have none.
- `rider_silent`: see below.

There are no planned routes yet. Until there are, a rider is expected to hand on what they took last within `riders.expected_hand_off_hours` (6). Two clocks start there. A rider who still has parcels `riders.call_after_minutes` (45) later, and whose phones were not heard of since, is called: somebody may be hurt or robbed, and that does not wait for the parcels. If nobody took the task up within `riders.call_within_minutes` (15), it is escalated. Support reads whom to call, in this order: the rider, the person they named for this and nothing else, the carrier, the public emergency number. Who read the numbers is written down. The parcels become tasks of their own `watch.late_hours` (4) after the expected hand-off, also when the rider is well.

A custody correction moves `WRITTEN → APPLIED`, once, with the approval of a second person, and only while the parcel did not change hands since it was written.

Two tasks of the kind `unconfirmed` name no event of a device. They say that somebody denies what our staff wrote down, end with a note, and only by a person who had no part in it:

- `HOLDER_OBJECTS`: a rider or a shop never had the parcel that a correction put down to them.
- `SELLER_DID_NOT_ASK`: our staff sent a parcel back because its seller asked, and nobody of the seller did.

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
| `ISSUED` | `push` | Included in a signed grant batch, for a device named in `offline-codes.md`. A payment on delivery was confirmed or waived | `PUSHED` | Sync |
| `PUSHED` | `acknowledge` | Device acknowledged the batch | `ARMED` | Sync |
| `ISSUED`, `PUSHED`, `ARMED` | `consume` | Conditional update where unconsumed; attempts under limit | `CONSUMED` | Custody applier, online validation |
| `ISSUED`, `PUSHED`, `ARMED` | `revoke` | Regenerated, parcel cancelled or redirected | `REVOKED` (every device holding it is told in its next batch) | Seller, support, aggregate |
| `ISSUED`, `PUSHED`, `ARMED` | time passes | `expires_at` reached | `EXPIRED` | Clock |
| `ISSUED`, `PUSHED`, `ARMED` | `lock` | Failed attempts reached the limit | `LOCKED` | Device or server |
| `ISSUED`, `PUSHED`, `ARMED` | `stop` | The phone was corrected and no code may follow by itself | `LOCKED` | Aggregate |
| `LOCKED`, `EXPIRED` | `replace` | Fewer than `grants.max_codes` codes had a wrong try, or this one had none; else a person was checked, and two people agreed above `grants.second_person_above_value` | stays, names its replacement, which starts `ISSUED` | Support, operations; the worker for `EXPIRED` |

The parcel's state decides which codes exist: collect while `READY`; return while a return leg is open; hand-over from the start of the final leg; deposit once the final leg to a locker has a rider. Codes it no longer needs are revoked. A locked code is never replaced without a person. When the recipient's code is locked they are told, and support gets a task (`code_locked`) with `grants.locked_answer_minutes` (60) to call them. Meanwhile their time does not run out, for `grants.locked_holds_hours` at most, so nobody holds a shelf by typing wrong codes. The next code leaves them at least `pickup.minimum_notice_hours`.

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
| `EXPECTED` | `claim_paid` | The device speaks for the holder of the parcel; or the recipient's own page, while the parcel can be given to them | `CLAIMED_PAID` | Recipient (tells the rider or point; the device records `PAYMENT_CLAIMED`; or says it on their page) |
| `DISPUTED` | `claim_paid` | As above; said fewer than `pay_on_delivery.max_claims` (3) times. All waiting times start again | `CLAIMED_PAID` | Recipient, as above |
| `EXPECTED`, `CLAIMED_PAID`, `DISPUTED` | `confirm` | From the seller's authenticated session or USSD, or from an authorised till notification | `CONFIRMED` | Seller, integration |
| `CLAIMED_PAID` | `dispute` | Seller says not received | `DISPUTED` | Seller |
| `EXPECTED`, `CLAIMED_PAID`, `DISPUTED` | `waive` | Seller releases without payment; reason | `WAIVED` | Seller |

`HANDOVER` of a pay-on-delivery parcel requires `CONFIRMED` or `WAIVED`. No field device can issue `confirm`.

Everybody at the seller who can answer is asked in the moment the server hears of the claim, once for each claim, also for one that is made again. The record says when a provider took the first of these messages and by which channel (`seller_asked_at`, `seller_asked_by`), or that nobody could be reached so far (`seller_ask_failed_at`). Until then no text says that the seller was asked. When the phone at the counter was offline, `claim_made_at` keeps when the recipient said it, by that phone's clock. It is shown beside the time the server heard of it, and nothing is counted from it.

While a claim has no answer the seller is reminded after `pay_on_delivery.remind_seller_minutes` (5). After `pay_on_delivery.wait_or_leave_minutes` (15) the recipient is told to wait or leave, and the pickup deadline is paused until the seller answers. After `pay_on_delivery.support_after_hours` (24) it is work for support, who ask the seller and cannot answer for them. The status stays `CLAIMED_PAID` throughout. All times count from the server's receipt of the claim. Before the pause begins the parcel does not expire either.

The pause has an end. `pay_on_delivery.give_up_after_days` (7) after support took over, the worker starts the time to collect again and tells the recipient. The parcel then expires and goes back like any other. Nobody can release it: what a recipient shows on their phone is still their own word. The claim stays open, and the seller can still answer.

**After a parcel ended without a delivery** (`RETURNED`, `CANCELLED`, `LOST`, `DAMAGED`, `DISPOSED`, `SEIZED`) its payment stays open when anybody said that it was paid: the status is `CONFIRMED`, the recipient claimed it once, or it was waived as `PAID_ANOTHER_WAY`. The status does not change any more, except by a late answer of the seller. Beside it:

| Step | Guard | Who | Effect |
|---|---|---|---|
| `open_settlement` | As above, once | Worker, within a minute | In the list of the seller and of support. Both sides are told |
| `settlement_to_support` | `pay_on_delivery.settle_after_hours` (24) later | Worker | Support takes over |
| `say_repaid` | Open; once | Seller | The recipient is told. It stays open |
| `settle` | Open; how it ended and who said so | Support | Leaves the list. Cannot be undone |

A seller who cancels a parcel or asks for it back first answers an open claim (`answer_payment_first`), and says that they will pay back money they have (`pay_back_first`).

Changing where buyers pay needs one of the seller's administrators, signed in within the last 15 minutes. Every administrator is told. Records keep the payee they were booked with. It is a till or a Pochi la Biashara number, with the name the payer sees. A PayBill and an ordinary personal number are refused; whether a phone number has Pochi, only the seller can say.

## 10. Location

| From | Command | Guard | To | Who |
|---|---|---|---|---|
| — | `register` | — | `PLANNED` | Operations, carrier admin |
| `PLANNED`, `INACTIVE` | `activate` | Hosting agreement and business permit in force; for lockers, device `ACTIVE` | `ACTIVE` | Operations |
| `PLANNED`, `INACTIVE` | approve an activation request | Setting `locations.interim_activation` on; a different person asked, with a reason; the location is unchanged since; opening hours, terms and a business permit in force exist | `ACTIVE` | Operations, second person |
| `ACTIVE` | missed heartbeats, or device reports no uplink | — | `OFFLINE` | Health monitor |
| `OFFLINE` | contact restored and events synced | — | `ACTIVE` | Health monitor |
| `ACTIVE`, `OFFLINE` | `report_fault` | Hardware fault, tamper, power lost beyond battery | `FAULT` | Device, maintenance |
| `FAULT` | `clear_fault` | Ticket closed | `ACTIVE` | Maintenance |
| `ACTIVE`, `OFFLINE` | `drain` | — | `DRAINING` | Operations, contract termination |
| `DRAINING` | last parcel leaves | Nothing is held there, reserved there or passing through | `INACTIVE` | Automatic |
| `ACTIVE` | `suspend` | Nothing does it yet: a permit that ends changes no status | `SUSPENDED` (no new parcels) | System |

The terms of a point (commission, number of parcels, days) are written by one person before it opens. Later a change is a proposal, which a second person approves exactly as it stands. Terms that are worse for the shop in any point start `points.terms_notice_days` (30) after the approval at the earliest, better ones may start at once. The people of the shop are told when it is approved. A new proposal needs a new approval. The worker starts it on its day, by the clock of the place.

An activation request moves `OPEN → APPROVED`, `DECLINED` or `LAPSED`. It lapses when someone asks again after the location changed. Only operations hold `locations.activate`, so whoever drains a point cannot reopen it.

`ACTIVE` accepts new parcels while its business permit is in force. When the permit ends the status stays: the location takes no new parcels, and receives, releases and returns what is on its way. A new permit opens it again. `OFFLINE`, `SUSPENDED` and `DRAINING` release and return parcels but accept none. `FAULT` does neither: its phones forget the codes they were given until it is cleared. A hand-over that happened all the same is still written down, because the record says where a parcel is, not where it should be. When the parcel went to its recipient or its seller at a moment inside the fault, by the time of the device, support gets a task (`released_in_fault`, within `custody.decide_within_hours`) to make sure that the right person has it. Parcels that are carried away from the place are none.

Nobody loses time to collect by a location that is `OFFLINE`, in `FAULT` or `SUSPENDED`. The time stands still for every parcel that waits there. When it is over, each gets the whole of it added to its last day, once, and until then none can expire. A second reason for time to stand still, such as a seller who has to answer, is not counted twice while both go on. A parcel that came in during the outage gets the whole of it too: a little too much is better than too little. The recipients are told when a location is in `FAULT` or `SUSPENDED`, and again when it is over, with the new last day. A location that is only out of contact is often back in minutes and may still hand over, so nothing is said.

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

One person can put a device on hold, with a reason from a closed list and a note. The person who uses it is told. One other person can lift it, never whoever uses the phone; after `STOLEN` or `THEFT` never whoever put it on hold either. A hold for `LOST`, `STOLEN`, `THEFT` or `LEFT` also ends every code the phone was sent.

When a role of a person ends, the server puts their own phones in that organisation on hold (`LEFT`), unless another role of theirs there still needs one. Phones they have for another organisation go on, and so do the phones of a place. What an honest person recorded before and sends later is not lost: it goes to support, who accepts it. The server cannot tell it from what somebody else recorded later, because a device's clock proves nothing. The phone is not given back while the person has no role there.

## 14. Contract

`DRAFT → PENDING_SIGNATURE → ACTIVE → TERMINATION_SCHEDULED → TERMINATED`; `DRAFT → VOID`. `TERMINATED` requires every linked location to be `INACTIVE`.

## 15. Organisation and rider

Organisation: `PENDING → ACTIVE ⇄ SUSPENDED → CLOSED`; `PENDING → CLOSED` when a seller is rejected, which frees its tax number. A seller becomes `ACTIVE` when operations approves it. That, and reinstating it, is refused while another active seller has its tax number. Suspending frees the number. Whoever registered a seller cannot approve or reinstate it (`registered_by_you`). Each decision carries a reason and is kept in `organisation_decision`. A suspended seller cannot book, and its parcels continue. Limits that rise with KYC review do not exist yet.

Rider: `APPLIED → VETTED → ACTIVE ⇄ SUSPENDED → LEFT`. Freelance and employed riders reach `ACTIVE` only while the platform's courier licence record is current (ADR 0014).

## 16. Case and claim

Case: `OPEN → IN_PROGRESS → WAITING_ON_CUSTOMER ⇄ IN_PROGRESS → RESOLVED → CLOSED`.

Claim: `OPEN → READY → PREPARED → APPROVED | REFUSED`, with `HALF_DECIDED` between for an owner's matter, and `APPROVED → PAID` when both parts are paid. `REFUSED`, and `APPROVED` before a payment, go back to `READY` by an objection. What is undecided can end `CLOSED`, and opens again when somebody tells of it. Who prepares, who decides and who pays are different people.

## 17. Message

| From | What happens | To |
|---|---|---|
| — | Something caused it (`message.key`) | `WAITING` |
| `WAITING` | A provider took it | `ACCEPTED` |
| `WAITING` | It is not true any more, or the person stopped this kind | `WITHDRAWN`, or `UNKNOWN` when an earlier try may have arrived |
| `ACCEPTED` | The provider says that it did not arrive, or says nothing in time | `WAITING`, for the next provider |
| any | A provider says that it arrived | `DELIVERED`, for good |
| `WAITING` | No provider is left to try | `NOT_DELIVERED`, or `UNKNOWN` when a try may have arrived |

Each provider has one try that left it. A fault of the provider itself does not count. Only a phone that was off gets the message again, after 30 minutes, up to `messages.most_sends`. Messages for which nobody stands at a counter wait for the end of the quiet hours (`messages.quiet_from_hour`, `messages.quiet_until_hour`). Codes never wait.

What is sent when: `docs/runbooks/messages.md`.

## 18. Invoice and settlement statement

Invoice: `DRAFT → ISSUED → PAID | OVERDUE → PAID`; `ISSUED → VOID`.
Statement: `OPEN → CLOSED` at period end; unique on `(organisation, period)`.

## 19. Approval

`OPEN → APPROVED → USED`; `OPEN → DECLINED`; `OPEN → LAPSED` when nobody decided in time. The person who asks is the first of the two; a different one approves, in their own session. It is for one step on one record and is used once.

## 20. Hold

Covers one parcel, all of a seller, what lies at a place, or everything.

| From | Command | Guard | To | Who |
|---|---|---|---|---|
| — | `place` | No other hold on the same is open; the parcel has not ended | `PLACED` for a parcel, else `ASKED` | Support, operations |
| `ASKED`, `PLACED` | `agree` | Another person, and the first may still ask; an `ASKED` one is not older than `approvals.valid_hours` | `AGREED` | Support or operations for a parcel, else operations |
| `ASKED` | `decline` | — | `DECLINED` | Support, operations |
| `PLACED` | `decline` | Another person | `LIFTED` | Support, operations |
| `AGREED`, `HANDED_OVER` | `review` | — | same, due again after `holds.review_every_hours` | Support, operations |
| `AGREED` | `agree_way_out` to lift | Another person than who asked, who may still ask | `LIFTED` | Operations |
| `AGREED` | `agree_way_out` to hand over | The same; one parcel that we have; a paper and a call to the station, or taken against our will | `CLOSED`; `HANDED_OVER` when nobody may be told | Operations |
| `HANDED_OVER` | `tell` | — | `CLOSED`, and the parcel `SEIZED` | Operations |

It never ends by a clock. When it is due and nobody came, operations are told.

## 21. Terms

`DRAFT → PUBLISHED` by a second person, with a number and a start after the notice. `DRAFT → WITHDRAWN`, and `PUBLISHED → WITHDRAWN` only before the start. The one that started last is in force. A text is never edited.
