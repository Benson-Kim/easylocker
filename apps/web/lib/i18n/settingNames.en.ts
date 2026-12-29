/** Kept apart, so that only the pages that name a setting download it. */
export const settingNamesEn = {
  "setting.name.approvals.valid_hours": "How long an approval by two people can be used",
  "setting.name.bookings.per_person_per_minute": "Bookings one person may send in a minute",
  "setting.name.bookings.per_seller_per_minute": "Bookings one seller may send in a minute",
  "setting.name.bookings.prepay_refusals_per_day":
    "Refused bookings a seller may have in a day because the recipient must pay first",
  "setting.name.capacity.reservation_hours":
    "How long room is kept for a parcel that was not handed over yet",
  "setting.name.custody.clock_skew_minutes": "How far the clock of a device may be off",
  "setting.name.custody.gap_alert_hours": "How long a record may be missing before it is a problem",
  "setting.name.custody.paper_max_age_days": "How old a time written on paper may be",
  "setting.name.custody.pending_window_hours":
    "How long a record waits for an earlier one from another device",
  "setting.name.custody.unconfirmed_alert_hours":
    "How long only one side may have recorded a hand-over",
  "setting.name.grants.code_length": "How many digits a code has",
  "setting.name.grants.location_wrong_tries": "Wrong codes at one place before it has to pause",
  "setting.name.grants.max_codes":
    "Codes of one hand-over that may have a wrong try before support checks the person",
  "setting.name.grants.max_tries": "Wrong tries that lock one code",
  "setting.name.grants.offline_cap_hours": "How long a code works on a device with no network",
  "setting.name.grants.online_cap_hours": "How long a code works that only we can check",
  "setting.name.grants.parcel_wrong_tries": "Wrong codes for one parcel before it has to pause",
  "setting.name.grants.second_person_above_value":
    "Parcel value above which one more code takes two people",
  "setting.name.grants.source_wrong_tries":
    "Wrong codes from one device or person before they have to pause",
  "setting.name.grants.wrong_tries_window_minutes": "How long a wrong code is remembered",
  "setting.name.liability.cap_amount": "The most we pay for one lost parcel",
  "setting.name.locations.interim_activation":
    "Two people may open a place before its papers are on record",
  "setting.name.locations.offline_after_minutes":
    "How long a place may be quiet before it is shown as offline",
  "setting.name.pay_on_delivery.remind_seller_minutes":
    "How long before the seller is reminded to say that the money came",
  "setting.name.pay_on_delivery.support_after_hours":
    "How long before support takes over asking the seller",
  "setting.name.pay_on_delivery.wait_or_leave_minutes":
    "How long before a buyer who paid is told to wait or leave",
  "setting.name.payment.callback_wait_seconds":
    "How long we wait for the payment provider before we ask",
  "setting.name.payment.unknown_deadline_hours":
    "How long a payment may stay unknown before finance looks",
  "setting.name.pickup.expiry_grace_minutes":
    "How long a started hand-over holds off the last moment",
  "setting.name.pickup.locker_window_hours": "How long a parcel may wait in a locker",
  "setting.name.pickup.minimum_notice_hours":
    "The shortest time to collect after the recipient was told",
  "setting.name.pickup.staffed_window_hours": "How long a parcel may wait at a shop",
  "setting.name.pricing.currency": "The currency of every quote",
  "setting.name.pricing.quote_valid_minutes": "How long a quote can be booked",
  "setting.name.sellers.max_declared_value": "The most one parcel of a seller may be worth",
  "setting.name.sellers.parcels_per_day": "Parcels a seller may book in one day",
  "setting.name.sellers.staffed_first_parcels":
    "First parcels of a seller that someone has to look into",
  "setting.name.grants.hand_on_minutes":
    "How long a rider’s code to take over parcels from a colleague works",
  "setting.name.grants.locked_answer_minutes":
    "How soon support has to call when a code was locked",
  "setting.name.grants.locked_holds_hours":
    "How long a locked code holds off the last moment to collect",
  "setting.name.staff.fresh_minutes": "How recent a sign-in must be for the strongest steps",
  "setting.name.staff.idle_minutes": "How long staff stay signed in without doing anything",
  "setting.name.staff.looks_told_after":
    "Recipients one person sees in an hour before colleagues are told",
  "setting.name.staff.looks_at_most": "The most recipients one person may see in an hour",
  "setting.name.staff.day_looks_told_after":
    "Recipients one person sees in a day before colleagues are told",
  "setting.name.staff.day_looks_at_most": "The most recipients one person may see in a day",
  "setting.name.invitations.valid_days": "Days that an invitation can be accepted",
} as const;
