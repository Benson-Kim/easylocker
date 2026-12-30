# Claims: design

Somebody says that a parcel is lost, broken or not complete. One person prepares an answer, others decide, and somebody else pays.

## One claim for a parcel, for ever

`claim.parcel_id` is unique. Whoever tells us again is added to the same claim (`claim_note` with their side), so nobody is paid twice for the same goods. A claim that was closed opens again. One that was refused goes to other people. One that was approved or paid stays as it is, and somebody looks (`told_after_payment`).

Only the seller is paid, because they booked. A buyer who told us hears that, and that we do not hold their money: they ask the seller for it. What a buyer paid the seller stays open on its own list, as after every parcel that ended without a delivery.

## The way

| From | Step | Who | To |
|---|---|---|---|
| — | `POST /own-claims`, `POST /claims`, `POST /claims/incident`, the job | Seller; support for a seller or a buyer; support after a robbery; nobody | `open` |
| `open` | `papers` | Support | `ready` |
| `ready` | `prepare` | Support | `prepared` |
| `prepared` | `decide` | Finance, signed in just now | `approved`, `refused`, or `half_decided` for an owner's matter |
| `half_decided` | `decide` | Another of finance or operations | `approved` |
| `prepared`, `half_decided` | `send-back` | Who decides | `ready` |
| `refused`, or `approved` and not paid | `objection` | Seller, or support for a seller or buyer | `ready`, for people without a part before |
| `approved` | both parts paid | Finance by hand, or payments | `paid` |
| anything undecided | `close` | Support | `closed` |
| anything undecided that no person told us of | It moves again | The job | `closed` |

A lost parcel that a device records later is in doubt until a person settled that record: nothing is paid, and whoever decides hears of it (`found_after_decision`), also when it was paid already.

Nobody decides about their own parcel (`own_parcel`). A parcel that is still on its way ends as `LOST` or `DAMAGED` with the approval, and not while it is on hold.

## What is paid

Goods: the lowest of what was proven, what was declared and the limit. Price: all that the seller paid for the parcel. Declared value, limit, price and terms are copied when the claim opens, as they were at booking. The answer says whose terms decided (`terms_of`), because a carrier's approved terms come first.

The limit does not count when our side took the parcel, did wrong on purpose or with gross carelessness, or gave it out without a right code. The system never concludes that. A person states it with evidence, two people decide, and all administrators hear of it. `refused_goods` and `false_contents` need evidence as well. The seller reads the reason and not where the evidence is.

## The port to payments

Claims decide and never move money. `payable_now(session, partners, claim_id)` says from the present state what is left of each part and who may not pay. It gives nothing while the parcel is on hold, was lost and seen again, or somebody objects. Ask it again in the moment of sending. `claims.payable` says that something can be paid.

`ClaimCommands.paid(claim_id, part, reference, paid_at)` is called once the provider confirmed. It is always written down, whatever else is true, because the money is gone. When it should not have left, somebody looks (`paid_in_doubt`). The same reference twice changes nothing. A reference is unique over all claims.

By hand (`POST /claims/{id}/paid`) only what may be paid now, with the provider's reference, by somebody who neither prepared nor decided it.

## Who is charged

Nobody yet. `ParcelsShown.who_answers` says who had the parcel when it went wrong, and nobody while an objection is open. Whoever builds a charge asks it first.

## Time

| Setting | Meaning |
|---|---|
| `claims.missing_after_hours` 72 | Without a hand-off for so long, a parcel on its way has a claim by itself. It closes when the parcel moves. Not while it is on hold |
| `claims.lost_after_working_days` 15 | From then on it counts as lost (`counts_as_lost`). Public holidays count as working days, because there is no list of them |
| `claims.decide_within_days` 7 | From the last paper |
| `claims.pay_within_days` 7 | From the decision |
| `claims.alarm_after_days` 60, `claims.wall_after_days` 90 | From the day we were told |
| `claims.sellers_tell_within_days` 183 | After that a seller calls us. Staff write down a claim at any time, and being late is no reason by itself |

Finance hears of each claim that is due, once for each time.

## For who decides

The sealed goods nobody looked at, the last record, how the parcel was given out (`GET /parcels/{id}/receipt`), and how many claims the seller and the recipient's number had in 180 days. The number is a sign and never a refusal. `two_people` in a receipt is no proof that our side did wrong.

## Left for later

- A buyer tells us on their own page. The command is there (`tell_for_somebody` takes the side).
- Photos and papers as files. Until then the claim says where they are kept.
- Winning money back from a carrier, a shop or an insurer.
