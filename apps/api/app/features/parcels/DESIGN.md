# Parcels: domain design

Covers the pure domain layer only. The specification is `docs/domain/`.

## Shape

`Parcel` is the only aggregate. It owns its ordered legs (`Route` of `ParcelLeg`), the current holder, unconfirmed hand-offs, the pickup deadline, and any dispute or delivery. All state sits in one frozen `ParcelRecord`. A command checks its guards, builds the next record, verifies it and swaps it in, so a refused command changes nothing. `Parcel(record)` rebuilds a stored parcel and refuses a record that breaks an invariant.

Every command bumps `version` once and records events, which `pull_events()` hands over once. Events carry ids, never names or phone numbers.

| Commands | Purpose |
|---|---|
| `book`, `confirm_fee`, `cancel`, `recipient_refuse`, `correct_recipient_phone` | Before collection |
| `assign_leg`, `fail_leg`, `start_final_leg`, `record_failed_attempt`, `redirect` | On the way |
| `apply_custody`, `confirm_handover` | Apply what the shared custody rule decided |
| `expire`, `extend_deadline`, `open_dispute`, `resolve_dispute_and_resume`, `resolve_dispute_with_return` | Waiting and disputes |
| `plan_return`, `dispose`, `decide_claim` | Returns and endings |

`transitions.py` holds which state allows which command. `facts.py` holds what other features supply: payments, arrival, door events, approvals. The aggregate never looks anything up and never reads a clock.

The custody rule in `packages/rules` decides whether an event applies. The aggregate accepts only an `APPLY` decision (or `CONFIRMS_PAIR` for the second half of a hand-off). It adds only what the rule leaves to it: payment, door evidence, two approvers, the return leg and the parcel's own seller. The applier records such a refusal as a conflict.

## Invariants

| Id | Enforced here | Left to later layers |
|---|---|---|
| I01 one holder | Holder changes only in `apply_custody`; each state permits certain holder kinds | Row lock |
| I03 only from the current holder | Checked again against the holder at apply time | Pending and conflict handling |
| I04 no overwrite on conflict | Only an accepted decision can be applied | Keeping both events |
| I08 `DELIVERED` only from `HANDOVER` | No other path sets it, including dispute resolution | Database |
| I32 no release while payment is due | Collection and every handover check `PaymentFacts` | Computing the facts |
| I34 no pay on delivery at a locker (ADR 0003) | Booking and redirect | Payment tables |
| I38 client never sets a price | Price comes only in a `ChosenOption` | Loading it by quote id |
| I43 stale edits refused | Version bump per command | Comparing on save |
| I70 status only through the aggregate | No setters, frozen record | Architecture test |
| I71 pure domain | import-linter contract | |

## Left out on purpose

Routes, policies, persistence, tracking-number uniqueness, parcel photos, grants, capacity holds, jobs, corrective events, notifications, and computing deadlines from opening hours. `ports.py` is a proposal.

## Readings chosen where the documents differ or are silent

1. `resolve_dispute` cannot set `DELIVERED` (I08). It resumes or returns.
2. A late `HANDOVER` applies from `IN_TRANSIT`, `AT_HUB` and `EXPIRED`, as `custody.md` says.
3. `TAKE_CUSTODY` applies only from `EXPIRED` and `RETURNING`, as the state table says.
4. A missing capacity hold at a point is flagged on the event, not refused: the parcel is there.
5. `EXPIRED`, `DISPUTED` and `RETURNING` survive a `TRANSFER`; only the holder moves. A resolved dispute resumes where the parcel now is.
6. A drop-off at the destination point goes straight to `AT_POINT`. At any other location it is `IN_TRANSIT`, as the table says.
7. Resolving a dispute extends the pickup deadline by the time it was held.
8. Custody wins over leg state: a leg never assigned is assigned and started by the hand-off. A rider who takes custody on the final leg counts as having accepted it.
9. A redirect or return fails a leg in progress, because `replace` is not allowed there. Phone correction stays closed once any final leg has started.
10. A rider who still holds the parcel can use `RETURN_HANDOVER` directly, since a `RETURN` to oneself is malformed. A return leg must exist.
11. `RETURN` also applies from `IN_CUSTODY`, so a seller can reclaim goods.
12. Storage time in custody starts at server time, not device time.
13. A confirmation is accepted in terminal states: it ends liability and changes neither state nor holder.

## Columns the model needs

`parcel_leg`: `stage`, `started_at`, `failure_reason`. `parcel`: `failed_attempts`, `deadline_extensions`, `in_custody_since`, the platform fee, the open dispute (reason, case, start, state to resume) and the delivery (device, releasing holder, earlier state). A table for unconfirmed hand-offs, or a flag on `custody_event`.
