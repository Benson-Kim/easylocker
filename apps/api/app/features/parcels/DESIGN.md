# Parcels: design

The specification is `docs/domain/`. This page covers the domain first, then storage, commands, reads and routes.

## Shape

`Parcel` is the only aggregate. It owns its ordered legs (`Route` of `ParcelLeg`), the current holder, unconfirmed hand-offs, the pickup deadline, and any dispute or delivery. All state sits in one frozen `ParcelRecord`. A command checks its guards, builds the next record, verifies it and swaps it in, so a refused command changes nothing. `Parcel(record)` rebuilds a stored parcel and refuses a record that breaks an invariant.

Every command bumps `version` once and records events, which `pull_events()` hands over once. Events carry ids and reason codes. Typed notes stay on the record and are hidden from its repr.

| Commands | Purpose |
|---|---|
| `book`, `confirm_fee`, `cancel`, `recipient_refuse`, `correct_recipient_phone` | Before collection |
| `assign_leg`, `reassign_leg`, `fail_leg`, `start_final_leg`, `record_failed_attempt`, `accept_redelivery`, `redirect` | On the way |
| `apply_custody`, `confirm_handover` | Apply what the shared custody rule decided |
| `expire`, `extend_deadline`, `pause_deadline`, `resume_deadline`, `open_dispute`, `attach_case`, `resolve_dispute_and_resume`, `resolve_dispute_with_return` | Waiting and disputes |
| `plan_return`, `dispose`, `decide_claim` | Returns and endings |

`transitions.py` holds which state allows which command, `movements.py` what each custody movement does, and `leg_history.py` turns leg changes into events. `facts.py` holds what other features supply: payments, arrival, door events, approvals. The aggregate never looks anything up and never reads a clock.

The custody rule in `packages/rules` decides whether an event applies. The aggregate accepts only an `APPLY` decision (or `CONFIRMS_PAIR` for the second half of a hand-off). It adds only what the rule leaves to it: payment, door evidence, the two people of an approval, the return leg and the parcel's own seller. 
## Errors, and what the caller does

| Family | Meaning | For a custody event |
|---|---|---|
| `RefusedError` | A business rule says no | Store a conflict for a person to resolve |
| `SystemFaultError` | A missing fact, a stale or mismatched decision, a naive time, a broken record | Roll back, never store a conflict. Judge again after `StaleDecisionError`; retry and alert on the others |
| `InvalidParcelDataError` | The caller's input is wrong | Does not arise from an event; tell the sender of a command |

Before judging, the applier asks `leg_kind(leg_id)` and `needs_arrival(event)`. It reads the payment facts once and gives the same value to the rule and to `apply_custody`. The command layer adds the actor and the cause to each event.

`confirm_fee` is allowed once, from `BOOKED`. The payment handler treats a repeated settlement as done when the parcel has left `BOOKED`, and sends one for a `CANCELLED` parcel to refunds.

## Invariants

| Id | Enforced here | Left to later layers |
|---|---|---|
| I01 one holder | Holder changes only in `apply_custody`; each state permits certain holder kinds | Row lock |
| I03 only from the current holder | Checked again against the holder at apply time | Pending and conflict handling |
| I04 no overwrite on conflict | Only an accepted decision can be applied | Keeping both events |
| I08 `DELIVERED` only from `HANDOVER` | No other path sets it, including dispute resolution | Database |
| I32 no release while payment is due | Collection and every handover check `PaymentFacts` | Computing the facts |
| I34 no pay on delivery at a locker (ADR 0003) | Booking, redirect and every stored record | Payment tables |
| I38 client never sets a price | Price comes only in a `ChosenOption` | Loading it by quote id |
| I43 stale edits refused | Version bump per command | Comparing on save |
| I70 status only through the aggregate | No setters, frozen record | Architecture test |
| I71 pure domain | import-linter contract | |

## Readings chosen where the documents differ or are silent

