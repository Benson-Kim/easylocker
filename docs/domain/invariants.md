# Invariants

Each row is something the code relies on being true. "Enforced by" names the mechanism that cannot be bypassed; "Proved by" names the test that will exist once the prompt in the last column is done. Test names are the ones the prompts must create.

## Custody

| # | Invariant | Enforced by | Proved by | Prompt |
|---|---|---|---|---|
| I01 | A parcel has exactly one holder | `parcel.holder_kind/holder_id` written only by `CustodyApplier.apply` under `SELECT … FOR UPDATE` on the parcel | `test_custody_property_one_holder` (random interleavings of two devices) | P18 |
| I02 | A device event is applied at most once | Unique `(device_id, sequence)` on `device_event` | `test_duplicate_batch_is_noop` | P18 |
| I03 | A hand-off is accepted only from the current holder | Check 12 in `packages/rules` custody rule; otherwise `PENDING` then `CONFLICT` | Shared vectors `custody/not_holder_*.json`; `test_two_devices_claim_one_parcel` (C29) | P08, P18 |
| I04 | A conflict never overwrites | Applier has no branch that changes holder on `CONFLICT`; both events kept | `test_conflict_keeps_both_events_and_holder` | P18 |
| I05 | Events from one device apply in sequence order | Applier selects the lowest unapplied sequence; gaps wait | `test_gap_waits_then_applies` | P18 |
| I06 | A malformed or badly signed event blocks nothing else | `QUARANTINED` state; applier continues | `test_poison_event_quarantined` (C33), `test_a_malformed_approval_refuses_that_event_and_nothing_behind_it` | P18 |
| I07 | Custody, device, parcel and access history are never edited | No `UPDATE`/`DELETE` grant for the app role; trigger `refuse_mutation` | `test_append_only_tables_refuse_update` | P05, P17 |
| I08 | `DELIVERED` comes only from an applied `HANDOVER` | No other transition to `DELIVERED` in the aggregate; architecture test on writers of `status` | `test_no_delivered_without_handover_event`, `test_from_the_booking_over_a_hub_and_a_point_to_the_recipient` | P21 |
| I09 | Corrections are new events | `resolve_exception` and `Correcting.apply` insert a `CORRECTIVE` custody event; no update path | `test_a_rejected_event_leaves_the_parcel_and_is_still_on_the_chain`, `test_the_correction_is_a_new_entry_and_names_its_record` | P37 |

## Capacity

| # | Invariant | Enforced by | Proved by | Prompt |
|---|---|---|---|---|
| I10 | One active hold per compartment | Partial unique index on `capacity_hold (compartment_id) where released_at is null` | `test_50_reservations_10_compartments` (C01) | P33 |
| I11 | One active hold per parcel | Partial unique index on `capacity_hold (parcel_id) where released_at is null` | `test_parcel_cannot_hold_twice` | P14 |
| I12 | Holds at a location never exceed its limit per size class | Count under `FOR UPDATE` on the location row in `reserve`, with the parcels on their way through | `test_50_reservations_limit_10_point` | P14 |
| I13 | Only `ACTIVE` locations with in-service capacity that fits are offered or reserved | `LocationQuery.offerable`; aggregate re-check at reserve | `test_draining_full_closed_never_offered` (C38) | P13, P15 |
| I14 | No parcel is dispatched to a locker whose grants are not `ARMED` | Guard in `dispatch_to_locker` on `grant_batch.acknowledged_at` | `test_dispatch_blocked_until_ack` | P33 |
| I15 | A compartment is not reused until closed and confirmed empty | Hold of kind `occupied` released only on door-closed plus empty confirmation by capability | `test_reuse_blocked_until_empty` (C07) | P34 |
| I16 | A location closes only when empty | `DRAINING → INACTIVE` only when no unreleased hold and no `passing_parcel` | `test_drain_then_inactive` (C25), `test_a_hub_closes_only_when_the_last_parcel_on_its_way_through_has_left`, `test_a_shop_holding_a_drop_off_for_another_place_stays_open` | P14 |

## Access

