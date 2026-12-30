# Chain of custody

The rule every device and the server must agree on. It is implemented once in `packages/rules` with shared test vectors (P08) and applied by the server (P18), the field app (P20, P22) and the locker firmware (P45).

## 1. The rule in one sentence

At any moment a parcel has exactly one holder, and the holder changes only through a custody event that the current holder's side released and the next holder's side accepted.

Acceptance is what ends the releasing side's liability. An event reported by the receiving side alone is complete. An event reported by the releasing side alone, without the receiver's code, changes the holder but is marked `unconfirmed`: the releasing side stays liable until a device that speaks for the receiving holder reports the same `handover_id`. Two devices of the same holder never confirm each other. A release is also confirmed when a device of the receiving holder hands the same parcel on: whoever gives it away had it. An event still unconfirmed after `custody.unconfirmed_alert_hours` (default 24) opens a custody exception.

## 2. Holders

| Holder kind | Identified by | Device that speaks for it |
|---|---|---|
| `SELLER` | seller organisation | seller's portal session, or a rider's device at collection |
| `RIDER` | rider user | that rider's paired field phone |
| `LOCATION` | point, desk or hub | a device paired to that location |
| `COMPARTMENT` | one locker compartment | that locker's controller |
| `RECIPIENT` | the parcel's recipient snapshot; the holder's id is the parcel id | none; proves itself with a code |
| `OPERATOR` | the platform (unclaimed goods, evidence) | an operations device at a hub |

`RECIPIENT` and, after a completed return, `SELLER` are terminal holders.

## 3. Event kinds

| Kind | From → to | Credential that makes it acceptable |
|---|---|---|
| `COLLECT` | seller → rider or location | Collect code held by the seller, entered on the receiving device; or the seller's signed booking when the seller drops off in person and the location scans the label |
| `TRANSFER` | rider ↔ location, location ↔ location (manifest line), hub ↔ rider, rider ↔ rider | Both devices sign the same `handover_id`, or one device with the other party's code (grant purpose `transfer`). Rider to rider always needs the code. A release reported alone without a code applies as `unconfirmed` (section 1) |
| `DEPOSIT` | rider → compartment | Reported by the locker controller only. Deposit code on the keypad, plus door-opened and door-closed events from the controller, plus occupancy or a photo by capability. If the power was out while the door moved, the controller may report the deposit from the accepted code and the occupancy sensor alone, with no door event numbers |
| `HANDOVER` | rider, location or compartment → recipient | Recipient's phone suffix and one-time code, verified on the releasing device. At a staffed location somebody else may bring the code. The staff ask for an ID when the recipient named somebody, and refuse nobody for a name. The record then says `taken_by`: `RECIPIENT`, `NAMED` with the moment the recipient named them, or `OTHER`; and `id_seen`: yes, no, or nothing when nobody was asked. It never says more about an ID. Without `taken_by` nobody was asked who came, which is not the same as `RECIPIENT`. At a locker the controller records `HANDOVER` only when it has seen the door open. If the power failed around the opening, it records `HANDOVER` at the next start when the door stands open or the compartment is found empty |
| `PUT_BACK` | recipient → compartment, location or rider | Only inside the dispute window (30 minutes) after a `HANDOVER`, on the same device, back to whoever handed it over. At a locker the door is closed with the item reported inside. A rider says why: `WRONG_PARCEL`, `DAMAGED` or `OTHER`, with a photo in `evidence_refs` once photos exist |
| `RETURN` | any holder → rider or location on the return leg | Same as `TRANSFER`, on a leg of kind return |
| `RETURN_HANDOVER` | rider or location → seller | Return code held by the seller |
| `TAKE_CUSTODY` | any holder → operator | Operations device, reason, and the approval of two different people of operations, each given in their own session before. The device names the approval, not the people |
| `MANUAL` | a `COLLECT`, `TRANSFER` or `RETURN` keyed in from paper | The paper manifest's printed per-parcel code, which resolves to the manifest line's `handover_id`; flagged `manual`, with the person who keyed it. Without a grant or a valid paper code it is `BAD_GRANT`. A paper code never stands in for the recipient's or the seller's own code: `HANDOVER`, `DEPOSIT`, `PUT_BACK`, `RETURN_HANDOVER` and `TAKE_CUSTODY` cannot be reported as `MANUAL`. `occurred_at` is the time of keying; the time written on the paper goes in `stated_at` |

