# U7 payments, access grants, unlock commands: deep independent review

Reviewed: branch `feat/p28-payment-grant-domain`, commit `c249ed3`. Date: 2026-12-24. Focus: security and money safety.
Paths are under `apps/api/app/features/`. "Reproduced" means a probe against an unmodified copy of the commit gave the stated result.

## Verdict

**Merge after fixes.** The layers are small and pure, the state tables are nearly complete, and 34 of 40 mutants are killed. Callbacks cannot settle a payment, refunds in progress are held, and codes stay out of `repr`. But several ordinary M-Pesa sequences still lose money or evidence.

Before merge: H1 to H4 and M1. Before the command layer is built on it: the other mediums and the Protocol changes in section 6.

| Feature | Rating | Main weakness |
|---|---|---|
| Payments | 6/10 | Fits the scripted fake better than it fits M-Pesa |
| Access grants | 7/10 | Honest offline releases can be refused; device claims are not tied to a device |
| Unlock commands | 8/10 | Resolving an unknown outcome loses or misdates evidence |

## 1. State tables compared

I built the tables from `state-machines.md` sections 7, 8 and 12 before comparing.

| Machine | Difference | Which side is wrong |
|---|---|---|
| Payment | Callback does not settle | Document. Amend it (section 5) |
| Payment | `PENDING` to `FAILED` on a refused request | Document is silent. Right idea, unsafe guard (H1) |
| Payment | Late success on a closed payment raises a case instead of being "recorded and ignored" | Document. The dossier (1.6) says accept or refund, never ignore |
| Payment | Wrong amount: `PENDING` to `UNKNOWN` | Document is silent. Accept, but the hold does not hold (H4) |
| Grant | `lock` from `ISSUED` and `PUSHED` | Document. Codes can be guessed online before any device is armed |
| Grant | `EXPIRED` or `REVOKED` to `CONSUMED` by an offline use | Table is incomplete; `custody.md` sections 5 and 7 require it |
| Grant | `LOCKED` refuses an earlier honest offline use | Code and document (check 9) agree, and both are wrong (M1) |
| Grant | `ARMED` tracked per device; online grants never pushed | Code is right |
| Unlock | `REQUESTED` to `TIMED_OUT` when expired before sending | Document is silent. Accept |
| Unlock | `SENT` to `DOOR_OPENED` | Document. An acknowledgement can be lost |
| Unlock | Late report leads to `OUTCOME_UNKNOWN` | Document is silent. Accept |

Every other (state, input) pair matches. The tests cover the state products well; what they miss is sequences of two or three inputs, where most findings below sit.

## 2. High findings

### H1. A timed-out prompt followed by a refusal allows a second charge
`payments/domain/payment.py:187-191`, `payments/ports.py:36-47`

`PromptUnanswered` leaves no trace on the payment. If the request is retried and the retry is refused, `never_reached_provider` is still true and the payment becomes `FAILED`. Reproduced: `FAILED`, and `open_charge` with a new key is allowed. The same happens from `UNKNOWN`.

This is a likely sequence. The dossier (1.4) lists "unable to lock subscriber" as a request error, a plausible reply while the first prompt is still on the phone. The customer can then pay both prompts.

The port makes it worse. It promises that "requests repeated with one key reach the payer once", but the dossier's STK field list (1.2) has no idempotency field. The fake removes duplicates by key, so no test can show the problem.

**Fix.**
- Add `begin_prompt(now)`, committed before the call, allowed once. A crash or timeout after it leads to waiting, never to a resend.
- Remember an unanswered attempt. After one, a refusal only asks for a query.
- Replace the port's promise with "sent at most once by the caller", and let the fake deliver two prompts if called twice.

**Tests:** `test_a_refusal_after_an_unanswered_prompt_does_not_fail_the_payment`, `test_a_prompt_is_never_sent_twice_after_a_crash`.

### H2. A refund cannot settle through this port
`payments/ports.py:28-47`, `payments/domain/provider.py` (`StatusAnswer`)

