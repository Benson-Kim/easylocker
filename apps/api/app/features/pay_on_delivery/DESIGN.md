# Pay on delivery: design

A recipient can pay the seller when they get the parcel. The money goes to the seller's own till (ADR 0003). We write down what is owed and what the seller said about it. We never hold it, count it or move it, so nothing here creates a payment.

## The record

One `cod_record` for each parcel that expects an amount, written in the transaction of the booking. The payee is the till as it was then. A later change of till does not touch it.

| Command | From | To | Who |
|---|---|---|---|
| `expect` | none | `EXPECTED` | The booking |
| `claim_paid` | `EXPECTED` | `CLAIMED_PAID` | The recipient, through the device of whoever holds the parcel |
| `confirm` | `EXPECTED`, `CLAIMED_PAID` | `CONFIRMED` | A person of the seller, signed in |
| `dispute` | `CLAIMED_PAID` | `DISPUTED` | The same |
| `waive` | `EXPECTED`, `CLAIMED_PAID`, `DISPUTED` | `WAIVED` | The same, with a reason |
| `chase` | `CLAIMED_PAID` | same | The worker |

Every other step is refused with `not_possible_in_this_state`. A claim that comes too late, or twice, changes nothing.

A hand-over needs `CONFIRMED` or `WAIVED`. The parcel checks it itself. It is told the status by `KnownPayments` in `app/partners`, and so is support when it accepts a refused hand-over.

## While a claim has no answer

Counted from the moment the server heard of the claim. The device's time is not used.

| After | Setting | What happens |
|---|---|---|
| 5 minutes | `pay_on_delivery.remind_seller_minutes` | The seller is reminded |
| 15 minutes | `pay_on_delivery.wait_or_leave_minutes` | The recipient is told to wait or leave. Their time to collect stands still until the answer |
| 24 hours | `pay_on_delivery.support_after_hours` | It is in the list of support, `GET /pay-on-delivery?with_support=true`. Support calls the seller. It cannot answer for them |

None of these steps releases the parcel, and none changes the version, so an open screen of the seller does not go stale. When the seller answers, a recipient who was told to wait hears the answer.

The job `pay_on_delivery.chase_answers` runs every minute and takes one transaction for each parcel. A worker that was down takes the missed steps together.

## The till

`PUT /pay-on-delivery/till`. Whoever changes it gets the money of every later booking, so:

- only an administrator of the seller can, and our own staff cannot;
- they must have signed in within the last 15 minutes, else `proof_needed`;
- every administrator gets a message on their own phone;
- the audit trail keeps who, when, and the last two digits before and after.

Only the form is checked: 5 to 7 digits, not starting with 0. Nobody checks that the till exists or whose it is, and no text says so. The form comes from what tills look like today. No document of the provider confirms it.

A till can be replaced and not taken away.

## Rules

| Rule | Held by |
|---|---|
| Pay on delivery needs a till | `BookParcel`, refused with `till_needed` |
| One record for a parcel | Unique `parcel_id` |
| No field device confirms | No event kind for it. `Answering` takes a person only |
| A seller answers only for their own parcels (I41) | `PayOnDeliveryPolicy`, and a scope on every read and write |
| Two people who answer at once: one is heard (I43) | Version, under the parcel's lock |
| A hand-over and an answer never pass each other | Both hold the parcel's lock first, then the record's |
| No balance and no payment (I34) | No such column. import-linter keeps this feature away from payments |

## Choices

- Administrators and staff of a seller can both answer (`pay_on_delivery.answer`). Whoever has the till's phone has to be able to within minutes. The record names the person.
- After `DISPUTED` the seller can only waive, as the state table says. If the money arrives later, `PAID_ANOTHER_WAY` is the reason to give.
- The recipient's name is shown in the list. When staff read it, that is written down like any other look at a seller's parcels.
- Payments of a parcel that has ended are in no list by default and are chased no more. Their record stays as it was.

## Left for later

- No message provider exists. In development the notices go to the log by id. Elsewhere the worker does not start without one.
- Confirming by USSD or by a till integration. The column `confirmed_by_kind` knows them, and `confirm` takes the kind.
- Nothing tells the device that the seller answered. `pay_on_delivery.seller_answered` is the topic to listen to.
- `with_support_since` is a mark in a list, not a case. Cases do not exist yet.
- The job `pay_on_delivery.record_missing` adds records for parcels that the release before this one booked during the roll-out. Remove it in the next release.