| # | Invariant | Enforced by | Proved by | Prompt |
|---|---|---|---|---|
| I20 | A grant is consumed once | `UPDATE … WHERE status in (…) AND consumed_at IS NULL` returning one row; device used-code set | `test_two_validations_one_success`, `test_two_phones_that_sync_at_the_same_moment_deliver_once`; vectors `verifier/used_code_*.json` | P17 |
| I21 | No offline verifier outlives its cap | Expiry inside the signed batch; rule refuses expired entries | Vectors `verifier/expired_*.json` | P08, P17 |
| I22 | Codes are never stored in clear or logged | `code_ciphertext` under an environment key, cleared on consume; redaction filter | `test_code_absent_from_logs_and_rows` | P06, P17 |
| I23 | Attempt limits survive restart, and wrong tries on a device count on the server | Counters persisted on the device and the server; `CODE_REJECTED` counted once per number | `test_lockout_persists_across_restart` (C16), `test_a_wrong_code_or_wrong_digits_open_nothing_and_count`, `test_five_wrong_tries_lock_the_code_on_every_phone` | P17, P45 |
| I24 | Every door open and every release leaves a log row | Event written durably before the action on the device; `access_log` insert in the applier transaction | `test_release_without_event_impossible` | P20, P34 |
| I27 | Waiting never uses up the codes of a hand-off, and after the last one with a wrong try each further code needs a checked person | `may_be_followed`; `codes_tried` counts in the database | `test_waiting_alone_never_uses_up_the_codes`, `test_after_the_last_code_support_checks_the_person_for_each_one_more`, `test_one_more_code_for_goods_of_value_takes_two_people` | P17 |
| I28 | An approval names two different people who each agreed in their own session, and is used once | `Approval.approve`, `Approval.use`; CHECK `two_people` | `test_one_person_asks_and_another_approves`, `test_two_people_approve_in_their_own_sessions_and_the_device_names_the_approval`, `test_two_names_typed_on_the_device_are_not_an_approval` | P17, P18 |
| I29 | A device has only the codes its own rider or place has to check, loses them when they are no longer needed, and never has the recipient's code before a payment on delivery was answered | `Supplying` compares what it holds with what it needs each time it asks; partial unique index on what a device holds | `test_a_parcel_given_to_another_rider_leaves_the_first_phone_and_can_come_back`, `test_the_phone_gets_the_code_only_after_the_seller_confirmed_the_payment`, `test_a_lost_phone_loses_every_code_and_the_people_get_new_ones` | P17, P18 |
| I25 | No bulk-open exists | No command or route accepts more than one compartment; per-device rate cap | Route matrix test; `test_mass_open_rate_capped` (C41) | P32 |
| I26 | An override always has a reason, a time box and, above the threshold, a second approver | `override` row required by `ManualRelease` handler; check that approver differs | `test_override_rules` (C24) | P36 |

## Money

| # | Invariant | Enforced by | Proved by | Prompt |
|---|---|---|---|---|
| I30 | A provider event is applied once | Unique `(provider, provider_event_id)` on `payment_event` | `test_duplicate_callback_applied_once` (C09) | P28 |
| I31 | Payment state moves only on provider events or queries | No client or device route reaches `Payment.apply_provider_result` | Route matrix test | P28, P29 |
| I32 | No release while a due payment is unconfirmed | Guard in the `HANDOVER` transition on `release_entitlement` and `cod_record.status`, both read under the parcel's lock | `test_every_release_path_checks_payment`, `test_a_confirmation_and_a_hand_over_at_once_never_release_unpaid` | P29, P30 |
| I33 | A paid release is never charged twice | Unique `release_entitlement.payment_id`; prompt refused while one is unresolved | `test_paid_then_jam_no_second_charge` (C08, C11) | P30 |
| I34 | The platform never records third-party money as its own | `payment.kind` check has no pay-on-delivery value; `cod_record` has no balance column; import-linter keeps pay on delivery away from payments | `test_cod_never_creates_payment` | P29 |
| I39 | A recipient's claim never releases a parcel, and a device can report nothing stronger | `CodRecord`; no event kind for a confirmation; `Answering` takes a person of the seller only | `test_no_manual_mark_paid` (C30), `test_only_the_holder_can_pass_a_claim_on`, `test_another_seller_finds_nothing_and_staff_cannot_answer` | P29 |
| I75 | Money that somebody said was paid for a parcel that ended without a delivery is in a list until support settles it. No answer of the seller takes it out | `CodRecord.may_be_with_the_seller`, `settle` and its policy; CHECK `settled`; `chase_answers` finds every such parcel | `test_goods_and_money_never_both_end_with_the_seller_unseen`, `test_a_claim_outlives_its_parcel_until_support_settles_it`, `test_the_sellers_word_that_they_paid_back_closes_nothing`, `test_a_payment_waived_to_get_rid_of_a_claim_stays_open_too` | P29 |
| I77 | Nobody is told that the seller was asked before a provider took a message for somebody who can answer, and a claim asks them once | `SELLER_ASKED` in the outbox with the claim; `CodRecord.seller_was_asked`; CHECK `seller_asked` | `test_everyone_who_can_answer_is_asked_at_once_with_what_they_need`, `test_a_repeat_asks_nobody_and_a_new_claim_after_a_no_asks_again`, `test_a_seller_who_could_not_be_reached_is_said_to_be_so_until_somebody_was`, `test_a_buyer_cannot_use_us_to_disturb_a_seller` | P29 |
| I76 | Every pause of the time to collect ends, and its end releases nothing | `CodRecord.chase` (`END_WAIT`); `claims` counts how often it can start | `test_a_seller_who_is_never_reached_does_not_hold_the_parcel_for_ever`, `test_saying_it_over_and_over_does_not_hold_the_shelf` | P29 |
| I35 | A refund never exceeds what was paid | Aggregate check; constraint trigger on sum of refunds per `refund_of` | `test_over_refund_refused_concurrently` | P31 |
| I36 | One statement per organisation per period; one invoice per contract per period | Unique indexes | `test_rerun_creates_nothing` (C27) | P31, P38 |
| I37 | Money in equals recognised fees plus refunds | Property test over random event sequences | `test_money_conservation_property` | P30 |
| I38 | The client never sets a price | `book` takes a quote id; price fields absent from request schemas | `test_mass_assignment_price_refused` | P15, P16 |