`query_status` returns its answer directly. Only the STK query works that way. Reversal and Transaction Status are asynchronous (dossier 1.5, 1.9): their results arrive at a result URL. Under "a callback is only a hint", a refund's answer is itself a callback, so no refund could ever become `PAID`.

`StatusQuery` also carries no method, direction or receipt, so an adapter cannot choose between STK query, Transaction Status and Pull Transactions.

**Fix.**
- Add method, direction, and the receipt or our conversation id to `StatusQuery`.
- Let `query_status` return "asked" as well as an answer.
- Accept an asynchronous result as a `StatusAnswer` only when it matches a query id we issued and have not yet used, from an allowed source.
- Script this in the fake.

**Tests:** `test_a_refund_settles_from_the_result_of_our_own_query`, `test_a_result_for_a_query_we_never_sent_is_only_a_hint`.

### H3. The M-Pesa receipt is thrown away, so normal payments cannot be refunded
`payments/domain/payment.py:192-203, 206-212, 220`

The STK query reply has no documented receipt number (dossier 1.5); the callback does. `apply_event` ignores `event.receipt`. Once `PAID`, a later answer that carries the receipt is ignored too. Reproduced: `PAID` with `receipt=None`, still `None` after a later answer containing it. `RefundRequest.original_receipt` is required, so the usual STK payment has nothing to refund with.

`DESIGN.md` lists "recovering a missing receipt" as later work, but the aggregate has no method that could accept one.

**Fix.** Keep the callback's receipt as `reported_receipt`. Add `record_receipt(answer)`, valid after settlement, set once; a different value raises a finance case. Refuse to send a refund without a receipt, using a distinct error. Add the column to `model.md`.

**Test:** `test_the_receipt_from_a_callback_survives_a_query_without_one`.

### H4. A disputed amount does not stop the payment from settling
`payments/domain/payment.py:200-203, 213-221, 303-313`

`AMOUNT_NOT_CONFIRMED` raises a case, but nothing consults it afterwards. All reproduced, with a fee of KES 150:

| Sequence | Result |
|---|---|
| Callback says 1, then the query says paid without an amount | `PAID`, 150 refundable |
| Query says 1, then a query says paid without an amount | `PAID`, 150 refundable |
| Query says paid 1, then a query says failed | `FAILED`, and a new prompt is allowed |
| Query settles it, then the callback says 1 | `PAID`, no case raised |

The STK query documents no amount, so the callback is the only evidence of one. The fourth row is therefore a normal ordering, not an exotic one.

**Fix.** While an amount is disputed, only an answer that states the full amount, or finance, may settle the payment. Compare the amount on callbacks for paid payments too. Store the amount and receipt actually seen. A forged callback could then force a hold; that fails safe and is limited by the source check.

**Test:** one parametrised test over the four rows.

## 3. Medium findings

**M1. An honest offline release is refused if the grant is locked before it syncs (medium-high).** `access_grants/domain/grant.py:237-242, 255`
Reproduced with a limit of 3: one wrong code online, two on the offline device, then the right code there. The device counts two misses and opens. On sync the server counts three, locks, and refuses the release as `BAD_GRANT`. The parcel is gone and the server shows a conflict. An attacker guessing online can cause the same thing.
Revoked and expired grants already get the lenient rule. Fix: record `locked_at`; accept a use inside the window and cap as `KnownRiskUse` unless that device had acknowledged the lock. The shared rule's `Grant.covers`, its vectors and check 9 need the same change. Test: `test_a_release_made_before_the_device_knew_of_the_lock_counts`.

**M2. Money on a closed payment is stuck (medium-high).** `payment.py:172-174, 206-212, 247`
After a late success the status stays `EXPIRED`, `refundable` is zero, `request_refund` raises, and new prompts are blocked with no way to lift the block. The customer has paid and the parcel cannot move. The answer's amount and receipt are dropped, so finance has no facts. `DESIGN.md` defers this; it should exist before any real money does. Fix: `accept_late_payment` and `return_late_payment`, both finance commands that require a stored provider answer, so I31 holds. Test: `test_money_conservation_property` (I37), including late successes.

