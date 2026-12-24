# Access grants: domain design

A grant lets one party prove one movement of one parcel with a one-time code. Pure domain only.

## Aggregate

`AccessGrant` owns its status, attempt count, the devices it was sent to and the handover that used it. `IssuedGrant` is the one place the plain code exists. The verifier, its check and the time window come from `packages/rules/python`.

| Command | From | To |
|---|---|---|
| `issue` | none | `ISSUED` |
| `push(device)` | `ISSUED`, `PUSHED`, `ARMED` | `PUSHED`, or stays `ARMED` |
| `acknowledge(device)` | `PUSHED`, `ARMED` | `ARMED`. Too late: no effect |
| `redeem` (code typed online) | live | `CONSUMED`, `LOCKED`, `EXPIRED`, or the attempt is counted |
| `record_device_rejection` | live | Counted, `LOCKED` at the limit |
| `record_device_use` (offline release) | any but `LOCKED` | `CONSUMED`. Repeated by the same handover: no effect |
| `revoke` | live | `REVOKED`, with a revocation for each device |
| `regenerate` | live, `LOCKED`, `EXPIRED`, once | Old grant retired, new one `ISSUED` |
| `expire` | live and overdue | `EXPIRED` |

`redeem` returns every result and never raises for a wrong code, so the handler can commit the count.

## Invariants

| # | Held here by | Still needed |
|---|---|---|
| I14 | `is_armed_on(device, now)` | Guard in locker dispatch |
| I20 | `CONSUMED` accepts only its own `handover_id` | Conditional update or row lock |
| I21 | Expiry checked against the cap at issue; offline use judged by the shared rule | Signed batch |
| I22 | Code never on the aggregate; secrets hidden in `repr` and errors | Encrypted column cleared on consume; log redaction |
| I23 | Count is part of the aggregate | Column; device counters |

## Choices where the documents differ or are silent

- **Locking** is possible from every live state, not only `ARMED`: a code can also be typed online before any device has it.
- **Offline use of an expired or revoked grant** is accepted if it happened inside the grant's window and synced inside the cap. A revoked or replaced grant also raises `KnownRiskUse`.
- **`ARMED` is kept per device.** The status alone cannot say that one particular locker is ready.
- **Online grants are never pushed**, because their cap may be longer.
- **Another rider's attempt** on a bound grant is refused before the code is checked, and is not counted.
- **Purpose `transfer`** is missing from `model.md` and included here.
- A leg is required except for `handover` and `service`; a phone suffix is required for `handover`.

## Left for later

The encrypted code and its resend. The code generator: `packages/rules` has none, so `CodeGenerator` is an injected Protocol. Per-device verifiers: `model.md` has one `verifier` column, but each device has its own key, so the pushed verifier belongs on `grant_batch_item`. Limits per location and per source. `access_log`.

## Repository, for the command layer

```python
class AccessGrants(Protocol):
    def add(self, grant: AccessGrant, code_ciphertext: bytes) -> None: ...
    def find_locked(self, grant_id: UUID) -> AccessGrant | None: ...
    def live_for_parcel_locked(self, parcel_id: UUID) -> Sequence[AccessGrant]: ...
    def save(self, grant: AccessGrant, expected_version: int) -> None: ...
    def overdue(self, now: datetime, limit: int) -> Sequence[UUID]: ...
```
