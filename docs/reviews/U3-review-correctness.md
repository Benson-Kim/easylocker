# U3 review: correctness and Python/TypeScript parity

Reviewed: `feat/p08-rules` at 44623d0. Code paths below are relative to `packages/rules/`.

## Verdict: merge after fixes

No case was found where Python and TypeScript disagree on well-typed input. All ten server checks and examples A to F are implemented and have vectors. Fix F1 and F5 before merge. F2, F3 and F4 each need a short decision: change the code, or record the reading in `custody.md` and the README.

## Read this first: `custody.md` changed during the review

This review is against the committed `custody.md`. An uncommitted amendment appeared in the main checkout at 14:06, after I had read the file. I did **not** review 44623d0 against the new text. From a read of its diff:

| Finding | Effect of the amendment |
|---|---|
| F1 | Now required by the text: the pair check names parcel and holders, and "a device of the other holder" (the code only asks for another device) |
| F2 | Settled: the new table puts the grant checks before the terminal check. No change needed for it |
| F3 | Now required by the text: `MANUAL` without a grant or valid paper code is `BAD_GRANT` |
| F6 | Rider to rider `TRANSFER` is now allowed with a code. The return-leg point stands |
| F7 | Now required by the text: `PUT_BACK` only from the delivering holder |
| F4, F5, F8 | Not affected, as far as the diff shows |

The amendment also adds rules the code does not have (among them `unconfirmed` hand-offs, `BAD_TIME`, `WRONG_STATE`, `DEVICE_NOT_ACTIVE`, event-hash comparison, effective time and the offline cap, controller-only `DEPOSIT`, re-checking in receipt order). If it is the intended design, the verdict is: **do not merge as it stands**; implement the amendment and its vectors first.

## Evidence

- `make check` in the worktree passed: ruff, mypy, eslint, tsc, pytest 272, vitest 269. No tracked file changed. `make install` was not needed.
- Both suites glob the same `vectors/` directory and each asserts that the set of rules in the files equals its set of runners (`python/tests/test_shared_vectors.py:129`, `src/sharedVectors.test.ts`). All six rules in the brief exist in both languages.
- Changing one expected value on a scratch copy (`worked_example_a.json`, first case) failed one test in each suite.
- Differential run, TypeScript bundled and compared with Python: 200,000 custody judgements and re-judgements on random input, plus 200,000 more weighted to valid movements; 40,000 each of phone, suffix, tracking parse and identifier inputs including Unicode digits, spaces and newlines; 5,000 each of parcel fit, tracking generation and verifier construction; 3,000 code verifications. No mismatches.
- Mutation run on the Python rules against the shared vectors (plus the two Python-only tracking tests): the survivors that matter are listed in F5.

## Ten checks

| # | Code (`custody.py`) | Vector | Order |
|---|---|---|---|
| 1 | 232 | `quarantined`, `check_order` "malformed before bad signature" | as documented |
| 2 | 234-237 | `quarantined`, "bad signature before seen" | as documented |
| 3 | 238 | `devices`, "seen before revoked" | as documented |
| 4 | 240 | `devices`, `worked_example_e`, "revoked before wrong device" | as documented |
| 5 | 242 | `devices`, "wrong device before the pair check" | as documented |
| 9 | 264-269 | `worked_example_a`, `check_order` | moved up to 6th |
| 7 | 272-276 | `grants` | moved before 6 |
| 8 | 277 | `grants`, `worked_example_d` | moved before 6 |
| 6 | 280 | `after_terminal` | moved after 8 |
| 10 | 283 | `not_holder_*`, examples B and C | as documented |

## Findings

### F1. Medium: the pair check does not compare the parcel

`python/easylocker_rules/custody.py:189-205`, `src/custody.ts:80` and `:194`.

`AppliedHandover` has no `parcel_id`. The other checks on an event compare the parcel (`Grant.covers`); this one relies wholly on the caller having looked the row up by parcel. `custody_event.handover_id` is indexed, not unique (`model.md:130`), and section 3 ties location to location transfers to manifest lines.

