# U6 deep review: parcel domain

Commit `03d1f68`, branch `feat/p16-parcel-domain`, reviewed in a scratch copy. Main attribute: integrity, with Tell-Don't-Ask and layering in section 7. Paths are relative to `apps/api/app/features/parcels/`.

## 1. Verdict: merge after fixes

### Integrity rating: 7/10 - the core custody invariants hold, but some legal sequences strand a parcel and some honest events become permanent conflicts

I could not get two holders, no holder, a `DELIVERED` without `HANDOVER`, a changed price or tracking number, or a terminal state that accepts anything but `PUT_BACK`. I compared the aggregate with the real shared rule over every state, holder kind and route: it never applied a movement the rule had refused.

The weak spots are at the edges: what follows a resolved dispute, a redirect or a replanned return, and which errors the applier is told to store as conflicts. INT-01 to INT-04 should be fixed before the merge. INT-01 needs a decision from the owner. The rest can follow, but INT-05 to INT-10 should land before the custody applier is built.

| Id | Severity | Finding |
|---|---|---|
| INT-01 | High | A parcel bound for a point or locker cannot be sent back while it is on the way |
| INT-02 | High | A door parcel put back at a hub resumes with no open leg, so it can be neither delivered nor returned |
| INT-03 | Medium-high | A missing fact or a stale holder is reported like a business refusal, so it becomes a permanent custody conflict |
| INT-04 | Medium-high | An offline `RETURN` that names a replaced return leg is refused for good |
| INT-05 | Medium | Redirecting to the shop that already holds the parcel never becomes `AT_POINT` |
| INT-06 | Medium | `RETURN` silently closes a dispute that nobody decided |
| INT-07 | Medium | A dispute opened by `PUT_BACK` can be resolved under any case id |
| INT-08 | Medium | Deadline arithmetic: wrong shift after a move, no extension while paused, no length limit |
| INT-09 | Medium | Event and decision are not checked against each other |
| INT-10 | Medium | The recipient holder's id is never checked |
| INT-11 | Medium | Custody events do not say which leg moved; an unknown leg id silently moves another leg |
| INT-12 | Medium | The stored record holds a whole quote option that the data model has no columns for |
| INT-13 | Low | Smaller gaps, listed together |

## 2. My table against the code

I wrote a table of 17 states by 20 commands and movements from the documents before opening the code. Every pair not listed here agrees.

| Pair | Documents | Code | Which is wrong |
|---|---|---|---|
| `resolve_dispute` → `DELIVERED` | Table allows it | Refused | Table. It breaks I08 |
| `IN_TRANSIT` → return, point or locker | "Attempts exhausted" | Same, but attempts only count for doors | Both (INT-01) |
| `RETURN` from `AT_HUB`, `AT_POINT`, `IN_LOCKER`, `RETURNING`, `IN_CUSTODY` | Table silent; `custody.md` says any holder | Allowed with an open return leg | Table is incomplete |
| `RETURN` from `DISPUTED` | Allowed | Allowed, and drops the dispute | Code (INT-06) |
| `RETURN_HANDOVER` from `IN_TRANSIT`, `AT_HUB`, `EXPIRED` | Only `RETURNING` | Allowed with a return leg | Table. But `AT_POINT` with an open return leg is refused, which is inconsistent |
| `HANDOVER` from `IN_TRANSIT`, `AT_HUB`, `EXPIRED` | Table no, `custody.md` yes | Allowed | Table |
| `COLLECT` from `BOOKED` with the fee settled | Table no, `custody.md` yes | Allowed | Table |
| `TRANSFER` from `OUT_FOR_DELIVERY`, `AT_POINT`, `EXPIRED`, `DISPUTED`, `RETURNING` | Table silent; the rule allows it | Allowed | Table is incomplete |
| `TAKE_CUSTODY` outside `RETURNING`, `EXPIRED` | Table no, `custody.md` "any holder" | Refused | Documents conflict (reading 3) |
| `start_final_leg` guard "recipient not refused" | Required | Not modelled | Code or table: nothing records a refusal after collection |
| Leg `replace` on reassignment | `SUPERSEDED` | `fail_leg` gives `FAILED` | Code, minor: a rider who declines looks like a failure |
| `DEPOSIT` from `OUT_FOR_DELIVERY`, `EXPIRED` | Silent | Allowed | Code, harmless: unreachable (section 7) |
| `plan_return`, `assign_leg`, `correct_recipient_phone` | Not in the parcel table | Present | Table |

