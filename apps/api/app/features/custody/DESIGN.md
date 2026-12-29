# Custody: design

Devices report hand-offs in signed logs. This feature stores the logs, judges each event with the shared rule in `packages/rules`, and moves the parcel when the rule says so.

## The path of a batch

1. `ReceiveBatch` stores every entry in one transaction, with the device row locked. An entry that is unreadable, foreign, too far ahead or a second one under its number goes to `stray_event` when it has no number of its own.
2. `Applier.judge_next` judges one event in one transaction, strictly by number. It stops at a gap.
3. The answer says what became of each entry, up to which number everything is held, and the lowest number at which another event is held.

A request judges at most 500 events. The job `custody.judge_waiting` goes on from there, and also after a crash.

Locks are taken in this order: device, parcel, grant.

## What an event can become

| Rule says | Written in the same transaction |
|---|---|
| `APPLY` | Parcel moved through `Parcel.apply_custody`, `custody_event`, grant spent, access log, outbox, then the parcel's waiting events are judged again |
| `DUPLICATE` | The first half of a pair becomes confirmed |
| `PENDING` | Nothing moves. Judged again after every movement of the parcel, and by `custody.recheck_pending` when the window ends |
| `CONFLICT`, `QUARANTINED` | A `custody_exception` for support |

If the rule accepts and the parcel's own rules refuse, the outcome is `WRONG_STATE` and `detail` names the refusal.

A fault of ours never becomes an exception. `ApplyFaultError` leaves the event `received`, stops that device's log, writes `custody.log_stopped` and is tried again by the job. When a partner is not available the whole batch answers 503. What was stored stays stored, and the device sends the batch again.

## What people decide

Accepting a refused event applies it through the parcel now, spends no grant and writes `CORRECTIVE`. The parcel is told that a person decided (`decided_by_person`), so that a first parcel nobody saw at a staffed point can still be put right. Rejecting writes `CORRECTIVE` with the same holder on both sides. Neither edits an earlier row. Nobody decides about a device they use or paired. A gap can be closed once its alert is due, with the exact numbers the person saw.

Goods that were put back end with `resumed` or `sent_back`, through the dispute of the parcel. The exception is its case. The rest is in `custody.md`, section 7.

`POST /custody-corrections` writes down who has a parcel when no event can say it. The approval names the correction and not the parcel, so the second person agrees to one holder and one time. `parcel.delivered_by_device_id` then holds the id of the correction, because no device did it. Nobody can put such a delivery back by device.

## Tasks about parcels

`code_locked` comes from the topic that the application passes in, because codes belong to a feature custody does not know. `standing_still` comes from the job `custody.watch_parcels`. It looks at `parcel.updated_at`, so anything a person or a device did to the parcel counts as something happening. It reads every parcel in a watched state once a minute, over `parcel (status, created_at, id)`. Give it a column of its own when that is too much.

A server of the release before this one does not know the new kinds and rulings of an exception, and fails on a list that holds one. Change all API servers before you start the new worker.

## Ports

| Port | Answered today by | Needs |
|---|---|---|
| `Parcels` | `app/partners/custody.py`, over the real aggregate, real places and real people | Nothing |
| Its payment facts | `KnownPayments`: a fee is owed while the parcel is `BOOKED`. What is paid on delivery is what the seller answered | The fee from the payment tables. It is read once for each event in the applier's transaction |
| Its payment claims | Pay on delivery | Nothing |
| `Grants` | Access grants, in the applier's transaction | Nothing. `for_event` locks the grant. `consume` never refuses and revokes the replacement of a replaced grant. `reject` counts a wrong code once for its number. `revoke_all_on` may be repeated |
| `TwoPeople` | Approvals. Both people must still be of support when it is used | Nothing |
| `KnownHolders` | Riders of active organisations, and locations | Nothing |
| `Watched` | Parcels, codes and the settings `watch.*` | Nothing |
| `PaperCodes` | `NoPaperCodes`: no manifest was printed | A manifest line with this code, hand-over and parcel |
| `Compartments` | `NoCompartments`: no locker is fitted | The compartments of a locker, the location of each, and which parcel one is reserved for |

