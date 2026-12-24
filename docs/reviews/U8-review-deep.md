# U8 device and locker simulator: deep independent review

Reviewed: branch `feat/p32-device-sim`, commit `466fb47`. Date: 2026-12-24.
Paths are under `apps/device-sim/device_sim/` unless stated. "Reproduced" means a probe against an unmodified copy of the commit gave the stated result.

## Verdict

**Merge after fixes.** Signing, chaining, seeding, link faults and the declared outcomes are sound. A verifier written without sight of the code agreed with every signature, hash, answer, outcome, reason and final parcel. Three things are wrong enough to teach the server and the firmware bad habits: the locker loses custody events around a power cut, the wire format cannot carry the key type most lockers will use, and a restored device loses events while believing they are safe.

| When | Findings |
|---|---|
| Before merge | H1, H4, H5, M1 to M4 |
| Before the field app, firmware or server copies the format | H2, H3, M5, M6, and the rules in section 5 |
| With the first locker work | M7 to M10, section 6 |

| Attribute | Rating | Main weakness |
|---|---|---|
| Integrity | 6/10 | Closing custody events are not finished after a reboot |
| Reliability of the instrument | 7/10 | Some faults can silently do nothing; some rule outcomes are never exercised |
| Extensibility of the format | 4/10 | No version, algorithm or key field |
| Maintainability | 8/10 | Small modules, clear names; one file to port after the merge |

## 1. High findings

### H1. A power cut can lose the `DEPOSIT` or `PUT_BACK` for good
`locker.py:203-221` (`_door_closed`), `:253-269` (`_poll_doors`), `:271-300` (`_interrupted_pickups`, `_close_interrupted`). Reproduced by cutting power at every write of a deposit, a pickup, a jam and a door shut on the parcel.

| Cut | Log afterwards | Server says | Truth |
|---|---|---|---|
| After `DOOR_CLOSED`, before `DEPOSIT` | `DOOR_OPENED`, `DOOR_CLOSED` | `IN_TRANSIT`, rider | In the locker |
| After the lock moved, before `DOOR_OPENED` (deposit) | `DOOR_OPENED` (`FOUND_AT_BOOT`, no grant), `DOOR_CLOSED` | `IN_TRANSIT`, rider | In the locker |
| After `OPEN_FAILED`, before `PUT_BACK` | `HANDOVER`, `OPEN_FAILED` | `DELIVERED` | In the locker |
| After `DOOR_CLOSED` (occupied), before `PUT_BACK` | `HANDOVER`, `DOOR_OPENED`, `DOOR_CLOSED` | `DELIVERED` | In the locker |
| After `HANDOVER`, before the lock moves, no occupancy sensor | `HANDOVER`, `OPEN_FAILED` (`POWER_LOST`) | `DELIVERED` | In the locker |

The code is spent each time, so nobody can open the door again. The recovery treats any door event as the end of the story. The existing tests cut power at only a few chosen points.

**Fix.** Store one durable session per door (grant, stage reached) before the lock is pulsed, and close it with the custody event. At boot, finish every open session from the log and the door reading. With no occupancy sensor, report "contents unknown" for a person to resolve; do not leave `DELIVERED` standing.
**Test.** Cut before, during and after every write of the four flows, with and without a sensor. After reboot the last custody event must match the box, or an explicit unknown must be on record.

### H2. The signed form has no version field, algorithm or key id
`wire.py:25-35`, README "Wire shapes". The only version is inside the domain string, which is not sent. Nothing says Ed25519. The dossier (3.2) lists the ATECC608B, Trust M and SLB 9672 as P-256 only, and item 22 of its section 14 asks for `alg`, `key_id`, boot count, time since boot and clock trust.

**Fix, before a second runtime exists.**
- Add `format`, `alg`, `key_id`, `boot_count`, `uptime_ms` and `clock_trust` to the signed fields, and send `format`.
- Accept `Ed25519` and `ES256`. The server takes the algorithm from the registered key and refuses an event that names another one. It never picks the verifier from the message.
- `ES256`: SHA-256 over the same bytes; signature is `r` then `s`, 32 bytes each, low `s` only, never DER.
- Keep the signature out of the event hash. That is already right, and P-256 needs it because two signatures of one event differ.
- The simulator signs P-256 deterministically (RFC 6979) so the same seed still gives the same bytes.