## Identity and data

| # | Invariant | Enforced by | Proved by | Prompt |
|---|---|---|---|---|
| I40 | Every route has a policy | Permission-registry walk fails the build for an unprotected route | `test_route_policy_matrix` | P07 |
| I41 | An actor reads and writes only its organisation's records | Policy ownership check on every load by id | `test_cross_organisation_matrix` (C23) | every feature |
| I42 | One checked tax id per organisation kind, legal type and country. Before the check it is only a claim | Unique index on the blind index where `kyc_level > 0`; approving a seller sets it | `test_two_sellers_approved_at_once_with_one_tax_number_leave_one_active` | P09 |
| I43 | Stale edits are refused | `version` column; 409 | `test_stale_write_409` | P06 |
| I44 | Updates are explicit | PUT rejects missing fields; PATCH keeps unspecified ones | `test_put_patch_semantics` | P09 |
| I45 | The last system admin cannot be removed | Aggregate check under lock | `test_last_admin_protected` | P41 |
| I46 | Erasure keeps custody and audit rows but unlinks the person | Anonymise snapshot fields; keep ids | `test_erasure_keeps_chain_unlinkable` | P41 |
| I47 | A page that shows one organisation never writes to another that the same person chose in a second window, nor gets its rows | `refuse_another_organisation`, in `requires`, before the idempotency record, for a request that names its organisation in `X-Expected-Organisation` | `test_a_window_that_shows_the_other_business_changes_nothing`, `test_it_holds_for_booking_too`, `test_a_page_never_gets_the_rows_of_the_other_business`, `test_the_way_back_is_never_refused` | P07 |
| I48 | Nobody becomes platform staff while they belong to another organisation, or the other way round | `IdentityPolicy.join`, `become_staff`; `Users.hold` lets one such change to a person run at a time | `test_a_member_of_a_seller_does_not_become_staff`, `test_staff_do_not_become_a_seller`, `test_both_at_the_same_moment_leave_one` | P07 |
| I49 | What two people agreed to counts only while both still work here and may still decide about it | `ApprovalsInUse` asks `Standing` for every kind; `AskerLeft` for opening a place and for new terms | `test_no_step_is_taken_once_one_of_the_two_is_gone`, `test_new_terms_are_not_approved_for_somebody_who_left`, `test_a_place_does_not_open_for_somebody_who_left`, `test_someone_who_lost_the_role_since_no_longer_counts` | P37 |

## Parties, places and contracts

