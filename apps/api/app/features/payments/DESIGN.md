# Payments: domain design

Collects the platform's own fee and returns it. Pure domain, a gateway port and a scripted fake. No storage, routes, commands or real provider yet.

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
| I35 | Held plus paid refunds never exceed the money received | Row lock on the original; constraint trigger |
| I37 | A property test follows late, held, returned and refunded money | Reconciliation with statements |

## Choices where the documents differ or are silent

- **The provider does not remove duplicates.** A prompt is sent once. If the reply is lost we ask, and never send again, even when a later reply is a refusal.
- **Amounts.** The provider's own answer outweighs a report. An answer without an amount confirms ours only where we fixed the amount and no callback said otherwise. A reported wrong amount is not replaced by a later report.
- **A disputed amount can still end in `FAILED`** when the query says no money moved. A callback alone is not proof of payment. Once a query has said "paid", no later answer closes the payment as unpaid.
- **Receipts.** The first one of each source is kept and a confirmed one wins. A different one raises `RECEIPT_CONFLICT`. A refund needs a receipt.
- **Paid after closing.** The status does not move. The money is held, blocks new charges for the subject, and waits for finance to accept or return it.
- **PayBill** is a second payment beside a stuck prompt, not a second attempt on the first. It has its own account reference, waits without a deadline until something is heard, and is not offered once a callback claims the prompt was paid. Two prompts, or two PayBill intents, never coexist.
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

## Left for later

Several transfers on one PayBill intent. The M-Pesa mapping, with recorded fixtures. Callback source checks, entitlements and statements.

## Repository, for the command layer

```python
class Payments(Protocol):
    def lock_subject(self, subject: PaymentSubject) -> None: ...
    def earlier_for(self, subject: PaymentSubject, idempotency_key: str) -> Sequence[Stored]: ...
    def add(self, payment: Payment) -> None: ...
    def find_locked(self, payment_id: UUID) -> Stored | None: ...
    def find_locked_by_prompt(self, provider: str, reference: str) -> Stored | None: ...
    def find_locked_by_account(self, provider: str, account_reference: str) -> Stored | None: ...
    def find_locked_by_query(self, query_id: UUID) -> Stored | None: ...
    def save(self, payment: Payment, expected_version: int) -> None: ...
    def store_event(self, payment_id: UUID | None, event: ProviderEvent, raw: bytes) -> None: ...
    def unmatched_events(self, provider: str, reference: str) -> Sequence[ProviderEvent]: ...
    def due_for_query(self, now: datetime, limit: int) -> Sequence[UUID]: ...
    def recent_queries(self, provider: str, since: datetime) -> Sequence[datetime]: ...
    def waiting_since(
        self, status: PaymentStatus, before: datetime, limit: int
    ) -> Sequence[UUID]: ...
```

- `Stored` is the aggregate with its version.
- `lock_subject` is an advisory lock on (kind, id), because subjects live in several tables. A key held by another subject is outside it: map that unique violation to `IdempotencyKeyReusedError`.
- The aggregate decides what is a duplicate, and `seen_event_ids` is read from `payment_event`. Call `apply_event` first, then `store_event`; the unique index is the backstop.
- `due_for_query` selects on `query_due` and `next_query_at`. The count in `recent_queries` and the new query are written under one lock per provider.