**Test.** Shared vectors for both algorithms: body, exact bytes in hexadecimal, hash, public key, signature. Refuse a swapped `alg`, a high `s`, a DER signature and an unknown `format`.

### H3. The canonical form is not tight enough for TypeScript and C
`encoding.py:22-28`, `payloads.py`, README line on RFC 8785. Reproduced against a Node serializer.

| Point | Today | Consequence |
|---|---|---|
| Key order | Python sorts by code point; RFC 8785 sorts by UTF-16 unit | Different bytes for keys outside the basic plane |
| Integers | No upper limit; 2^53+1 parses | JavaScript signs a rounded number |
| Absent or `null` | `grant_id`, `position`, `distance_to_place_m` and `evidence_refs` may be absent or `null`; both parse, with different hashes | Two correct devices hash one fact differently; README does not say which to send |
| Text | No normalisation rule; a lone surrogate raises `UnicodeEncodeError` | Undefined on two other runtimes |
| Signature text | Upper case and embedded spaces are accepted (`signing.py:21`) | README says lower case only |
| Fractions | `80.0` in a payload raises `TypeError` out of `accepts` and `parse_payload` | The reference server crashes on a poison event instead of quarantining it (I06) |

**Fix.** Sign the exact bytes sent. The event travels as a text field `body` plus `signature`; signature and hash cover the domain line plus the bytes of `body` as received. The receiver verifies first, then parses, and C needs no canonical serializer. Also state the producer rules: ASCII keys in a fixed order, integers within ±(2^53-1), every field present with `null` for none, valid UTF-8 without normalisation, duplicate keys refused. If the owner prefers canonical JSON, the same rules become mandatory and need vectors.
**Test.** Vectors in `packages/rules/vectors/` run by Python and TypeScript now and by C later: a non-ASCII name, both integer limits, `null` fields, control characters. Fractions, duplicate keys and 2^53 must be `QUARANTINED`, not raise.

### H4. A device restored from an old copy loses events and is told they are safe
`device.py:234-241`, README assumption 5. Reproduced: six events synced, storage restored to event 3, four hand-offs recorded offline, then sync. `sync` returned `True`, the device did not stop, nothing was left to send. The server had quarantined all four (`SEQUENCE_REUSED`, then `BROKEN_CHAIN` three times) and no parcel moved. The "server knows more" check works only while the copy is still behind.

**Fix.** Add `acknowledged_hash`, the hash of the event held at `acknowledged_through`. A device whose own event there differs stops, keeps its log and raises an alarm. Add a `RestoreStorage` fault.
**Test.** The sequence above ends with the device stopped and four events still marked unsent.

### H5. The locker answers `FAILED` when the door may be open
`locker.py:97-101`, `commands.py:63`. Two reproduced cases:
- Lock moved, door sensor silent: `FAILED`, `DOOR_NOT_SEEN_OPEN`. The scenario `sensor-failed` itself expects `OUTCOME_UNKNOWN`, so the reply and the declared states disagree.
- Power lost after the pulse, same command sent again: `REPEATED`, first outcome `FAILED`, `INTERRUPTED`, while the door reads `OPEN`. The boot event carries no `command_id`, so the server cannot link the open door to the command.

`state-machines.md` section 12 allows `FAILED` only when the lock did not move, and the dossier (2.6) says never to call an unknown outcome "failed".

**Fix.** Add reply outcome `UNKNOWN` for both; keep `FAILED` for `LOCK_DID_NOT_MOVE`. Put the `command_id` in the boot event.
**Test.** One per row of the dossier table that this model can show, asserting the reply and the state together.

## 2. Medium and low findings

**M1. The merge breaks the reference server.** After merging, `effective_time_ms` has a new signature and `AppliedHandover` needs `kind`: six type errors, all in `reference_server.py:264-300`, and the tests cannot load. I ported it in a copy; see section 4. *Fix:* the three edits listed there, in the merge itself.

**M2. No scenario reaches `BAD_GRANT`, `AFTER_TERMINAL`, `WRONG_STATE` or the custody reason `WRONG_DEVICE`,** and none sends `RETURN`, `RETURN_HANDOVER`, `TAKE_CUSTODY` or a rider-to-rider hand-off. A server that ignores checks 5, 9, 11 and 13 passes everything. *Fix:* one scenario per missing reason and kind, plus the new rule behaviour (repeat by the same holder, `MANUAL` pairing). *Test:* the set of reasons across all scenarios equals the shared rule's set.