| # | Invariant | Enforced by | Proved by | Prompt |
|---|---|---|---|---|
| I50 | Nothing new begins without the papers it needs, checked by a second person and in force: a permit for a location, a courier licence for a carrier, a licence and an insurance for a rider. What is on its way still arrives and comes back. I56 may stand in for a hosting agreement, never for a permit | `subjects_with` in quotes, `offerable`, `hubs_for` and `Space.admit`; `assign_rider`; the days on the paper, no job | `test_nobody_is_quoted_or_booked_without_a_licensed_carrier`, `test_a_place_whose_permit_ends_takes_nothing_new_and_opens_again_by_itself`, `test_a_parcel_on_its_way_goes_on_when_the_papers_end`, `test_two_people_cannot_agree_to_go_without_a_permit` | P12, P13 |
| I51 | Platform-signed riders work only while the platform's licence is valid | `assign_rider` asks for the `courier_licence` of the organisation the rider rides for, the operator included | `test_a_parcel_on_its_way_goes_on_when_the_papers_end` | P46 |
| I108 | Nobody checks a paper that they added or that is about them, and one number counts for one subject | `Paper.check`; CHECK `somebody_else`; a lock on the number | `test_nobody_checks_what_they_added`, `test_nobody_keeps_their_own_papers`, `test_a_number_counts_for_one_only` | P12 |
| I52 | Contract detail matches contract kind | Deferred constraint trigger | `test_wrong_detail_refused_by_db` | P12 |
| I53 | A contract ends only when its locations are inactive | Guard in `terminate`; otherwise `TERMINATION_SCHEDULED` | `test_termination_blocked` | P12 |
| I54 | No overlapping shifts or vehicle use | Exclusion constraints | `test_overlap_refused_by_db` | P46 |
| I55 | A point never holds more than its terms allow | I12 with limits from `point_terms` | `test_point_limit_stops_offers`, `test_parcels_on_their_way_through_count_against_the_agreed_limit` | P14 |

## Ways on and ways back

