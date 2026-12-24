# Custody: design

Devices report hand-offs in signed logs. This feature stores the logs, judges each event with the shared rule in `packages/rules`, and moves the parcel when the rule says so.

## The path of a batch

1. `ReceiveBatch` stores every entry in one transaction, with the device row locked. An entry that is unreadable, foreign, too far ahead or a second one under its number goes to `stray_event` when it has no number of its own.
2. `Applier.judge_next` judges one event in one transaction, strictly by number. It stops at a gap.
3. The answer says what became of each entry, up to which number everything is held, and the lowest number at which another event is held.

A request judges at most 500 events. The job `custody.judge_waiting` goes on from there, and also after a crash.

Locks are taken in this order: device, parcel, grant.

## What an event can become

| Rule says | Written in the same transaction |
|---|---|
| `APPLY` | Parcel moved through `Parcel.apply_custody`, `custody_event`, grant spent, access log, outbox, then the parcel's waiting events are judged again |
| `DUPLICATE` | The first half of a pair becomes confirmed |
| `PENDING` | Nothing moves. Judged again after every movement of the parcel, and by `custody.recheck_pending` when the window ends |
| `CONFLICT`, `QUARANTINED` | A `custody_exception` for support |

If the rule accepts and the parcel's own rules refuse, the outcome is `WRONG_STATE` and `detail` names the refusal.

A fault of ours never becomes an exception. `ApplyFaultError` leaves the event `received`, stops that device's log, writes `custody.log_stopped` and is tried again by the job. When a partner is not available the whole batch answers 503. What was stored stays stored, and the device sends the batch again.

## What people decide

Accepting a refused event applies it through the parcel now, spends no grant and writes `CORRECTIVE`. Rejecting writes `CORRECTIVE` with the same holder on both sides. Neither edits an earlier row. Nobody decides about a device they use or paired. A gap can be closed once its alert is due, with the exact numbers the person saw.

## Ports

| Port | Answered today by | Needs |
|---|---|---|
| `Parcels` | `app/custody_parcels.py`, over the real aggregate | Payments, places and compartments below it are stand-ins |
| `Grants` | `FakeGrants` | `for_event` locks the grant and sets `sent_to_device` and `locked_at_ms`. `consume` runs in the same transaction, never refuses, and revokes the replacement of a replaced grant. `revoke_all_on` may be repeated |
| `PaperCodes` | `FakePaperCodes` | A manifest line with this code, hand-over and parcel |
| `Compartments` | `FakeCompartments` | The compartments of a locker |

Outside local and test environments the stand-ins are not used, and `/device-events` answers 503.

## Invariants

I01 to I07, I09, I41, I65 and I66, each by the test that `docs/domain/invariants.md` names.

## Left for later

- Hand-overs do not move real capacity holds yet.
- `ATTEMPT_FAILED` is stored and changes nothing.
- The dispute window is a constant of 30 minutes.
