# Device simulator

Phones, desks, lockers and operations devices that write correct signed event logs and, on request, precisely wrong ones. Everything runs in one process: no network, no database, no real clock. Test use only: its keys and random values come from a seed.

```
python -m device_sim list
python -m device_sim run example-a-shop-offline --seed 1 --out run.jsonl
python -m device_sim record apps/field/fixtures
```

The same scenario and seed always give the same bytes.

## Use it from a server test

`device_sim.transport.Link` is one method, `exchange(request) -> response`. Write an adapter that posts the `body` of a `SyncRequest` with its `signature` in the `Device-Signature` header, and returns a `BatchAck`. Then pass it to `SimulatedDevice.sync`. Wrap it in `FaultyLink` to add faults. A `LockerController` is itself a link from `DeviceCommand` to `CommandReply`.

`ReferenceServer` is a small in-memory server used to check the scenarios. It judges with `packages/rules` and is not a model for production code.

| Fault | Switch |
|---|---|
| Lost request, lost answer, delay, duplicate, reorder, offline, replayed message | `DropRequest`, `DropAnswer`, `Delay`, `Duplicate`, `Reorder`, `Offline`, `ReplayOldest` |
| Number skipped, clock moved, stored event changed or gone, key cloned, old copy restored | `SkipSequence`, `ShiftClock`, `TamperStoredEvent`, `LoseStoredEvent`, `clone_device`, `RestoreStorage` |
| Power lost around a write, revoked device goes on | `LosePower`, `KeepTalkingWhenRevoked` |
| Lock jams, door sensor fails, door opens by itself | `JamLock`, `FailDoorSensor`, `OpenUncommanded` |

Every fault has `fired`. Apply device and locker faults through `Stage.break_device` and `Stage.break_locker`, and a scenario fails when one of its faults did nothing. Link faults stack. `OnCalls`, `Always` and `Chance` decide when they fire.

## Signed message format, version 1

`packages/rules/vectors/signed_event/` is the specification: `canonical_form.json`, `sign_ed25519.json`, `sign_p256.json` and `read_event.json`. This section says the same in words. A client is right when it passes the vectors.

The private keys in `sign_ed25519.json` and `sign_p256.json` are public. Never pair either of them with any server. `ReferenceServer` refuses them unless it is created with `test_mode=True`, and a real server must refuse them always.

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

**Reserved for format 2:** `boot_count`, `uptime_ms` and `clock_trust`. They let the server order and date events from a device whose clock was wrong or stopped, but phones cannot supply them reliably, so format 1 leaves them out. Until then a receiver refuses an event that carries them.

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

Custody kinds have `parcel_id`, `leg_id`, `from_holder`, `to_holder`, `handover_id`, `grant_id`, `position_hash`, `distance_to_place_m` and `evidence_refs`. The position itself and its salt are in `positions` of the batch, outside the event, so that they can be deleted (`packages/rules/vectors/position`). The last release signs `position` in place of `position_hash`; the server still reads it. `DEPOSIT` adds `door`, `PUT_BACK` adds `item_inside`, `TAKE_CUSTODY` adds `approval_id` and `reason` (the server also reads the earlier form, with exactly two different `approver_ids` in place of `approval_id`), `MANUAL` adds `keyed_by`, `paper_code` and `stated_at_ms`. The schemas are in `payloads.py`.

**Batch and answer**

```
batch:  batch_id, device_id, sent_at_ms, events[]
answer: batch_id, device_id, acknowledged_through, conflict_at, device_status
```

**Other signed messages** carry the same `v`, `alg`, `key_id` and `signature` and differ only in the first line: `GrantBatch` (`easylocker/grant-batch/v1`) and `DeviceCommand` (`easylocker/device-command/v1`) from the platform, `CommandReply` (`easylocker/command-reply/v1`) from the device. Their fields are in `messages.py`. In the simulator lockers sign with `p256` and everything else with `ed25519`.

## Scenario output

One JSON object per line, in the order things happen: `scenario`, `settings` (every time limit the outcomes depend on), then `device`, `parcel`, `grant`, `grant_batch`, `grant_revoked`, `device_status`, `batch`, `command`, `command_answered`, `expected_command`, `gap_closed`, `pending_window_closed`, and at the end `expected_event` and `expected_parcel`.

