# Unlock commands: domain design

One signed order from the server to open one door. Offline keypad pickups do not use it. Pure domain only.

## Aggregate

`UnlockCommand` owns its status, nonce and expiry. `request_open` is the only way to create one.

| Input | Moves |
|---|---|
| `request_open` | Creates `REQUESTED`, returns the command the key already started, or refuses at the rate cap with an alarm event |
| `mark_sent` | `REQUESTED` to `SENT`; already expired: `TIMED_OUT`, never sent |
| `record_report` | `SENT` to `ACKED`; to `DOOR_OPENED`; to `FAILED`; `DOOR_OPENED` to `DOOR_CLOSED` |
| `record_report` at or after expiry, still waiting | `OUTCOME_UNKNOWN`, and asks the door |
| `stop_waiting` | `SENT`, `ACKED` to `OUTCOME_UNKNOWN` |
| `apply_door_history` | `OUTCOME_UNKNOWN` to `DOOR_OPENED`, `DOOR_CLOSED`, `FAILED`, `TIMED_OUT` |
| `check_unknown_deadline` | Never. Raises one maintenance case |

Every other pair changes nothing. A report before sending, or with another nonce, is refused.

## Invariants

| # | Held here by | Still needed |
|---|---|---|
| I15 | A close heard while the outcome is unknown is applied once the door's history says it opened | Compartment release reads `DOOR_CLOSED` |
| I25 | An order holds one compartment; a test refuses bulk wording; `request_open` applies the cap | Route matrix; count and insert under one lock on the device; alarm delivery |

## Choices where the documents differ or are silent

- **A repeated key** returns the first command even at the cap. The same key for another order is refused.
- **One unresolved command per door.** A new one is refused until the first is settled.
- **`SENT` to `DOOR_OPENED`** is allowed: a lost acknowledgement must not hide an open door.
- **Late reports on an unknown outcome** do not settle it; they ask for the door query again.
- **The query must return this command's history**, not whether the door is open now. A closed door does not prove it stayed closed.
- **"Never acted" is final only if we asked after expiry plus the clock skew.** An answer given earlier says nothing about what the device did later.
- **A door that opens after `FAILED` or `TIMED_OUT`** leaves the status alone and raises `UnexpectedDoorOpening`.
- `mark_sent` is committed before transmitting, so a crash leaves a command that will be asked about.

## Left for later

Signing, the locker gateway port, the entitlement check and alarm delivery.

## Repository, for the command layer

```python
class UnlockCommands(Protocol):
    def lock_device(self, device_id: UUID) -> None: ...
    def recent(self, device_id: UUID, since: datetime) -> Sequence[PastCommand]: ...
    def earlier_for(
        self, compartment_id: UUID, idempotency_key: str
    ) -> Sequence[UnlockCommand]: ...
    def add(self, command: UnlockCommand) -> None: ...
    def find_locked(self, command_id: UUID) -> UnlockCommand | None: ...
    def save(self, command: UnlockCommand, expected_status: UnlockStatus) -> None: ...
    def awaiting(self, before: datetime, limit: int) -> Sequence[UUID]: ...
```

- `awaiting` covers `SENT` and `ACKED` past the answer wait, `OUTCOME_UNKNOWN`, and `REQUESTED` commands that were never sent.
- The nonce and the idempotency key each need a unique index.
