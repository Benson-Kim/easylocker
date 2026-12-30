# Payments: domain design

Collects the price of a delivery from the seller (ADR 0024). Decisions and what is only assumed of M-Pesa: ADR 0023. How to run it: `docs/runbooks/payments.md`.

## How it fits together

| Step | Where |
|---|---|
| The seller chooses parcels and a phone | `AskingForFees`: a `FeeBill`, a `Payment`, `payments.prompt_due` |
| The worker sends the prompt | `Prompting`, two transactions around one call |
| M-Pesa reports, or nobody does | `Hearing` keeps it and asks; `watch_payments` ends the waiting |
| The worker asks M-Pesa | `Checking`; only its answer settles |
| Everything that follows | `HeldBill.saved`: the bill, late and double money, cases, `payments.fee_settled` for each parcel |
| The parcel may travel | `partners/payments.confirm_fee` |

The bill is always locked before its payments. No transaction is open during a call.

What is in `domain` came first and covers more than is used.

## Aggregate

`Payment` is one intent to move money: one prompt, one transfer the payer starts, or one refund. Its terms, including the idempotency key, are frozen at creation. `open_charge` is the only way to start a collection. A refund is a `Payment` too, so it has the same pending and unknown states.

| Command | Fed by | Moves the state |
|---|---|---|
| `open_charge` | A request, with the subject's earlier payments | Creates `PENDING`, or returns the payment the key already started |
| `begin_prompt` | The outbox, committed before the provider is called | Never. A second call is refused |
| `note_prompt_reply` | The provider's immediate reply | A certain refusal: `FAILED`. No answer: `UNKNOWN` |
| `apply_event` | A callback | Never. Keeps amount and receipt, and asks for a status query |
| `begin_query` | The query worker, committed before asking | Never. Allowed, not yet, or budget spent |
| `renew_queries` | Finance | Never. A new round of queries |
| `apply_status_answer` | The answer to a query begun here, at once or later | `PAID`, `FAILED`, `CANCELLED`, `EXPIRED` |
| `stop_waiting` | Clock job | `PENDING` to `UNKNOWN` |
| `check_unknown_deadline` | Clock job | Never. Raises one finance case |
| `accept_held_money` | Finance | To `PAID`, only with a confirmed right amount |
| `return_held_money` | Finance | Starts a refund. Once it is paid, an open payment becomes `FAILED` |
| `request_refund` | Finance | Holds the amount and returns a new `OUT` payment |
| `note_refund` | The refund payment, once its provider has settled it | `PARTIALLY_REFUNDED`, `REFUNDED` |

`flag_double_payments` runs after any payment of a subject is paid. It marks the later of two paid ones for refund.

## Invariants

| # | Held here by | Still needed |
|---|---|---|
| I30 | `ProviderEvent.event_id` is derived from the content; `seen_event_ids` | Unique `(provider, provider_event_id)` |
| I31 | Only an answer to a query begun here settles. Finance can accept only money a provider confirmed | Route matrix test |
| I33 | `ensure_allows_another_charge`; `begin_prompt` works once | Unique `release_entitlement.payment_id`; partial unique index for open prompts per subject |
| I34 | `PaymentKind` has no pay-on-delivery value | Column check |
| I35 | Held plus paid refunds never exceed the money received | Built: the bill's lock and a trigger |
| I37 | A property test follows late, held, returned and refunded money; the daily match (ADR 0026) | The portal's own statement |

## Choices where the documents differ or are silent

- **The provider does not remove duplicates.** A prompt is sent once. If the reply is lost we ask, and never send again, even when a later reply is a refusal.
- **Amounts.** The provider's own answer outweighs a report. An answer without an amount confirms ours only where we fixed the amount and no callback said otherwise. A reported wrong amount is not replaced by a later report.
- **A disputed amount can still end in `FAILED`** when the query says no money moved. A callback alone is not proof of payment. Once a query has said "paid", no later answer closes the payment as unpaid.
- **Receipts.** The first one of each source is kept and a confirmed one wins. A different one raises `RECEIPT_CONFLICT`. A refund needs a receipt.
- **Paid after closing.** The status does not move. The money is held, blocks new charges for the subject, and waits for finance to accept or return it.
- **PayBill.** Each transfer that comes is a payment of its own (`note_transfer`), under its receipt. A transfer that fits a prompt whose receipt we never heard is that prompt's money, because M-Pesa reports a paid prompt in both ways.
- **A refund's result is an answer.** `apply_refund_result` settles, although it comes as a callback: it names our request by an id that M-Pesa gave us in the reply to it and that nobody else has seen. No query can find out more yet, so a refund without a result waits for a person.
- **A return by hand** is a person's word with a receipt (`note_returned_by_hand`), kept as reported and not as confirmed. The daily match gives it to a second person.
- **The list settles.** `apply_listed` is an answer to one question about everything that came in since a moment. It goes the same way as any other answer.
- **A receipt named for the wrong bill.** A callback can claim a real receipt for another bill. The list says what the payer typed, and the money moves there. The first payment finds nothing under its account and expires.
- **A no against a receipt** keeps the payment unknown (`CONTRADICTED`), unless the provider was asked for that very receipt and does not know it (`denies_report`).
- **Storage extensions** are each their own subject, so each is paid once.
- **Unsettled refunds** keep their amount held. A failed refund that later proves paid is counted again and may raise `OVER_REFUNDED`.
- **Whole units only** for M-Pesa collections. Cents are refused, never rounded.
- **Direction.** Only a refund goes out. Paying site rent to a host would need a new rule.

## Duties of the command layer

- Commit `begin_prompt` and `begin_query` before the call. A payment that is `PENDING` with no `prompt_sent_at` was never sent: the outbox sends it.
- Send reversal and transaction status results that match one of our query ids to `apply_status_answer`. Everything else is a `ProviderEvent`.
- Keep a callback that matches no payment, and match it again when the prompt reference is stored. The receipt may be only there.
- Lock the original before its refund, always in that order.
- After any payment becomes `PAID`, run `flag_double_payments` under the subject lock.

## Paying what a claim decides (ADR 0027)

Claims decide and never move money. Payments move it and never decide. The port is `ClaimsToPay`: `payable(claim_id)` and `paid(claim_id, part, reference, paid_at)`. Until claims are built `NoClaims` answers that nothing is to be paid.

- **Goods and price are two payments.** The price is a refund (`RefundDesk.for_claim`): it goes back to the number that paid. The goods are a payout (`PayoutDesk`): it goes to the seller's payout number.
- **A payout cannot be taken back.** So it is asked again right before it leaves whether it is still owed. Once it has left the claim is told, whatever happened to it.
- **The reference is ours**, and M-Pesa refuses one that it had before. We still send only once.
- **How to connect it** when `feat/lawful-carriage` is in: `payable` maps `claims.wiring.payable_now` (its `Part` values are our `GOODS` and `PRICE`, `opened_at` stays `opened_at`), and `paid` calls `claim_commands(uow, partners).paid(claim_id, Part(part), reference, paid_at)`. Both go into `partners`, in the place of `NoClaims`. The route `POST /claims/{id}/paid`, by hand and without a number, then goes away.

## Left for later

Asking M-Pesa about a reversal, reading in the portal's statement, entitlements. Fixtures recorded from the real sandbox.