Events that do not move the parcel are also logged by devices and synced the same way, but are not custody events: `ATTEMPT_FAILED` (with reason), `RECIPIENT_REFUSED` (with reason, and from a rider the visit), `DOOR_OPENED`, `DOOR_CLOSED`, `CODE_REJECTED`, `TAMPER`, `HEARTBEAT`, `CODE_ACCEPTED` (a locker accepted a code; stored together with the code's use, before the door moves), `OPEN_FAILED` (a door was told to open and no opening was seen: `LOCK_DID_NOT_MOVE`, `DOOR_NOT_SEEN_OPEN` or `POWER_LOST`), `CONTENTS_UNKNOWN` (the controller cannot say whether the parcel is inside; opens a custody exception), `PAYMENT_CLAIMED` (the recipient says they paid the seller; holds only `parcel_id`).

`PAYMENT_CLAIMED` is evidence of what was said. It moves the pay-on-delivery record from `EXPECTED` to `CLAIMED_PAID` and releases nothing. It counts only from a device that speaks for the parcel's holder. Until that device is the holder it is `PENDING`, for as long as a hand-off would be. After that, or once the parcel has ended, it is `APPLIED` with the flag `CLAIM_NOT_COUNTED` and nobody has to look at it. No event says that a payment was confirmed: such a kind is unknown and `QUARANTINED`.

`CODE_REJECTED` with the reason `WRONG_CODE` counts as a wrong try on the grant it names, once for its number and only when that device was sent the grant. At the limit the grant is `LOCKED` for every device.

## 4. What a device records

```
v, alg, key_id                 format version, signature algorithm, signing key
device_id, sequence            numbered per device, no gaps
kind, parcel_id, leg_id
from_holder, to_holder
handover_id                    fixed by the server per manifest line or planned leg, and read from it by both
                               devices and by the printed paper code; random from the releasing side only
                               for a hand-off the server did not plan
grant_id                       the access grant used, if any
occurred_at                    device clock; recorded, never trusted for ordering
position_hash, distance        evidence only; the position lies beside the event for 90 days (ADR 0021)
evidence_refs                  photo, signature
idempotency_key
prev_hash                      hash of this device's previous event
signature                      over all of the above, with the device key; exact bytes are fixed by
                               packages/rules/vectors/signed_event
```

The device writes the event durably before it shows success. A `TAKE_CUSTODY` event carries `approval_id` and `reason`; an earlier release sends exactly two different `approver_ids`, which count only when those two approved. A locker writes `CODE_ACCEPTED` durably before it opens a door, and finishes every opening it started after a power cut. A `MANUAL` event also carries `stated_at`, `keyed_by` and the paper code.

## 5. When the server accepts an event

Checks 1 to 4 apply to every device event, custody or not. Checked in this order when the event is applied. The first failure decides the outcome.

| # | Check | Outcome on failure |
|---|---|---|
| 1 | Payload parses and matches the schema for its kind | `QUARANTINED` |
| 2 | Signature verifies with the device's registered key, and `prev_hash` matches the stored event at `sequence - 1` | `QUARANTINED`, device flagged |
| 3 | `(device_id, sequence)` not seen before. Seen with the same event hash: resend. Seen with a different hash: restored, cloned or tampered device | `DUPLICATE` (acknowledged, no effect); or `QUARANTINED`, device flagged, event kept |
| 4 | Device was `ACTIVE` at server receipt time, or the event's sequence is at or before the revocation point | `CONFLICT: REVOKED_DEVICE` if revoked, `CONFLICT: DEVICE_NOT_ACTIVE` otherwise |
| 5 | Device speaks for the side that may report this movement (section 2; `DEPOSIT` controller only, `TAKE_CUSTODY` operations device only) | `CONFLICT: WRONG_DEVICE` |
| 6 | `occurred_at` is not later than server receipt plus the skew allowance | `CONFLICT: BAD_TIME` |
| 7 | The parcel is known to the server | `PENDING` (see section 6) |
| 8 | An event with this kind, `handover_id`, parcel and holders is already applied. From a device of the other holder: the pair is complete and the first event becomes confirmed. From another device of the same holder: a repeat, which confirms nothing. The kinds must match, so a `TRANSFER` never pairs with a `RETURN`. `HANDOVER` and `RETURN_HANDOVER` are never repeats: a second one goes on to check 10 and is `GRANT_REUSED` | `DUPLICATE` |
| 9 | The grant exists for this parcel, leg, purpose and bound rider, and was valid at the event's effective time within the skew allowance, and the event reached the server within the grant's offline cap. A locked grant is refused, unless it had been sent to the reporting device and the event's effective time is before the moment the server recorded the lock; no skew allowance is added there | `CONFLICT: BAD_GRANT` |
| 10 | The grant is unconsumed. Only a `TRANSFER` or `RETURN` may use a grant consumed by its own `handover_id` | `CONFLICT: GRANT_REUSED` |
| 11 | The parcel is not in a terminal state (`PUT_BACK` from the delivering holder inside the dispute window is the one exception) | `CONFLICT: AFTER_TERMINAL` |
| 12 | `from_holder` equals the parcel's current holder | `PENDING` (see section 6) |
| 13 | The parcel's state does not forbid the movement (table below) | `CONFLICT: WRONG_STATE` |

Effective time is the later of `occurred_at` and the effective time of the device's previous event, so a clock set back after a truthful event gains nothing. An `occurred_at` earlier than the effective time of the device's previous event is flagged `CLOCK_SUSPECT`. A time refused as `BAD_TIME` never became an effective time, so the honest event after it is not flagged. A `MANUAL` event is checked on the time of keying, which the device measured. Its `stated_at` moves no clock and raises no `CLOCK_SUSPECT`. It is flagged `STATED_TIME_SUSPECT` when it is later than server receipt or older than `custody.paper_max_age_days` (default 7), and the timeline shows it as the time on the paper. An event refused as `BAD_TIME` does not move the device's effective time forward, so one wrong future time cannot make the device's later codes look expired. The skew allowance is the setting `custody.clock_skew_minutes`.

The last day to collect is not decided by the effective time alone: `state-machines.md`, section 1, `pickup_deadline`.

What the server decides about a grant after its code was used does not undo the handover, because an offline device cannot know of it. An event that applies with a grant since locked, revoked or replaced is flagged `KNOWN_RISK`. If the grant was replaced, its replacement is revoked in the same transaction.

A code typed online consumes the grant at once, under the `handover_id` that the custody event will carry. When that event arrives, the grant counts as unconsumed for that `handover_id`, one time. Check 10 refuses every other use.

Forbidden by state, judged only once the holder matches, so a hand-off that syncs before the collection it depends on waits as `PENDING` instead of becoming a permanent conflict. Everything else is allowed, because the server's state can lag behind honest offline work: a handover while `IN_TRANSIT` or `EXPIRED` applies.

| Movement | Refused while the parcel is |
|---|---|
| `HANDOVER`, `DEPOSIT` | `BOOKED`, `DISPUTED`, `IN_CUSTODY`, `RETURNING` |
| `COLLECT` | `BOOKED` with a payment the parcel requires still outstanding |
| `RETURN` | any state, when the event's leg is not of kind return or names no known leg |

Payment rules stay in the parcel aggregate (I32). A `HANDOVER` before the seller confirmed or waived a payment on delivery is `CONFLICT: WRONG_STATE` with `PaymentOutstanding`. Support can accept it only after the seller has.

If all pass: in one transaction, under a row lock on the parcel, the event is stored as `APPLIED`, the grant is consumed, the holder changes, the leg and parcel states advance, the places the parcel leaves and enters are counted, and outbox messages are written.

Sequence gaps: events from one device are applied strictly in sequence order. A batch that skips a number waits for the missing one. A gap older than the setting `custody.gap_alert_hours` raises a device ticket. Support may then close the gap with a recorded decision that names the device, the missing numbers, the reason and the person. The server never does this by itself. The events behind the gap are then judged. The first one is accepted without the `prev_hash` check, because there is nothing to compare with, and is flagged `AFTER_GAP`. A missing event that arrives later is kept, quarantined as `GAP_CLOSED` and sent for review.

Numbers: a quarantined event still takes its number, so the events after it go on. An entry that cannot be read, or that belongs to another device, takes the number the sender's own numbering leaves open, and none if there is no hole. A batch is refused whole only when the sending device is unknown. For every batch the server answers with the highest number up to which it holds everything, and with the lowest number at which it holds a different event from the one sent. A device told of such a conflict stops and keeps its log.

## 6. Events that arrive out of order across devices

Two devices can be offline for different lengths of time, so a later hand-off can reach the server before the earlier one.

- An event whose `from_holder` is not the current holder is stored as `PENDING`, not rejected.
- An event for a parcel the server does not know yet is also `PENDING`: a desk may key in a paper booking after the hand-off.
- Every time another event for that parcel is applied, pending events for it are re-checked in server receipt order, repeating until none changes. Device time never orders events (I65).
- The pending window starts at server receipt.
- A pending event still unresolved after `custody.pending_window_hours` (default 48) becomes `CONFLICT: NOT_HOLDER` and opens a custody exception.
- While nobody has decided about it, such a conflict is judged again each time the parcel moves. If the hand-off it waited for has come, it applies, and its exception ends by itself (`settled`). So a flood that keeps phones offline for a week leaves no work behind.

What a recipient told the holder (`PAYMENT_CLAIMED`), a visit to a door in vain (`ATTEMPT_FAILED`) and a refusal (`RECIPIENT_REFUSED`) count only from a device of the parcel's holder. A visit counts also from a rider who had the parcel and has handed it on, because the next phone may have network first. `ATTEMPT_FAILED` carries the whole stop (`visit`: arrival, wait, calls, position, why the rider left early), or the reason alone from an earlier app. What is kept of it, and whether the rider is owed for it, is in `apps/api/app/features/visits/DESIGN.md`. They wait in the same way for the hand-off that made it the holder. After the window they are kept, flagged as not counted, and need nobody.

## 7. Conflicts

A conflict never overwrites anything. Both events are kept, the parcel keeps its last applied holder, and a `custody_exception` is opened for a person in support (P37).

| Conflict | Typical cause | What the resolver can do |
|---|---|---|
| `NOT_HOLDER` | Two devices each claim to have received the parcel; a scan at the wrong place | Pick the true chain from evidence; write a corrective event |
| `GRANT_REUSED` | One code used at two offline devices | Decide which handover was real; open a claim for the other |
| `BAD_GRANT` | Code used after its offline cap; clock rolled back | Accept with reason, or reject and open a case |
| `REVOKED_DEVICE` | Events from a phone reported lost | Review each; accept those before the loss was reported |
| `WRONG_DEVICE` | Rider signed in on someone else's phone | Accept with reason; flag the account |
| `AFTER_TERMINAL` | Late event for a delivered or cancelled parcel | Usually discard with reason. A `COLLECT` of a cancelled parcel is no conflict: see below |
| `WRONG_STATE` | Handover of a disputed or unpaid parcel; goods taken into our care that two people did not approve; a new seller's first parcel that did not pass its staffed point | Resolve the dispute or payment first; accept with reason or open a case |
| `BAD_TIME` | Device clock ahead of the server | Correct the time from evidence; accept with reason |
| `DEVICE_NOT_ACTIVE` | Events from a suspended or not yet activated device | Review once the device's status is settled |

Resolution writes a new `CORRECTIVE` event signed by the resolver's session, naming the events it settles. History is never edited.

**A hand-over without a code that was checked.** To accept a `HANDOVER` or `RETURN_HANDOVER` whose code was wrong, used or never looked at, a second person of support approves that exception first (kind `accept_hand_over`). Checks 1 to 8 come before the code, so only `NOT_HOLDER`, `AFTER_TERMINAL` and `WRONG_STATE` say that the code was right; one person is enough for those. Neither of the two may use or have registered the device.

**When there is no event to accept.** The phone is gone, the event came behind a closed gap, or it was rejected by mistake. Support writes a correction: who has the parcel now, when it happened, and the evidence. A second person approves exactly that record (kind `correct_holder`). Applying it adds a `CORRECTIVE` entry that names the correction. The parcel's own rules hold as for a device: no delivery while a payment is open, and no return to the seller before a way back is planned. For a recipient somebody has asked them, and they said yes. A correction that waited while the parcel changed hands is refused, also when it came back to the same holder (`holder_moved_on`). It does not undo a delivery.

Who writes, agrees to and applies a correction has no part in the parcel: they are not its recipient by any number we know them by, not one of its seller's people, and not who had it or gets it (`own_parcel`). Whoever really has a parcel tells a colleague, who writes it down. The same holds for every other step of staff about one parcel: another code, a way back, collecting it elsewhere, naming a rider, a task, and closing its payment.

The time is not before the booking, and not before the last hand-off that both sides stand for. When that hand-off is itself wrong, the writer says so (`corrects_last_handoff`), and the one before it is the limit.

A correction says what is true, so it can name a rider whose work phone is lost or on hold, with a warning (`taker_has_no_device`). An errand still to be done cannot: nobody could show them a code (`rider_has_no_phone`).

**Who answers for it is told.** The rider, or everybody who works at the shop, hears that a parcel was put down to them, and reads which one (`GET /account/corrections`). If they never had it they object, and somebody who had no part in the correction looks at it (`unconfirmed`, detail `HOLDER_OBJECTS`). While that is open nobody is charged for the parcel: whoever decides about money asks `objection_is_open`.

**The lost record comes after all.** When the device says the same two sides as the correction, it is settled as `DUPLICATE` with the flag `AS_CORRECTED`. When it says something else, it becomes a task as any refused event, and the detail says whom the correction names differently: `CORRECTED_TO_ANOTHER` or `CORRECTED_FROM_ANOTHER`.

**Taken in while the seller cancelled.** The code, if one is needed, was right. The `COLLECT` applies and is flagged `AFTER_CANCEL`. The cancellation and its reason stand, whoever has the parcel is recorded and counts it, and a way back without a price is planned. Support gets a task (`collected_after_cancel`).

**Put back at a counter or a door.** The recipient is told that somebody says they gave it back, because a rider or a shop could make that up to keep the goods. Support gets a task (`put_back`) with a last day, `custody.decide_within_hours` (24) later. They let it be handed over again, with a new code (`resumed`; a rider then has a new last leg, at no cost to the seller), or send it to the seller (`sent_back`).

A used revoked code inside its offline cap is **not** a conflict. It applies normally and is also logged as a known-risk event (H46, C32).

### Who was serving

A shop's phone writes `ON_DUTY` into its log when somebody takes over the counter: the person's id, and `PIN`, `SIGN_IN` or nothing for how they showed who they are. Support reads the last one before an event beside that event. It moves nothing and proves nothing.

### What the device hears afterwards

The answer to a batch is only the first word about it. An event can wait and be settled later, the other side can confirm it, a person can decide about it, and a parcel can move on by someone else's record. So a device asks again with `POST /device-outcomes`: what changed since the `through_ms` of its last answer, in pages of 100, in the order of its log.

- An event the server had already is answered with `DUPLICATE` in a batch, whatever became of it the first time. Until the device has asked, that settles nothing.
- `with_you` says whether the parcel is on record with the holder this device speaks for. It names no parcel and nobody, and goes only to the device that signed the event, or to the phone that took its place once a second person agreed to that.
- A phone on hold, revoked or replaced is answered as well. The records say what its holder answers for.
- Changes are told again for two minutes, because one request can write while another one reads. A phone may ask 120 times in an hour.

## 8. Worked examples

**A. Shop offline all day.** A rider hands a parcel in at 09:00. The rider's phone is online and its `TRANSFER` applies at once as `unconfirmed`: holder is the shop, and the rider stays liable. The shop's phone is offline; its matching `TRANSFER` arrives at 17:00 with the same `handover_id`, is recorded as `DUPLICATE`, and confirms the hand-in. At 11:00 the shop hands the parcel to the recipient with a code; that `HANDOVER` also arrives at 17:00, passes every check, and the parcel becomes delivered with an `occurred_at` of 11:00.

**B. Later event arrives first.** Rider 1 delivers to a bus desk at 08:00 while offline. The desk hands the parcel to rider 2 at 10:00, and rider 2's phone is online. Rider 2's `TRANSFER` arrives first, but the server still shows rider 1 as holder, so it is `PENDING`. At 12:00 rider 1's phone syncs: the rider 1 → desk event applies, the pending event is re-checked, and it applies too.

**C. Two shops claim one parcel.** A rider carrying two similar parcels gives the wrong one to shop X. Shop X scans what it was given: the label is parcel P, expected at shop Y. The app refuses and names shop Y (C18). If shop X's device had no manifest and accepted it offline, and shop Y later also records receipt, shop Y's event applies first and shop X's is `PENDING`, then `NOT_HOLDER`. Support sees both events and the rider's events and decides where P is.

**D. One code, two devices.** A recipient's code is valid at a point. The point's first phone hands over the parcel offline. Someone then reads the code to a second point phone, also offline. Both events arrive. The first applies; the second is `GRANT_REUSED`. The device-side used-code set prevents this on a single device; across devices it is caught here.

**E. Lost phone.** A rider reports a phone lost at 14:00 and the device is revoked. Every code it had ends, and the people who hold those codes get new ones. At 20:00 the phone syncs events 211 to 219. The revocation point is the last sequence the server had seen, 210. All nine are `REVOKED_DEVICE` conflicts for review.

**F. Paper.** A desk's phone is dead. It receives twelve parcels against a printed manifest, ticking each and noting the per-parcel code. Next morning the desk keys them in as `MANUAL` events, dated when they are keyed, with yesterday's time as the stated time. They go through the same checks; `manual` is shown on the timeline.

## 9. What the rule guarantees, and what it does not

Guaranteed: one holder per parcel on the server; no event lost once written to a device that later syncs; no silent overwrite; every change of holder traceable to a device, a credential and a person.

Not guaranteed: that the physical parcel is where the chain says. A person can hand over the wrong box or an empty one. That is why evidence (photo, weight or occupancy where fitted) is collected and why the dispute hold exists (H63).

Not covered by the rule: a device destroyed before it ever syncs. Its events are lost. The age and size caps on unsynced queues (H64) bound how much.
