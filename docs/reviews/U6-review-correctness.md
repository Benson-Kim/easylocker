# U6 review: correctness and tests of the parcel domain

`feat/p16-parcel-domain` at `03d1f68`, `apps/api/app/features/parcels/`. Paths below are relative to `apps/api/`; `domain/` means `app/features/parcels/domain/`.

## 1. Verdict: merge after fixes

**Rating: 7/10. The state machine and custody handling are sound, but many guards are not pinned by a test and a few inputs and events are unchecked.**

Fix before merge: T-01 (at least the first group), C-01, C-03, C-04. C-02 needs an owner decision. The rest can follow.

No Critical or High finding. Nothing found lets a parcel get two holders, reach `DELIVERED` without a `HANDOVER`, or be released with payment outstanding.

| Severity | Finding |
|---|---|
| Medium-high | T-01: 34 of 58 guard mutants survive the parcel tests |
| Medium | C-01: a disputed parcel that reaches its point never emits `ParcelAtPoint` |
| Medium | C-02: a rider can go out again after the recipient refused at the door (depends on business rule) |
| Medium | C-03: free text goes into domain events unfiltered |
| Medium | C-04: currency is not checked for declared value, redirect leg or return leg |
| Medium-low | C-05: redirect to the location already holding the parcel leaves it with no deadline |
| Medium-low | C-06: literal-typed inputs are not checked at run time |
| Medium-low | T-02: some tests promise more than they check |
| Low | C-07: no way to reassign an assigned leg · C-08: a naive `now` raises `TypeError` |

## 2. Findings

### T-01 - Medium-high: guards can be deleted and the 542 parcel tests still pass
Each line was mutated alone and the parcel tests run with `-x`. The code is correct today; nothing keeps it so.

| Group | Survivors |
|---|---|
| Money, custody, safety | `for_custody_rule` `payment_outstanding=False` · `_return_handover` without `_require_return_leg()` · `paused = check.paused_for` · extension check ignoring `deadline_paused` · arrival not resetting `deadline_paused` · rider pickup and hub landing keeping `pickup_deadline` · disputed-while-`EXPIRED` transfer branch removed · `liable_holder` taking the newest hand-off · return not clearing `in_custody_since` |
| Legs not closed | on cancel, delivery, claim, take-custody (`parcel.py` `abandoned(...)` calls) · `reached` ignoring the named leg |
| Value checks | `repr=False` on recipient email · `Place` id · quote `expires_at` aware · quote `COLLECT`-later and `RETURN` clauses · redirect leg/return leg kind · offer leg ends at destination · negative `paused_for`, `storage_period` · settlement reference, consent record, device id · arrival deadline aware · cancel reason · empty `Carrier` · `attempt_limit < 1` · clamp on negative dispute time · payment error message |

Fix: tests only. Pin first: `test_custody_rule_is_told_the_fee_is_outstanding` (BOOKED, unpaid: `judge_event` gives `WRONG_STATE`); `test_return_handover_needs_a_planned_return_leg`; `test_closing_a_parcel_leaves_no_open_leg` (parametrised over cancel, claim, custody, delivery with a planned return); `test_expiry_and_extension_count_stored_paused_time`; `test_leaving_the_point_clears_the_deadline`; `test_liable_holder_is_the_earliest_waiting`.

### C-01 - Medium: arrival during a dispute is silent
`domain/parcel.py:513-514`: `_transfer` takes `_landed(...).after` and drops its event makers. A disputed parcel transferred to its destination point, then resolved, is `AT_POINT` with events `CustodyChanged` and `DisputeResolved` only (probed). `state-machines.md` says arrival emits `ParcelAtPoint` and sets `pickup_deadline`; a consumer that sends the pickup code on that event never sends it. The deadline set at arrival is also extended by the whole dispute, including the time before arrival (probe: +5 h).
Fix: emit the arrival event when resolution resumes into `AT_POINT` (or keep the makers), and measure the held time from the later of dispute opening and arrival.
Test: `test_a_disputed_arrival_is_announced_and_extends_only_the_time_held_there`.

