# U3 shared rules: deep independent review

Reviewed: branch `feat/p08-rules`, commit 44623d0, against `docs/implementation-plan`. Date: 2026-12-24.
Paths are relative to `packages/rules/`. "py" is `python/easylocker_rules/`, "ts" is `src/`.

## Verdict

**Merge after fixes.** The two implementations agree, the code is small and pure, and the vectors fail both suites when changed. The problems are in the shapes, not the arithmetic. Five should be fixed before merge, because every later unit would build on them:

1. The code verifier cannot serve a keypad, and its state mixes two scopes (H1).
2. An unrecognised parcel state is treated as "not finished" and the event applies (H2).
3. A rider's phone can claim a locker deposit alone, and the locker's own record then becomes a false conflict (H3).
4. The custody rule cannot process the other events a device logs, and cannot see a reused sequence number (H4).
5. Kenyan business identifiers refuse valid sole traders and unknown registration numbers (H5).

Owner decisions 14 to 17 do not block the merge if the interface changes in H4 and M1 are made now. They do block the custody applier (P18).

`make check` in the worktree: **passes**. 272 Python tests, 269 TypeScript tests; format, lint, types and import rules clean.

## Findings

### High

**H1. The verifier takes one known grant, but a keypad only has a suffix and a code.** py `handover_code.py:49-51, 89-102`; ts `handoverCode.ts` `VerifierState`, `verifyHandoverCode`

P34 and P45 say the customer types a phone suffix and a code. Nothing says which parcel. The firmware must therefore try every armed grant, and each miss returns `failed_attempts + 1`.

`VerifierState` also mixes scopes. `used_grant_ids` is for the whole device, while `failed_attempts` is compared with one grant's `attempt_limit`. Nothing says that the counter must be stored per grant.

- Reproduced: with one state object and three armed grants (limit 5), **two** wrong entries lock the device, and the next customer's correct code returns `LOCKED`.
- Storing the counter per grant does not solve it: five wrong entries by anyone lock every parcel in the locker.

Fix:
- Make the state per grant: `GrantUse(failed_attempts, used)`.
- Add a second function that takes all live grants and one entry, and returns the matching grant or none. A miss charges a keypad counter, not every grant.
- Add vectors for: match among several, no match, one expired grant among live ones, keypad locked.

**H2. An unknown parcel state fails open.** py `custody.py:159, 293`; ts `custody.ts:62, 236`

`Parcel.state` is a plain string checked only against the terminal set. Reproduced: `"delivered"` and `"TYPO"` both return `APPLY` for a transfer of a delivered parcel. The risk is real because `model.md` writes several enumerations in lower case (device status, grant purpose, exception kind), while the rule uses upper case.

Fix: declare a `ParcelState` type with every state in `state-machines.md` section 1, raise `InvalidRuleInputError` for anything else, and add a vector for each. Settle one spelling for stored values before P17.

**H3. A rider's phone can report a locker deposit alone.** py `custody.py:135-138, 262-267`; ts `custody.ts:189`

`custody.md` section 3 says a deposit is proved by the code on the keypad plus door events from the controller. The rule accepts it from either side.

- Reproduced: `DEPOSIT` from the rider's phone returns `APPLY`, with no door event.
- Reproduced: when the controller's own `DEPOSIT` then arrives with the same `handover_id`, it returns `PENDING`, and would become a false `NOT_HOLDER` after 48 hours. The pair check covers only `TRANSFER` and `RETURN`.

This is not in the implementer's list. Fix: let each movement name the side that may report it, with `DEPOSIT` receiver-only. Add both cases as vectors.

**H4. Envelope checks are welded to the custody checks.** py `custody.py:142-149, 230-244`; ts `judgeEvent`

- Checks 1 to 4 apply to every device event, but `DOOR_OPENED` passed to `judge_event` returns `QUARANTINED: MALFORMED` (reproduced). The sync unit would have to reimplement checks 2 to 4 for door events, heartbeats and failed attempts.
- `sequence_seen` is a yes/no, so a different event reusing a number is indistinguishable from a resend. It is dropped as `DUPLICATE` (finding 16).