| # | Invariant | Enforced by | Proved by | Prompt |
|---|---|---|---|---|
| I80 | A parcel for a door that is not delivered can go back after a known number of visits, and only what the recipient did uses up their tries | `Parcel.record_failed_attempt`, `FailedVisit.uses_up_a_try`, `VisitRules` | `test_after_three_days_at_a_closed_door_the_seller_can_have_it_back`, `test_a_rider_cannot_use_up_the_tries_from_one_doorstep`, `test_a_visit_that_was_not_safe_costs_the_buyer_nothing_and_has_an_end`, `test_waiting_for_the_sellers_answer_is_no_failed_visit` | P21 |
| I81 | No route is sold that a parcel cannot come home from at a known price | `compose` | `test_a_route_that_a_parcel_cannot_come_home_from_is_not_sold`, `test_no_route_is_sold_that_a_parcel_cannot_come_home_from` | P15 |
| I83 | No delivery and no return to the seller is recorded without a checked code unless two people of support agreed to exactly that one | `SupportCommands._require_two_people`, `Correction`, `Approval.use` | `test_one_person_cannot_turn_a_refused_hand_over_into_a_delivery`, `test_an_approval_of_one_hand_over_does_not_fit_another`, `test_what_was_approved_is_what_is_done`, `test_a_correction_never_gets_round_a_payment` | P37 |
| I84 | A parcel that somebody took in is counted where it is, also when its seller had cancelled it | `Parcel.collect_after_cancel`; the consumer that frees the place looks again | `test_a_box_taken_in_while_its_seller_cancelled_is_counted_and_comes_home_free` | P18 |
| I85 | A record that was honest applies however late the one before it comes, unless a person decided | `Applier._recheck` | `test_honest_records_settle_by_themselves_however_late_the_missing_one_comes`, `test_what_a_person_has_decided_is_not_judged_again` | P18 |
| I86 | Whoever registered a seller does not let it in | `Organisation.decide` | `test_whoever_registered_a_seller_does_not_also_let_it_in` | P09 |
| I87 | A parcel that nothing happens to, and a recipient whose code is locked, become a task with a last day, until it is over | `Alerts.standing_still`, `Alerts.code_locked`; one open task of a kind for a parcel (partial unique index) | `test_a_parcel_that_stands_still_becomes_a_task_once_and_again`, `test_every_state_that_can_last_has_a_limit`, `test_a_locked_code_reaches_the_buyer_and_support_within_the_hour`, `test_whoever_types_wrong_codes_does_not_hold_a_shelf_for_ever` | P37 |
| I82 | A parcel on its way back never waits for its recipient | `is_arrival` and `_landed` look at the open return leg | `test_a_parcel_going_back_is_not_announced_to_the_buyer_when_it_reaches_the_shop` | P18 |
| I88 | Nobody loses time to collect by a place that could not be relied on, and none gets it twice | `location_outage`; `Expiring` refuses while one is owed; `PlaceOutages.ended` | `test_a_fault_costs_the_recipient_no_time`, `test_the_time_is_given_back_once`, `test_a_second_fault_before_the_time_came_back_loses_nothing` | P13 |
| I89 | A Pochi number is shown in full only to the device of whoever is about to give that parcel to its buyer | `payment_at_the_counter`; `Payee.public_number` | `test_only_who_is_about_to_hand_it_over_sees_where_to_pay`, `test_everyone_in_charge_hears_of_it_and_no_trail_holds_the_number` | P29 |
| I90 | Every recipient may look inside before they pay, unless the seller said at booking that the goods are of the closed list, and the recipient was told then | `SealedGoods`; `Capabilities.__post_init__`; `parcels.tell_sealed` | `test_no_place_can_forbid_looking_inside`, `test_sealed_goods_are_announced_before_they_are_sent`, `test_a_seller_cannot_seal_just_anything` | P13 |
| I91 | A refusal ends the wait, costs the recipient no try and goes back by itself; one that was made up stops nobody | `Parcel.refuse`, `SendingRefusedBack` | `test_what_was_not_ordered_goes_back_by_itself`, `test_a_shop_that_lies_about_a_refusal_does_not_stop_the_buyer`, `test_nothing_goes_back_while_the_seller_has_not_said_if_the_money_came` | P18 |
| I92 | Goods that were delivered come back only to whoever handed them over, within 30 minutes, with a reason at a door, and the recipient is told | `_terminal_problem` in the shared rule; `read_payload`; `parcels.tell_put_back` | `test_a_rider_can_take_back_a_wrong_parcel_at_a_door_and_deliver_the_right_one`, `test_a_rider_cannot_take_it_back_after_half_an_hour`, `test_a_rider_who_takes_it_back_says_why` | P18 |
| I93 | Nobody whose work ended checks codes or moves parcels with their phone | `identity.role_ended`; `EndingWork.work_ended`; `DeviceCommands.reactivate` | `test_a_dismissed_riders_phone_stops_and_what_they_have_is_fetched`, `test_a_role_that_ends_elsewhere_does_not_touch_this_phone`, `test_a_phone_is_not_given_back_to_somebody_who_left` | P17 |
| I94 | A rider with parcels who falls silent is somebody's task within the hour, before the parcels are | `WatchedRiders`; `Alerts.rider_silent`; one open task for a person (partial unique index) | `test_a_rider_nobody_hears_of_is_called_and_then_it_is_escalated`, `test_a_rider_whose_phone_speaks_is_not_missed` | P18 |
| I95 | Numbers of people who were named for an emergency are read only while the rider is missed, and who read them is on record | `whom_to_call` | `test_support_sees_whom_to_call_in_order_and_only_then` | P18 |
| I96 | No recipient is sent a code for a place before the parcel is reported there | `Need.tell_now`; `access_grant.announced_at` | `test_the_buyer_hears_when_it_arrives_and_not_before`, `test_nobody_can_have_it_sent_early` | P20 |
| I97 | A shop in service gets other terms only from two people, and worse ones only in good time | `PointTerms.propose`, `approve`; CHECK `next_two_people` | `test_worse_terms_need_a_second_person_and_a_month`, `test_a_late_approval_does_not_shorten_the_notice`, `test_a_new_proposal_needs_a_new_approval` | P13 |
| I98 | Nobody becomes the holder of a colleague's parcels without agreeing to exactly those | `HandingOn`; the shared rule needs a code from rider to rider | `test_one_code_hands_on_all_of_them_and_works_offline`, `test_a_parcel_the_colleague_did_not_agree_to_cannot_be_passed_on`, `test_without_the_code_nothing_moves` | P18 |
| I99 | A parcel keeps the most we pay for it as its quote named it, whatever the setting says later | `ParcelQuotes._liability_cap` reads the setting as it was when the quote was given; `parcel.liability_cap` | `test_the_limit_of_the_quote_holds_when_the_setting_changes_before_the_booking`, `test_a_later_change_never_touches_a_booked_parcel`, `test_after_the_quote_ended_nobody_can_book_under_its_limit` | P15 |
| I100 | A setting that says when two people are needed is changed only by two people, to exactly the value that was asked for | `SettingKey.needs_two`; `SettingRequest.approve`; CHECK `two_people` | `test_nobody_changes_one_alone_and_two_do`, `test_lower_takes_two_as_well`, `test_a_planned_change_is_agreed_to_with_its_day`, `test_two_answers_at_once_make_one_change` | P37 |
| I101 | A staff session that nobody used for an hour is over, whatever its length | `SessionAuthenticator._find`; `session.last_used_at`; `staff.idle_minutes` | `test_an_hour_without_use_ends_it`, `test_one_that_was_never_used_counts_from_its_start`, `test_sellers_and_riders_keep_theirs` | P07 |
| I102 | Every role with the platform is given by two people, never to one of them, and `staff_request` says how each came about | `MemberCommands._require_first_colleague`, `_require_agreed`; `StaffRequest.approve`; CHECK `two_people` | `test_nobody_gives_themselves_a_role`, `test_a_role_is_given_when_a_second_person_agrees`, `test_the_first_administrator_brings_in_one_person_alone`, `test_two_first_colleagues_at_once_leave_one`, `test_an_invitation_that_one_person_sent_before_is_not_enough`, `test_it_makes_an_administrator_and_leaves_a_mark` | P07 |
| I103 | One person is never both administrator and operations | `KEPT_APART`; `IdentityPolicy.keep_apart` under `Users.hold` | `test_one_person_is_not_both_administrator_and_operations`, `test_two_invitations_do_not_make_one_person_both` | P07 |
| I104 | Every look of staff at parcels or saved recipients is on record, a search that finds nothing too, and never what was searched for | `DisclosureLog.listed`, `opened`, `searched_in_vain` | `test_every_search_that_finds_nothing_is_on_record`, `test_a_list_without_a_search_and_a_sellers_own_search_are_not` | P07 |
| I105 | One person of the staff opens a limited number of parcels in an hour, over all their sessions, and somebody else hears of it before anything is refused | `Looks`, counted in Redis for all servers; `ManyLooks` | `test_the_others_are_told_long_before_anything_is_refused`, `test_who_helps_a_caller_goes_on_with_what_is_open`, `test_it_is_one_count_for_a_person_with_two_sign_ins`, `test_the_message_and_the_page_reach_somebody_else` | P07 |
| I106 | What one person did alone with roles, and who opened very many parcels, waits on a page until somebody else has seen it | `StaffNotice.see`; CHECK `somebody_else` | `test_the_first_colleague_hears_that_they_came_in_alone`, `test_it_makes_an_administrator_and_leaves_a_mark`, `test_two_who_see_it_at_once_leave_one_name` | P07 |
| I107 | A hand-over at a place in fault is never lost and never passes unseen | `Applier._left_a_faulty_place`; `location_outage.fault_from`, `fault_until` | `test_what_a_faulty_place_gave_out_stands_and_somebody_looks_at_it`, `test_what_was_given_out_before_or_after_the_fault_is_no_task`, `test_carrying_parcels_away_from_a_faulty_place_is_no_task` | P18 |
| I109 | No buyer is shown to staff who was not counted for that person, and what was refused is refused again | `Looks`; `RateLimiter.see` counts all or none in one step; `NamesOnList.count` before the answer is sent | `test_what_was_refused_is_refused_again`, `test_only_as_many_as_are_left_are_answered_at_the_same_moment`, `test_a_list_counts_each_name_on_it_once_an_hour`, `test_just_under_the_line_all_day_is_seen`, `test_two_servers_never_let_more_through_at_the_same_moment` | P07 |
| I110 | Staff get a buyer's number only by asking for it, and each time it is written down | `ParcelDetail.contact_withheld`; `/parcels/{id}/recipient-contact` | `test_staff_ask_for_a_number_by_itself` | P16 |
| I111 | Nobody accepts an invitation that is too old, or a staff role that one of the two behind it may not give any more | `Membership.has_ended`; `MemberCommands._require_agreed` | `test_an_invitation_ends_after_a_week_and_is_easily_given_again`, `test_an_invitation_ends_when_somebody_behind_it_leaves` | P07 |
| I112 | Whoever took part in something that others have to hear of cannot put it away | `StaffNotice.see` with `took_part` | `test_the_first_colleague_hears_that_they_came_in_alone`, `test_the_others_hear_of_everybody_who_can_agree_from_now_on` | P07 |
| I113 | What people stopped does not move until two people end it, whatever a clock says | `Parcel._require_no_hold`, asked for by `ParcelRepository`; `Supplying`; `Delivering.message_for`; `expire` waits for the time to be given back | `test_every_change_of_a_parcel_asks_or_says_why_not`, `test_a_parcel_is_loaded_and_saved_in_one_place_that_asks_about_holds`, `test_whoever_sends_a_code_asks_about_holds`, `test_a_refused_parcel_on_hold_does_not_go_home_by_itself`, `test_the_same_code_works_again_and_no_time_is_lost` | P16 |
| I114 | A hand-over of a parcel on hold is never lost and never passes unseen | `Applier._held_since`; exception `released_on_hold` | `test_what_an_offline_phone_gave_out_stands_and_somebody_goes_after_it` | P18 |
| I115 | Goods go to an authority only with a paper, a call to the station and two people, or as taken against our will | `Authority`; `Hold.agree_way_out`; CHECK `two_people_end_it`, `authority` | `test_an_officer_without_a_paper_or_a_station_gets_nothing`, `test_an_authority_takes_one_parcel_with_two_names`, `test_what_was_taken_by_force_is_written_down_as_that` | P16 |
| I116 | Nobody outside our staff learns why a parcel does not move | One refusal and one message for all; `on_hold` without a reason; `HANDED_OVER` before `CLOSED` | `test_until_they_may_know_both_sides_see_only_that_it_does_not_move`, `test_what_stops_more_than_one_parcel_takes_two_first` | P16 |
| I117 | Nobody of our staff decides about a parcel that is for them or from a seller they work or worked for, neither alone nor as one of two | `Uninvolved`, asked by each step of staff about one parcel and by `ApprovalCommands`; `is_own_parcel` | `test_the_recipient_neither_writes_nor_agrees_nor_applies`, `test_a_number_somebody_gave_us_to_call_is_theirs_too`, `test_staff_do_nothing_else_with_their_own_parcel`, `test_nobody_names_themselves` | P18 |
| I118 | What two people agreed to about a holder ends when the parcel changes hands | `Correction.apply`; `Chain.moved_since` | `test_an_agreement_ends_when_the_parcel_changed_hands_and_came_back` | P18 |
| I119 | Whoever is made answerable by our word hears of it and can object, and only somebody without a part in it decides | `Answering.tell`, `Objecting`, `require_third_person` | `test_a_rider_hears_that_they_answer_for_a_parcel_and_can_object`, `test_the_people_of_a_shop_hear_it_too`, `test_a_seller_reads_who_sent_it_back_and_can_deny_that_they_asked` | P18 |
| I120 | No seller books without having agreed to the terms in force, and which text that was can be shown for ever | `BookParcelHandler._require_active`; `terms_acceptance` append-only with the digest; `Terms` is never edited | `test_nobody_books_before_there_are_terms_and_they_agreed`, `test_only_who_can_bind_a_seller_agrees_and_only_to_what_they_saw`, `test_nobody_changes_what_was_agreed` | P16 |
| I121 | New terms are published by two people, told before they start, and change nothing for parcels booked before | `Terms.publish`; `terms.tell_sellers`; `terms_at` | `test_one_writes_and_another_publishes_exactly_that`, `test_new_terms_are_told_first_and_stop_nothing_on_its_way` | P16 |
| I122 | Whether a parcel was given out by a right code can always be told from the chain, and is never read as a word about the goods | `receipt_of` | `test_the_right_code_is_what_gave_it_out`, `test_without_a_right_code_it_was_the_word_of_two`, `test_a_code_that_was_replaced_is_no_right_one`, `test_goods_that_came_back_were_not_given_out` | P18 |
| I123 | One parcel has one claim, and each part of it is paid once, whoever tells us | Unique `claim.parcel_id`, `claim_payment (claim_id, part)` and `reference`; `Claim.tell_again` | `test_seller_and_buyer_are_on_one_claim`, `test_the_provider_says_twice_that_it_paid`, `test_each_part_is_paid_once` | P37 |
| I124 | Who prepares, who decides and who pays a claim are different people, and after an objection others than before | `Claim.decide`, `require_other_payer`, `had_a_part`; CHECK `other_people` | `test_a_lost_parcel_is_paid_by_somebody_else_than_who_decided`, `test_a_refusal_is_explained_and_others_look_again` | P37 |
| I125 | Nobody is charged and nothing is paid while somebody objects or the parcel is on hold. Money that is gone is never called unpaid | `who_answers`, `payable_now`, `Claim.was_paid` | `test_nobody_is_charged_and_nobody_paid_while_somebody_objects`, `test_money_that_is_gone_is_never_called_unpaid` | P37 |
| I126 | A claim is measured by the limit, price and terms at booking. That the limit does not count is stated by a person with evidence and agreed by two | `AtBooking`; `Answer`; CHECK `owners_matter` | `test_the_limit_and_terms_are_those_of_the_booking`, `test_what_our_side_did_wrong_takes_two_and_the_owner_hears` | P37 |
| I127 | A parcel that nobody heard of has a claim without anybody asking, and no claim passes its last day in silence | `claims.look_for_missing`, `claims.chase` | `test_a_parcel_nobody_heard_of_has_a_claim_by_itself`, `test_an_unpaid_claim_raises_an_alarm_long_before_the_wall` | P37 |

