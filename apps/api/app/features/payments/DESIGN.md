# Payments: domain design

Collects the platform's own fee and returns it. Pure domain, a gateway port and a scripted fake. No storage, routes, commands or real provider yet.

## Aggregate

`Payment` is one intent to move money: one prompt, or one refund. Its terms, including the idempotency key, are frozen at creation. `open_charge` is the only way to start a collection.

| Command | Fed by | Moves the state |
|---|---|---|
| `open_charge` | A request, with the subject's earlier payments | Creates `PENDING`, or returns the payment the key already started |
| `note_prompt_reply` | The provider's immediate reply | Only a certain refusal, before any other sign of the prompt: `FAILED` |
| `apply_event` | A callback | Never. Records it and asks for a status query |
| `apply_status_answer` | The answer to our own query | `PAID`, `FAILED`, `CANCELLED`, `EXPIRED` |
| `stop_waiting` | Clock job | `PENDING` to `UNKNOWN` |
| `check_unknown_deadline` | Clock job | Never. Raises one finance case |
| `request_refund` | Finance | Holds the amount and returns a new `OUT` payment |
| `note_refund` | The refund payment, once its provider has settled it | `PARTIALLY_REFUNDED`, `REFUNDED` |

## Invariants

| # | Held here by | Still needed |
|---|---|---|
| I30 | `seen_event_ids` on the aggregate | Unique `(provider, provider_event_id)` |
| I31 | No method takes a client's or device's word | Route matrix test |
| I33 | `ensure_allows_another_charge` | Unique `release_entitlement.payment_id`; partial unique index on `(subject_kind, subject_id)` for open incoming payments |
| I34 | `PaymentKind` has no pay-on-delivery value | Column check |
| I35 | Held plus paid refunds never exceed the payment | Row lock on the original; constraint trigger |

## Choices where the documents differ or are silent

- **Callbacks are hints.** `state-machines.md` lets a callback settle a payment. Callbacks are unsigned, so here only a query does. To follow the table instead, `apply_event` would settle an open payment the way `apply_status_answer` does.
- **Paid after closing.** A success for a failed, cancelled or expired payment does not move it, but raises a finance case and blocks a new prompt for that subject. The money has arrived and the dossier says it must never be ignored.
- **Wrong or missing amount.** The payment is held as `UNKNOWN` with a finance case. A missing amount is accepted only where we fixed the amount ourselves (STK, card).
- **Charging twice.** A subject has one paid payment per kind, except `storage_extension`.
- **Unsettled refunds** keep their amount held. A failed refund that later proves paid is held again.
- **Direction.** Only a refund goes out. Paying site rent to a host would need a new rule.

## Left for later

Closing a finance case, which must also lift the block on new prompts. Refunding money that arrived on a closed payment. Recovering a missing receipt, without which a reversal cannot be sent. Callback source checks, the M-Pesa mapping, entitlements and statements.

## Repository, for the command layer

```python
class Payments(Protocol):
    def lock_subject(self, subject: PaymentSubject) -> None: ...
    def earlier_for(self, subject: PaymentSubject, idempotency_key: str) -> Sequence[Payment]: ...
    def add(self, payment: Payment) -> None: ...
    def find_locked(self, payment_id: UUID) -> Payment | None: ...
    def find_locked_by_prompt(self, provider: str, reference: str) -> Payment | None: ...
    def save(self, payment: Payment, expected_version: int) -> None: ...
    def record_event(self, payment_id: UUID | None, event: ProviderEvent, raw: bytes) -> bool: ...
    def overdue(self, status: PaymentStatus, before: datetime, limit: int) -> Sequence[UUID]: ...
```
