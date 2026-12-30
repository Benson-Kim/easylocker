# Pay on delivery: design

A recipient can pay the seller when they get the parcel. The money goes to the seller's own till or Pochi number (ADR 0003). We write down what is owed and what the seller said about it. We never hold it, count it or move it, so nothing here creates a payment.

## The record

One `cod_record` for each parcel that expects an amount, written in the transaction of the booking. The payee is the seller's as it was then. A later change does not touch it.

| Command | From | To | Who |
|---|---|---|---|
| `expect` | none | `EXPECTED` | The booking |
| `claim_paid` | `EXPECTED`, `DISPUTED` | `CLAIMED_PAID` | The recipient, through the device of whoever holds the parcel |
| `confirm` | `EXPECTED`, `CLAIMED_PAID`, `DISPUTED` | `CONFIRMED` | A person of the seller, signed in |
| `dispute` | `CLAIMED_PAID` | `DISPUTED` | The same |
| `waive` | `EXPECTED`, `CLAIMED_PAID`, `DISPUTED` | `WAIVED` | The same, with a reason |
| `chase` | `CLAIMED_PAID` | same | The worker |

Every other step is refused with `not_possible_in_this_state`. A claim that comes too late, or twice, changes nothing. After "nothing came" it can be made again, `pay_on_delivery.max_claims` times in all: mobile money comes late, and people pay a second time after a mistake. The limit keeps a buyer from holding a shelf by saying it over and over. The seller can confirm at any time.

A hand-over needs `CONFIRMED` or `WAIVED`. The parcel checks it itself. It is told the status by `KnownPayments` in `app/partners`, and so is support when it accepts a refused hand-over.

## While a claim has no answer

Counted from the moment the server heard of the claim. The device's time is not used.

| After | Setting | What happens |
|---|---|---|
| At once | | Everybody who holds `pay_on_delivery.answer` at the seller is asked, on their own phone: parcel, amount, the last two digits of the till, and to look in their own M-Pesa first |
| 5 minutes | `pay_on_delivery.remind_seller_minutes` | The seller is reminded |
| 15 minutes | `pay_on_delivery.wait_or_leave_minutes` | The recipient is told to wait or leave. Their time to collect stands still until the answer |
| 24 hours | `pay_on_delivery.support_after_hours` | It is in the list of support, `GET /pay-on-delivery?with_support=true`. Support calls the seller. It cannot answer for them |
| 7 days after that | `pay_on_delivery.give_up_after_days` | The wait ends. The time to collect goes on, the recipient is told, and the parcel can expire and go back. The claim stays open |

None of these steps releases the parcel, and none changes the version, so an open screen of the seller does not go stale. When the seller answers, a recipient who was told to wait hears the answer.

The job `pay_on_delivery.chase_answers` runs every minute and takes one transaction for each parcel. A worker that was down takes the missed steps together.

Each question is a message of its own in the outbox, so one phone that cannot be reached holds up nobody. It is tried for an hour. `seller_asked_at` is set when a provider took the first one. The log sender of a development machine is no provider, so there it stays empty. A failed reminder or question sets `seller_ask_failed_at` until one gets through. The times above count from the claim and wait for none of this.

A buyer can disturb a seller three times for one parcel, and only after the seller said each time that nothing came (`pay_on_delivery.max_claims`).

A confirmation or a waiver leaves the recipient at least `pay_on_delivery.collect_after_answer_hours` to collect. A parcel does not expire between the claim and the pause.

Why nobody may release the parcel when the seller is never reached, not even two people: all they could go by is a message on the buyer's phone, which anyone can write. The goods go back, or into our care, and the money stays an open matter.

## After the parcel ended without a delivery

The goods are with the seller again, or gone, and the money may be with the seller. We cannot pay it back, so we keep the matter open and say whose it is.

It opens when anybody said that it was paid, whatever the seller answered: a seller who answers "nothing came" or waives after a claim does not get rid of it. `chase_answers` looks for such parcels every minute, so it also finds those that ended while another release ran.