## Pilot rules

| # | Invariant | Enforced by | Proved by | Prompt |
|---|---|---|---|---|
| I56 | A location opens without its records only when two different people agreed on it as it is now | `ActivationRequest.approve`; CHECK `two_people`; version of the location in the request | `test_nobody_approves_their_own_request`, `test_a_stale_approval_returns_409` | P15 |
| I57 | A seller never books more parcels in a day than its limit | Count under a lock per seller that lasts until the booking commits | `test_bookings_at_the_same_moment_cannot_pass_the_daily_limit` | P15 |
| I58 | A new seller's first parcels pass a person who can see the contents | `FirstParcels` and CHECK `contents_seen` at booking; `Acceptance` when it is collected, released or redirected | `test_the_first_parcels_pass_a_staffed_point_and_show_their_contents`, `test_a_first_parcel_is_handed_in_at_its_drop_off_and_nowhere_else`, `test_a_first_parcel_that_a_rider_fetched_still_passes_its_point`, `test_a_first_parcel_taken_past_its_staffed_point_waits_for_a_person` | P15 |
| I59 | No parcel is cancelled because its reservation ran out, and none loses its place on the road | Expiry touches only the hold, and a collection takes the end off it; the seller is told through the outbox | `test_the_parcel_stays_booked_and_its_seller_is_told_once`, `test_a_place_is_kept_for_as_long_as_the_parcel_is_on_the_road`, `test_the_seller_hears_that_a_parcel_on_the_road_has_no_place` | P15 |

