# U3 review: attacker and fraud investigator

Reviewed: `feat/p08-rules` at 44623d0 against `docs/implementation-plan`. Paths are under `packages/rules/` unless they start with `docs/`.

## Verdict: merge after fixes

The primitives hold up: no field confusion in the HMAC input, no check-digit gap, no phone collision found, and Python and TypeScript custody decisions agree. The verifier can fail open on bad numbers, the state it returns invites a wrong lockout, and the custody rule marks a parcel delivered in cases where it should refuse.

- **Fix before merge:** C1, C2, C3, C4.
- **Decide before P17, P18, P20 or P22 rely on the rule:** D1, D2, D3. These are not fixable inside `packages/rules` alone.

## Code defects

### C1. High: the verifier fails open on non-finite or missing numbers
`src/handoverCode.ts:52-58,100-105,131`; `python/easylocker_rules/handover_code.py:30-34,77-86,102`

Every guard is a `<` or `>=` that is false for `NaN` and `undefined`. Nothing checks that the numbers are integers.

| Input | Result observed |
|---|---|
| TS `expiresAtMs: NaN`, `nowMs: 9999` | `ACCEPTED` |
| TS or Python `nowMs = NaN`, grant that expires at 1000 | `ACCEPTED` |
| TS stored state with no `failedAttempts` field, 1000 wrong codes | counter stays `NaN`, then the right code is `ACCEPTED` |
| Python `failed_attempts = nan`, 1000 wrong codes | same |
| TS `attemptLimit: NaN` or `Infinity` | never `LOCKED` |

`JSON.stringify` writes that `NaN` counter as `null`, and `null + 1` is 1, so a reload also resets it.

Precondition: the caller has to pass a bad value, for example `Date.parse` on a malformed timestamp, or a renamed field after a change to the stored format. The person at the keypad cannot inject it.

Impact: unlimited guesses or no expiry, silently.

Fix: require safe integers for `now_ms`, `not_before_ms`, `expires_at_ms`, `attempt_limit` (at least 1, with a sensible maximum) and `failed_attempts` (at least 0) on every call, and raise `InvalidRuleInputError`. Add vectors.

### C2. High: one attempt counter is compared with every grant's limit
`handover_code.py:49-51,80,102`; `handoverCode.ts:22-25,102,131`

`VerifierState` holds one `failed_attempts` next to a set of used grant ids, which reads as one state per device (the README says "per device"). Probe: three wrong codes against grant 1, then the correct code for grant 2 returns `LOCKED`. Success never clears the counter.

Attack: anyone at a locker keypad types three wrong codes and no parcel on that device can be collected. A rider can do the same to a shop phone.

If a caller keeps one state per grant instead, this does not happen, but nothing in the types or the README says so.

Fix: key the count by grant id (`failed_attempts: {grant_id: n}`), or make the state explicitly per grant. If a device-wide throttle is wanted, make it a separate, time-limited rule.

Related hazard, documented but not enforced: the function is pure and the TS one is async, so 200 parallel guesses from one state all return `WRONG_CODE` with `failedAttempts = 1` (`handoverCode.ts:108-111`). The same right code from one state is accepted twice. Offer a wrapper that owns the state, serialises calls and persists before returning, so each app does not write its own.

### C3. High: a parcel can be marked delivered again with a code already used
`custody.py:185-186,277`; `custody.ts:228`; `docs/domain/custody.md:69` (check 8)

A consumed grant is accepted when the event repeats the `handover_id` that consumed it. After `PUT_BACK` the parcel is `DISPUTED` with the store as holder. The same device signs a new `HANDOVER` (new sequence) with the old `grant_id` and `handover_id`.

Observed: `APPLY`. The parcel moves to `RECIPIENT` with no new code.

Impact: the recipient returns an empty or wrong box, and the desk marks it delivered again. This is the "marked delivered, not received" case of ADR 0006.

Fix: allow the same-`handover_id` exception only for the paired movements (`TRANSFER`, `RETURN`), which check 9 already answers. A consumed grant on `HANDOVER`, `DEPOSIT`, `COLLECT` or `RETURN_HANDOVER` should be `GRANT_REUSED`; a true re-upload is already caught by check 3. Change check 8 in the document and add a vector.

### C4. Medium: `APPLY` for movements the parcel state does not allow
`custody.py:289-295`; `custody.ts:231-236`

Only terminal states are refused. `HANDOVER` returns `APPLY` while the parcel is `DISPUTED`, `BOOKED`, `EXPIRED`, `RETURNING` or `HELD`. `Grant` also has no locked status, so a grant locked for too many attempts still covers an event.

The close-out in `docs/reviews/U3-custody-findings.md` (items 17, 18) says the applier must guard. The README section "What the caller must do" does not, so P18 can easily miss it.