1. The seller and the recipient are told. The message says what the seller answered, and claims nothing more.
2. After `pay_on_delivery.settle_after_hours` it is work for support.
3. The seller can say `POST /{parcel}/repaid`. The recipient is told. It stays open.
4. Support asks both and closes it with `POST /{parcel}/settle`: how it ended, and who said so.

`GET /pay-on-delivery?to_settle=true` is the list, for the seller and for staff.

Before that, a seller who cancels or asks for the parcel back has to answer an open claim (`answer_payment_first`), and to promise the money back when they have it (`will_pay_back`, else `pay_back_first`). When our own staff send it back they promise nothing: it opens all the same.

## Where buyers pay

A till or a Pochi la Biashara number, with `PUT /pay-on-delivery/till`. Whoever changes it gets the money of every later booking, so:

- only an administrator of the seller can, and our own staff cannot;
- they must have signed in within the last 15 minutes, else `proof_needed`;
- every administrator gets a message on their own phone;
- the audit trail keeps who, when, the kind, and the last two digits before and after.

Only the form is checked: 5 to 7 digits, not starting with 0. Nobody checks that the till exists or whose it is, and no text says so. The form comes from what tills look like today. No document of the provider confirms it.

Pochi la Biashara takes business payments on a phone number. Nobody outside the provider can look up whether a number has it. So the seller has to say it (`is_pochi`, else `pochi_not_declared`), and a phone number typed as a till stays refused. An ordinary personal number is not taken: a payment to it is a private transfer, and the payer sees no sign that it is a business. A PayBill needs an account number for each payment, which nothing here gives.

A Pochi number is somebody's phone number. It is in no log, event or audit entry. The seller and our staff see its last two digits. All of it is shown in one place, `POST /pay-on-delivery/pay-to`: a counter's phone or a rider's asks with its own signature, and hears the amount, the number and the name for a parcel it holds and may now give to its recipient. Anything else is `not_found`. Once the buyer says they paid, the answer has no payee, so nobody pays twice. The recipient's own page shows a till and its name under the same conditions, and of a Pochi number the last two digits.

`registered_name` is the name the payer sees in M-Pesa, typed by the seller. The buyer compares the two. We never checked it, and every text has to say so. It holds no link and no phone number, so it cannot lead a buyer to another account. It is needed with Pochi. A till can still be set without it, because the seller web of the previous release does not ask.

The payee can be replaced and not taken away.

## Rules

| Rule | Held by |
|---|---|
| Pay on delivery needs a till or a Pochi number | `BookParcel`, refused with `till_needed` |
| One record for a parcel | Unique `parcel_id` |
| No field device confirms | No event kind for it. `Answering` takes a person only |
| A seller answers only for their own parcels (I41) | `PayOnDeliveryPolicy`, and a scope on every read and write |
| Two people who answer at once: one is heard (I43) | Version, under the parcel's lock |
| A hand-over and an answer never pass each other | Both hold the parcel's lock first, then the record's |
| No balance and no payment (I34) | No such column. import-linter keeps this feature away from payments |

## Choices

- Administrators and staff of a seller can both answer (`pay_on_delivery.answer`). Whoever has the till's phone has to be able to within minutes. The record names the person.
- One person of support settles. It moves no money and no goods, the record names them, and staff are never members of a seller.
- The recipient's name is shown in the list. When staff read it, that is written down like any other look at a seller's parcels.
- Payments of a parcel that was delivered, or that nobody said was paid, are in no list once it ended.

## Left for later

- No message provider exists. In development the notices go to the log by id. Elsewhere the worker does not start without one.
- Confirming by USSD or by a till integration. The column `confirmed_by_kind` knows them, and `confirm` takes the kind.
- Nothing tells the device that the seller answered. `pay_on_delivery.seller_answered` is the topic to listen to.
- `with_support_since` is a mark in a list, not a case. Cases do not exist yet.
- The job `pay_on_delivery.record_missing` adds records for parcels that the release before this one booked during the roll-out. Remove it in the next release.