Fix:
- Expose `judge_envelope(receipt, device)` and have `judge_event` call it.
- Replace `sequence_seen: bool` with `sequence_status: NEW | SAME_EVENT | DIFFERENT_EVENT`. The outcome for the third value is decision 16 below.

**H5. Kenyan business identifiers contradict the research.** py `identifiers.py:14, 78-81`; ts `identifiers.ts:7, 62-67`

- A business with an `A` PIN is refused. Sole traders hold `A` PINs, and they are the most likely first sellers.
- An unknown registration shape returns `null`, the same as "invalid". The dossier says to store it and warn, never reject.
- A sole trader registered as an individual cannot supply a business name number: the call raises an error.

Fix: accept `^[AP][0-9]{9}[A-Z]$` for a business. For registration numbers, return the capitalised text plus a `recognised` flag, with a length limit of about 30. This changes the return type, so do it before P09 uses it.

### Medium

**M1. The decision does not say which movement was judged.** py `custody.py:223-227`; ts `custody.ts:101`

For a `MANUAL` event the rule works out the real movement and then discards it. The applier needs it to choose the next parcel state, so it would have to copy the movement table. Fix: add `movement` to `Decision`.

**M2. No way to ask what a movement needs.** py `custody.py:54` (private table); ts `custody.ts:138`

The field app must know, before recording anything, whether a hand-off is allowed and whether to ask for a code. Today it would have to submit a made-up receipt to `judgeEvent` and interpret the refusal. Fix: export `credential_for(from_kind, to_kind)`, returning the purpose, whether it is required, and which side reports.

**M3. `MANUAL` applies without the printed paper code.** py `custody.py:98-109`

Section 3 makes the manifest's per-parcel code the credential for `MANUAL`. The rule has no input for it. Reproduced: a keyed receipt with no code returns `APPLY`. Finding 13 does not say this. Fix: add `paper_code_valid` to the context, and return `BAD_GRANT` when a `MANUAL` event has neither a grant nor a valid paper code.

**M4. A grant bound to one rider is not enforced.** py `custody.py:165-184`

`access_grant.bound_rider_profile_id` exists in `model.md`, but `Grant` has no such field and the README does not mention it. Rider Y can use rider X's collect code on their own phone and the rule applies it. Fix: add the field and check it, or state in the README that the applier must.

**M5. Two receipt fields are easy to fill in wrongly.** py `custody.py:142-149`

- `prev_hash_matches` must compare with the stored event at `sequence - 1`. If the applier compares with the newest event, every ordinary resend becomes `BROKEN_CHAIN` and flags an honest device (reproduced), because check 2 runs before check 3.
- `device.status` must be the status **when the event was received**. An event held behind a gap may be judged after the device is revoked.

Fix: document both, and rename the second to `status_at_receipt`.

**M6. Vectors leave important cases unproved.** See the mutation table. The ones to close first:
- a device at shop X reporting for shop Y;
- a hash-chain failure on a sequence already seen;
- phone ranges beyond `071` and `011`;
- the pair check with a different `handover_id` or a different `from_holder`;
- `RETURN` and `RETURN_HANDOVER` from a rider; `TAKE_CUSTODY` from a seller;
- `MANUAL` for collect, deposit and return.

**M7. A third runtime can read the vectors, but not run all of them as written.**

What works: plain JSON, one rule per file, integer milliseconds, hexadecimal keys, and the exact HMAC message layout.

What does not:
- No schema and no format version. The meaning of `{"error": "INVALID_INPUT"}` lives only in the README.
- Some cases cannot be expressed in C types: event kind `TELEPORT`, a side of `1.5` mm, a missing event.
- Nothing says which rules the firmware must run. It needs the verifier and custody rules, not Romanian tax ids.

Fix: add a JSON Schema checked in `make check`, plus a `runtimes` list in each file. Mark parse-layer cases so a typed runtime can skip them knowingly.