Fix: judge the state in the rule (at least refuse `HANDOVER` while `DISPUTED`), add the grant's locked status, or write both duties into the README.

### C5. Medium: `PUT_BACK` is not tied to where the parcel was handed over from
`custody.py:152-154,289-300`; `custody.ts:231-241`

`Delivery` records the device and time, not the releasing holder. A locker controller speaks for many compartments, so a parcel delivered from compartment A can be put back "into" compartment B, and `APPLY` follows.

Fix: add the releasing holder to `Delivery` and require `to_holder` to equal it.

### C6. Low: codes and verifiers print in clear
`handover_code.py:23-41`

`repr(CodeEntry(...))` gives `CodeEntry(code='483920', phone_suffix='5678')`; `repr(ArmedGrant(...))` includes the verifier. A log line, an assertion message or an error reporter that captures locals breaks I22. No logging call or error message in the rule sources includes either value.

Fix: `field(repr=False)` on `code`, `phone_suffix` and `verifier`. In TS, document that `CodeEntry` must never be logged, and cover it in the caller's redaction test.

### C7. Low: "other half" means only "another device"
`custody.py:190-205`; `custody.ts:194-201`

The pair check does not require the second device to speak for the other side, so two phones of one shop form a "complete" pair. `AppliedHandover` also has no `parcel_id`; a manifest that reuses one `handover_id` for several parcels depends on the caller's lookup to stay correct.

Fix: carry `parcel_id`, and have the caller record a pair as two-sided only when the two devices speak for different holders.

### C8. Low: identifier validators are loose
`identifiers.py:14-18,57-66`

- CNP accepts birth dates in the future (`5990101010012`, `6991231520015`) and does not check the county or serial digits.
- Kenya business registration keeps `C.7` and `C.007`, or `CPR/2015/7` and `CPR/2015/007`, as different values, so a duplicate-business check can be passed with a second spelling. The format is already marked unverified; canonicalise once it is confirmed.

## Design weaknesses (`docs/domain`, `docs/adr`)

### D1. Critical: one device can move custody to someone who never received the parcel
`custody.py:59-62,66`; `custody.ts:139-145`; `docs/domain/custody.md:27,104`

`TRANSFER`, `RETURN` and `COLLECT` at a location need no grant and no second device. All of these returned `APPLY`:

- A rider records `TRANSFER` rider → any shop. The shop becomes responsible; the rider keeps the parcel.
- A rider records `TRANSFER` from a location → themselves with no release by the location. A dishonest desk plus a friendly rider moves blame off the desk.
- A shop device records `RETURN` from rider r7 to itself.
- A location device records `COLLECT` from any seller.

A rider can also send the event early: it waits as `PENDING` and fires when the parcel reaches that holder (48 h window, and the vector "holder now matches, even after the window" lets it apply later still).

Section 3 says that with only one working device, the other party's code is needed. The rule makes that code optional to make example A work, so the document contradicts itself (close-out item 14). This undermines the one-sentence rule of section 1.

Fix, owner to choose: (a) apply a one-sided transfer only with the other party's code, as section 3 says; or (b) keep liability with the releasing holder until the receiving side's half or code arrives, shown as "claimed hand-over", with an exception raised after N hours. Never allow the side that gains from releasing to be the only signature.

### D2. Critical: "delivered" proves only that the device says so
`handover_code.py:65-67`; `custody.py:176-183`; `docs/adr/0006`

Two separate problems:

1. The `HANDOVER` event carries a `grant_id` and nothing derived from the code. The releasing device is given that id, so modified software can sign `HANDOVER` without any code. Observed: `APPLY`, flags none.
2. The releasing device holds both the key and the verifier. A 6-digit code with a known phone suffix was recovered offline in 11 s in single-core Python (about 42,000 HMACs a second through the rule). Native code would take about a second or less (estimate). The attempt limit does not apply. The suffix adds nothing against a rider, who knows the recipient's number.

Online guessing is fine (3 tries at 6 digits is 0.0003 %). The issuer must still set the length: the verifier accepts 4 digits (0.03 % in 3 tries).

Fix:
- Put a code-derived proof in the event, for example `HMAC(code, grant_id || handover_id)`, which the server checks because it holds the code until consumption. This stops problem 1 and forces an attacker to brute force first.
- To stop problem 2, give smartphone recipients a QR carrying a 128-bit secret in place of the typed code. A short typed code verified offline cannot be hidden from the verifying device.
- For typed codes, say plainly in ADR 0006 that the code does not protect against the releasing party, tell the recipient at once that the parcel was marked delivered, and watch for riders whose offline deliveries draw disputes.