**M3. The final outcome hides a confirmation.** In `example-a-shop-offline` the rider's event ends as `UNCONFIRMED`, though check 8 says it becomes confirmed. A correct server test would look wrong. *Fix:* add `confirmed` to `expected_event`, or define `final` as the original decision and state confirmation separately.

**M4. Faults that silently do nothing.** `TamperStoredEvent(99)` on a shorter log changes nothing and raises nothing (`event_log.py:71`). A pending `SkipSequence` is lost on reboot. A trigger or power cut that is never reached also passes quietly. *Fix:* raise when the target is absent; expose `fired` on every fault and have `Stage` report faults that never fired.

**M5. Two network and storage faults are missing.**
- *Request lost without the sender knowing.* `Offline` tells the sender; `DropAnswer` delivers. Neither leaves an unsent request with an unknown outcome.
- *Event lost.* `SkipSequence` produces a numbering bug: event 4 links to event 2. A lost or withheld event 3 leaves 4 linked to 3, which shows as `GAP` plus `BROKEN_CHAIN`. Servers will meet the second kind.

*Fix:* `DropRequest` and `LoseStoredEvent`.

**M6. One foreign event blocks a device for ever.** Assumption 2 refuses the whole batch, and the device resends the same batch each time (reproduced, `reference_server.py:187-188`). That breaks I06. *Fix:* section 5.

**M7. Damage in the middle of the log is cut off silently.** `journal.py:109-115` drops everything after the first bad line, not only a torn tail. Reproduced: five events, one flipped bit in the first, then one event left and number 2 used again, with no alarm. *Fix:* truncate only an incomplete last record. Otherwise keep the bytes, stop and raise an alarm (dossier 3.5).

**M8. Door queries count against the unlock cap** (`commands.py:58-63`). After six unlocks, `REPORT_DOOR` is `RATE_CAPPED`, so the query that resolves `OUTCOME_UNKNOWN` fails exactly when it is needed. *Fix:* cap unlocks only; give queries their own limit.

**M9. A deposit with a silent door sensor leaves no custody event.** Only `OPEN_FAILED` is logged while the parcel is inside. *Fix:* use the H1 session and end in "contents unknown".

**M10. A code can be spent with no event behind it.** `grants.py` stores the code as used in one write, `device.py:184-206` stores the event in another. A cut between them answers `ALREADY_USED` for ever. *Fix:* one journal record holding both. *Test:* a cut at every write leaves the code usable or the event stored.

**Low**
- L1. A wrong code typed while a device clock is 30 days ahead makes every later code `EXPIRED` after the clock is corrected (reproduced). The cause is `last_seen_ms` in the shared rule, so it belongs to `packages/rules`.
- L2. `CLOCK_SUSPECT` is never set on non-custody events, so a clock set back between heartbeats raises nothing (C22).
- L3. The skew, dispute and pending settings are not in the scenario output. The blind verifier had to guess them. Add a `settings` line.
- L4. README sends readers to `payloads.py` and `messages.py` for field lists. A TypeScript or C author needs a schema file.
- L5. The command gate rewrites every nonce on each command and never drops expired ones. Harmless here; firmware must not copy it.
- L6. `paper_code` is written in clear in events and scenario files. Send a keyed digest, or the code only in transit and strip it before storage.

## 3. Independent verification

I had already read `signing.py` and `wire.py` when I reached this step, so a separate agent wrote the verifier in Node. It saw only the README, `custody.md`, `state-machines.md` and the 37 outputs (seed 1).

| Check | Result |
|---|---|
| Event hashes | 374 of 374 |
| Event signatures | 374 of 374 as expected (one deliberately bad) |
| Chain links | 365 of 366; the other is the declared `BROKEN_CHAIN` |
| Batch answers | 62 of 62 |
| Grant batches, commands, replies | 17, 24 and 24, all as expected |
| Outcome and reason, all arrivals | All agree |
| Flags | 14 of 367 events differ |
| Final parcels | 50 of 50 |

The 14: thirteen are one ambiguous sentence. `custody.md` section 5 flags an `occurred_at` "earlier than the previous event's"; the shared rule compares with the previous *effective* time. The rule is the better reading (a refused future time should not make the next honest event suspect), so correct the document. The fourteenth is M3.