`tests/parcels/test_state_machine.py` matches the code on every pair. It says its table comes from the documents, but it includes the readings above, and it builds states directly, so it also "proves" the unreachable pairs.

## 3. Findings

### INT-01 - High: no way back for a point or locker parcel on the way
**Evidence.** `domain/parcel.py:392-394` refuses `plan_return` from `IN_TRANSIT` or `AT_HUB` while `failed_attempts < attempt_limit`. Only `record_failed_attempt` raises that count, it needs `OUT_FOR_DELIVERY`, and `start_final_leg` (`:255`) needs a door.
**Why it matters.** If the point closes or the locker faults and the recipient does not consent to a redirect, the only commands that end the journey are a claim for loss or damage. `TAKE_CUSTODY` is refused here too.
**Fix.** The state table has the same hole, so the owner must decide. I suggest `plan_return(return_leg, reason, now)`, where the reason is attempts exhausted (count checked), destination unavailable, or refused by the recipient. Record the reason on `ReturnPlanned`.
**Test.** A collected point parcel with an unavailable destination can be planned back and reaches `RETURNED`.

### INT-02 - High: put back at a hub, then stranded
**Evidence.** `_handover` closes every open leg (`parcel.py:570-586`). `_put_back` (`:592`) and `resolve_dispute_and_resume` (`:309`) restore the state but not the route.
**Sequence, judged by the real rule.** Door parcel at the hub, `HANDOVER` at the hub desk, `PUT_BACK`, dispute resumed. Result: `AT_HUB`, both legs `DONE`. After a rider picks it up, `assign_leg`, `start_final_leg` and `plan_return` all refuse. Redirect with consent or a claim remain.
**Fix.** When resuming to a state on the way with no open leg, require a new final leg plan as an argument, or refuse and make support choose the return.
**Test.** That sequence, asserting an open leg exists or that resume was refused.

### INT-03 - Medium-high: system faults recorded as custody conflicts
**Evidence.** `domain/errors.py:51` (`MissingFactError`) and `:101` (`CustodyMismatchError`) both extend `GuardRefusedError`. The hand-over note tells the applier to store every `GuardRefusedError` as `CONFLICT: WRONG_STATE`.
**Why it matters.** If an adapter fails to supply the arrival deadline, an honest hand-in is stored as a conflict and needs a person. `CustodyMismatchError` for a changed holder should be judged again, as its own message says. `InvalidParcelDataError` from `verify()` has no stated handling at all, and events apply strictly in sequence, so it would block that device.
**Fix.** Three families: refused by a business fact (conflict), stale decision (judge again), and caller fault (roll back, retry, alert). State the mapping in `DESIGN.md`.
**Test.** Each error raised by `apply_custody` belongs to exactly one family; a missing arrival is not a refusal.

### INT-04 - Medium-high: honest offline return becomes a conflict
**Evidence.** `parcel.py:607` requires the event's leg to be the one open return leg. `fail_leg` gives the return leg a new id.
**Sequence.** The return leg is replaced while the rider is offline. The rider's `RETURN` names the old leg. The rule says `APPLY`, because the leg is of kind return, and the aggregate raises `UnknownLegError`.
**Why it matters.** `custody.md` section 5 says server state can lag behind honest offline work.
**Fix.** Accept any leg of this parcel whose kind is `RETURN`, provided one return leg is open, and move the open one.
**Test.** That sequence, asserting the holder is the rider.

### INT-05 - Medium: redirect to the current holder
**Evidence.** `redirect` (`parcel.py:277`) always leaves `IN_TRANSIT`. A seller drops a parcel at shop A, which is not the destination, so it is `IN_TRANSIT` with A as holder. The recipient redirects to A. No later movement can bring it "to" A.
**Why it matters.** No pickup deadline, no "ready to collect" event, no expiry. A handover still works.
**Fix.** If the holder is the new destination, arrive in the same command; it then needs an `Arrival`.
**Test.** Redirect to the holding shop gives `AT_POINT` with a deadline.

### INT-06 - Medium: a return ends an undecided dispute
**Evidence.** `parcel.py:611` sets `dispute=None` without a `DisputeResolved` event. Reachable: attempts used up, redirect to a point, return planned, parcel arrives at the point anyway, dispute opened, `RETURN` applied.
**Why it matters.** The case stays open while the parcel says there is no dispute, and `resolve_dispute` is then refused.
**Fix.** Either keep the dispute through the movement, as `TRANSFER` does, or emit an event that names the case.
**Test.** That sequence, asserting the dispute or an event survives.