The answers are the same in every environment. A parcel whose fee is owed cannot be collected (`WRONG_STATE`). The fakes in `fakes.py` are for tests.

A device that is revoked, or whose key was lost, loses its codes through the outbox (`device.revoked`, `device.key_lost`), so a moment after the person's request.

## A recipient says they paid

`PAYMENT_CLAIMED` moves no parcel. The applier passes it on only when the device speaks for the holder, under the parcel's lock. A claim can arrive before the hand-off that made the device the holder, so it waits as `PENDING` and is judged again with the hand-offs. When it waited in vain it is closed with `CLAIM_NOT_COUNTED` and raises no exception, because the seller can answer without it.

An API or worker of the release before this one does not know the kind and would quarantine it. Release a device app that sends it only when every server has this release.

## Places

Everything here commits with the event, or not at all.

| Movement | The parcel's place |
|---|---|
| To its destination | The reservation becomes occupied. Without one it is occupied all the same and `ParcelAtPoint` says `over_capacity`. The audit entry says whether the location is over its limit |
| From the seller to a rider or a shop | The reservation at the destination is kept until the parcel arrives, or taken again when it had run out. Without room the seller is told |
| At a hub, or at a shop that is not its destination | Counted there until it leaves, against that place's limit. The reservation at the destination stays |
| Out of the place it is in | Freed |
| Handed over, on its way back, returned, or in the platform's custody | Freed, also when only reserved. On its way back it is counted where it waits |
| `PUT_BACK` | Taken again and kept as evidence |

The time to collect is `pickup.staffed_window_hours` or `pickup.locker_window_hours`, counted in opening hours from the arrival. A location without opening hours is counted around the clock.

The arrival rests on the device's clock, which can be wrong, and a shop without network reports it late. So the recipient always has at least `pickup.minimum_notice_hours` (24) opening hours from the moment the server hears of the parcel, which is when they are told. An event flagged `CLOCK_SUSPECT` counts from its receipt.

## Taking goods into the platform's care

Two people of operations approve it for the parcel first, each in their own session (`/approvals`, kind `take_custody`). The device's `TAKE_CUSTODY` event names the approval in `approval_id`, never the people. The applier spends the approval with the event and writes the two people it finds there on the parcel. Without a valid approval the outcome is `WRONG_STATE` with `NotApprovedByTwo`, the parcel stays where it is, and the device may report it again with a new approval.

A device of the earlier release sends `approver_ids` in place of `approval_id`. That form is still read. It works when exactly those two people approved this parcel. Names alone move nothing. Remove `EARLIER_FIELDS` when no such device is left.

A list that is not exactly two different people, or an approval that is no id, is `MALFORMED`: that one event is set aside and the log goes on.

## Invariants

I01 to I07, I09, I41, I65 and I66, each by the test that `docs/domain/invariants.md` names.

## Left for later

- The dispute window is a constant of 30 minutes.

## How a parcel was given out

`receipt_of(session, parcel_id)` reads it from the chain, for claims and for whoever has to show it: when, by whom, and how (`GET /parcels/{parcel_id}/receipt`). There is nothing while we have the parcel, also after goods were put back.

| `how` | Meaning |
|---|---|
| `code` | The right code was checked. Also when the device reported too late or from the wrong place, and support accepted it: the code is looked at first |
| `old_code` | A phone without network took a code that had been replaced |
| `two_people` | The code was wrong, or did not count any more. Two people of support accepted what the device reported |
| `written_later` | No device recorded it. Two people wrote it down |

`taken_by` says who collected it (`RECIPIENT`, `NAMED`, `OTHER`) and `id_seen` whether they showed an ID. Both are empty when nobody was asked, and empty is never a no. No parcel is marked for an ID because of its value: the mark would show which ones to steal.

It says that the parcel was handed over. It says nothing about the state of the goods, and no page, text or claim may use it that way.