## 4. Faults, and what to update after merging

| Fault | Exact defect only | Seeded | Notes |
|---|---|---|---|
| `DropAnswer`, `Delay`, `Duplicate`, `Reorder`, `Offline`, `ReplayOldest` | Yes | By trigger | Compose in the order given |
| `SkipSequence` | Yes, but see M5 | Not random | Lost on reboot |
| `ShiftClock` | Yes | Not random | |
| `TamperStoredEvent` | Bad signature plus the next link | Not random | No next-link break when the last event is altered before more are written |
| `clone_device` | Yes | Yes | Clone that catches up is H4 |
| `LosePower` | Yes | Yes | Counts every journal write, not only events |
| `KeepTalkingWhenRevoked`, `JamLock`, `FailDoorSensor`, `OpenUncommanded` | Yes | Not random | Sensor can only fail as "closed" |

Stacked link faults with random triggers replay byte for byte and lose nothing (12 seeds in the suite). Stacking a link fault with power loss is not tested.

After merging the current rules, in `reference_server.py`:
1. `_judge`: call `effective_time_ms(occurred_at_ms, receipt, clock_skew_ms)`, drop the local `ahead` test, allow `None`.
2. `_apply`: same call for the delivery time.
3. `AppliedHandover`: pass `event.kind`, the recorded kind.

With those edits all 368 tests and the strict type check pass, and all 37 scenarios give identical bytes for seed 1 and no mismatch for three seeds. So no declared outcome changes. It also means no scenario exercises the changed rules (M2). The branch merges without text conflicts.

**Durability claims**

| Claim | Result |
|---|---|
| A reported event survives any cut during a write | Holds, including every torn length |
| No sequence reused after a cut | Holds for a torn tail; fails for M7 and H4 |
| Resume after lost answers | Holds |
| A gap that never fills | Holds later events as `RECEIVED` for ever; no way out (section 5) |

## 5. Assumptions and document gaps

| # | README assumption | Decision |
|---|---|---|
| 1 | Acknowledged through | Accept, and add `acknowledged_hash` (H4) |
| 2 | Refuse a whole foreign batch | Change. Refuse whole only for an unknown device. Quarantine a foreign event under the sender's next number. A batch that cannot be read is answered with the position of the bad entry |
| 3 | Batches unsigned | Accept, with an authenticated connection |
| 4 | Quarantined event takes its number | Accept. Write it into `custody.md` |
| 5 | Status in the answer; stop when behind | Accept with H4. A stopped device must keep its log and still upload it for review |
| 6 | Future time never moves effective time | Accept; now in the shared rule. Also flag the device `CLOCK_SUSPECT` and alert |
| 7 | Own platform key per device, nonce, expiry | Accept. Add `key_id` so the key can be changed |
| 8 | Nonce stored first | Accept, with outcome `UNKNOWN` until settled (H5) |
| 9 | Local command cap | Accept for unlocks only (M8) |
| 10 | `OPEN_FAILED` | Accept, and add it to `custody.md` section 3 with its three reasons |
| 11 | `HANDOVER` before the door opens | Change, below |
| 12 | Bolt reported apart from the door | Accept; the dossier (2.6) requires both switches |

**`HANDOVER` before the door.** Log a non-custody `CODE_ACCEPTED` (grant, door) before the pulse. Write `HANDOVER` when the door is seen open, or at boot once the session is resolved. This still satisfies "writes the event durably before it opens a door", matches the dossier's log order (3.5), and stops a jam from sending "delivered" and turning into a dispute. A jam then ends as `OPEN_FAILED` and the grant can be released for another try.

**A number that never comes.** After `custody.gap_alert_hours`, support may close the gap with a recorded decision naming the device, the missing numbers and a reason. The server then judges the later events. The first one after the gap is accepted without a link check and flagged `AFTER_GAP`. If the missing event arrives later, it is kept and sent to review. Never skip automatically.

**One bad signature damages the next event** (gap 5). If the event at `sequence - 1` was itself quarantined for its signature, judge the next one on its own signature and flag the device. The link cannot be checked, and refusing an authentic event breaks I06.

**Paper entries flagged `CLOCK_SUSPECT`** (gap 3). Compare the clock only on time the device measured. Give `MANUAL` a separate `stated_at_ms` from the paper and keep `occurred_at_ms` as the time of keying. Flag a stated time in the future or older than a setting.

