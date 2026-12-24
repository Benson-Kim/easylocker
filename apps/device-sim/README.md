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

## Signed message format, version 1

`packages/rules/vectors/signed_event/` is the specification: `canonical_form.json`, `sign_ed25519.json`, `sign_p256.json` and `read_event.json`. This section says the same in words. A client is right when it passes the vectors.

**Event**

```
v, alg, key_id, device_id, sequence, kind, payload, occurred_at_ms, idempotency_key, prev_hash, signature
```

| Field | Form |
|---|---|
| `v` | `1`. A receiver refuses any other |
| `alg` | `ed25519` or `p256` |
| `key_id` | First 32 characters of the SHA-256 of the public key bytes, in hexadecimal |
| `sequence` | From 1, no gaps |
| `kind` | Capitals and underscores, at most 64 |
| `device_id`, `idempotency_key` | 1 to 200 characters |
| `prev_hash` | Hash of this device's previous event; 64 zeros for event 1 |
| `signature` | Exactly 128 characters of lower-case hexadecimal, for both algorithms |

- **Signed bytes:** the text `easylocker/device-event/v1`, one newline (0x0A), then every field but `signature` in canonical form.
- **Hash:** SHA-256 of the signed bytes. The signature is left out, because two valid P-256 signatures of one event differ.
- **`ed25519`:** RFC 8032 over the signed bytes. The public key is 32 bytes.
- **`p256`:** ECDSA with SHA-256 over the signed bytes. The signature is `r` then `s`, 32 bytes each, never DER. `s` must be at most half the group order; a signer whose hardware returns a higher one sends order minus `s`. The public key is the uncompressed point, 65 bytes starting with 04. A signer need not be deterministic, so compare a new P-256 signature by verifying it, not by its text.
- **The receiver** takes the algorithm and the key from the device's registration. An event that names another algorithm or key is a bad signature.

**Canonical form**

RFC 8785 with these limits, so that every language produces the same bytes:

1. Field names match `[a-z][a-z0-9_]*` and are sorted by byte. A repeated name is refused.
2. No spaces or line breaks between tokens. Lists keep their order.
3. Numbers are whole, from -(2^53 - 1) to 2^53 - 1, without a point or an exponent. `80.0` is refused.
4. Every field a kind defines is present. One without a value is `null`. A missing field is refused, because absent and `null` give different bytes.
5. Text is UTF-8 as given, with no normalisation. Half of a surrogate pair is refused. Only `"`, `\` and characters below 0x20 are escaped: `\b \f \n \r \t` in short form, the rest as `\u00` and two lower-case digits.
6. At most 16 levels of objects and lists, counting the outermost as one. A `payload` is level two.

An entry that breaks any of this is stored as it came and `QUARANTINED` as `MALFORMED`. It never stops the batch.

**Payloads**

Custody kinds have `parcel_id`, `leg_id`, `from_holder`, `to_holder`, `handover_id`, `grant_id`, `position`, `distance_to_place_m` and `evidence_refs`. `DEPOSIT` adds `door`, `PUT_BACK` adds `item_inside`, `TAKE_CUSTODY` adds `approver_ids` and `reason`, `MANUAL` adds `keyed_by`, `paper_code` and `stated_at_ms`. The schemas are in `payloads.py`.

**Batch and answer**

```
batch:  batch_id, device_id, sent_at_ms, events[]
answer: batch_id, device_id, acknowledged_through, conflict_at, device_status
```

**Other signed messages** carry the same `v`, `alg`, `key_id` and `signature` and differ only in the first line: `GrantBatch` (`easylocker/grant-batch/v1`) and `DeviceCommand` (`easylocker/device-command/v1`) from the platform, `CommandReply` (`easylocker/command-reply/v1`) from the device. Their fields are in `messages.py`. In the simulator lockers sign with `p256` and everything else with `ed25519`.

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