### INT-07 - Medium: any case closes a put-back dispute
**Evidence.** `_put_back` stores `case_id=None` (`parcel.py:599`) and `_disputed_in` accepts any id when it is `None` (`:344`). No command attaches a case.
**Fix.** Add `attach_case(case_id)`, allowed once, and refuse resolution while no case is attached.
**Test.** Resolving under an unrelated case is refused; attaching twice is refused.

### INT-08 - Medium: deadline arithmetic
- **Shift after a move** (`parcel.py:313-320`). The full dispute time is added even when the deadline was set during the dispute. With a point deadline set 96 hours into a dispute and resolved an hour later, the parcel gains 97 hours instead of 1. Count from the later of the dispute's start and the arrival.
- **Paused time counted twice.** `ExpiryCheck.paused_for` covers all closed time since the deadline was set, so closures during a dispute are added on top of the shift. Say which side subtracts the overlap.
- **Extension while paused** (`:370`). `deadline_paused` is only written by `expire`, so it is always zero here. A parcel kept alive by a 48-hour outage is refused an extension 30 hours after its nominal deadline. Pass the paused time in, as `expire` does.
- **No length limit.** `ExtensionTerms` caps the count only; ten years was accepted. Add `max_length`.

**Tests.** One for each bullet.

### INT-09 - Medium: decision and event can disagree
**Evidence.** `AcceptedCustody` (`domain/facts.py:134`) checks only that the outcome is `APPLY` with a movement. A `TRANSFER` event with a `HANDOVER` decision was applied and gave `DELIVERED`. A `TRANSFER` into a compartment was applied from `EXPIRED`, `DISPUTED` and `RETURNING`. `ConfirmedPair` (`:156`) accepts a decision reported by the releasing side, which ended that side's own liability.
**Reachability.** The shared rule produces none of these. It takes an applier that pairs the wrong two values, for example in the pending re-check loop.
**Fix.** In `apply_custody`, require `event.movement(kind of the event's leg) == decision.movement`. In `ConfirmedPair`, require `reported_by == "RECEIVING"`. This reuses the rule and copies nothing.
**Test.** The mismatches above are refused.

### INT-10 - Medium: a handover to another recipient id applies
**Evidence.** A `HANDOVER` to `RECIPIENT/someone-else`, with a valid grant, passed the real rule and the aggregate, and that id became the holder. `_return_handover` does check its seller (`parcel.py:617`); `_handover` has no equivalent.
**Why it matters.** The code proves the person, so this is not a release to a stranger. It is a wrong permanent holder in the chain, and a later `PUT_BACK` from the correct id will not match.
**Fix.** Define the recipient holder's id in `custody.md` (the tests use the parcel id) and check it.
**Test.** Another id is refused.

### INT-11 - Medium: legs move without saying so
**Evidence.** `CustodyChanged.leg_id` copies the event's value (`parcel.py:472`), often `None`, not the leg that moved. `Route.picked_up` (`domain/legs.py:180-183`) falls back to the first open leg when the named one is unknown, and `carried_by` replaces an assigned rider without a `LegAssigned` event.
**Why it matters.** Jobs start and finish on leg changes. The job feature would have to work out the leg again, and the first rider's job would stay `ACCEPTED`.
**Fix.** Emit leg started, completed and reassigned facts with the resolved leg id. Flag an unknown leg id on the event rather than refusing it.
**Test.** `COLLECT` without a leg id reports `leg-collect`; a takeover by another rider is visible in the events.

### INT-12 - Medium: the record cannot be stored as modelled
**Evidence.** `ParcelRecord.option` (`domain/record.py:87`) is a full `ChosenOption`: quote id, expiry, size limit, original destination and original leg plans, all validated on load. `docs/domain/model.md` has no columns for these, and the list in `DESIGN.md` names only the platform fee.
**Why it matters.** After booking the aggregate reads only the platform fee and the currency. The repository would have to store or invent the rest, and tightening a quote check later would stop old parcels loading.
**Fix.** Keep a small price snapshot on the record (quote id, total, platform fee, lines) and let `ChosenOption` end at `book`.
**Test.** A record round-trips through the columns the model lists.