**M3. A device can claim a grant it never held.** `grant.py:123-130, 244-263`
`DeviceUse` has no device id. Reproduced: an online-only grant that was never pushed is consumed by a device report. A stolen or modified phone could report a handover without knowing any code. Fix: add `device_id`, and refuse unless the grant was pushed to that device, leaving a conflict for support. The existing test accepts `ISSUED`; change it.

**M4. Online redemption then blocks its own handover event.** `grant.py:227-233`; `packages/rules/python/easylocker_rules/custody.py:331-334`
`redeem` consumes the grant. The custody rule lets only `TRANSFER` and `RETURN` reuse a grant consumed by their own `handover_id`. For `HANDOVER`, `DEPOSIT` and `COLLECT`, `spent_for` returns true, so a later custody event becomes `GRANT_REUSED` and the parcel never reaches `DELIVERED`. Fix: decide now that online redemption and the custody event commit in one transaction, with the grant judged before it is consumed; write it in both design notes. Test: `test_an_online_handover_is_delivered`.

**M5. The PayBill fallback has no representation.** `payment.py:172, 223`; `provider.py` (`ProviderEvent`)
P28 asks for STK and PayBill on the same intent, and `degraded-modes.md` offers PayBill while a prompt is unresolved. Here the method is frozen and a second payment is refused. A customer who uses PayBill anyway pays twice with nothing to match the money to. A PayBill intent also turns `UNKNOWN` after the 90-second callback wait, which makes no sense for a manual payment. Fix: model several collection attempts under one payment, or a separate "money received" record matched by account reference, and a wait per method.

**M6. Status queries have no budget.** `payment.py:192-203`
Each new event id asks for a query: 1,000 ids gave 1,000 queries. An `UNDECIDED` answer schedules nothing, and no attempt count or next time is stored. M-Pesa publishes no limits but does return spike-arrest and quota errors (dossier 1.4, 1.5), so one noisy payment could starve the rest. Fix: `query_attempts` and `next_query_at` on the payment, at most one outstanding query, backoff with jitter, and a global limiter in the adapter.

**M7. The callback's event id is undefined for STK.** `provider.py` (`ProviderEvent.event_id`)
The callback has no event id of its own (dossier 1.3). If the adapter uses only `CheckoutRequestID`, a first false message makes the real one a `DUPLICATE`, which asks for nothing (reproduced). Fix: state in the port that the id is the request id plus a hash of the normalised result, and test it with recorded fixtures.

**M8. Refund keys can collide with the charge.** `payment.py:243-246`
A refund using the charge's own key is accepted. Reproduced with the fake: `REFUNDED`, zero refunds sent. The planned unique column would stop this, but the aggregate should too. A repeated refund key also raises the same error whether or not the terms match, unlike `open_charge`. Fix: refuse the charge's key; return the first refund for identical terms; raise `IdempotencyKeyReusedError` otherwise.

**M9. A storage extension can be paid twice.** `payment.py:90, 175`; `charging.py:36-38`
The kind is repeatable, so a page refresh that makes a new key charges again (reproduced). Fix: make the subject the specific extension, or refuse while a paid extension has not been applied.

**M10. An answer that names no prompt settles the payment.** `payment.py:297-301`
Reproduced: `prompt_reference=None` gives `PAID`. A handler that mixes up two answers is not caught. Fix: carry `payment_id` in `StatusAnswer`, and require the reference once we know ours.

**M11. A "never acted" answer can be out of date.** `unlock_commands/domain/unlock_command.py:188`
The check uses when the answer arrived, not when the device was asked. A device asked just before expiry can answer "never acted", then open. If the answer is delayed past expiry plus skew, the command becomes `TIMED_OUT` and a second command may be sent. Reproduced, with only `UnexpectedDoorOpening` afterwards. Fix: pass `asked_at` and compare that.