## Messaging and sync

| # | Invariant | Enforced by | Proved by | Prompt |
|---|---|---|---|---|
| I60 | One notification per event, recipient and channel | Unique `dedupe_key` | `test_duplicate_event_sends_once` | P24 |
| I61 | Side effects leave only after commit | Outbox rows in the same transaction; no provider call in a handler | `test_rollback_sends_nothing` | P06 |
| I62 | Messages carry no payment links | Template linter in CI | `test_templates_have_no_links` (C42) | P24 |
| I63 | A USSD flow commits once | `ussd_session.committed` conditional update | `test_repeated_final_step_single_effect` (C37) | P25 |
| I64 | Unsynced events are not silently discarded | Logout and clear blocked or warned; queue caps alert | `test_logout_blocked_while_unsynced` | P20 |
| I65 | Device time never orders events | Applier orders by sequence and receipt; clock used only for display, grant-expiry skew and the arrival, which never leaves less than the shortest notice from receipt | `test_skewed_clock_same_outcome` (C22), `test_a_clock_that_was_reset_does_not_shorten_the_time_to_collect`, `test_a_recipient_told_late_still_has_a_day_of_opening_hours` | P18 |
| I66 | A revoked device's later events are never auto-applied | Check 4 with `revoked_at_sequence` | `test_lost_phone_events_conflict` (C31) | P18 |

## Structure

| # | Invariant | Enforced by | Proved by | Prompt |
|---|---|---|---|---|
| I70 | Status changes only through aggregates | No setters; import-linter and a grep-based architecture test | `test_architecture_status_writers` | P06 |
| I71 | Domain code imports no infrastructure | import-linter contract | CI | P03 |
| I72 | Channel adapters hold no business rules | Adapters may import only command and query handlers | `test_architecture_channels` | P19 |
| I73 | The custody rule and verifier are identical everywhere | One set of JSON vectors run by Python, TypeScript and firmware tests | `make check` fails all three when a vector changes | P08, P45 |
| I74 | Startup never migrates | Migrations only via `make migrate` | `test_app_start_does_not_migrate` | P05 |