1. `resolve_dispute` cannot set `DELIVERED` (I08). It resumes or returns.
2. A late `HANDOVER` applies from `IN_TRANSIT`, `AT_HUB` and `EXPIRED`, as `custody.md` says.
3. `TAKE_CUSTODY` applies only from `EXPIRED` and `RETURNING`, as the state table says. The owner has yet to confirm this for a disputed parcel.
4. A missing capacity hold at a point is flagged on the event, not refused: the parcel is there.
5. `EXPIRED`, `DISPUTED` and `RETURNING` survive a `TRANSFER`; only the holder moves. A resolved dispute resumes where the parcel now is, and needs a new final leg if it is on the way with none open.
6. A drop-off at the destination point goes straight to `AT_POINT`. At any other location it is `IN_TRANSIT`, as the table says.
7. Resolving a dispute extends the pickup deadline by the time held, counted from the later of the dispute opening and the arrival. An arrival during a dispute is announced when it resumes.
8. Custody wins over leg state: a leg never assigned is assigned and started by the hand-off. A rider who takes custody on the final leg counts as having accepted it. If another rider was assigned, `LegRiderChanged` says so. `CustodyChanged.leg_id` is the leg that moved.
9. A redirect or return fails a leg in progress, because `replace` is not allowed there. Phone correction stays closed once any final leg has started.
10. A `RETURN` may name any return leg of the parcel; the open one moves. A rider who still holds the parcel can use `RETURN_HANDOVER` directly, since a `RETURN` to oneself is malformed. A return leg must exist.
11. `RETURN` also applies from `IN_CUSTODY`, so a seller can reclaim goods.
12. Storage time in custody starts at server time, not device time.
13. A confirmation is accepted in terminal states: it ends liability and changes neither state nor holder.

14. The `RECIPIENT` holder's id is the parcel id. A handover to any other id is refused.
15. After `REFUSED` at the door the parcel does not go out again until a redirect or newer consent.
16. A `RETURN` during a dispute ends the dispute on the parcel; the event names the case, which stays open.
17. A parcel moved out of its point has no leg to travel until it is redirected, returned or brought back. The move is a fact and is not refused.
18. A pause and a dispute both stop the deadline, and time in both counts once. The pause belongs to the wait at one place: it ends when the parcel leaves.

## Storage

- `SqlParcels` loads under a row lock, remembers the version it loaded, and compares it on save. Every load by id takes a `Scope` from the policy. A parcel outside it is reported as missing.
- `parcel_event` is append-only in the database. The journal writes history, audit entry and outbox row in the command's transaction.
- Two unique indexes settle races: `tracking_number` (another number is tried, five times) and `quote_id` (a quote books one parcel).
- A parcel's address must belong to the same organisation. The database checks this with a composite foreign key.

## Commands

| Command | Refusals with a code of their own |
|---|---|
| `BookParcel` | `seller_not_active`, `quote_not_found`, `no_route`, `quote_expired`, `collection_address_needed`, `pickup_area_mismatch`, `daily_parcel_limit`, `declared_value_needed`, `declared_value_too_high`, `staffed_point_needed`, `drop_off_not_found`, `drop_off_unavailable`, `contents_refused`, `refused_goods_list_changed`, `quote_already_booked`, `price_changed`, `destination_mismatch`, `address_not_found`, `address_without_area`, `location_not_found`, `location_unavailable`, `no_capacity`, `till_needed`, `recipient_must_prepay`, `pay_on_delivery_paused`, `parcel_does_not_fit`, `phone_not_confirmed`, `prohibited_items_not_accepted` |
| `CancelParcel` | `answer_payment_first`, `pay_back_first`, `not_possible_in_this_state`, `stale_version` |
| `RequestReturn` | `return_not_possible`, `buyer_may_object` (with `until`), `refusal_in_doubt`, `return_already_planned`, `return_not_priced`, `answer_payment_first`, `pay_back_first`, `reason_required` and `answer_awaited` (our staff), `stale_version` |
| `CollectHere` | `not_at_a_point`, `location_unavailable`, `not_possible_in_this_state`, `stale_version` |
| `SellerDidNotAsk` | `only_the_seller`, `nobody_said_so`, `already_said` |
| `GiveToRider` | `rider_not_found`, `rider_has_no_phone`, `no_leg_to_give`, `not_possible_in_this_state`, `stale_version` |
| `SaveRecipient`, `EditRecipient` | `recipient_already_saved`, `phone_not_confirmed`, `stale_version` |
| `AddAddress` | |
| `SetCollectionAddress` | `address_not_found`, `address_without_area`, `unknown_area`, `stale_version` |
| `SecurePlace` | `no_capacity`, `location_unavailable`, `no_place_to_keep`, `not_possible_in_this_state` |
| `ChangeSellerLimits` | `stale_version` |

Our own staff also hear `own_parcel` for a parcel that is for them or from a seller they work for, and for naming themselves as the rider.

The seller reads who asked for a way back (`return_asked_by`) and, when it was our staff, why (`return_staff_reason`), but not who. Both come from the `ReturnPlanned` entry of the history. Entries from before this was written down say nothing.

- Only an `active` organisation can book. A repeated booking key still returns its first answer after a suspension.
- Booking reserves space after the parcel is stored, in the same transaction. A refusal undoes everything.
- A cancelled parcel's space is given back by a consumer of `parcel.cancelled`, which may run twice.
- The reason of a return comes from the server's facts (`ReturnGrounds`), never from the person asking. Our own staff say besides why they ask (`staff_reason`). That goes to the audit trail.
- An address is never edited. Quotes, bookings and saved recipients refer to it by id.
- `after_failure` tells the custody applier what to do when the aggregate raises. Only a `RefusedError` becomes a conflict.