**M12. A closed door can stay recorded as open.** `unlock_command.py:155-156`
In `OUTCOME_UNKNOWN`, reports of opened then closed are dropped. When the query answers `OPENED`, the command ends in `DOOR_OPENED` for good, because the device will not resend an accepted event. I15 frees the compartment only once it is closed. Reproduced. Fix: add `OPENED_AND_CLOSED` to `DoorHistory`, or remember the close and apply it on resolution.

**M13. The rate cap and key reuse are optional for the caller.** `rate_cap.py:39`; `unlock_command.py:128`
`UnlockCommand.request` can be called without `decide_open`, an unresolved-command check or a key comparison. One key reused for another compartment would return the wrong door's command. Fix: one `request_open(order, recent, unresolved, same_key, cap, now)`, in the style of `open_charge`.

**M14. Brute force is bounded per grant only.** `grant.py:274-292`
Each regeneration resets the count: 50 regenerations gave 150 guesses, and the last grant was still live. Each offline device also has its own limit, so the total is about limit × (devices + 1). With six digits and the phone suffix the odds stay low, but nothing raises an alarm. Fix: carry a `generation` count, cap it per parcel and leg, and count failures per parcel, location and source, as P17 requires.

## 4. Low findings

- **L1.** `revoke` raises for a grant that is past expiry but not yet marked, so cancelling a parcel could fail (`grant.py:268-269`, reproduced). Expire it instead and still send the device revocations.
- **L2.** After an offline use of a replaced grant, its successor still opens (reproduced). `KnownRiskUse` should carry `replaced_by` so the handler retires it.
- **L3.** No key version is stored with the verifier. After a server key change, right codes count as wrong and lock the grant (reproduced).
- **L4.** `record_device_rejection` takes no device, time or event id, so it relies wholly on sync to remove duplicates.
- **L5.** `Money.less` hides an over-refund by stopping at zero. After a refund that failed, was replaced, and then proved paid, twice the amount is out and `refundable` reads zero. The finance case does fire. The property test counts only refunds whose status is `PAID`, so it cannot see this.
- **L6.** KES 150.50 is accepted for STK. Whole shillings are confirmed only for C2B, but the adapter must refuse cents, never round.
- **L7.** A non-text code raises `InvalidRuleInputError`, outside the feature's error family. `dataclasses.asdict` on `IssuedGrant` shows the code; ban serialising it.
- **L8.** `OUTCOME_UNKNOWN` has no deadline or owner, which the cross-cutting rules in `CLAUDE.md` require.

## 5. Judgements asked for

**Callback as a hint only: right, keep it, and amend `state-machines.md`.**

- *Security.* STK callbacks are unsigned. An address allow-list is useful but is not proof.
- *Load.* One query per payment is about 5,000 a day at launch and 100,000 in the load test, or just over one a second on average. That is modest, but Safaricom's limits are unpublished, so M6 matters.
- *Cost.* The dossier records no fee for queries. It does not say they are free; ask Safaricom.
- *Outage.* If queries fail while callbacks arrive, payments wait. That is the safe direction and matches "zero releases unconfirmed".
- *Limit.* The query alone is not enough. It proves payment but not the amount or receipt, so the callback must supply those as evidence (H3, H4). Refunds need the asynchronous form (H2).

**Locking from any live state: accept**, with M1. **Offline use of an expired or revoked grant inside the window: accept.** It matches C32 and `custody.md`. Add the device check (M3).

**Code secrecy.** Comparison uses `hmac.compare_digest` in both features. No code, suffix, verifier or key appears in the `repr`s, errors or events I checked. The generator contract is right (six digits, cryptographic source, leading zeros), but only the length and digits can be checked. Ship one implementation with `secrets.randbelow` and wire only that one.

**Bulk open.** No path exists. One compartment per order is enforced by type, and the cap counts per device.

