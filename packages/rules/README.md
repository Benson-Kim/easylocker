# Shared rules

Pure rules that more than one runtime needs, written once in Python (`python/easylocker_rules`) and once in TypeScript (`src`). The JSON files in `vectors/` are the specification both must pass, and the firmware will run its share of them too. The rules read no clock, random source, database or file. `HandoverCodeChecker` is the one exception: it owns stored state, through a store and a clock you pass in.

## Vectors

`vector.schema.json` describes the format, and the TypeScript suite checks every file against it. Each file names one `rule` and lists cases of `name`, `input` and `expected`.

- Keys are snake case; the TypeScript suite converts them. Times are whole milliseconds since 1970 UTC.
- `runtimes` lists who must pass the file. The firmware needs only `custody/` and `verifier/`.
- An expected value of `{"error": "INVALID_INPUT"}` means the caller broke the contract and the rule raises `InvalidRuleInputError`.
- A case with `"layer": "parse"` cannot be written in a typed runtime such as C. That runtime skips it and must refuse the same input while parsing.
- `"confidence": "unverified"` marks a format not confirmed by an official source.

To change a rule, change its vector first, watch both suites fail, then change both implementations.

## What the caller must do

**Tracking number**
- Pass a cryptographic random source, retry when the unique index reports a collision, and rate limit public lookup.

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

**Custody**
- Validate each payload before building the event, and pass `null` when it does not parse. Both languages take `1.0` as `1`, because JavaScript cannot tell them apart.
- Present one device's events in sequence order and hold back anything after a gap.
- `prev_hash_matches` compares with the stored event at `sequence - 1`. Comparing with the newest event would flag honest resends.
- `status_at_receipt` is the device's status when the event arrived, not when it is judged. Keep the receipt with a pending event and pass it again.
- Store `effective_time_ms` with every event, custody or not. Run `judge_envelope` for events that are not custody events.
- Fill `CustodyContext` under the parcel's row lock. Look up `applied_handover` by `handover_id` and parcel, and store the decision's `reported_by` with each applied event.
- Judge pending events again in server receipt order until none changes.
- On `CONFIRMS_PAIR`, mark the first event confirmed. On `UNCONFIRMED`, start the alert timer.
- Pass the kind of the event's leg as `leg_kind`, or `null` when the event names no known leg.
- The rule does not judge: door events for `DEPOSIT`, the item being inside for `PUT_BACK`, the two approvers and reason for `TAKE_CUSTODY`, the signed booking for a drop-off, or payment.

**Identifiers**
- `recognised: false` means warn, never refuse.
- A match does not prove that the number exists. Romanian birth dates in the future are accepted, and Kenyan registration numbers with leading zeros are kept as typed.

## Custody: readings the vectors fix

`docs/domain/custody.md` is the specification. Where it leaves room, the vectors settle it like this.

| Topic | Reading |
|---|---|
| Paper code | Stands in only where the movement itself needs no code. A `MANUAL` handover to a recipient still needs the recipient's code, because a handover without one can never read as delivered |
| Unknown parcel | `PENDING` straight after the time check. Its grant or paper code cannot be judged until the parcel exists |
| Offline cap | Measured from the event's effective time to server receipt. Exactly at the cap is still in time |
| `CLOCK_SUSPECT` | Set when `occurred_at` is earlier than the effective time of the device's previous event. Added to any outcome after the envelope checks |
| Device that speaks for both sides | Counts as the receiver, and cannot confirm itself |
| Bound rider | Must be one of the event's two holders |
| `PUT_BACK` on another device, to another holder or too late | `AFTER_TERMINAL` |
| Reused sequence number | Reason `SEQUENCE_REUSED` |
| `RETURN` off a return leg | `WRONG_STATE`, also when the event names no known leg. A `MANUAL` event on a return leg is judged as a `RETURN` |
| Pair of `TRANSFER` and `RETURN` | The kinds are not compared, because a keyed event may name either |

## Open question

A correct code entered again returns `ALREADY_USED`, and so does a wrong one. If a door jams after acceptance, the customer cannot prove themselves again on that device. The locker flow must decide how to release the parcel.
