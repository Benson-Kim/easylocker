# Access grants: domain design

A grant lets one party prove one movement of one parcel with a one-time code. Pure domain only.

## Aggregate

`AccessGrant` owns its status, attempt count, the devices it was sent to and the handover that used it. `IssuedGrant` is the one place the plain code exists; it refuses to be serialised. The verifier, its check and the time window come from `packages/rules/python`.

| Command | From | To |
|---|---|---|
| `issue` | none | `ISSUED` |
| `push(device)` | `ISSUED`, `PUSHED`, `ARMED` | `PUSHED`, or stays `ARMED` |
| `acknowledge(device)` | `PUSHED`, `ARMED` | `ARMED`. Too late: no effect |
| `redeem` (code typed online) | live | `CONSUMED`, `LOCKED`, `EXPIRED`, or the attempt is counted |
| `record_device_rejection` | live | Counted once per device and sequence, `LOCKED` at the limit |
| `record_device_use` (offline release) | any, if sent to that device | `CONSUMED`. Repeated by the same handover: no effect |
| `revoke` | live | `REVOKED`, or `EXPIRED` when overdue, with a revocation for each device |
| `regenerate` | live, `LOCKED`, `EXPIRED`, once, up to `max_codes` | Old grant retired, new one `ISSUED` |
| `expire` | live and overdue | `EXPIRED` |

`redeem` returns every result and never raises for a wrong code, so the handler can commit the count. `decide_attempt` is a pure limit on wrong codes per parcel, location and source, asked before `redeem`.

## Invariants

| # | Held here by | Still needed |
|---|---|---|
| I14 | `is_armed_on(device, now)` | Guard in locker dispatch |
| I20 | `CONSUMED` accepts only its own `handover_id` | Conditional update or row lock |
| I21 | Expiry checked against the cap at issue; offline use judged by the shared rule | Signed batch |
| I22 | Code never on the aggregate; secrets hidden in `repr` and errors | Encrypted column cleared on every final state; log redaction |
| I23 | Count is part of the aggregate; `generation` bounds new codes | Columns; device counters; failure counts for `decide_attempt` |

## Choices where the documents differ or are silent

- **Locking** is possible from every live state, not only `ARMED`: a code can also be typed online before any device has it.
- **Offline use after a lock, revocation or expiry** is accepted if it happened inside the grant's window, synced inside the cap, and the grant had been sent to that device. For a lock it must also have happened before the lock, with no skew allowance: a doubtful case goes to support. A revoked, replaced or locked grant raises `KnownRiskUse`, which names the replacement that still opens.
- **Online use and its custody event** share one `handover_id`. After `redeem` the grant expects that one event, and `as_custody_grant` shows it as unspent to that handover only. Judge the event, then call `record_device_use`. Any later event is reuse.
- **A device that was never sent the grant** gets no grant from `as_custody_grant`, so the shared rule answers `BAD_GRANT`.
- **`ARMED` is kept per device.** The status alone cannot say that one particular locker is ready.
- **Online grants are never pushed**, because their cap may be longer.
- **Another rider's attempt** on a bound grant is refused before the code is checked, and is not counted.
- **The server key's id** is stored with the grant. The wrong key is an error, not a wrong code.
- **Purpose `transfer`** is missing from `model.md` and included here.
- A leg is required except for `handover` and `service`; a phone suffix is required for `handover`.

## Left for later

The encrypted code and its resend. The code generator: ship one, with `secrets.randbelow`. Per-device verifiers, which belong on `grant_batch_item`. `access_log`. Each offline device keeps its own count, so the most guesses for one parcel is about limit × (devices + 1) × `max_codes`.

## Repository, for the command layer

```python
class AccessGrants(Protocol):
    def add(self, grant: AccessGrant, code_ciphertext: bytes) -> None: ...
    def find_locked(self, grant_id: UUID) -> Stored | None: ...
    def live_for_parcel_locked(self, parcel_id: UUID) -> Sequence[Stored]: ...
    def save(self, grant: AccessGrant, expected_version: int) -> None: ...
    def code_for_delivery(self, grant_id: UUID, actor: Actor, purpose: str) -> bytes: ...
    def recent_failures(self, scope: GuessScope, key: str, since: datetime) -> int: ...
    def overdue(self, now: datetime, limit: int) -> Sequence[UUID]: ...
```

- `Stored` is the aggregate with its version.
- `live_for_parcel_locked` includes overdue grants whose status is still live, so that cancelling a parcel also revokes them on devices.
- `code_for_delivery` is the only read of the ciphertext and writes an audit row. `save` clears the ciphertext on every final state.