| Other gap | Rule |
|---|---|
| Signature scheme (1) | H2 |
| Code spent after a jam or a cut (10) | `CODE_ACCEPTED` plus one retry inside the same session |
| `MANUAL` fields (9) | Add `keyed_by` to section 4; store no clear paper code (L6) |
| Old check numbers in `state-machines.md` section 3 (12) | Correct the document |

## 6. Locker model against dossier section 14

| State | Items |
|---|---|
| Modelled | 17, 25 |
| Partly | 2 (cloud link only), 11 (no bulk form exists), 12 (two tries, no rest), 13 (one switch, fails closed only), 15 (permanent jam only), 16 (left open only), 18 (4 of 11 rows), 20 (H1), 21 (torn tail only), 22 (no `alg`, `key_id`, boot count or clock trust), 23 (shifts only), 28 (battery level, no 40% rule), 31 (offline only), 32 (mains in heartbeat, no last message), 33 (no full queue), 35 (absent sensor only) |
| Missing | 1, 3 to 10, 14, 19, 24, 26, 27, 29, 30, 34, 36 |

Needed for the first locker work, in order: 18 with 13 (second switch, inverted and stuck), 20 and 21, 22, 12 and 15, 28 (refuse deposits at 40%), 35, 33. Items 1 to 10 and 14 belong in a separate lock-board simulator behind the driver port, needed when the driver starts. Items 24, 26, 27, 29, 30 and 36 can wait for firmware.

## 7. Dependency

`cryptography` 51.0.1 brings `cffi` 2.1.1 and `pycparser` 3.11. Needed: Python's standard library has no Ed25519 or P-256 signing. All three are exact and hashed (62, 100 and 2 hashes), and `make install` uses `--require-hashes`. Local packages install by path with `--no-deps`, so their names are never looked up on a public index. Licences are permissive. Installed versions match the lock. When the server verifies events, move it to the runtime requirements. **Not checked:** that these are the latest stable releases or free of advisories, because the review had no network.

## 8. Mutation check

26 changes, one at a time, on the ported copy, stopping at the first failing test. An unchanged control passed. **20 killed, 6 survived.**

Killed: domain line, key order and text encoding of the signed bytes; `occurred_at_ms`, `prev_hash` and `idempotency_key` left out of the signature; every signature accepted; link always to the first hash; skip not cleared; same key written twice; torn tail kept; lost answer, reorder, replay and tamper faults; server chain check; reused number read as a resend; "server knows more" ignored; nonce not stored first; old grant batch accepted.

| Survivor | Meaning | Test to add |
|---|---|---|
| Journal checksum ignored | Nothing tests damage inside a complete record | Flip one byte in a stored line, with M7 |
| `MID_WRITE` keeps no bytes | The half-write fault could turn into "before write" unnoticed | Assert that storage grew by part of a record |
| Acknowledgement may go back | A late, lower answer would cause resends | Deliver an old answer after a newer one |
| `SkipSequence` ignores `count` | Only a count of 1 is tested | Skip 3 |
| `Delay` exactly at the timeout | Boundary not pinned | `by_ms` equal to `timeout_ms` |
| Event remembered before it is stored | Harmless today, because power loss blocks the device until it reloads | Read the log after the cut and before the reboot |

## 9. Strengths to keep

- `Link` with separate "never left" and "no answer" errors makes uncertainty explicit.
- The event hash leaves the signature out.
- `SeededEntropy.child` keeps one random stream from disturbing another.
- `Stage.mismatches` fails on undeclared outcomes as well as wrong ones.
- `DeviceCommand` has no form that opens several doors, and the nonce is stored before the lock moves.

## 10. What I ran and did not check

| Check | Result |
|---|---|
| Simulator tests on the commit | 368 passed |
| Same with current rules, unported | Fails to load, six type errors |
| Same with current rules, ported in a copy | 368 passed, types, lint and format clean |
| All scenarios, three seeds, both rule versions | No mismatch |
| Power cut before and after every write, four flows, two sensor settings | H1 |
| Independent verifier | Section 3 |

Not checked: the full `make check` and the other apps' tests; a real server, since none exists; TypeScript or C implementations beyond a small Node serializer; a second power cut during recovery; the simulator's `expected_command` states against the unlock machine on its own branch; dependency freshness. All work was done in a private copy; the branch and the main checkout were not changed apart from this file.
