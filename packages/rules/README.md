# Shared rules

Pure rules that more than one runtime needs, written once in Python (`python/easylocker_rules`) and once in TypeScript (`src`). The JSON files in `vectors/` are the specification both must pass, and the firmware will run its share of them too. The rules read no clock, random source, database or file. `HandoverCodeChecker` is the one exception: it owns stored state, through a store and a clock you pass in.

## Vectors

`vector.schema.json` describes the format, and the TypeScript suite checks every file against it. Each file names one `rule` and lists cases of `name`, `input` and `expected`.

- Keys are snake case; the TypeScript suite converts them. Times are whole milliseconds since 1970 UTC.
- `runtimes` lists who must pass the file, and each suite runs only the files that name it. The firmware needs only `custody/`, `verifier/` and `signed_event/`.
- `signed_event/` fixes the bytes of a signed device event. `signed_event.py` holds the receiving side in Python: reading, hashing and verifying, never signing. The device simulator and the field app keep their own code, which signs too, and all of them run these vectors. The format is described in `apps/device-sim/README.md`. The private keys in `sign_ed25519.json` and `sign_p256.json` are public. Never pair either of them with any server.
- An expected value of `{"error": "INVALID_INPUT"}` means the caller broke the contract and the rule raises `InvalidRuleInputError`.
- A case with `"layer": "parse"` cannot be written in a typed runtime such as C. That runtime skips it and must refuse the same input while parsing.
- `"confidence": "unverified"` marks a format not confirmed by an official source.

To change a rule, change its vector first, watch both suites fail, then change both implementations.

## What the caller must do

**Tracking number**
- Pass a cryptographic random source, retry when the unique index reports a collision, and rate limit public lookup.
- `parse_tracking_number` reads a field that holds only the number. `find_tracking_number` reads what people paste, with the message around it. Bound the length of the text first.

**Handover code**
- Use `HandoverCodeChecker` on a device. It runs one check at a time and saves before giving the outcome. The plain functions leave both to you.
- Use `check` when the parcel is known, and `checkKeypad` when only a suffix and a code are typed.
- Losing the stored state gives fresh attempts and forgets used codes. Keep it, and the key, in hardware-backed storage where there is any. The server's single consumption is the real control.
- Keep a grant's record until the grant has expired, or a clock set back could reuse it.
- A clock that once ran ahead expires grants early, because the latest time seen wins. Correct `last_seen_ms` only from server time.
- Stop offering a grant once its revocation arrives.
- The device key is a random secret per device, never the signing key or anything derived from it.
- The rule accepts 4 to 10 digits. The issuer picks one length; six is a sensible start.
- A typed code is no protection against the releasing party, whose device holds the key and the verifier. Tell the recipient at once when a parcel is marked delivered.
- On a runtime without Web Crypto (React Native), pass an `HmacSha256` implementation.
- Never log a `CodeEntry`, a verifier or a device key.

**Visits in vain**
- `judge_visit` never says no to a rider for what is missing: `UNCLEAR` is for a person. Pass `null` for a distance nobody could measure, never 0.
- `waited_ms` comes from the phone's running time, not from its clock.
- `said_paid` is a payment claim of the recipient that the server or the phone recorded.

**Positions**
- An event holds `position_hash`, never the position. Position and salt travel beside the event in the batch and are kept apart from it, so that they can be deleted.
- Take 16 new random bytes for each event. A salt used twice lets somebody see that two events were at one place.
- `positionText` returns what is hashed, because each TypeScript runtime brings its own SHA-256. The value is the hash in lower-case hexadecimal.
- A position that does not match its hash counts as missing. It is no reason to refuse the event.