### INT-13 - Low
- `verify()` (`record.py:104`) checks holder kind, not id: `RETURNED` with another seller and `AT_POINT` held by a different location both load.
- `confirm_fee` is refused once the parcel was collected from `BOOKED`. A late or repeated payment message will fail in the outbox, so its handler must treat "already past `BOOKED`" as done, and "cancelled" as a refund.
- `RedirectOffer` checks where the new leg ends, not where it starts.
- An arrival during a dispute emits no `ParcelAtPoint`, not even on resume, so nobody is told where to collect.
- A `now` without a time zone raises `TypeError` in `expire`, not a domain error.
- Cancel, leg-failure and approval reasons are free text copied into events, despite the promise that events carry ids only.

## 4. Attempts that failed to break it

`PUT_BACK` twice, to another place, or outside its window. The same confirmation twice, or naming other holders. Expiry after delivery, and delivery after expiry. A late delivery after a return was planned (it closes the return leg). A handover after the return left. An old holder. Three commands in one transaction: version plus three, events in order. A refused command left the record identical every time. In all, 25 of 33 attack cases failed, several on the same finding. So did 4 of 7 further cases, most of them judged by the real rule.

## 5. The 13 chosen readings

| # | Judgement |
|---|---|
| 1 | Accept. Correct the state table |
| 2 | Accept |
| 3 | Accept for now, owner to decide. `custody.md` names the operator as holder of evidence, so a disputed parcel handed to operations becomes a conflict. Safer long term: allow it from `DISPUTED` and stay `DISPUTED`, so that `dispose` cannot follow |
| 4 | Accept. Note that a locker refuses the same situation, and C02 expects the deposit to reassign |
| 5 | Accept the principle, with INT-05, INT-06 and INT-08 fixed |
| 6 | Accept, with INT-05 fixed |
| 7 | Reject as written. Shift only from the later of dispute start and arrival, without counting closures twice |
| 8 | Accept that custody wins. Reject the silent takeover: report it (INT-11) |
| 9 | Accept |
| 10 | Accept, and allow it from `AT_POINT` with an open return leg for consistency |
| 11 | Accept |
| 12 | Accept. `PUT_BACK` should do the same: its dispute starts at device time, which feeds the deadline |
| 13 | Accept. It matches `custody.md`: the rider stays liable even after the shop has delivered the parcel |

## 6. Mutation check

36 single changes; 29 caught, 7 survived the whole parcel suite.

| Change | Result |
|---|---|
| holder recheck removed | Caught by `test_custody_is_refused_for_another_parcel_or_an_old_holder` |
| COLLECT payment guard | Caught by `test_an_unpaid_parcel_is_not_collected` |
| HANDOVER payment guard | Caught by `test_every_release_checks_payment[IN_TRANSIT]` |
| CLAIMED_PAID releases | Caught by `test_every_release_checks_payment[IN_TRANSIT]` |
| release fee guard | Caught by `test_every_release_checks_payment[IN_TRANSIT]` |
| plain DUPLICATE confirms | Caught by `test_only_an_accepted_decision_can_be_applied_or_confirmed` |
| PENDING/CONFLICT decision applied | Caught by `test_only_an_accepted_decision_can_be_applied_or_confirmed` |
| PUT_BACK to another holder | Caught by `test_put_back_in_a_locker_needs_the_item_inside` |
| PUT_BACK without item | Caught by `test_put_back_in_a_locker_needs_the_item_inside` |
| PUT_BACK from RETURNED | Caught by `test_every_state_and_command[RETURNED-PUT_BACK]` |
| TAKE_CUSTODY from DISPUTED | Caught by `test_every_state_and_command[DISPUTED-TAKE_CUSTODY]` |
| claim after DELIVERED | Caught by `test_every_state_and_command[DELIVERED-decide_claim_lost]` |
| expiry ignores pause | Caught by `test_expiry_boundaries` |
| handover grace | Caught by `test_expiry_boundaries` |
| grace boundary | Caught by `test_expiry_boundaries` |
| RETURN on another leg | Caught by `test_a_return_needs_its_own_leg_and_seller` |
| return before attempts used | Caught by `test_a_return_on_the_way_needs_the_attempts_used_up` |
| storage boundary | Caught by `test_unclaimed_goods` |
| storage starts at device time | Caught by `test_unclaimed_goods` |
| same approver twice | Caught by `test_two_different_people_must_approve` |
| version +2 | Caught by `test_every_state_and_command[BOOKED-confirm_fee]` |
| confirm ignores holders | Caught by `test_a_confirmation_must_name_the_same_holders` |
| resolve under another case | Caught by `test_resolving_a_dispute_gives_back_the_time_it_took` |
| no deadline shift after dispute | Caught by `test_resolving_a_dispute_gives_back_the_time_it_took` |
| delivery at server time | Caught by `test_a_shop_offline_all_day` |
| old deadline kept in transit | **Survived** |
| extensions not reset on arrival | Caught by `test_arrival_at_the_point_sets_the_deadline_and_flags_lost_capacity` |
| extensions not counted | Caught by `test_extension_limits` |
| final leg while not held by a rider | **Survived** |
| skipped legs stay open | Caught by `test_custody_moves_legs_that_were_skipped_or_never_assigned` |
| another rider starts final leg | **Survived** |
| latest instead of earliest liable | **Survived** |
| custody start kept after RETURN | **Survived** |
| dispute from EXPIRED forgets expiry | **Survived** |
| legs left open after delivery | **Survived** |
| COD at locker | Caught by `test_booking_guards` |