## Reads

- Search text is read as the most exact thing it can be: tracking number, phone number, last four digits, then words of a name. Each has an index.
- "Needs attention" is a parcel that is `BOOKED`, `DISPUTED` or `RETURNING`. Payments that wait for the seller have a list of their own, `GET /pay-on-delivery`.
- The timeline names a colleague. For another organisation it gives the organisation and the role. No holder id leaves the server.
- A hand-off is `unconfirmed` while the parcel still lists it as reported by one side.

## Permissions

`parcels.read`, `parcels.book`, `parcels.cancel`, `parcels.return`, `parcels.redirect`, `parcels.dispatch`, `recipients.read`, `recipients.manage`. Identity's registry says which roles hold them. Each route names one, and `ParcelPolicy` turns it into the records it reaches: one seller's, or every seller's for the operator's staff.

`can_cancel` and `can_request_return` are true only for someone who holds the permission.

## What other features supply

`ports.py` lists it. `app/partners/` is the only place that knows both sides, and it runs the same in every environment.

| Port | Answered by |
|---|---|
| `Sellers`, organisation names in `Parties` | Identity |
| `Quotes` | Pricing, with the route rule below |
| `Capacity` | Capacity, in the booking's own transaction |
| `Locations` | Locations, three queries for any number of ids |
| Rider names in `Parties` | Nobody yet: no name is shown |
| `PayOnDelivery`, `PaymentStandings` | Pay on delivery, in the booking's own transaction |
| `RecipientStandings` | Nobody yet: no recipient is flagged |
| `ReturnLegs` | One leg from where the parcel is to its seller, at the price of a `return` rule in force. Without one the answer is `return_not_priced` |
| `VisitRulesInForce` | Settings `delivery.*` |
| `Arrivals` | Capacity and the opening hours, as for custody |
| `Riders` | Identity: whoever is a rider of an active organisation. Papers: the courier licence of that organisation, and what the rider lacks (I50, I51) |

### The route rule

A quote knows areas and a parcel needs legs between places.

- Within one area, one carrier goes from the seller to the destination.
- Between areas, the parcel is collected to the hub of the first area. The haul ends at the point, or for a door at the hub of the second area.
- The hub of an area is its oldest active one, else the oldest in the same town. Without one the quote does not offer the route. If the hub closes after the quote, booking answers `no_route`.
- When one hub serves both areas, there is no haul leg and no charge for one.

The quote and the legs use the same hubs, so what is charged is what is planned. The routing unit replaces `hubs_for` in locations.

### Checks on a quote

- The option names its location, or its area for a door. Another destination is refused with `destination_mismatch`, before any price is shown.
- A saved address needs an `area` before a parcel can go to it (`address_without_area`).
- The pickup area of the quote must be the area of the seller's collection address (`pickup_area_mismatch`). The parcel stores it.

## Pay on delivery

A booking that expects an amount needs a till on file (`till_needed`), which is checked before the recipient's number is looked up. The record is written with the parcel. `commands/deadlines.py` holds the parcel for the feature that makes its recipient wait.

`pay_on_delivery_available` in the list, the parcel and the booking receipt says whether the reader's organisation can use it now. `pay_on_delivery_status` says where the payment of a parcel stands.

## The platform fee