**Custody**
- Validate each payload before building the event, and pass `null` when it does not parse. Both languages take `1.0` as `1`, because JavaScript cannot tell them apart.
- Present one device's events in sequence order and hold back anything after a gap.
- `prev_hash_matches` compares with the stored event at `sequence - 1`. Comparing with the newest event would flag honest resends.
- `status_at_receipt` is the device's status when the event arrived, not when it is judged. Keep the receipt with a pending event and pass it again.
- Store the result of `effective_time_ms` with every event whose signature and chain check out, custody or not and whatever its outcome, and pass it as `previous_effective_at_ms` for the next one. It leaves out a time refused as `BAD_TIME`, and is `null` until the device has sent a usable time. For a payload that did not parse, carry the previous value forward.
- Run `judge_envelope` for events that are not custody events.
- Fill `CustodyContext` under the parcel's row lock. Look up `applied_handover` by `handover_id` and parcel. It is the event that was applied, never a later `DUPLICATE`. Its `kind` is the kind recorded on the event (`MANUAL` stays `MANUAL`, not the decision's `movement`), and its `reported_by` comes from the decision, so store both.
- Judge pending events again in server receipt order until none changes.
- On `DUPLICATE` with `CONFIRMS_PAIR`, mark the first event confirmed. On `DUPLICATE` without it, only acknowledge: an unconfirmed event stays unconfirmed. On `UNCONFIRMED`, start the alert timer.
- Fill `locked_at_ms` with the server time of the lock and `sent_to_device` for the device that reports the event, not for any other device that holds the grant.
- Pass the kind of the event's leg as `leg_kind`, or `null` when the event names no known leg.
- The rule does not judge: door events for `DEPOSIT`, the item being inside for `PUT_BACK`, the two approvers and reason for `TAKE_CUSTODY`, the signed booking for a drop-off, or payment.

**Signed events**
- Read each event of a batch with `read_event`. `None` means `MALFORMED`: keep it as it came.
- Take the algorithm and key from the registration and pass them as a `PublicKey`. Refuse one that `is_published`.
- Check that the event's `device_id` is the device's own. The signature check does not.
- `hash` leaves the signature out. Compare it, never the raw bytes, to tell a resend from a clash.

**Identifiers**
- `recognised: false` means warn, never refuse.
- A match does not prove that the number exists. Romanian birth dates in the future are accepted, and Kenyan registration numbers with leading zeros are kept as typed.

## Custody: readings the vectors fix

`docs/domain/custody.md` is the specification. Where it leaves room, the vectors settle it like this.

| Topic | Reading |
|---|---|
| Paper code | Stands in only where the movement itself needs no code. A keyed rider collection or rider-to-rider hand-off still needs the other party's code |
| `MANUAL` for another movement | `BAD_GRANT` even with a valid grant, judged with the grant checks. A wrong device, a bad time or an unknown parcel is reported first |
| Unknown parcel | `PENDING` straight after the time check. Its grant or paper code cannot be judged until the parcel exists |
| Holder before state | A handover that arrives before its collection is `PENDING`, also when the parcel is disputed or the leg is wrong. The state is judged once the holder matches |
| Locked grant | Refused from the moment the server recorded the lock. A code used earlier still applies, as a known risk, if the grant had been sent to the reporting device. The skew allowance is not added, so a doubtful case goes to support |
| Offline cap | Measured from the event's effective time to server receipt. Exactly at the cap is still in time |
| `CLOCK_SUSPECT` | Set when `occurred_at` is earlier than the effective time of the device's previous event. Added to any outcome after the envelope checks |
| Future time | Never moves the effective time forward, also when an earlier check refused the event or it is not a custody event |
| Device that speaks for both sides | Counts as the receiver. It cannot confirm a hand-off reported by itself or by another device of a holder it speaks for |
| Bound rider | Must be one of the event's two holders |
| `PUT_BACK` on another device, to another holder or too late | `AFTER_TERMINAL` |
| Reused sequence number | Reason `SEQUENCE_REUSED` |
| `RETURN` off a return leg | `WRONG_STATE`, also when the event names no known leg. A `MANUAL` event on a return leg is judged as a `RETURN` |
| Same event from another device | The kinds must match. A `MANUAL` event does not name its movement, so it matches the kind the other device recorded, and the reverse |
| Same event from the same device | Not a repeat. It gets a new sequence number only through a fault, so it goes through the remaining checks |
| Code spent twice under one `handover_id` | `HANDOVER` and `RETURN_HANDOVER` are never a repeat. The second is `GRANT_REUSED`, as in worked example D, because support must see a code used at two devices |

## Open question

A correct code entered again returns `ALREADY_USED`, and so does a wrong one. If a door jams after acceptance, the customer cannot prove themselves again on that device. The locker flow must decide how to release the parcel.
