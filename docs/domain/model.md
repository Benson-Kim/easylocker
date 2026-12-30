# Data model

PostgreSQL. Conventions for every table unless stated:

- `id uuid` primary key; `created_at`, `updated_at timestamptz not null`.
- `version int not null default 1` on rows two people can edit (marked **v**).
- Append-only tables (marked **A**) have no `updated_at`; the application role has no `UPDATE` or `DELETE` on them and a trigger refuses both.
- Money is `numeric(12,2)` with a `currency char(3)` beside it. Times are UTC. Enumerations are `text` with a `CHECK`.
- `?` marks a nullable column. `→` marks a foreign key. **U** unique, **I** indexed.
- Field types: `text`, `int`, `bool`, `ts` (timestamptz), `date`, `num` (numeric), `json` (jsonb), `bytes` (bytea), `geo` (two `double precision` columns, latitude and longitude).

## Overview

```mermaid
erDiagram
    ORGANISATION ||--o{ ORGANISATION_MEMBER : has
    USER ||--o{ ORGANISATION_MEMBER : joins
    ORGANISATION ||--o{ CONTRACT : signs
    ORGANISATION ||--o{ LOCATION : hosts
    ORGANISATION ||--o{ RATE_CARD : publishes
    ORGANISATION ||--o{ PARCEL : sends
    LOCATION ||--o| LOCKER_UNIT : "is (kind locker)"
    LOCKER_UNIT ||--o{ COMPARTMENT : contains
    COMPARTMENT_TYPE ||--o{ COMPARTMENT : sizes
    PARCEL ||--|{ PARCEL_LEG : "travels by"
    PARCEL ||--o{ PARCEL_EVENT : history
    PARCEL ||--o{ CUSTODY_EVENT : "held through"
    PARCEL ||--o{ ACCESS_GRANT : "opened by"
    PARCEL ||--o{ CAPACITY_HOLD : reserves
    PARCEL ||--o| COD_RECORD : "may expect"
    PARCEL ||--o{ PAYMENT : "fee for"
    PARCEL ||--o{ CASE : about
    PARCEL_LEG ||--o| JOB : "done as"
    PARCEL_LEG }o--o{ MANIFEST : "listed on"
    DEVICE ||--o{ DEVICE_EVENT : logs
    DEVICE_EVENT ||--o| CUSTODY_EVENT : "may be"
    DEVICE_EVENT ||--|| DEVICE_EVENT_OUTCOME : "ended as"
    DEVICE ||--o{ GRANT_BATCH : receives
    GRANT_BATCH }o--o{ ACCESS_GRANT : carries
    LOCATION ||--o{ DEVICE : "paired to"
    USER ||--o{ DEVICE : "paired to"
    LOCATION ||--o{ CAPACITY_HOLD : limits
    COMPARTMENT ||--o{ CAPACITY_HOLD : holds
    CUSTODY_EVENT }o--o{ CUSTODY_EXCEPTION : "disputed in"
    PAYMENT ||--o{ PAYMENT_EVENT : "moved by"
    CASE ||--o| CLAIM : "may raise"
```

## 1. Identity

**user** **v** — `phone text? U` (E.164), `email text? U`, `password_hash text?` (argon2id), `full_name text`, `status text` (active, locked, disabled), `failed_logins int` and `locked_until ts?` (no longer used, to be dropped), `last_login_at ts?`. Check: phone or email present. **emergency_contact** — `user_id → U`, `name text?`, `phone text?`: whom to call when this person falls silent at work, and for nothing else. Empty once taken back.

**staff_request** **v** — how a staff role came about: `organisation_id →`, `full_name text?` and `phone text?` for a new person, or `member_version int?` for a change, `member_id →?` (the membership that came of it), `role →`, `reason text`, `requested_by →?` (none in an emergency), `status open|approved|declined|lapsed|alone|emergency`, `expires_at ts`, `decided_by →?`, `decided_at ts?`. One open for a person.

**staff_notice** **v** — what somebody else of the platform has to see: `kind text` (emergency_admin, first_colleague, many_parcels, many_parcels_in_a_day, new_approver), `person_id →` (whom it is about), `request_id →?`, `seen_by →?` (nobody who took part in it), `seen_at ts?`.