**M8. The injected HMAC type rejects ordinary React Native functions.** ts `handoverCode.ts:3-4`

`Bytes` is `Uint8Array<ArrayBuffer>`. A native function returning plain `Uint8Array` does not compile under the field app's own `tsconfig` (reproduced, TS2322). Fix: accept and return `Uint8Array`, and copy inside `webCryptoHmacSha256`.

### Low

- **L1.** A correct code after use returns `ALREADY_USED`, and so does a wrong one. If a locker door jams after acceptance, the customer cannot prove themselves again. P34 needs an answer; it affects the outcome list.
- **L2.** Check 7 cannot catch a clock rolled back **into** the grant's validity: the device accepts the expired code and records a matching time. `custody.md` section 7 suggests it does. The applier must compare times along the device's sequence.
- **L3.** Both text cleaners miss characters common in pasted text: direction marks (as in some copied contacts), non-breaking hyphens and en dashes. The number is refused, so this costs convenience, not safety.
- **L4.** Example E is nine near-identical cases. Two at the boundary would prove the same.
- **L5.** `make check` rewrites the tracked file `apps/web/tsconfig.tsbuildinfo`. Not caused by U3; ignore it in git. I restored it.

## Can each caller use these rules?

| Caller | Custody rule | Code verifier | Other rules |
|---|---|---|---|
| Server applier (Python) | Yes after H2, H4, M1. Pure, and takes a context that fits one locked transaction | Yes | Yes, after H5 |
| Offline field app (React Native) | Partly. Compiles, but M2 is missing | Yes with an injected HMAC, after M8. Sets must be converted for storage | Yes |
| Locker firmware (C) | Portable: comparisons and one small table | **No** until H1 | Parcel fit is portable |

## Mutation results

Run in a throwaway copy outside the repository. Baseline there: 268 Python and 266 TypeScript rule tests, all passing.

**Changing an expected value: the claim holds.** Three separate edits (a custody reason, a phone number, an HMAC digest) each failed exactly one case in both suites.

**Bugs requested in the brief**

| Bug | Python | TypeScript |
|---|---|---|
| Verifier accepts at the exact expiry time | Caught (2) | Caught (2) |
| Custody grant accepted one step past the skew allowance | Caught (2) | Caught (2) |
| Terminal check before grant checks | Caught (2) | Caught (2) |
| Wrong device before revoked | Caught (1) | Not run |
| Pair check after the grant and terminal checks | Caught (1) | Not run |
| Sequence seen before signature | Caught (1) | Not run |
| Holder before terminal | Caught (2) | Not run |
| Hash chain before signature | **Missed** | Not run |
| Sequence seen before hash chain | **Missed** | Not run |
| Phone: `01` numbers dropped | Caught (1) | Caught (1) |
| Phone: landline `02` accepted | Caught (1) | Not run |
| Phone: wrong country code | Caught (10) | Not run |
| Phone: only `010` and `011`, losing Safaricom `0140`-`0146` | **Missed** | **Missed** |
| Phone: only `070`-`072`, losing most `07` numbers | **Missed** | Not run |
| Phone: `04`-`06` landlines accepted | **Missed** | Not run |

**Further bugs (Python only)**

| Bug | Result |
|---|---|
| Pending window boundary; dispute window boundary; revocation point boundary | Caught |
| Skew missing at the start of validity; its boundary | Caught |
| Known-risk flag dropped; compartment not matched; rider id not matched | Caught |
| Used set not updated; suffix left out of the HMAC; attempt limit off by one | Caught |
| KRA `P` accepted for an individual; CNP remainder 10 | Caught |
| **Location id not compared** (any shop speaks for any shop) | **Missed** |
| Pair check ignores `handover_id` | **Missed** |
| Pair check ignores `from_holder` | **Missed** |
| Grant id not compared | **Missed** (low risk if loaded by id) |
| `PUT_BACK` allowed out of any finished state | **Missed** (matters only if a delivery is recorded) |
| `TAKE_CUSTODY` from seller or recipient refused | **Missed** |
| `RETURN` from a rider refused | **Missed** |
| `RETURN_HANDOVER` from a rider refused | **Missed** |
| `MANUAL` limited to transfer and handover | **Missed** |
| 8-character registration number refused | **Missed** |