Survivors that need a test:
- **Another rider starts the final leg**: tests cover only a leg with no rider. Assign rider B, let rider A hold the parcel, and expect a refusal.
- **Legs left open after delivery**: plan a return, apply a late `HANDOVER`, and expect no open leg. Otherwise a return job could outlive the delivery.
- **Dispute from `EXPIRED` forgets expiry**: put back a parcel delivered after expiry, move it, resume, and expect `EXPIRED`.
- **Latest instead of earliest liable holder**: use two unconfirmed hand-offs in a row.

The other three matter less: a rider-less final leg is still refused by the next check, and the stale deadline and custody start are overwritten before they are used again.

## 7. Ports and design for what comes next

**Awkward**
- The applier needs the kind of the event's leg before it can call the rule, and `Parcel` offers only `record.route.leg(id).kind`, which raises for an unknown id. Add `parcel.leg_kind(leg_id)` returning `None`.
- Payments are read twice: `ParcelPayments` before judging and `CustodyFacts.payments` after. The two can differ. Read once and pass the same value to both.
- `CustodyFactsSource` must know whether this event is an arrival in order to compute a deadline, which repeats the decision in `_landed`. Let the parcel say which facts a movement needs.
- `save(expected_version=…)` relies on each handler noting the version before its first command. Let the repository remember what it loaded.
- The kernel's `update_versioned` still stores `expected_version + 1`, so several commands in one transaction would store the wrong version. The unit's own note is right; the kernel must change first.

**Leaks**
- `ParcelRepository.get` takes only an id. The kernel's update needs a scope, and I41 needs an owner check, so the port should require the scope.
- `parcel_event` needs an actor and a cause. No event carries either and no port mentions them. Decide that the command layer adds them, and write it down.
- Frozen records do not enforce I70. Any layer can write `Parcel(replace(parcel.record, status=…))`, and the kernel's architecture test does not look for `replace`. Add that case to the test.

**Over-built**
- `DEPOSIT` from `OUT_FOR_DELIVERY` and `EXPIRED` cannot happen: the first needs a door destination, the second is only reached at a point or in a compartment. Remove both with the special branch at `parcel.py:551`.
- `deadline_paused` is written once, on expiry, and never usefully read.

**Worth keeping**
- One frozen record swapped in after `verify()`, which is why refused commands leave no trace.
- Commands are intentions, with facts passed in as typed values. Tell-Don't-Ask is good inside the aggregate.
- `_MOVEMENTS` and `ALLOWED_STATES` as data; the custody rule is called, never copied.
- `parcel.py` is 701 lines. If it grows, the custody movements are the natural part to split out.

## 8. Order of work

1. Before merge: INT-01 (after the owner decides), INT-02, INT-03, INT-04, and tests for the surviving mutants that matter.
2. Before the custody applier: INT-05 to INT-11 and the port changes above.
3. Before the repository: INT-12 and the kernel version fix.
4. Documents: correct the state table as listed in section 2.

## 9. What I ran

- ✅ Parcel tests in the scratch copy: 542 passed.
- ✅ `ruff check`, `ruff format --check` and `mypy` on the feature; `lint-imports`, 2 contracts kept.
- ✅ Rule against aggregate comparison over every state, holder kind and route.
- ❌ My attack cases, as described in section 4. These failures are the findings.
- ⚠️ The mutation run stopped at the first failing test for each change, so it shows one catching test, not all of them.

## 10. What I did not check

The full `make check`, TypeScript, other features' tests, coverage, and the shared rule itself beyond using it. Nothing was tested with a database, real locks or concurrent transactions; race findings come from ordering commands. The kernel was read only where it touches this unit.
