# ADR 0024: The seller pays the whole price before a parcel travels, and whose money it is stays open

Status: proposed to the owner, 2026-12-29, and built as the default. Changes ADR 0003 and one sentence of ADR 0018. What buyers pay sellers for the goods stays out, exactly as there.

## Context

ADR 0003 lets us collect our own fee only. A quote also has a part for whoever carries the parcel and one for the shop that hands it over, and together they are most of the price. Nothing asked anybody for them. A parcel could travel with its rider and its shop unpaid, and nobody would have noticed.

## Decision

- **The seller pays the whole quoted price**, by one bill for one parcel or several, before it travels. `Price.owed` says what a parcel owes, and its twin `_owed` in `parcels/queries.py` says it for lists. `Parcel.confirm_fee` asks for that amount.
- **Each line of the price stays on the bill**: what it is for, how much, and who does the work (`fee_bill_part`). Tax, refunds and statements need them.
- **Whose money each line is** is written beside it: `ours`, `for_the_carrier`, or `not_said`. The contract with whoever does that part says so, asked through `CarriageTerms` when the bill is made. It is never a constant in the code and never a setting. Contracts are not kept here yet, so every line except our own fee is `not_said`.
- **A switch**, `payment.sellers_pay_first`, takes two people. It is on. Off, new bookings cost nothing and travel at once, for a test without a payment account. What was booked before keeps what it owes.
- **Prices are in whole shillings**, because M-Pesa takes no cents and nothing is rounded.

## Open: two shapes, and only a lawyer and an accountant settle which

| | (a) We sell the carriage | (b) We are the agent of a licensed carrier |
|---|---|---|
| Who carries, for the seller | We do, and buy the ride and the shop's work from others | The carrier. We arrange it |
| The part for the ride | Our income, and what we owe is a cost | The carrier's money. It is paid to the carrier directly, or we take it for them and pass it on under a written contract |
| Tax on value added | On the whole price | On our commission |
| Who bills the seller | We, for everything | The carrier for the ride, we for our commission |
| The worry of ADR 0003 | Does not arise: we pay our own suppliers | Arises. Holding money for the carrier may need consent of the payment provider or a licence |

The seller pays the same in both. **Until it is settled no bill, receipt, statement or page may say that we sell the carriage or that we are an agent**, name a tax, or call itself an invoice. A statement says what was asked, paid and given back.

Different carriers may end up with different answers, which is why it belongs to the contract.

## What would make us revisit

- Written advice from the lawyer or the accountant that fits neither shape, or that taking the carrier's part is not allowed.
- A carrier that has to bill the seller itself. Its part then leaves our bill.
- The payment provider refusing to let us take it.

## Consequences

Without a payment account nothing travels unless the switch is off. A bill for many parcels reaches the most that M-Pesa moves at once sooner than a fee did, and is then refused with `too_much_at_once`.