Boundaries are well covered. Breadth is not: most misses are a movement, holder or range that no vector mentions.

## Phone and identifier rules against the dossier

I ran 774 inputs: every mobile range in dossier section 4.4, in six written forms. **All normalised correctly.** Landlines were refused, and unlisted ranges were accepted, as advised.

| # | Dossier | Code | Severity |
|---|---|---|---|
| 1 | A sole trader has an `A` PIN; do not require `P` of every business | Business accepts only `P` | High (H5) |
| 2 | Unknown registration shape: warn, never reject | Returns `null` | High (H5) |
| 3 | Store as entered, up to about 30 characters | Removes spaces; no length rule because unknown shapes are refused | Medium |
| 4 | KRA PIN shape is confirmed by KRA | Vector file still says `unverified`. Mark the shape verified; note that no check-letter rule is published | Low |
| 5 | Current `PVT-` and `BN-` numbers have 8 characters (one certificate shows 7) | Pattern allows 6 to 8, but no vector uses 8 | Low |
| 6 | Do not infer the legal form from the prefix | It does not | None |
| 7 | Vectors should cover the published ranges | Only `071` and `011` appear as valid Kenyan numbers | Medium (M6) |

Not a mismatch, but a product limit: a number from any country other than Kenya or Romania is refused, so a recipient with a Ugandan number cannot be booked.

## The implementer's findings

| # | View | Comment |
|---|---|---|
| 1 | Agree | Example D needs it. Correct the table in `custody.md` |
| 2 | Agree | Otherwise a normal late half opens a false exception |
| 3 | Agree | |
| 4 | Agree | Add `transfer` to `model.md` and to P17's list |
| 5 | Agree it is the applier's | Use server receipt order, and repeat until nothing changes. I65 should win over section 6 |
| 6 | Agree | Name the setting `custody.clock_skew_minutes` |
| 7 | Partly disagree | Holding the events is right, the name is not. A suspended phone is not a lost one, and support will act differently. Add `DEVICE_NOT_ACTIVE` |
| 8, 9 | Agree | |
| 10 | Agree | Correct and important; add the missing vectors (M6) |
| 11 | Disagree with leaving it | `state-machines.md` section 5 allows rider to rider. A real hand-off would be quarantined. Allow it with a required `TRANSFER` code, or remove it from the job table, before P22 |
| 12 | Agree | |
| 13 | Partly disagree | Working out the movement is right; ignoring the paper code is not (M3) |
| 14 to 17 | | Owner decisions, below |
| 18 | Agree these are the applier's | Except the reporting side of `DEPOSIT` (H3). Treat a `LOCKED` grant used offline like a revoked one: apply and flag |
| 19 | Agree | It needs an interface change now (H4) |
| 20 | Do not drop it yet | The point about brute force is right, but it applies to the verifier too: with the key and suffix, one Python core tries all six-digit codes in about 17 seconds. The suffix hash may be needed to decide which grants a wrong keypad entry counts against. Decide with H1 |
| 21 | Agree | One length, set by the issuer. Six digits is a sensible start |

## Owner decisions

**14. May one device's word move a parcel?** Today a rider's phone alone can record "handed to shop Y", and the shop becomes the holder.

| Option | Effect |
|---|---|
| A. Apply it and mark it unconfirmed until the other side reports | Offline shops keep working. The gap is visible |
| B. Wait for both sides | Strongest, but example A fails: the shop could not hand over all day |
| C. Require the other party's code when only one side reports | Strong, but adds a code to every hand-in at an offline shop |

**Recommendation: A**, only when the *releasing* side reports alone without a code. A receiver reporting alone is accepting liability, so the risk is lower. The rider stays liable until confirmation, and an unconfirmed hand-off opens a ticket after a set time. The confirmation must come from the **other side**: today two phones at the same shop count as a pair (reproduced). This needs a new flag in `Decision`.