| Documented choice | Judgement |
|---|---|
| Payments: callbacks are hints | Accept, with H2 to H4 |
| Payments: paid after closing raises a case and blocks | Accept the block; reject leaving no exit (M2) |
| Payments: wrong or missing amount | Reject as built (H4). Accept a missing amount only when nothing contradicts it |
| Payments: one paid payment per kind except extensions | Reject the exception (M9) |
| Payments: unsettled refunds stay held; only refunds go out | Accept |
| Grants: lock from any live state; `ARMED` per device; online never pushed | Accept |
| Grants: offline use after expiry or revocation | Accept, with M3 |
| Grants: another rider's attempt is not counted | Accept; it reveals nothing about the code. Rate-limit it per source |
| Grants: `transfer` purpose; leg and suffix rules | Accept; add `transfer` to `model.md` |
| Grants: per-device verifier on `grant_batch_item` | Accept; the single column in `model.md` cannot work |
| Unlock: `SENT` to `DOOR_OPENED`; late reports ask again; history per command | Accept, with M12 |
| Unlock: "never acted" final after expiry plus skew | Reject as built (M11) |
| Unlock: opening after `FAILED` raises an event; commit before transmitting | Accept |

## 6. Repository Protocols

**All three.** `save` takes an expected version (payments, grants), but no aggregate or finder returns one. Return it with the aggregate.

**Payments**
- `lock_subject` needs a real lock target. Subjects are of several kinds, so use an advisory lock on (kind, id). A key held by another subject is outside that lock; map the unique violation to `IdempotencyKeyReusedError`.
- `record_event` and `seen_event_ids` both remove duplicates. If the row is inserted before the aggregate loads, every event looks like a duplicate. Choose one; I suggest the unique index.
- A callback can arrive before the accepted reply is saved, so `find_locked_by_prompt` finds nothing. Keep the event with no payment and match it again when the reference is stored, or the receipt is lost.
- Lock the original before its refund, always in that order.
- `overdue` should select on `next_query_at` (M6).

**Access grants**
- Nothing reads `code_ciphertext` back, yet resending and per-device verifiers both need it. Add a narrow, audited `code_for_delivery`.
- Clear the ciphertext on every final state, not only on consume.
- `live_for_parcel_locked` must define whether overdue rows count (L1).

**Unlock commands**
- `awaiting` does not list `OUTCOME_UNKNOWN` or a `REQUESTED` command that was never sent. Both would be forgotten.
- The nonce needs a unique index.

## 7. Mutation check

40 mutants, one at a time, each against its own feature's tests: **34 killed, 6 survived**.

| Feature | Killed | Survived |
|---|---|---|
| Payments (17) | Duplicate event; wrong amount; missing amount; held refunds; refund cap; late-payment block; other prompt; refusal after a sign; key terms; currency mix; late-paid refund; query after contradiction; re-settling; reopened refund line | P10 `refund_of` link; P11 refund amount link; P14 subject comparison in `open_charge` |
| Grants (13) | Attempt count; lock; rider online; rider offline; locked offline; other handover; cap; online push; double regeneration; code length; known-risk event; unknown device | G12 `repr=False` on `sealed` (equivalent: the shared type hides the verifier itself) |
| Unlock (10) | Nonce; expired send; late report; early "never acted"; cap off by one; cap across devices; many compartments; unexpected opening | U9 `!=` for `compare_digest` (tests cannot see timing); U10 `is_unresolved` |

Tests to add: P10 and P11 with a refund that has the right id but wrong terms; P14 with a paid payment of another subject in `earlier`; U10 over every status, since the second-command guard will depend on it.

## 8. What I ran

All in a scratch copy made with `git archive c249ed3`; the worktree was not touched.

| Check | Result |
|---|---|
| Tests of the three features | 450 passed |
| mypy strict on `apps/api/app` | Clean, 30 files |
| ruff check and format on `apps/api` | Clean |
| import-linter | 3 contracts kept |
| 28 attack probes | Results quoted above |

## 9. What I did not check

- `make check` as a whole, the other apps, and the TypeScript rules.
- A merge with the kernel branch, whose status-writer test needs a change according to the unit's hand-over note.
- Real concurrency: there is no storage yet, so I20, I30 and I35 are judged only in memory.
- Any provider behaviour. Statements about M-Pesa come from the dossier, which marks several as not found.
- M4 was shown through `Grant.spent_for`, not a full custody run.