### C-02 - Medium (depends on business requirements): refusal at the door does not stop redelivery
`state-machines.md` guards `start_final_leg` with "recipient not refused". `domain/parcel.py:254-270` has no such check: after `record_failed_attempt("REFUSED")`, `start_final_leg` succeeds (probed). `recipient_refuse` cancels before collection, so it cannot be what that guard means. The hand-over note records the documents as silent on door refusal.
Fix: owner decides; then store the last attempt reason and refuse `start_final_leg` after `REFUSED` until a redirect or recorded consent.
Test: `test_a_refused_parcel_does_not_go_out_again`.

### C-03 - Medium: free text in events
`domain/events.py:49-50,71-74` and the approval reason on `ParcelInCustody`/`ParcelDisposed` copy caller text into the outbox. `cancel("Achieng 0712345678 asked")` puts name and phone in `repr` of the event (probed), against the module docstring "never names or phone numbers". `test_events_and_representations_carry_no_personal_data` (`tests/parcels/test_guards.py:468`) does not call these commands. `DeclaredContents.description` also shows in `repr(record)`.
Exception messages were clean: they carry state and command names, and `easylocker_rules` errors never carry the value.
Fix: events carry a reason code from a closed set; keep the free text on the record or case only. Mark `description` `repr=False`.
Test: `test_no_event_field_carries_caller_text` (run every command with a sentinel name and phone).

### C-04 - Medium: mixed currencies accepted
`domain/record.py:117` checks only `expected_on_delivery`; `domain/quote.py:82` only the quoted legs. Probed: a KES parcel accepts `declared_value` in RON, a redirect final leg in RON, and a return leg in RON. Payouts and claim caps read these later.
Fix: in `ParcelRecord.verify`, require every leg price and `contents.declared_value` to share `option.total.currency`.
Test: `test_every_amount_on_a_parcel_is_in_one_currency`.

### C-05 - Medium-low: redirect to the current holder strands the parcel
Drop off at a point that is not the destination (`IN_TRANSIT`), then redirect to that point (`domain/parcel.py:277`): status stays `IN_TRANSIT`, `pickup_deadline` is `None` (probed). A transfer to the same holder is malformed, so it never arrives and never expires. Handover still works.
Fix: refuse the offer when its destination is the current holder, or arrive at once using an `Arrival` fact.
Test: `test_redirecting_to_where_the_parcel_is_does_not_strand_it`.

### C-06 - Medium-low: `Literal` types trusted at run time
`ApprovedClaim("c", "CANCELLED")` on a `READY` parcel gives `CANCELLED` with a `ParcelDamaged` event (`domain/parcel.py:423`, probed). `open_dispute` accepts reason `"Achieng"`, `record_failed_attempt` accepts any non-blank string (which then reaches the event), `book` accepts `booked_via="FAX"`.
Fix: check membership (`get_args`) in `ApprovedClaim`, `open_dispute`, `record_failed_attempt` and `book`.
Test: `test_unknown_names_are_refused`.

### C-07 - Low: reassignment is missing
The leg table allows `replace` for "redirect or reassignment". `assign` needs `PLANNED`, so a second rider on an `ASSIGNED` leg raises `IllegalLegTransitionError`; the only way is `fail_leg`, which records `FAILED`, not `SUPERSEDED`.
Fix: `reassign_leg` that supersedes and appends at the same stage. Test: `test_reassigning_supersedes_the_leg`.

### C-08 - Low: naive time escapes the error type
Only `book` and the event header check awareness. `expire` with a naive `now` raises `TypeError` (probed); `dispose`, `extend_deadline` and `resolve_dispute_and_resume` compare the same way (read, not probed).
Fix: `require_aware(now)` on entry to every command. Test: `test_every_command_refuses_a_naive_time`.

### T-02 - Medium-low: names that promise more than the body checks
- `test_the_walk_covers_every_state` (`test_state_machine.py:73`) compares its own constants; it passes with the whole aggregate deleted.
- The personal-data test (above) sets no email and checks neither the address nor most events.
- `test_a_quote_must_add_up_and_connect`: the `COLLECT`-later and `RETURN` rules are not what refuses any of its rows.
- `test_e_lost_phone` asserts a shared-rule refusal and an unchanged record; it would pass with `apply_custody` empty.
- `test_f_paper` builds twelve fresh records with the same parcel id, not twelve parcels.

No table test skips rows. Leg and state tables are hand-written and full products.

## 3. Requirements