**15. How does a paper receipt match the rider's synced record?**

| Option | Effect |
|---|---|
| A. Fix the `handover_id` per manifest line when the manifest is closed; phones and the printed code both use it | Matches exactly. The rider's app must take the id from the manifest |
| B. Match on parcel, leg and both holders | No id needed, but can hide a genuine second hand-off |
| C. Leave it to support | A false conflict for each such parcel on every paper day |

**Recommendation: A.** Decide before P20, because it changes where the field app gets its ids.

**16. What if a different event arrives under a number already used?** It means a restored backup, a cloned phone or tampering.

| Option | Effect |
|---|---|
| A. Keep treating it as a duplicate | A real hand-off can vanish silently, which `custody.md` section 9 promises will not happen |
| B. Quarantine it and flag the device | Nothing is lost; support sees it |
| C. B, and also suspend the device | Safest, but one bad restore stops a shop |

**Recommendation: B.** The database has a unique key on `(device_id, sequence)`, so the second event needs its own place to be stored.

**17. What if the parcel's state does not allow the movement, or the parcel is unknown?** Reproduced: a handover returns `APPLY` while the parcel is `DISPUTED`, `BOOKED`, `IN_CUSTODY` or `RETURNING`.

| Option | Effect |
|---|---|
| A. Leave it to the applier | The device cannot warn staff, and the rule exists only on the server |
| B. Put the full state table in the rule | One source, but it would refuse genuine offline work (see below) |
| C. Put only the forbidden pairs in the rule | One source, and offline work still applies |

**Recommendation: C**, with a new `CONFLICT: WRONG_STATE`. Block a handover while `BOOKED`, `DISPUTED`, `IN_CUSTODY` or `RETURNING`, and a collection while `BOOKED`. Do **not** block a handover while `IN_TRANSIT` or `EXPIRED`. An offline rider's "out for delivery" step may not have reached the server, and a parcel can expire there after a shop has already handed it over. `state-machines.md` must allow both. Payment checks stay in the parcel aggregate (I32).

For an unknown parcel, wait as `PENDING`, then raise an exception. Desks may key in paper bookings later than the hand-off.

## Over-built, and missing for the next units

**Over-built:** very little.
- The detailed registration-number pattern does harm (H5).
- `identifier_kinds` has no named user yet.
- The Romanian rules were requested by the plan.

**Missing on day one**

| Unit | Needs |
|---|---|
| Access grants (P17) | H1; one code length; the `TRANSFER` purpose; enforcement of the rider binding (M4); a rule for how long used ids are kept. Removing one early lets a rolled-back clock reuse the code |
| Custody applier (P18) | H2, H3, H4, M1, M5; decisions 14, 16 and 17; pending order (finding 5); an agreed mapping between stored and rule spellings |
| Field app (P20) | M2, M8; decision 15 |

## Standards

- **DRY, integrity:** met for the rules that exist. At risk where callers must copy knowledge (M1, M2, H4).
- **Safety, security:** H2 and H3 fail open. Comparison is constant-time, inputs are bounded, and errors never repeat the value.
- **Extensibility:** the country registries work.
- **Maintainability:** good. Small files, no dependencies, one command.

Worth keeping: the split between judging on arrival and judging again, the exact `handover_id` and holder match, the versioned HMAC prefix, and the tracking number's check digit, which has exhaustive error tests.

## Not checked

- No C program was written and nothing ran on Android or in Hermes. Those conclusions come from reading, plus a type check under the field app's settings.
- Most extra mutations ran in Python only. The vectors are shared, so gaps should carry over, but I confirmed that for one.
- Line-level correctness and security were left to the other two reviewers; I did not read their work.
- I relied on the dossier for Kenyan facts and did not open its sources. The dossier has no Romanian identifier facts, so CNP and CUI were not checked against a source.
- No timing measurement of the constant-time comparison.