**session** — `user_id →`, `token_hash bytes U`, `organisation_id →?` (the one the person acts for), `method text` (password, code, password_and_code; staff roles count only in the last), `created_ip inet?`, `expires_at ts I` (12 hours for staff, 7 days for sellers and dispatchers, 30 days for riders and point staff; the shortest of a person's roles), `first_used_at ts?`, `last_used_at ts?` (written once a minute, for sessions with a staff role, which end after `staff.idle_minutes` without use), `revoked_at ts?`. A `device_id →?` is added with the device table.

**login_code** — `user_id →`, `code_hmac bytes`, `expires_at ts`, `attempts int`, `consumed_at ts?`. One live code per user (partial **U** where unconsumed).

**role** — `key text U` (system_admin, operations, support, finance, maintenance, seller_admin, seller_staff, carrier_dispatcher, rider, point_staff). Permissions are a registry in code, not a table.

**role_placement** — `role_id →`, `organisation_kind text`; primary key on both. Which roles exist in which kind of organisation. Migrations write it and `role`; the application only reads them.

**organisation** **v** — `kind text` (operator, seller, carrier, point_host, site_host), `code text` (**U** with kind), `legal_type text` (individual, business), `name text`, `tax_id_ciphertext bytes?`, `tax_id_blind_index bytes?` (**U** with `kind`, `legal_type`, `country` where `kyc_level > 0`; a claim before that), `country char(2)`, `phone text`, `email text?`, `address text?`, `status text` (pending, active, suspended, closed), `kyc_level int`, `limits json`, `registered_by_id →?`. One row of kind operator.

**organisation_member** **v** — `organisation_id →`, `organisation_kind text`, `user_id →`, `role_id →`, `status text` (invited, active, removed), `invited_name text?`, `invited_phone text?` (what the inviter typed, kept until the person accepts). **U** `(organisation_id, user_id, role_id)`. Foreign keys `(organisation_id, organisation_kind)` → organisation and `(role_id, organisation_kind)` → role_placement refuse a role in the wrong kind of organisation.

**organisation_decision** (append-only) — `organisation_id →`, `organisation_version int` (**U** with the organisation), `decision text` (approved, rejected, suspended, reinstated), `reason text`, `decided_by →`.

**document** **v** — `organisation_id →`, `kind text` (kyc, licence, insurance, permit, contract, evidence), `object_key text`, `content_sha256 bytes`, `mime text`, `size_bytes int`, `review_status text` (pending, accepted, rejected), `reviewed_by →?`, `expires_on date?`. A `rider_profile_id →?` is added with rider profiles.

**terms** **v** — `text_en text`, `text_sw text`, `what_changed text`, `approved_reference text`, `wanted_start ts?`, `written_by →`, `status text` (draft, published, withdrawn), `number int? U`, `starts_at ts?`, `published_by →?` (never `written_by`), `published_at ts?`, `withdrawn_by →?`, `withdrawn_at ts?`. **U** one draft.

**terms_acceptance** (append-only) — `organisation_id →`, `terms_id →` (**U** together), `accepted_by →`, `language text` (en, sw), `digest text`.

**hold** **v** — `scope text` (parcel, seller, place, everything), `subject_id uuid? I`, `grounds text` (drugs, weapon, stolen, fake, wildlife, fraud, danger, asked_by_authority, other), `status text` (asked, placed, agreed, handed_over, declined, lifted, closed), `placed_by →`, `in_force_since ts?`, `agreed_by →?` (never `placed_by`), `due_at ts`, `chased_for ts?`, `way_out text?` (lift, hand_over), `way_out_asked_by →?`, `way_out_asked_at ts?`, `may_tell bool?`, `officer_name`, `officer_number`, `station`, `paper` (court_order, warrant, written_demand, none), `paper_number`, `confirmed_by`, `goods_list_reference`, `taken_against_our_will`, `ended_by →?` (never `way_out_asked_by`), `ended_at ts?`, `told_by →?`, `settled_through uuid?`, `settled_at ts?`. **U** one open hold for a scope and subject.

**hold_note** (append-only) — `hold_id →`, `hold_version int` (**U** with the hold), `step text`, `by →`, `text text`.

**compliance_paper** **v** — `subject_kind text` (location, organisation, rider), `subject_id uuid I`, `kind text` (business_permit, hosting_agreement, courier_licence, carrier_agreement, liability_insurance, compliance_certificate, riding_licence, motor_insurance, no_motor), `number text`, `number_key text I` (letters and digits only), `issuer text`, `holder_name text`, `valid_from date`, `valid_to date`, `file_reference text` (where the copy is kept, never a link), `licence_classes text[]`, `vehicle_kind text?`, `vehicle_registration text?`, `covers_delivery bool?`, `status text` (waiting, checked, refused, withdrawn), `owner_id →`, `added_by →`, `checked_by →?` (never `added_by` or the subject), `checked_at ts?`, `checked_how text?` (issuers_list, asked_issuer, original_seen), `last_confirmed_at ts?`, `ended_by →?`, `ended_at ts?`, `end_reason text?`. What is written on it never changes. Whether it is over is read from its dates.

## 2. Parties

**seller_profile** **v** — `organisation_id → U`, `default_till text?` or `pochi_number text?` (payee for pay-on-delivery: exactly one; 5 to 7 digits, or a Kenyan mobile number; not verified), `payee_name text?` (typed by the seller, needed with Pochi). `fee_balance num`, `currency` and `prepay_required bool` come with the platform fee.

**carrier_profile** — `organisation_id → U`, `accepts_platform_jobs bool`, `waybill_prefix text?`, `plan text?`.

**rider_profile** **v** — `user_id → U`, `organisation_id →` (seller, carrier or operator), `engagement text` (seller_own, partner, freelance, employed), `status text` (applied, vetted, active, suspended, left), `photo_object_key text?`, `vehicle_kind text` (motorcycle, bicycle, van, foot), `hired_on date?`. No salary column (H14).

**saved_recipient** **v** — `organisation_id →`, `name text`, `phone text`, `email text?`, `address_id →?` (of the same organisation). **U** `(organisation_id, phone)`.

**message_preference** — `phone text` **U**, `language text`, `stopped text[]` (coming, last_day, late). Of people without an account, by the number their parcels are booked for. What a person needs to get a parcel cannot be stopped.

**recipient_flag** — `phone_hash bytes U`, `prepay_required bool`, `accessibility_low_door bool`, `refusals int`, `preferred_language text?`. Keyed by a hash of the phone so it survives across sellers without building a profile.

## 3. Places

**location** **v** — `organisation_id →` (host), `kind text` (point, desk, hub, locker), `code text` (**U** per organisation), `name text`, `address text`, `landmark text?`, `area text`, `area_key text` (for comparing), `position geo I`, `plus_code text?`, `timezone text`, `status text` (planned, active, offline, fault, draining, inactive, suspended), `capabilities json` (takes_counter_payment, checks_id, has_printer; inspection_allowed is always true), `max_parcel dims+weight`, `contract_id →?`, `placement_start date?`, `placement_end date?`, `last_contact_at ts?`, `schedule_version int`.

**opening_hours** **A** — `location_id →`, `schedule_version int`, `weekday int`, `opens time`, `closes time`. **opening_exception** **A** — `location_id →`, `schedule_version int`, `on_date date`, `closed bool`, `opens time?`, `closes time?`. A change adds a whole new set. Only the location's current `schedule_version` counts.

**location_activation_request** **v** — `organisation_id →` (host), `location_id →` (**U** where open), `location_version int`, `waived json` (the records known to be missing), `reason text`, `requested_by →`, `status text` (open, approved, declined, lapsed), `decided_by →?` (never the requester when approved), `decided_at ts?`.

**location_outage** — `location_id → I`, `started_at ts`, `ended_at ts?`, `people_told bool`, `time_returned_at ts?` (once the parcels waiting there had it added), `fault_from ts?`, `fault_until ts?`. One open at a time.

**point_terms** **v** — `location_id → U`, `commission_per_parcel num`, `currency`, `max_parcels int`, `max_hold_days int`, `effective_from date`; `next_commission num?`, `next_max_parcels int?`, `next_max_hold_days int?`, `next_effective_from date?`, `next_proposed_by →?`, `next_approved_by →?` (another person).

**locker_unit** — `location_id → U`, `serial text U`, `capabilities json` (door_sensor, occupancy_sensor, camera, keypad, screen, offline_codes, battery_report), `battery_pct int?`, `on_mains bool?`, `payment_methods text[]` (replaces LOCKER_PAYMENT_METHOD).

**compartment_type** — `key text U` (S, M, L, …), `inner_length_mm`, `inner_width_mm`, `inner_height_mm int`, `max_weight_g int`.

**compartment** **v** — `locker_unit_id →`, `number int` (**U** with unit), `compartment_type_id →`, `physical_state text` (in_service, out_of_service, door_fault), `low_reach bool`, `bus_address int`, `bus_channel int`.

**address** — `organisation_id →` (who entered it, **U** with `id`), `free_text text`, `landmark text?`, `pin geo?`, `pin_confirmed_by text?` (recipient, seller; empty when nobody has), `plus_code text?`, `area text?`. Never edited: a correction is a new row.

**seller_collection_address** **v** — `organisation_id → U`, `address_id →` (of the same organisation). Where the seller's parcels are picked up. Its area must be on the fixed list in `app/shared/areas.py`.

**delivery_place** — `phone_hash bytes I`, `area text`, `position geo`, `confidence real`, `verified_handovers int`, `last_used_at ts`. **U** `(phone_hash, area)`. Written only from code-verified door handovers.

## 4. Commercial

**rate_card** **v** — `organisation_id →` (carrier, rider group, point host, or operator for the markup), `kind text` (party, platform), `name text`, `currency`, `rules_version int`, `status text` (draft, published, retired), `effective_from ts?` (set when published), `effective_to ts?`. Partial **U** `(organisation_id, kind) where status = 'published' and effective_to is null`.

**rate_rule** **A** — `rate_card_id →`, `rules_version int`, `leg_kind text` (collect, line_haul, door, locker_handling, return, platform_fee; point handling is priced by `point_terms`), `service text` (same_day, next_day, standard), `zone_from text?`, `zone_to text?` (each with a `_key` for comparing), `weight_from_g int` (excluded), `weight_to_g int` (included), `price num`, `payee_organisation_id →` (always the card's organisation).

**contract** **v** — `number text U`, `organisation_id →`, `kind text` (site_purchase, site_lease, point_hosting, carrier_service, seller_plan, rider_employment), `status text`, `signed_at ts?`, `signer_name text?`, `signed_document_id →?`, `signed_file_sha256 bytes?`, `terminates_on date?`.

**contract_site_purchase** — `contract_id → U`, `cadastral_number text`, `purchase_value num`, `currency`, `ownership_transfer_date date`.
**contract_site_lease** — `contract_id → U`, `rental_start date`, `rental_end date?`, `monthly_rent num`, `currency`, `notice_period_days int`. Check: end after start.
**contract_terms** — `contract_id → U`, `terms json` for the other kinds (commission, plan price, shift pattern), validated per kind in the aggregate.

A deferred trigger checks that the detail row matches `contract.kind`.

## 5. Parcel

**parcel** **v** — `tracking_number text U`, `seller_organisation_id → I`, `booked_via text` (portal, link, ussd, desk, api), `recipient_name text`, `recipient_phone text`, `recipient_phone_hash bytes I`, `recipient_email text?`, `length_mm`, `width_mm`, `height_mm`, `weight_g int`, `contents text`, `declared_value num?`, `prohibited_ack_at ts`, `refused_goods_version int?`, `sealed_goods text?` (cosmetics, underwear, food_supplements, hygiene), `is_discreet bool` (name neither the goods nor the seller to the recipient before the phone was checked), `pickup_area text?`, `drop_off_location_id uuid?`, `contents_check_required bool`, `service text`, `destination_kind text` (door, point, locker), `destination_location_id →?`, `destination_address_id →?`, `quote_id uuid U`, `price_total num`, `platform_fee num`, `liability_cap num?` (the most we pay when it is lost, as its quote said; empty on parcels booked before this was kept), `currency`, `price_breakdown json` (label, amount, payee, rule version), `cod_expected num`, `status text I`, `holder_kind text`, `holder_id uuid` (the parcel's own id for the recipient), `unconfirmed_handoffs json`, `failed_attempts int`, `uncounted_visits int`, `last_visit_at ts?`, `door_refused_at ts?`, `refusal_reason text?` (not_ordered, damaged, changed_mind; counts only with `door_refused_at`), `refusal_in_doubt bool` (a person has to find out first), `refused_by_recipient bool` (they said so themselves), `redirect_consent_at ts?`, `cancel_reason text?`, `cancel_note text?`, `pickup_deadline ts? I`, `deadline_paused interval`, `deadline_paused_since ts?`, `deadline_extensions int`, `delivered_at ts?`, `delivered_by_device_id uuid?`, `delivered_from_kind`, `delivered_from_id`, `delivered_from_status`, `dispute_reason text?`, `dispute_case_id uuid?`, `dispute_opened_at ts?`, `dispute_resume_status text?`, `dispute_arrived_at ts?`, `dispute_over_capacity bool?`, `in_custody_since ts?`, `custody_approval json?`, `disposal_approval json?`, `returned_at ts?`. `created_at` is when it was booked. The destination address belongs to the same organisation. `recipient_phone_hash` waits for its first reader and an index key. Enumerated values are stored in capitals, as the domain names them.

Check: exactly one of `destination_location_id`, `destination_address_id`. Check: `cod_expected = 0` when `destination_kind = 'locker'`.

**parcel_leg** — `parcel_id →`, `seq int` (**U** with parcel), `stage int`, `kind text` (collect, line_haul, final, return), `from_kind`, `from_id`, `to_kind`, `to_id`, `carrier_organisation_id →?`, `carrier_name text?` and `carrier_licence text?` (as they were when the leg was planned), `rider_id uuid?` (the same id a `RIDER` holder has), `status text`, `price num` (in the parcel's currency), `payee_organisation_id →?`, `started_at ts?`, `closed_because text?`, `failure_note text`, `assigned_by uuid?`.

**parcel_event** **A** — `parcel_id →`, `parcel_version int`, `ordinal int` (**U** together, in the order it happened), `type text`, `schema_version int`, `from_status text?`, `to_status text`, `actor_kind text` (person, device, provider, system, anonymous), `actor_id uuid?`, `cause_id uuid?` (custody event, payment, case), `occurred_at ts`, `data json`.

**parcel_photo** — `parcel_id →`, `stage text` (booking, collect, deposit, handover, dispute), `object_key text`, `content_sha256 bytes`, `taken_by_device →?`.

**buyer_visit** — `parcel_id → I`, `token_hash bytes U`, `phone_mark bytes` (made from the token and the recipient's phone, so a corrected phone ends it), `standing text` (link, reader, owner), `phone_checked_until ts?` (they typed a code we sent to the phone), `expires_at ts I`. One browser of somebody without an account, for one parcel. Deleted once expired. **buyer_link** — the same without a standing, and `opened_by uuid?` (the visit that pressed it first). Made by the seller to pass on; no message of ours carries it. **buyer_parcel** — `parcel_id → U`, `accepted_at ts?` (the recipient said that it is theirs; it does not count once the phone was corrected), `code_asked_at ts?` (they last asked for the code again), `refused_at ts?` (they said themselves that they do not want it), `collector_name text?` (whom they let collect, for the shop to compare with an ID), `collector_at ts?`, `collector_gone_at ts?`, `code_was_replaced bool` (when the name was taken back). **buyer_phone_check** — `parcel_id →? I` (empty when nobody has the number that was typed: whoever asked is not told), `visit_id uuid?` or `token_hash bytes? U` (who asked), `wish text` (other_collector, other_place, refuse, see), `wrong_tries int`, `expires_at ts I`, `used_at ts?`, `sent_at ts?`, `was_held bool` (too many were sent to everybody together). The code follows from the id and a key and is not kept. Only the newest of a parcel works. Deleted a day after it expired.

## 6. Custody and devices

**device** **v** — `organisation_id → I`, `kind text` (field_phone, desk, locker_controller, operations), `algorithm text` (ed25519, p256), `public_key bytes`, `key_fingerprint bytes U`, `claimed_protection text`, `verified_protection text?`, `sealed_verifier bytes`, `user_id →?`, `location_id →?`, `registered_by →`, `status text` (registered, active, suspended, revoked), `app_version text?`, `model text?`, `release_ring int`, `last_contact_at ts? I`, `last_sequence bigint`, `acknowledged_through bigint`, `judged_through bigint`, `effective_at ts?`, `revoked_at ts?`, `revocation_reason text?`, `revoked_at_sequence bigint?`, `revoked_by →?`, `suspended_at ts?`, `suspension_reason text?`, `suspension_note text?`, `suspended_by →?` (empty when the server did it), `replaces_device_id →?`, `replaced_last_sequence bigint?`, `approved_by →?`, `approved_at ts?`, `flagged_at ts?`, `flag_reason text?`, `battery_pct int?`. Checks: exactly one of `user_id` and `location_id`; the approver neither paired nor uses it; `judged_through <= acknowledged_through`.

**device_event** **A** — `device_id →`, `sequence bigint` (**U** with device), `receipt_order bigint U`, `kind text?`, `payload json?`, `prev_hash bytes?`, `signature bytes?`, `event_hash bytes`, `raw bytes` (the entry as received), `status_at_receipt text`, `revoked_at_sequence bigint?` (both as the device stood on receipt), `occurred_at ts?`, `received_at ts I`. Strictly append-only: what became of an event is in `device_event_outcome`. The optional fields are empty when the entry could not be read.

**device_event_outcome** — `device_event_id → U`, `applied_state text` (received, applied, duplicate, pending, conflict, quarantined, resolved), `reason text?`, `flags text[]`, `own_flags text[]`, `movement text?`, `reported_by text?`, `parcel_id uuid?`, `handover_id uuid?` (only with a parcel), `previous_effective_at ts?`, `effective_at ts?`, `received_at ts`, `judged_at ts?`, `applied_at ts?`, `awaiting_confirmation bool`, `confirmed_at ts?`. One row per event, written as `received` in the transaction that stores the event. The applier updates this row and never the event. `parcel_id` has no foreign key, because an event can arrive before its parcel.

**stray_event** **A** — `device_id →`, `sequence bigint?`, `raw bytes`, `raw_hash bytes` (**U** with device), `reason text`, `received_at ts`. An entry that has no number of its own in the log: unreadable or foreign with no hole to fill, a second event under a taken number, one that arrived after its gap was closed, or one too far ahead.

**device_gap** **A** — `device_id →`, `first_missing bigint` (**U** with device), `last_missing bigint`, `reason text`, `decided_by →`. Support's decision to give up on missing numbers.

**custody_event** **A** — `chain_order bigint U`, `device_event_id →? U`, `parcel_id → I`, `leg_id uuid?`, `kind text`, `from_kind`, `from_id`, `to_kind`, `to_id`, `handover_id uuid I`, `grant_id uuid?`, `occurred_at ts` (the effective time), `stated_at ts?` (the time on the paper), `lat_e7 int?`, `lon_e7 int?`, `accuracy_m int?`, `distance_m int?`, `manual bool`, `corrects uuid[]` (for `CORRECTIVE`: the device events it settles, or the correction it was written from), `resolver_user_id →?`, `correction_id →?`.

**custody_correction** **v** — `parcel_id → I`, `from_kind`, `from_id`, `to_kind`, `to_id`, `happened_at ts`, `evidence text`, `recipient_agrees bool`, `written_by →`, `applied_at ts?`, `applied_by →?`. Check: a recipient has it only when they agree.

**custody_exception** **v** — `parcel_id uuid? I`, `device_id →? I`, `kind text` (not_holder, grant_reused, bad_grant, revoked_device, device_not_active, wrong_device, after_terminal, wrong_state, bad_time, quarantined, unconfirmed, contents_unknown, sequence_gap, missing_events, put_back, collected_after_cancel, code_locked, standing_still, phone_on_hold, left_with_parcels, rider_silent, released_in_fault, not_found_at_shop, shop_problem), `person_id →?` (phone_on_hold, left_with_parcels, rider_silent), `device_event_ids uuid[]`, `stray_event_id →?`, `first_missing bigint?`, `last_missing bigint?`, `detail text?`, `status text` (open, in_review, escalated, resolved), `case_id uuid?`, `reviewer_id →?`, `ruling text?` (accepted, rejected, noted, resumed, sent_back, settled), `resolution text?`, `resolved_by →?` (empty when settled), `resolved_at ts?`, `due_at ts?`. Partial **U** so that one gap or one unconfirmed hand-off is raised once.

**capacity_hold** — `parcel_id →`, `location_id →`, `compartment_id →?`, `kind text` (reserved, occupied, evidence), `size_class text`, `expires_at ts?` (only on a reservation; empty while a carrier has the parcel), `released_at ts?`. Partial **U** `(compartment_id) where released_at is null`; partial **U** `(parcel_id) where released_at is null`.

**passing_parcel** — `parcel_id →`, `location_id →`, `left_at ts?`. A parcel that is at a location which is not its destination, so that the location counts it. Partial **U** `(parcel_id) where left_at is null`; **I** `(location_id, created_at, id)` where the same.

**access_grant** **v** — `announced_at ts?` (its holder was sent the code), `bundle_id uuid? I` (grants a rider's colleague takes over with one code), `parcel_id → I`, `leg_id →?`, `purpose text` (collect, deposit, handover, return, transfer, service), one live row per parcel, leg and purpose (**U**, partial, NULLs equal), `holder_kind text` and `holder_id` (who receives the code; the check allows only the party custody.md names for the purpose), `code_ciphertext bytes?` (the code and the phone digits it was made with; kept while live so that a resend sends the same code, cleared on every final state by a check), `verifier bytes` (the server's own), `generation int`, `replaced_by →?`, `locked_at ts?`, `server_key_id text`, `custody_event_due bool`, `delivery_mode text` (online, offline), `not_before ts`, `expires_at ts`, `status text`, `attempts int`, `attempt_limit int`, `consumed_at ts?`, `consumed_handover_id uuid?`, `revoked_at ts?`, `bound_rider_id uuid?`.

**approval** **v** — `kind text` (extra_code, take_custody, accept_hand_over, correct_holder), `subject_id uuid` (the record the step is about; **U** with kind where open), `reason text`, `requested_by →`, `status text` (open, approved, declined, lapsed, used), `expires_at ts`, `decided_by →?` (never the requester when approved), `decided_at ts?`, `used_at ts?`.

**grant_batch** — `device_id →`, `sequence bigint` (**U** with device), `key_id text`, `signature bytes`, `sent_at ts`, `acknowledged_at ts?`. **grant_batch_item** — `grant_batch_id →`, `access_grant_id →`, `action text` (arm, revoke), `verifier bytes?` (each device has its own key), the hand-off the code allows (`handover_id`, `from_kind`, `from_id`, `to_kind`, `to_id`, `compartment_id?`), `acknowledged_at ts?`, `last_rejection_sequence bigint?`, `forgotten_at ts?` (when a later message told the device to forget what this one armed). Partial **U** `(access_grant_id, device_id) where action = 'arm' and forgotten_at is null`; partial **I** `(device_id)` where the same. **grant_rejection** (append-only) — `access_grant_id →`, `parcel_id →`, `location_id?`, `source_id` (the device or person that typed it), `created_at`; counts wrong codes across grants. The typed code is never stored.

Payment, grant and unlock columns added by the domain work, to be folded into the entries above when their tables are built:

- **payment**: `subject_kind` gains `storage_extension`. `provider_reference` becomes `prompt_reference text?` (**U** with provider). Adds `account_reference text?`, `prompt_sent_at ts?`, `first_heard_at ts?`, `settled_at ts?`, `reported_amount num?`, `reported_currency text?`, `confirmed_amount num?`, `confirmed_currency text?`, `reported_receipt text?`, `confirmed_receipt text?`, `paid_but_unsettled bool`, `held_amount num?`, `held_currency text?`, `returns_held_money bool` (on refunds), `query_due bool`, `queries_asked int`, `next_query_at ts?` **I**.
- **payment_query** (new): `payment_id →`, `provider text`, `asked_at ts` **I**, `answered_at ts?`. Its id is the query id.
- **payment_event**: `provider_event_id` is the prompt reference plus a hash of verdict, amount and receipt, because M-Pesa sends no id.
- **unlock_command**: adds `device_id →`, `unknown_since ts?`, `closed_since_unknown bool`, `case_raised_at ts?`; `nonce` becomes `bytes` **U**.
- **case**: for finance cases raised by a payment, unique (payment_id, reason).

**access_log** **A** — `location_id →?`, `compartment_id →?`, `parcel_id →?`, `actor_kind text` (grant, user, device, override), `actor_id uuid?`, `action text` (collect, deposit, handover, return, service, override, code_rejected, tamper), `outcome text`, `device_event_id →?`, `occurred_at ts I`, `reason text?`.

**unlock_command** — `idempotency_key text U`, `compartment_id →`, `parcel_id →?`, `reason text` (paid_release, phone_unlock, service, override), `status text`, `nonce bytes`, `expires_at ts`, `sent_at ts?`, `settled_at ts?`.

**override** **A** — `user_id →`, `approver_user_id →?`, `subject_kind text`, `subject_id uuid`, `reason text`, `expires_at ts`.

## 7. Work

**job** **v** — `parcel_leg_id → U`, `kind text` (collect, deliver, return), `status text`, `offered_pay num?`, `currency`, `rider_profile_id →?`, `accepted_at ts?`, `arrived_at ts?`, `completed_at ts?`, `fault_attribution text?` (rider, recipient, seller, platform, location).

**event_position** — `device_event_id → PK`, `lat_e7 int`, `lon_e7 int`, `accuracy_m int`, `salt bytes?` (empty when an earlier release signed the position itself), `received_at ts I`. The only place with an exact position. Deleted after `custody.position_days`. The chain of custody keeps an area, rounded to a hundredth of a degree.

**door_visit** **v** — `device_event_id → U`, `parcel_id → I`, `seller_organisation_id →`, `rider_id →`, `carrier_organisation_id →`, `visit_id uuid?` (the same for every parcel of one stop), `reason text` (NOT_FOUND, NOT_ANSWERING, REFUSED, UNSAFE, CLOSED, PAYMENT_NOT_ANSWERED, LEFT_EARLY), `left_because text?`, `arrived_at ts?`, `ended_at ts`, `waited_ms int?`, `has_number bool?`, `calls json`, `distance_m int?`, `accuracy_m int?`, `evidence json`, `tries text` (USED, KEPT, SAME_VISIT, NOT_COUNTED, GIVEN_BACK), `pay text` (DUE, NOT_DUE, LOOK, WITH_ANOTHER, WITH_STOP; never an amount), `paid_with → door_visit?` (the record that is paid for this one too), `missing text[]`, `decided_by →?`, `decided_at ts?`, `decided_because text?`. The exact position is in `event_position`. Nobody decides about their own (CHECK).

**shelf** — `parcel_id → PK`, `location_id →`, `stay_id → custody_event` (the hand-off that brought it in; a shelf of an earlier stay is not shown), `name text?`, `put_by →`, `put_at ts`. The last word wins.

**counter_report** **A** — `number text I` (what a shop quotes, the same for every report of one open task), `exception_id → I`, `parcel_id → I`, `location_id →`, `what text` (NOT_FOUND, NOT_ORDERED, EMPTY, DAMAGED), `words text?`, `said_by →`.

**manifest** **v** — `number text U`, `from_kind`, `from_id`, `to_kind`, `to_id`, `status text`, `closed_count int?`, `received_count int?`. **manifest_line** — `manifest_id →`, `parcel_id →` (**U** together), `paper_code_hmac bytes`, `received_state text?` (ok, missing, extra, damaged).

**route_suggestion** — `rider_profile_id →`, `for_date date`, `ordered_job_ids uuid[]`, `engine text`, `followed_order uuid[]?`.

**shift** — `rider_profile_id →`, `starts_at ts`, `ends_at ts`. Exclusion constraint on overlapping ranges per rider.

**vehicle** **v** — `organisation_id →`, `registration_number text U`, `chassis_number text U`, `make`, `model`, `fuel_type text`, `average_consumption num?`, `last_service_date date?`, `status text`. **vehicle_usage** — `vehicle_id →`, `rider_profile_id →`, `period tstzrange`, `odometer_start int`, `odometer_end int?`, `fuel_litres num?`, `notes text?`. Exclusion constraints on overlapping `period` per vehicle and per rider.

## 8. Money

**payment** **v** — `subject_kind text` (parcel, invoice, fee_topup), `subject_id uuid I`, `direction text` (in, out), `kind text` (platform_fee, storage_extension, subscription, site_rent, penalty, refund), `amount num`, `currency`, `method text` (mpesa_stk, mpesa_paybill, airtel_money, bank_transfer, pesalink, crypto, card), `status text`, `provider text`, `provider_reference text?` (**U** with provider), `idempotency_key text U`, `payer_phone text?`, `refund_of →?`, `unknown_since ts?`. Check: `amount > 0`. No kind for pay-on-delivery exists.

**payment_event** **A** — `payment_id →?`, `provider text`, `provider_event_id text` (**U** with provider), `raw json`, `received_at ts`, `applied bool`.

**release_entitlement** — `parcel_id →`, `payment_id → U`, `valid_until ts`, `used_at ts?`, `pushed_to_device_at ts?`.

**cod_record** **v** — `parcel_id → U`, `seller_organisation_id → I`, `expected num`, `currency`, `payee_till text?` or `payee_pochi text?` (a phone number), `payee_name text?` (as they were at booking; no payee on parcels booked before payees were kept), `status text`, `claimed_at ts?`, `claim_event_id uuid?` (the device event), `seller_reminded_at ts?`, `recipient_told_at ts?`, `with_support_since ts?`, `confirmed_at ts?`, `confirmed_by_kind text?` (seller_session, seller_ussd, till_integration), `confirmed_by_id →?`, `disputed_at ts?`, `disputed_by_id →?`, `waived_at ts?`, `waived_by_id →?`, `waive_reason text?`, `waive_note text?`, `claims int`, `claim_made_at ts?` (the device's time), `seller_asked_at ts?`, `seller_asked_by text?` (sms, whatsapp, push), `seller_ask_failed_at ts?`, `wait_ended_at ts?`, `to_settle_since ts?`, `settlement_with_support_since ts?`, `repaid_at ts?`, `repaid_by_id →?`, `settled_at ts?`, `settled_by_id →?`, `settlement text?` (paid_back, nothing_was_paid, agreed_between_them, not_recovered), `settlement_note text?`. Holds no balance. Checks: `expected > 0`; each status has its time and its person; nothing is repaid or settled before `to_settle_since`. A `provider_reference` comes with the till integration.

**settlement_statement** — `organisation_id →`, `period daterange` (**U** together), `status text`, `totals json`, `document_id →?`.

**invoice** **v** — `number text U`, `contract_id →`, `period daterange` (**U** with contract), `direction text`, `status text`, `total num`, `currency`, `due_on date`. **invoice_line** — `invoice_id →`, `description text`, `quantity num`, `unit_price num`, `amount num`.

## 9. Messaging

**message** — `key text` **U** (what caused it), `kind text`, `parcel_id →?`, `also_about uuid[]` (more parcels in the same text), `seller_id →?`, `person_id →?` (empty for a recipient), `grant_id uuid?`, `language text`, `template_version int?`, `fields json`, `text text?` (never when it holds a code), `status text` (waiting, accepted, delivered, not_delivered, unknown, withdrawn), `unsent text?`, `not_before ts`, `stuck_since ts?`, `delivered_at ts?`. It never holds a phone number.
**message_attempt** — `message_id →`, `number int` (**U** with message), `provider text`, `reference text?` (**U** with provider), `parts int?`, `status text` (sending, accepted, refused, delivered, failed, unknown), `because text?`, `started_at ts`, `answered_at ts?`, `reported_at ts?`.
**message_early_report** — a report that overtook the provider's answer; removed after 3 days. **message_route** — `provider text` **U**, `faults int`, `rests_until ts?`, `distrusted_until ts?`. **message_outage** — `began_at ts`, `ended_at ts?`; one goes on at most.

**ussd_session** — `session_ref text U`, `phone text I`, `flow text`, `step int`, `state json`, `committed bool`, `expires_at ts`.

**consent_record** **A** — `phone_hash bytes I`, `kind text` (messaging, redirect, proxy_pickup), `granted bool`, `channel text`, `parcel_id →?`, `occurred_at ts`.

## 10. Support and operations

**case** **v** — `reference text U`, `parcel_id →? I`, `kind text` (not_received, wrong_or_empty, damaged, cannot_collect, payment_query, custody_exception, other), `status text`, `owner_user_id →?`, `opened_by_kind text`, `summary text`. **case_entry** **A** — `case_id →`, `author_user_id →?`, `kind text` (note, call, assisted_action, status_change), `body text`.

**claim** **v** — `organisation_id →` (the seller), `parcel_id → U`, `kind text` (lost, damaged, missing_goods), `told_by text` (seller, buyer, system), `told_at ts`, `status text` (open, ready, prepared, half_decided, approved, refused, paid, closed), as at booking: `declared_value num?`, `limit_at_booking num?`, `price_paid num`, `currency`, `terms_id →?`, `is_sealed bool`; `wall_at ts`, `alarm_at ts`, `due_at ts?`, `chased_for ts?`, `incident_id uuid? I`, `papers_at ts?`, `decide_by ts?`, `proven_value num?`, `not_paid text?`, `no_limit text?`, `terms_of text?` (ours, carrier), `carrier_terms text?`, `reason text?`, `evidence text?`, `goods num?`, `price num?`, `prepared_by →?`, `decided_by →?`, `second_by →?` (three different people), `decided_at ts?`, `pay_by ts?`, `had_a_part uuid[]`, `look_because text?`.

**claim_note** (append-only) — `claim_id →`, `step text`, `side text?`, `by →?`, `text text?`.

**claim_payment** (append-only) — `claim_id →`, `part text` (goods, price; **U** with the claim), `reference text U`, `paid_at ts`, `paid_by →?`.

**maintenance_ticket** **v** — `subject_kind text` (location, compartment, device, vehicle), `subject_id uuid`, `kind text`, `status text`, `assignee_user_id →?`, `auto bool`, `opened_reason text`.

**setting** **A** — `name text`, `scope_kind text?`, `scope_id uuid?`, `value json`, `effective_from ts`, `revision int` (**U** with name and scope), `changed_by →`, `approved_by →?`, `reason text?`. Current value is the latest row at or before now for the narrowest scope. Known keys are a typed registry in code; unknown keys are refused.

**setting_request** (**v**) — a value that takes two people: `name`, `scope_kind text?`, `scope_id uuid?`, `value json`, `setting_revision int`, `effective_from ts?`, `reason text`, `requested_by →`, `status open|approved|declined|lapsed`, `expires_at ts`, `decided_by →?`, `decided_at ts?`. One open for a setting in a scope.

**country_rule** — `country char(2)`, `kind text` (identifier, retention, unclaimed_goods, message_footer), `rule json`, `effective_from date`.

**release_ring** — `ring int U`, `target_version text`, `halted bool`.

**outbox** — `event_id uuid` (**U** with consumer), `position bigint` (assigned by the database), `topic text`, `consumer text`, `lane text` (unlock, code, payment, message, bulk, default), `subject_kind text?`, `subject_id uuid?`, `payload json`, `request_id text I`, `actor_kind text` (person, device, provider, system, anonymous), `actor_id uuid?`, `provider_name text?`, `on_behalf_of uuid?`, `organisation_id uuid?`, `due_since ts`, `available_at ts`, `attempts int` (never reset), `window_attempts int` (since the last requeue), `lost_claims int`, `claim_id uuid?`, `claimed_until ts?`, `done_at ts?`, `dead bool`, `last_error text?`. One row per consumer of an event.
**audit_entry** **A** — `actor_kind text` (as in outbox), `actor_id uuid?`, `actor_role text?`, `provider_name text?`, `on_behalf_of uuid?`, `organisation_id uuid?`, `request_id text I`, `action text`, `subject_kind text`, `subject_id uuid`, `subject_version int?` (the record's version after the change, for versioned records), `schema_version int`, `snapshot json`, `occurred_at ts`. Indexed on (`subject_kind`, `subject_id`, `occurred_at`) and (`organisation_id`, `occurred_at`). These ids are not foreign keys, so entries outlive what they describe.
**idempotency_record** — `key text`, `scope text` (**U** together), `request_hash bytes` (HMAC-SHA-256), `request_hash_key_version int`, `response json`, `expires_at ts`.
**job_run** — `job_name text`, `started_at ts`, `finished_at ts?`, `outcome text`, `rows int`.

## 11. Indexes that carry the load

| Query | Index |
|---|---|
| Seller's parcels, newest first | `parcel (seller_organisation_id, created_at desc, id)` |
| A seller's parcels by status, destination kind | `parcel (seller_organisation_id, …)`, one index each |
| Parcels by phone, last four digits, for one seller or for staff | `parcel (recipient_phone, seller_organisation_id)` and the same for the last four digits |
| Every seller's parcels, for staff | `parcel (created_at, id)`, `parcel (status, created_at, id)` |
| What a place or a rider has to expect | `parcel (destination_location_id)` where the parcel has not ended; `parcel_leg (rider_id)` where the leg is open; `parcel (holder_kind, holder_id)` |
| A seller's parcels that need attention | `parcel (seller_organisation_id, created_at, id) where status in ('BOOKED','DISPUTED','RETURNING')` |
| Search by words of a recipient's name | GIN on `to_tsvector('simple', recipient_name)`; the same on `saved_recipient.name` |
| Expiry job | `parcel (pickup_deadline) where status in ('AT_POINT','IN_LOCKER')` |
| Parcels held at a location | `parcel (holder_kind, holder_id) where status not in (terminal)` |
| Nearest open locations | `location (kind, status)` plus a bounding-box range on latitude and longitude |
| Apply device events in order | `device_event (device_id, sequence)`; `device_event_outcome (applied_state, received_at) where applied_state in ('received','pending')` |
| Pending custody for a parcel | `custody_event (parcel_id, occurred_at)` |
| Outbox claim | `outbox (lane, available_at, position) where done_at is null and not dead` |
| Outbox order per subject | `outbox (consumer, subject_kind, subject_id, position) where done_at is null` |
| Unknown payments | `payment (unknown_since) where status = 'UNKNOWN'` |
| Messages of a parcel, of a state, and those that find no way out | `message (parcel_id, created_at)`, `message (status, created_at)`, `message (stuck_since)` where set |
| Compliance lapsing | `compliance_paper (kind, subject_id, valid_to) where status = 'checked'` |

## 12. What happened to each README entity

| README entity | Here |
|---|---|
| CLIENT | `organisation` (kind seller or site_host) with `seller_profile` |
| CONTRACT, PURCHASE_CONTRACT_DETAIL, LEASE_CONTRACT_DETAIL | `contract`, `contract_site_purchase`, `contract_site_lease` |
| LOCKER | `location` (kind locker) with `locker_unit` |
| LOCKER_PAYMENT_METHOD | `locker_unit.payment_methods` |
| COMPARTMENT | `compartment`, `compartment_type`; status RESERVED / OCCUPIED replaced by `capacity_hold` |
| RECIPIENT | Snapshot columns on `parcel`; `saved_recipient`; `pickup_code_hash` replaced by `access_grant` |
| PARCEL | `parcel`, `parcel_leg`, `parcel_event` |
| ACCESS_LOG | `access_log`, backed by `device_event` and `custody_event` |
| NOTIFICATION | `message` |
| PAYMENT | `payment`, `payment_event`; `refundable_value` becomes `parcel.cod_expected` and `cod_record` |
| COURIER | `rider_profile` (salary dropped) |
| VEHICLE, VEHICLE_USAGE | `vehicle`, `vehicle_usage` |