| Source | Status |
|---|---|
| Parcel table: `book`, `confirm_fee`, `cancel`, `recipient_refuse`, `COLLECT`, `TRANSFER` in/out, `DEPOSIT`, `HANDOVER`, `PUT_BACK`, `redirect`, `open_dispute`, `extend_deadline`, `expire`, `RETURN`, `TAKE_CUSTODY`, `dispose`, `decide_claim` | Implemented and tested (gaps in T-01) |
| `record_failed_attempt` "reason given"; `RETURN_HANDOVER` needs a return leg | Implemented, guard untested |
| `start_final_leg` "recipient not refused" | Missing (C-02) |
| Arrival events during a dispute | Missing (C-01) |
| Capacity hold at a point | Flagged on the event, not refused (stated reading 4) |
| `resolve_dispute` to `DELIVERED` | Left out on purpose for I08; document to correct |
| `RETURN` from `AT_POINT`, `IN_LOCKER`, `OUT_FOR_DELIVERY` | Allowed per `custody.md`, wider than the state table |
| Legs: `plan`, `assign`, `start`, `complete`, `fail`, `replace` on redirect | Implemented and tested |
| Leg `replace` on reassignment | Missing (C-07) |
| Examples A, B, D, E, F | Implemented and tested (E exercises mainly the shared rule) |
| Example C | Order and `PENDING` tested; app refusal and the `NOT_HOLDER` window are outside the aggregate, not tested here |
| I01, I03, I08, I32 | Implemented and tested; row lock is later work |
| I04 | Domain part tested (only an accepted decision applies); keeping both events is later work |
| I34 (no pay on delivery at a locker) | Implemented and tested |
| I38 | Price only via `ChosenOption`; route test is later work |
| I43 | Version bump tested; compare-on-save is later work |
| I70, I71 | No setters (tested); import-linter contract kept |

## 4. Value objects, privacy, code rules

- Money: `Decimal` only, finite, 0 to under 10^10, two places, `-0` normalised; tested. `Money(x, None)` raises `TypeError`. Currency: C-04.
- Size: zero, negative, bool refused; whole floats such as `300.0` accepted and kept as floats (shared rule's JSON leniency).
- Phone: normalised and confirmed; mismatch, short, unknown country tested. A Romanian number entered under `KE` is accepted by the shared rule. The bare constructor skips the confirm step, as loading from storage needs.
- Declared value and prohibited items: only `True` accepts. No length limit on description or name (10^6 characters accepted); leave to request schemas and say so.
- Tracking number: parse, check digit and non-canonical form tested; randomness injected.
- Code rules: domain imports only the standard library and `easylocker_rules`; no plan ids; no clock reads; docstrings explain why. The import-linter contract forbids `app.shared` and frameworks but not other features; add them when they exist.

## 5. Strengths worth preserving
- One frozen `ParcelRecord` with `verify()` before the swap: a refused command changes nothing, and `refuses()` asserts it.
- `transitions.py` as a single table, tested against a hand-written product of 17 states and every command.
- The custody rule is reused, not reimplemented; `Field` in the tests judges with the real rule.
- Fixed dates and a seeded random walk; no order or clock dependence found.

## 6. Review checks
Run in a copy of the commit under the scratchpad with `PYTHONPATH` pointing at the copy (import paths confirmed).

| Check | Result |
|---|---|
| `make check` | ✅ exit 0: ruff format and lint, mypy (34 files), import-linter 2 kept, 1324 pytest passed (1 FastAPI deprecation warning), JS format, lint, types, 656 tests |
| Parcel tests shuffled (seeds 1, 77, 4242; a local plugin, none installed) | ✅ 542 passed each |
| Parcel test files reversed; `PYTHONHASHSEED` 0 and 123 | ✅ 542 passed each |
| 58 single-line mutants of the domain guards | ❌ 24 killed, 34 survived (T-01); some survivors may be unreachable or equivalent, not each proven otherwise |
| Probe script for C-01 to C-08 | Confirmed as stated |

## 7. Not checked
Database, network, Docker, persistence, routes and policies (none exist). The shared custody rule and its TypeScript twin (assumed reviewed in U3). `ports.py` against the kernel branch, including the three integrator notes in the U6 hand-over. No coverage tool was run. A redirect leaves the quoted price and price lines unchanged; whether that is intended was not decided here.
