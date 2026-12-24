# Unlock commands: domain design

One signed order from the server to open one door. Offline keypad pickups do not use it. Pure domain only.

## Aggregate

`UnlockCommand` owns its status, nonce and expiry. `decide_open` is a pure rate-cap decision per device.

| Input | Moves |
|---|---|
| `mark_sent` | `REQUESTED` to `SENT`; already expired: `TIMED_OUT`, never sent |
| `record_report` | `SENT` to `ACKED`; to `DOOR_OPENED`; to `FAILED`; `DOOR_OPENED` to `DOOR_CLOSED` |
| `record_report` at or after expiry, still waiting | `OUTCOME_UNKNOWN`, and asks the door |
| `stop_waiting` | `SENT`, `ACKED` to `OUTCOME_UNKNOWN` |
| `apply_door_history` | `OUTCOME_UNKNOWN` to `DOOR_OPENED`, `FAILED`, `TIMED_OUT` |

Every other pair changes nothing. A report before sending, or with another nonce, is refused.

## Invariants

| # | Held here by | Still needed |
|---|---|---|
| I25 | An order holds one compartment; a test refuses bulk wording; `decide_open` | Route matrix; count and insert under one lock on the device; alarm delivery |

## Choices where the documents differ or are silent

- **`SENT` to `DOOR_OPENED`** is allowed: a lost acknowledgement must not hide an open door.
- **Late reports on an unknown outcome** do not settle it; they ask for the door query again.
- **The query must return this command's history**, not whether the door is open now. A closed door does not prove it stayed closed.
- **"Never acted" is final only after expiry plus the clock skew.** Before that the device may still act on a delayed command.
- **A door that opens after `FAILED` or `TIMED_OUT`** leaves the status alone and raises `UnexpectedDoorOpening`.
- `mark_sent` is committed before transmitting, so a crash leaves a command that will be asked about.

## Left for later

Signing, the locker gateway port, the entitlement check, a guard against a second command while one is unresolved for the same door (`is_unresolved` supports it), and alarms.

## Repository, for the command layer

```python
class UnlockCommands(Protocol):
    def lock_device(self, device_id: UUID) -> None: ...
    def recent(self, device_id: UUID, since: datetime) -> Sequence[PastCommand]: ...
    def unresolved_for(self, compartment_id: UUID) -> UnlockCommand | None: ...
    def find_by_key(self, idempotency_key: str) -> UnlockCommand | None: ...
    def add(self, command: UnlockCommand) -> None: ...
    def find_locked(self, command_id: UUID) -> UnlockCommand | None: ...
    def save(self, command: UnlockCommand, expected_status: UnlockStatus) -> None: ...
    def awaiting(self, sent_before: datetime, limit: int) -> Sequence[UUID]: ...
```