`expected_event` gives the outcome of each arrival in `arrivals` and the lasting one in `final`. Outcomes use the names of the shared rule, plus `RECEIVED` for an event stored but waiting for a missing number. `confirmed` is true when the other holder's device reports the same hand-off; it changes the hand-off, not the outcome of this event, which stays `UNCONFIRMED` in `final`. `GAP_CLOSED`, `AFTER_GAP` and `STATED_TIME_SUSPECT` are not names of the shared rule. The reference server checks all of this. It has no unlock state machine, so `expected_command` is declared only.

Each `batch` line also has `request_signature`, over the batch as `requests.request_body` writes it.

## How a locker keeps custody through a power cut

An accepted code, its event and an open door session are stored as one record before the lock moves. The events that end a session are stored in one record with its end. At boot every open session is finished from the door and the occupancy sensor:

| Found at boot | Deposit | Pickup |
|---|---|---|
| Door open | `DOOR_OPENED`, session goes on | `DOOR_OPENED`, `HANDOVER`, session goes on |
| Shut, was seen open | `DOOR_CLOSED`, `DEPOSIT` | `DOOR_CLOSED`, and `PUT_BACK` if the item is inside |
| Shut, never seen open, item inside | `DEPOSIT` without door numbers | `OPEN_FAILED` |
| Shut, never seen open, empty | `OPEN_FAILED` | `HANDOVER` |
| Shut, never seen open, no occupancy sensor | `OPEN_FAILED`, `CONTENTS_UNKNOWN` | `OPEN_FAILED`, `CONTENTS_UNKNOWN` |

A command is answered `FAILED` only when the lock did not move. If the door may be open the answer is `UNKNOWN`, and the door query or the event found at boot, which names the command, settles it.

## Assumptions about the sync endpoint

1. `acknowledged_through` is the highest sequence up to which the server holds every event, whatever it decided about them.
2. `conflict_at` is the lowest sequence in the batch at which the server holds a different event. The device then stops and keeps its log. A hash of the last event held would not do: a restored device's later events have new numbers, so the server holds them and the hash matches, although the ones before were not kept.
3. A device moves its mark to the last event of a batch only when that batch was answered and every batch before it too. So no conflict is missed because an answer was lost.
4. Only a sender that is unknown or did not sign has its batch refused. An unreadable or foreign entry is quarantined. It takes the number that the sender's own numbering leaves open, or none if there is no hole.
5. Every request is signed by its sender with the event key, over `easylocker/device-request/v1`, a newline, `sync`, a newline and the body as sent (`requests.py`). A request for codes has the purpose `grants` in its place. A request with no signature or a wrong one is refused whole and stores nothing.
6. A quarantined event still takes its number. An event with a number already taken does not replace the first.
7. The answer carries the device's status. An honest device stops when it reads `REVOKED`, a conflict, or more acknowledged than it ever wrote. A device whose own storage is damaged stops too. A stopped device records nothing more and keeps its log.
8. After an unreadable event the next link cannot be checked, so the next event stands on its own signature.
9. Support may close a gap older than the alert time. The first event behind it is flagged `AFTER_GAP`, and a missing event that comes later is quarantined as `GAP_CLOSED` for review.
10. An event dated beyond the skew allowance never moves the device's effective time.
11. A paper entry is dated when it is keyed in and carries the paper's own time in `stated_at_ms`. That time is flagged when it is after receipt or more than seven days old.
12. Each device trusts its own platform signing key. A command names one device and one compartment and carries a nonce and an expiry. The nonce is stored before the door moves, and a repeat is answered `REPEATED` and never acts.
13. The locker caps unlocks at six a minute and raises one `TAMPER` per burst. Door queries have their own limit of sixty.
14. The lock board reports whether the bolt moved. Without that, a jam and a failed door sensor look the same.
15. `CODE_ACCEPTED`, `OPEN_FAILED` and `CONTENTS_UNKNOWN` are event kinds the custody document does not name yet.