Failing input: applied event for parcel `p1`, `h1`, rider to shop, from `phone-r1`. Judge `TRANSFER` of parcel **`p2`**, `h1`, rider to shop, from `shop-1`, with `p2` held by the rider. Result: `DUPLICATE`. It should be `APPLY`. The event is acknowledged and dropped, `p2` never moves, and no exception opens.

The movement kind is not compared either: an applied `TRANSFER` makes a `RETURN` with the same id and holders `DUPLICATE`.

Fix: add `parcel_id` (and the movement kind) to `AppliedHandover`, compare them in `is_other_half_of` in both languages, and add vectors for a different parcel, a different `handover_id` and a different `from_holder`.

### F2. Medium: the check order departs from `custody.md` further than example D requires

`custody.py:270-282`, `src/custody.ts:245`, `vectors/custody/check_order.json:364`, README line 23.

Example D needs only a reused grant to beat the terminal check. The code moves all of check 7 ahead of check 6 as well. So a late `HANDOVER` with an expired or missing code on a `CANCELLED` parcel returns `BAD_GRANT`; the table says `AFTER_TERMINAL`, and support gets the wrong queue reason (the findings file notes this as a side effect).

Fix (keeps every worked example): return `GRANT_REUSED` when the grant covers the event and was spent elsewhere, then apply check 6, then return `BAD_GRANT`. Change the expected value of "bad grant before terminal". If the wider order is preferred, amend the table in `custody.md`; the vectors are what the firmware will follow.

Related, no action on code: moving check 9 ahead of 7 is needed for example A mirrored and is sound.

### F3. Medium: `MANUAL` applies with no credential where no grant is required

`custody.py:57-70` and `:103`, README line 32, `vectors/custody/worked_example_f.json` "keyed receipt applies".

`custody.md` section 3 says the credential for `MANUAL` is the printed per-parcel code, and `model.md:152` stores it as `manifest_line.paper_code_hmac`. The rule has no input for it. A `MANUAL` event from rider to desk with `grant_id: null` returns `APPLY`, so a keyed receipt nobody ticked is accepted like a real one. Example F is exactly this movement.

Choice 13 ("code still required for recipient, seller, compartment and rider collection") therefore does not satisfy the `MANUAL` row for the other movements.

Fix: give the context a `paper_code_matches` fact (or the matching manifest line) and require it for `MANUAL` where the movement itself needs no grant; or state in `custody.md` that the applier verifies the paper code before calling the rule, and record that as a P18 obligation.

### F4. Medium: the scope of `failed_attempts` is undefined and unsafe if shared

`python/easylocker_rules/handover_code.py:49` and `:80`, `src/handoverCode.ts:22`, README line 14.

`VerifierState` pairs a single failure counter with a set of used grant ids. The set is per device; the limit is per grant. A device that keeps one state, which the type and README invite, locks every grant after one recipient's mistakes.

Failing input: one state, five wrong codes on grant 1 (limit 5), then the right code on grant 2: `LOCKED`.

The opposite mistake, a fresh state per screen or per restart, breaks I23.

Fix: key failures by grant id in the state (`failed_attempts: {grant_id: n}`), with a two-grant vector. At minimum, document that the counter is per grant and the used set is per device.

### F5. Medium: vectors that do not test what they say, or are missing

Each of these rule changes left every vector passing:

| Change that survived | Missing or weak vector |
|---|---|
| Drop `parcel.state != "DELIVERED"` from the `PUT_BACK` exception (`custody.py:293`) | `put_back.json:369` "parcel lost" has `delivery: null`, so it passes on the null check alone. Give it a delivery record, or a `PUT_BACK` on a `RETURNED` parcel would pass too |
| Drop the `handover_id` or `from_holder` comparison in the pair check | none has an applied event that differs in either |
| Run the pair check for every movement kind | nothing shows a `HANDOVER` with a matching applied id is not a duplicate |
| `RETURN` grant purpose changed from `TRANSFER` | no `RETURN` vector carries a grant |
| Check 8 before check 7 | no grant that is both expired and spent |
| Allow `PUT_BACK` to a rider | none |
| CUI check digit without the final `% 10` | no CUI whose remainder is 10. `230` is valid and would be rejected |
| November given 31 days (CNP) | no 31st of a 30-day month other than April, June, September |
| Drop 1900 or 2000 for CNP first digit 9 | no 29 February 00 for digits 7 to 9 |
| Kenya registration: drop the `LLP/` form, raise either length limit by one | none |
| E.164 suffix check: allow 16 digits or a leading 0 | none |
| `expires_at_ms <= not_before_ms` to `<` in the armed grant | no equal-times case |