Also: a `MANUAL` handover "credential" is a code printed on the releasing desk's own manifest, so it is no evidence against that desk.

### D3. High: expiry and the dispute window trust the device clock
`custody.py:182,300`; `handover_code.py:82-85`; `docs/domain/custody.md:68`

- A `HANDOVER` sent days after the grant expired, with `occurred_at` back-dated inside the window: `APPLY`.
- A `PUT_BACK` long after the dispute window with a back-dated clock: `APPLY`.
- The verifier with the clock rolled back from 2000 to 500: an expired grant is `ACCEPTED`.

The verifier keeps no high-water mark and `Receipt` carries no server time.

Fix: give the rule the server receipt time and refuse `occurred_at` later than receipt plus skew, or earlier than receipt minus the offline cap, or earlier than the device's previous event. Keep `last_seen_ms` in `VerifierState` and use the larger of it and the clock.

### D4. Medium: offline limits live in storage the holder can change
`handover_code.py:23-34,65-67`

- The MAC covers grant id, suffix and code, not `not_before`, `expires_at` or `attempt_limit`. Editing them on the device still verifies.
- Clearing app data gives a fresh state: unlimited new attempts, and a used grant is `ACCEPTED` again.

Fix: put the limits in the MAC (a `v2` domain string) or sign the armed batch, so that writing to storage is not enough; keep the state and key in hardware-backed storage where the device has it; treat the server's consume check as the real single-use control.

### D5. Medium: a different event with a used sequence number vanishes
`custody.py:238`; `custody.ts:273`; `docs/domain/custody.md:64`

`(device_id, sequence)` seen means `DUPLICATE` whatever the content. After a phone is restored from backup or its key is cloned, the second stream's events are dropped with no flag (close-out item 16).

Fix: compare the event hash. Same hash is `DUPLICATE`; different hash is `QUARANTINED` with `FLAG_DEVICE`.

### D6. Medium: the verifier key is not defined
`docs/domain/model.md:126`; `docs/adr/0007`

The model gives a device only a `public_key`. The HMAC key that arms verifiers has no column, issue step or rotation. State that it is a separate random secret per device, never the signing key or anything derived from the public key. The rule checks only its length: 32 zero bytes are accepted.

## Checked and found sound

- **HMAC input:** domain string, fixed-shape UUID, suffix of 4 digits or empty, digits-only code, newline-joined. No two inputs give the same message. Leading zeros are kept.
- **Comparison:** Python uses `hmac.compare_digest`; TS XORs all 64 characters with no early exit (a JIT gives no hard guarantee; the risk is small).
- **Tracking number:** the table is a Latin square with a zero diagonal and is weakly totally anti-symmetric (checked exhaustively), so every single-digit error and adjacent swap is caught. 2,000 random numbers with every such change: 0 missed. Non-ASCII digits and newlines are refused.
- **Tracking randomness:** as good as the injected source; nothing enforces a secure one. With 12 random digits, expect about 0.5 collisions per million parcels, so the caller must retry on the unique index. Public lookup needs a rate limit.
- **Phone:** Arabic-Indic and full-width digits, tabs, newlines and unusual spaces are refused; `+254`, `00254`, `254`, `07…`, the bare 9 digits and `+254 07…` give the one correct number. No two different numbers normalised to one. The bare 9 digits depend on the default country. A new calling code that is a prefix of another would depend on registry order.
- **Identifiers:** only ASCII letters are upper-cased, in both languages; non-ASCII look-alikes are refused.
- **Revoked device:** events after the revocation point are `CONFLICT`, including the second half of a pair. Events at or below it apply, as documented. A stored `PENDING` event is not re-checked for revocation (deliberate, has a vector).
- **Parity:** 200,000 and then 100,000 random custody cases, `judge` and `rejudge`, compiled TS against Python: 0 mismatches. Most random cases are refusals, so `APPLY` and `PENDING` had about 1,500 hits in the second run.
- **Tests:** `pytest packages/rules/python/tests` passes with the worktree `.venv`.

## Not checked

- The TypeScript test suite, `make check`, lint and types, and the brief's "change one vector, both suites fail" demonstration.
- The vectors case by case; `parcel_fit` beyond a glance at the TS; `vectors.json` loading code and the test harnesses.
- Official formats for KRA PIN and business registration; CUI rules beyond the check digit.
- Real timing measurements for side channels; React Native or firmware HMAC implementations (none exist yet).
- The server applier, issuer, storage and transport, which do not exist in this unit. Findings about callers are about the contract.
- The other reviewers' reports.

Probes were throwaway scripts in the session scratchpad, run locally against this code only. The only other change was removing the gitignored `__pycache__` folders under `packages/rules` in the `u3` worktree, which my first probe wrote to.
