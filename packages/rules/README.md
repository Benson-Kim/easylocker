# Shared rules

Pure rules that more than one runtime needs, written once in Python (`python/easylocker_rules`) and once in TypeScript (`src`). The JSON files in `vectors/` are the specification both must pass, and the firmware will run them too. Nothing here reads a clock, a random source, a database or a file.

## Vectors

Each file names one `rule` and lists cases of `name`, `input` and `expected`. Keys are snake case; the TypeScript suite converts them. Times are whole milliseconds since 1970 UTC. An expected value of `{"error": "INVALID_INPUT"}` means the caller broke the contract and the rule raises `InvalidRuleInputError`. A file with `"confidence": "unverified"` describes a format that has not been checked against an official source.

To change a rule, change its vector first, watch both suites fail, then change both implementations.

## What the caller must do

- **Tracking number:** pass a cryptographic random source, and rely on the unique index for collisions.
- **Handover code:** store the returned state durably before showing the result or opening a door, and run one verification at a time per device. Stop offering a grant once a revocation arrives. On a runtime without Web Crypto (React Native), pass an `HmacSha256` implementation.
- **Custody:** present events from one device in sequence order and hold back anything after a gap, because the hash chain cannot be checked across one. Fill `CustodyContext` under the parcel's row lock. Use `judgeEvent` on arrival and `rejudgePendingEvent` afterwards.

## Custody: where the document left a choice

`docs/domain/custody.md` is the source. These are the readings the vectors fix.

| Topic | Reading |
|---|---|
| Order of checks | 1, 2, 3, 4, 5, 9, 7, 8, 6, 10. Example D needs `GRANT_REUSED` on a parcel that is already delivered, so the grant checks come before the terminal check. The second half of a transfer often arrives after delivery, so the pair check does too |
| `PUT_BACK` | The only movement out of `DELIVERED`. Another device gives `WRONG_DEVICE`; outside the window gives `AFTER_TERMINAL` |
| Other half of a pair | Same `handover_id`, another device, and the same two holders. Also applies to `RETURN` |
| Re-checking a pending event | Runs only the parcel checks. The receipt checks were settled on arrival |
| Pending window | Counted from server receipt, and ends exactly at the limit |
| Revocation point | The recorded sequence itself is still accepted. A suspended or unpaired device gives `REVOKED_DEVICE` |
| Missing grant | `BAD_GRANT` wherever a code is required. Not required for `TRANSFER`, `RETURN`, `PUT_BACK`, `TAKE_CUSTODY`, or `COLLECT` at a location |
| Grant for a transfer | Needs a `TRANSFER` purpose, so a recipient's code cannot authorise one |
| Skew allowance | Applied to both ends of the grant's validity |
| `MANUAL` | Takes the rules of the movement its two holders describe, including the need for a code |
| `TAKE_CUSTODY` | Only an operations device may report it |
| Movements not in the event table | `QUARANTINED` as malformed, including rider to rider |