A parcel with a platform fee stays `BOOKED`: it gets no collect code, no rider, and cannot be collected. Without a fee it is `READY` as soon as it is booked. To let a paid one go on, these parts are missing. `features/payments` has the payment's own rules and a scripted gateway, and no tables, commands, routes or adapter. It needs a stored payment for each parcel's fee with its provider events, a gateway for a real provider (the prompt to the seller's phone, a callback route that only keeps evidence, and the status query that alone settles a payment), a route where a seller starts or repeats the payment of a booked parcel, a worker job that asks about payments without an answer, and a consumer that calls `Parcel.confirm_fee` with the settled payment under the parcel's lock, which nothing calls today. A payment that arrives for a cancelled parcel has to go to refunds, which do not exist either. A seller's prepaid fee balance would be a second source for the same call. `KnownPayments` in `app/partners/payments.py` then reads the payment and no longer the parcel's state.

## Who carries it next

`POST /parcels/{id}/rider` gives the first leg nobody is on yet to a rider, so that their phone has the code before they get there. Operations do it until jobs exist. It is a plan and not a fact: whoever takes the parcel has it, and the leg then names them. A new rider on a leg to the seller's door makes a new collect code, because the leg is a new one.

## Visits to a door

A rider's device records `ATTEMPT_FAILED`. Custody checks that it speaks for the holder and calls `record_failed_attempt`. `FailedVisit.uses_up_a_try` is the one place that says which reasons count. It works from `IN_TRANSIT` too, because nothing calls `start_final_leg` yet, and whichever leg is open: a rider may go from the first hub straight to the door.

The time of a visit is the device's effective time, which can only move forward and never past the server's receipt. So a rider cannot use up three tries in one afternoon.

## Left at a shop near the door

A shop that scans a parcel for a door is a hub to it. When the recipient agrees, support sends `collect-here`: the shop becomes the destination, the time to collect begins, and a new code goes to the recipient's phone. A shopkeeper and a dishonest person of support could agree on it without asking, and would still have no code. There is no record of consents yet; the audit entry carries the id that one will get.

## The time to collect runs out

`parcels.expire_overdue` runs every minute. It leaves a parcel alone while its time stands still, while a claim waits for its first answer, and while its place is `OFFLINE` or in `FAULT`. An expired parcel can still be handed over until it goes back.

## Limits on booking

Every limit is a setting that can differ by seller. These are the defaults.

| Limit | Count | Then |
|---|---|---|
| Bookings by a person | 30 a minute | `too_many_requests` |
| Bookings by a seller | 120 a minute | `too_many_requests` |
| Times a seller hears `recipient_must_prepay` | 5 a day | `pay_on_delivery_paused` for every pay-on-delivery booking, before the number is looked up |
| Parcels a seller books | 10 a day, from midnight in Nairobi; cancelled ones do not count | `daily_parcel_limit` |
| Declared value of a parcel | KES 10,000 | `declared_value_too_high`. An undeclared value is asked for |
| First parcels through a staffed point | 3 | `staffed_point_needed` |

`hold_bookings_of` takes a lock for the seller before anything is counted. Bookings of one seller therefore follow each other, and those of different sellers do not wait. The order is organisation, seller, location.

Operations raise a seller's limits with a reason (`seller_limits.manage`). `GET /seller-limits/{id}` says whether the seller has earned it: 30 days since approval or the last reinstatement, and 30 delivered parcels. That is advice. Nothing changes by itself.

## A new seller's first parcels

Until a seller has handed over three parcels, each one goes to a point or is dropped off at one (`drop_off_location_id`). The parcel says `contents_check_required`, so that the point's screen can ask to see the contents before sealing. Parcels are counted when they are handed over. Otherwise a seller could book and cancel three.

The hand-over itself is held to it, not only the booking (`Acceptance`):

| Booked | Refused as `ContentsNotSeen` |
|---|---|
| With a drop-off | A first collection by anyone but that shop or the destination point. No rider or hub takes it unseen |
| To a point, without a drop-off | A rider or a hub giving it to the recipient before the point had it, and a redirect to a door or a locker |

A refused hand-over goes to support as an exception, because the parcel may have moved all the same. When support accepts it with a reason the rule no longer stands in the way.

## Refused goods

`domain/refused_goods.py` holds numbered lists. The seller answers the current one for each parcel, and the parcel stores its number. To change the list, add a new number. An answer to an old list is refused.

## When a reservation runs out

The parcel stays booked. A consumer of `capacity.reservation_expired` tells the seller, also when the parcel is on its way by then, unless it has arrived or ended, is going back, or has a place again (`needs_its_place`). `POST /parcels/{id}/place` takes a place again before the hand-over.

From the collection until the arrival the reservation does not run out. The custody applier takes a new one when it had run out before. It never refuses the collection, which already happened. `secure_place(uow, partners).before_handover(parcel)` is for a channel that can still say no before the seller lets go.

After the fifth refusal, flagged and clean numbers get the same answer. Bookings without pay on delivery go on. Bookings sent at the same moment can pass the check together, up to the limit per minute.

## Who read whose data

When staff list or open another organisation's parcels or saved recipients, `audit_entry` gets one row for each owner: `parcels.disclosed` or `saved_recipients.disclosed`, with the reader, the owner, the record ids and the kind of search. The text searched for and the data shown are never stored. The answer is sent only after the row is committed. If it cannot be kept, nothing is shown.

## Left out on purpose

- No message provider is set up. In development the notice goes to the log. Elsewhere the worker does not start without one.
- The pickup is still charged for a parcel that is dropped off. No place is reserved at the drop-off point; the parcel counts there once it is handed in.
- A seller cannot choose another destination when the place is full. They cancel and book again.

- Correcting a phone, refusing before dispatch, the share link and photos have no command or route yet.
- `destination_location_id` has no foreign key yet, nor have a leg's carrier and payee. Tests still book with invented ones.
- `recipient_phone_hash` waits for its first reader and an index key.
- A seller cannot call back a parcel on its way without grounds.
- The timeline does not say what proof was taken. That is on `custody_event`.