Fix: add the cases to the JSON files.

### F6. Low: `RETURN` is a way round the `TRANSFER` limits

`custody.py:66-70`. `RETURN` needs no code to a rider or location, takes from a compartment or operator, and allows rider to rider. The return leg is not checked (choice 18). So a move that is refused as `TRANSFER` (compartment to rider, rider to rider) is `APPLY` when labelled `RETURN`. This follows the section 3 table, but P18 must check the leg is a return leg, or add it to the context here. It also makes choice 11 uneven: rider to rider is quarantined outbound and accepted on return, while `release` (`state-machines.md:79`) allows it outbound.

### F7. Low: `PUT_BACK` accepts another compartment of the same controller

`custody.py:289-300`. `Delivery` records the device and time, not the releasing holder. A parcel handed out of compartment `c1` can be put back into `c2` by the same controller and returns `APPLY`. The table only says "same device", so decide; if it must be the same door, add the releasing holder to `Delivery`.

### F8. Low: type strictness differs between the languages

Python rejects a float where TypeScript cannot tell (`1.0` as a parcel side or a random draw raises `InvalidRuleInputError` in Python and is accepted in TypeScript). Python checks `type(value) is int` only for parcel sizes and tracking draws; neither language checks custody field types. Check 1 therefore rests on the caller's schema validation. No change needed now; P18 should validate the schema before building the event.

## The choices in `U3-custody-findings.md`

| # | Assessment |
|---|---|
| 1 | Contradiction is real. Fix is broader than needed (F2) |
| 2, 3 | Sound. For 3 see F7 |
| 4 | Sound. `model.md:136` still lacks a `transfer` purpose and must gain it |
| 5 | Sound to leave to the applier. P18 needs a stated order that does not use `occurred_at` as authority (I65) |
| 6, 7, 8, 9 | Sound and consistent. For 8, sequence equal to the point is already caught by check 3 |
| 10 | Sound, but incomplete without the parcel (F1) |
| 11 | Defensible until decided, but uneven (F6). Needs an owner decision before P20 |
| 12 | Sound |
| 13 | Does not meet the `MANUAL` credential in section 3 (F3) |
| 14, 15 | Valid open questions. 14 is consistent with example A; note that one location phone can also pull a parcel from a rider alone |
| 16 | Agree it should be fixed: compare event hashes |
| 17 | Must be tracked for P18. The rule returns `APPLY` for moves `state-machines.md` does not allow, for example `HANDOVER` while `DISPUTED` or `EXPIRED` |
| 18, 19, 20, 21 | Accurate |

## Close-out

Invariants with vectors in this unit: I03, I20 (device used set), I21, I73 (two of three runtimes). Chaos rows with vectors: C29 (example C). No code changed, so no new engineering-standards or secure-coding application. `docs/PROGRESS.md` was left alone because the brief allows only this file.

## Not checked

- The amended `custody.md`, beyond the table above, and the other two reviewers' reports.
- The `quality-review` skill was not run; this report follows the format the brief asked for.

- Firmware: no third implementation exists, so I73 holds for two of three.
- The KRA PIN, business registration, CNP and CUI formats against official sources.
- Verifier expected values against an independent OpenSSL run; only that the two implementations agree.
- The React Native `HmacSha256` injection path, constant-time behaviour, and how a device or server stores verifier state (P17, P18).
- Offline guessing of short codes from a stolen device key and verifier (security review's area).
- Mutation testing of the TypeScript source; parity was tested by comparing outputs instead.
