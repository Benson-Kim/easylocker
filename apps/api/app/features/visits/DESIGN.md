# Visits in vain: design

A rider was at a door and nobody took the parcel. This feature keeps what their phone told of that stop, and whether they are owed for it. It never says how much, and it never decides about the parcel.

## What the phone sends

`ATTEMPT_FAILED` with a `visit`: its id, when the rider arrived, how long they waited, whether the app had a number to call, each call and what the rider said about it, why they left early, the position, the distance and references to photos. The event is complete in itself, so nothing that arrives before or after it, or never, changes what it says.

- The wait is measured by the phone's running time, not its clock. A changed clock changes nothing.
- The app only opens the dialler, so the result of a call is what the rider said. It is never shown as measured.
- A stop for several parcels sends one event for each, with the same visit id.
- An app of the last release sends the reason alone. That is still read, and a person looks at it, because nobody can tell whether the rider waited.
- An earlier server would set the longer form aside for good. So the answer to every batch lists `accepts`, and an app sends the longer form only after it was told `ATTEMPT_FAILED.visit`.

## When it arrives

| What happens | What becomes of it |
|---|---|
| Before the hand-off that gave the rider the parcel | It waits, as a hand-off would |
| After the shop or a colleague took the parcel, because their phone had network first | It counts. Custody asks whether this rider ever had the parcel |
| For a time after the rider had handed the parcel on, by more than `custody.clock_skew_minutes` | It is kept, uses up nothing and a person looks at it (`HANDED_ON`), because one of the two clocks may be wrong |
| Days late, after the visit of the next day | Both count. Two visits are one only when less than `delivery.hours_between_attempts` lies between them, whichever came first |
| After the delivery, the way back or another end | It is kept and can be paid. It uses up nothing |
| Twice | One record, by the device event |
| From somebody who never had the parcel | Nothing is kept here |

## Tries of the recipient

The parcel decides (`Parcel.record_failed_attempt`, `record_late_visit`). Here is only what came of it: `USED`, `KEPT`, `SAME_VISIT`, `NOT_COUNTED`, `GIVEN_BACK`. A refusal is no try, so it is `NOT_COUNTED`, and it is paid all the same. It arrives as `RECIPIENT_REFUSED` with a `visit` that also says whether they met.

## Is it paid

`judge_visit` in `packages/rules` says it, the same on the phone before the rider leaves and here afterwards.

| Reason | The rider did their part when |
|---|---|
| `UNSAFE` | Always |
| `NOT_ANSWERING` | They waited `visits.wait_minutes` (8), called `visits.calls` (3) times if they had a number, and were near |
| `NOT_FOUND` | They called as often, if they had a number. Far from the map pin is no fault: that is what not found means |
| `CLOSED` | They called once, if they had a number, and were near |
| `REFUSED` | They were near, and met the recipient or called them once |
| `PAYMENT_NOT_ANSWERED` | The buyer had said that they paid, and the rider waited `pay_on_delivery.wait_or_leave_minutes` (15) |
| `LEFT_EARLY` | Never |

Whatever is missing makes it `LOOK`: a person asks. It is never a no by itself. No position is not far, and the phone's own doubt about its position counts for the rider. Near is `visits.near_metres` (300). When the place is on the map and the phone sent a position, the distance is measured here.

One evening is paid once: a second record of the same rider and parcel within the same hours is `WITH_ANOTHER`. A rider who left in the rain and came back is paid for coming back.

## One stop is paid once

A building with six parcels is one stop and one pay. Every parcel keeps its own record, and `paid_with` names the one that is paid. The others are `WITH_STOP`.

Two records of one rider are one stop when

- the phone gave them the same visit id, or
- the parcels go to places within `visits.one_stop_metres` (50) of each other, with no more than `visits.one_stop_minutes` (30) between them. A phone that calls every parcel a visit of its own is not paid for each.

Places that are known to be apart are two stops, also when the rider forgot to end the first. When the times overlap and a place is not on the map, nobody can tell: the second is `LOOK` with `ONE_STOP`.

It does not matter which parcel arrives first or which of them shows everything. As soon as one is due, those of the stop that were waiting for a person are paid with it. When a person says that the paid one was no visit, the others are looked at. The pay of one rider is settled one record at a time.

`visits.further_parcel_addition` is what a further parcel adds. It is nothing, and nothing reads it until riders are paid from here. Because every parcel keeps its record, pay for each parcel stays possible.

## A person decides

Support reads `GET /visits?pay=LOOK` and sends `POST /visits/{id}/decide` with a reason. `was_there: false` says that nobody was at the door: it is not paid and the recipient gets the try back, once. Nobody decides about their own visit. The parcel is locked first, as when a visit is recorded, so one evening is not paid twice by two decisions either. What was typed stays on the record and out of the audit trail.

## Who sees what

| Who | Which | Not shown |
|---|---|---|
| A rider | Their own | |
| A carrier's dispatcher | Those of its riders | |
| A seller | Those to its buyers | Who the rider is, whether they are paid, what was missing |
| Support, operations, finance | All | |

The exact position is in `event_position` and nowhere else. It is deleted after `custody.position_days` (ADR 0021). The distance stays.

## Left for later

- A seller or a buyer who says that nobody came cannot say so here. They call support, who decide.
- Photos: only their hashes are kept until there is a place to send them.
