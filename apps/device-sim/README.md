# Device simulator

Phones, desks, lockers and operations devices that write correct signed event logs and, on request, precisely wrong ones. Everything runs in one process: no network, no database, no real clock. Test use only: its keys and random values come from a seed.

```
python -m device_sim list
python -m device_sim run example-a-shop-offline --seed 1 --out run.jsonl
```

The same scenario and seed always give the same bytes.

## Use it from a server test

`device_sim.transport.Link` is one method, `exchange(request) -> response`. Write an adapter that posts an `EventBatch` to the server and returns a `BatchAck`, then pass it to `SimulatedDevice.sync`. Wrap it in `FaultyLink` to add faults. A `LockerController` is itself a link from `DeviceCommand` to `CommandReply`.

`ReferenceServer` is a small in-memory server used to check the scenarios. It judges with `packages/rules` and is not a model for production code.

| Fault | Switch |
|---|---|
| Lost answer, delay, duplicate, reorder, offline, replayed message | `DropAnswer`, `Delay`, `Duplicate`, `Reorder`, `Offline`, `ReplayOldest` |
| Number skipped, clock moved, stored event changed, key cloned | `SkipSequence`, `ShiftClock`, `TamperStoredEvent`, `clone_device` |
| Power lost around a write, revoked device goes on | `LosePower`, `KeepTalkingWhenRevoked` |
| Lock jams, door sensor fails, door opens by itself | `JamLock`, `FailDoorSensor`, `OpenUncommanded` |

Link faults stack. `OnCalls`, `Always` and `Chance` decide when they fire.

## Wire shapes

All messages are JSON. Times are whole milliseconds since 1970 UTC. Hashes, keys, nonces and signatures are lower-case hexadecimal. There are no fractions.

**Event**

```
device_id, sequence, kind, payload, occurred_at_ms, idempotency_key, prev_hash, signature
```

- `sequence` starts at 1. `prev_hash` of event 1 is 64 zeros.
- The signed bytes are `easylocker/device-event/v1`, a newline, then every field but `signature` as canonical JSON: keys sorted, no spaces, UTF-8 (RFC 8785 for this subset).
- The signature is Ed25519 over those bytes. The event's hash is SHA-256 of the same bytes, so it leaves the signature out.
- A custody `payload` has `parcel_id`, `leg_id`, `from_holder`, `to_holder`, `handover_id`, `grant_id`, `position`, `distance_to_place_m` and `evidence_refs`. `DEPOSIT` adds `door`, `PUT_BACK` adds `item_inside`, `TAKE_CUSTODY` adds `approver_ids` and `reason`, `MANUAL` adds `keyed_by` and `paper_code`. The schemas are in `payloads.py`.

**Batch and answer**

```
batch:  batch_id, device_id, sent_at_ms, events[]
answer: batch_id, device_id, acknowledged_through, device_status
```

**Platform to device**: `GrantBatch` (domain `easylocker/grant-batch/v1`), `DeviceCommand` (`easylocker/device-command/v1`). **Device to platform**: `CommandReply` (`easylocker/command-reply/v1`). They are signed the same way; the fields are in `messages.py`.

## Scenario output

One JSON object per line, in the order things happen: `scenario`, then `device`, `parcel`, `grant`, `grant_batch`, `grant_revoked`, `device_status`, `batch`, `command`, `command_answered`, `expected_command`, `pending_window_closed`, and at the end `expected_event` and `expected_parcel`.

`expected_event` gives the outcome of each arrival in `arrivals` and the lasting one in `final`. Outcomes use the names of the shared rule, plus `RECEIVED` for an event stored but waiting for a missing number. The reference server checks these. It has no unlock state machine, so `expected_command` is declared only.

## Assumptions about the sync endpoint

1. `acknowledged_through` is the highest sequence up to which the server holds every event, whatever it decided about them. A device resends from the next one.
2. An unknown device, or a batch holding another device's events, is refused whole. Everything else is judged event by event.
3. Batches are not signed; events are. Who may connect is decided separately.
4. A quarantined event still takes its number, so the events after it go on. An event with a number already taken does not replace the first.
5. The answer carries the device's status. An honest device that reads `REVOKED` disarms its codes and stops. So does one that sees more acknowledged than it ever wrote, because its storage is a copy or was restored.
6. An event dated beyond the skew allowance never moves the device's effective time, whether or not it is a custody event.
7. Each device trusts its own platform signing key. A command names one device and one compartment and carries a nonce and an expiry.
8. A nonce is stored before the door moves. A repeated command is answered `REPEATED` with the first outcome and never acts again.
9. The locker itself caps commands (six a minute by default) and raises one `TAMPER` per burst, as a second line behind the server's cap.
10. `OPEN_FAILED` is an event kind the custody document does not name. It reports a door that was told to open and was not seen to.
11. A locker writes `HANDOVER` before it opens the door. If the lock then does not move, it follows with `OPEN_FAILED` and `PUT_BACK`.
12. The lock board reports whether the bolt moved. Without that, a jam and a failed door sensor look the same.
