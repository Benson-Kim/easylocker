"""Every setting the platform knows. A name that is not here is refused.

in_use is False until running code reads the setting, and clients are told so. Turn it on in the
change that enforces it.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Generic, TypeVar

from app.features.settings.domain.scopes import ScopeKind
from app.features.settings.domain.values import (
    Amount,
    CurrencyCode,
    DayList,
    LicenceClasses,
    SupportPhone,
    Switch,
    ValueRule,
    WholeNumber,
)
from app.shared.errors import NotFound

T = TypeVar("T")

PLATFORM_ONLY = frozenset({ScopeKind.PLATFORM})
PER_ORGANISATION = frozenset({ScopeKind.PLATFORM, ScopeKind.ORGANISATION})
DOWN_TO_LOCATION = frozenset(ScopeKind)
TWO_PEOPLE_DECIDE = (
    "approvals.",
    "claims.",
    "custody.",
    "grants.",
    "holds.",
    "invitations.",
    "liability.",
    "locations.interim_activation",
    "messages.alarm_after_minutes",
    "messages.closed_days",
    "messages.expected_after_days",
    "messages.support_phone",
    "messages.take_over_minutes",
    "pay_on_delivery.",
    "papers.",
    "payment.",
    "pickup.more_time",
    "points.",
    "pricing.currency",
    "riders.",
    "sellers.max_declared_value",
    "sellers.staffed_first_parcels",
    "staff.",
    "terms.",
    "visits.",
    "watch.",
)


@dataclass(frozen=True)
class SettingKey(Generic[T]):
    name: str
    description: str
    rule: ValueRule[T]
    default: Any
    scopes: frozenset[ScopeKind] = PLATFORM_ONLY
    in_use: bool = False

    def __post_init__(self) -> None:
        self.rule.parse(self.default)

    @property
    def needs_two(self) -> bool:
        """These say when a second person is needed, how hard a code is to guess, who may come in
        and how much they see. Others move money, say what a rider is paid for or how
        much is paid for a lost parcel, and when somebody looks for a parcel or a rider that is not
        heard of, or hears that one is late. One is the number that worried people call. Whoever
        could change one alone could take something and see to it that nobody asks."""
        return self.name.startswith(TWO_PEOPLE_DECIDE)

    def parse(self, raw: Any) -> T:
        return self.rule.parse(raw)


APPROVALS_VALID_HOURS = SettingKey(
    "approvals.valid_hours",
    "How long after it is asked for an approval by two people can be given and used.",
    WholeNumber(1, 24 * 14),
    72,
    in_use=True,
)
BOOKINGS_PER_PERSON_PER_MINUTE = SettingKey(
    "bookings.per_person_per_minute",
    "How many bookings one person may send in a minute.",
    WholeNumber(1, 600),
    30,
    PER_ORGANISATION,
    in_use=True,
)
BOOKINGS_PER_SELLER_PER_MINUTE = SettingKey(
    "bookings.per_seller_per_minute",
    "How many bookings all the people of one seller may send in a minute.",
    WholeNumber(1, 6000),
    120,
    PER_ORGANISATION,
    in_use=True,
)
BOOKINGS_PREPAY_REFUSALS_PER_DAY = SettingKey(
    "bookings.prepay_refusals_per_day",
    "How many bookings a seller may have refused in a day because the recipient must pay first.",
    WholeNumber(1, 1000),
    5,
    PER_ORGANISATION,
    in_use=True,
)
CAPACITY_RESERVATION_HOURS = SettingKey(
    "capacity.reservation_hours",
    "How long a place at a location is kept for a parcel that its seller has not handed over.",
    WholeNumber(1, 24 * 14),
    24,
    DOWN_TO_LOCATION,
    in_use=True,
)
CUSTODY_CLOCK_SKEW_MINUTES = SettingKey(
    "custody.clock_skew_minutes",
    "How far a device's clock may differ from the server's.",
    WholeNumber(0, 120),
    10,
    in_use=True,
)
CUSTODY_DECIDE_WITHIN_HOURS = SettingKey(
    "custody.decide_within_hours",
    "How long support has to decide what becomes of goods that were put back at the counter, or"
    " taken in just after their seller cancelled.",
    WholeNumber(1, 24 * 14),
    24,
    in_use=True,
)
CUSTODY_GAP_ALERT_HOURS = SettingKey(
    "custody.gap_alert_hours",
    "How long a missing device event may stay missing before a ticket is raised.",
    WholeNumber(1, 24 * 14),
    24,
    in_use=True,
)
CUSTODY_PAPER_MAX_AGE_DAYS = SettingKey(
    "custody.paper_max_age_days",
    "How old the time written on paper may be when it is keyed in.",
    WholeNumber(1, 60),
    7,
    in_use=True,
)
CUSTODY_POSITION_DAYS = SettingKey(
    "custody.position_days",
    "How long the exact position of a hand-off or a visit is kept. Its time and its area stay.",
    WholeNumber(1, 365),
    90,
    in_use=True,
)
CUSTODY_PENDING_WINDOW_HOURS = SettingKey(
    "custody.pending_window_hours",
    "How long an event waits for an earlier hand-off from another device.",
    WholeNumber(1, 24 * 14),
    48,
    in_use=True,
)
CUSTODY_UNCONFIRMED_ALERT_HOURS = SettingKey(
    "custody.unconfirmed_alert_hours",
    "How long a hand-off may be recorded by one side only.",
    WholeNumber(1, 24 * 14),
    24,
    in_use=True,
)
DELIVERY_ATTEMPT_LIMIT = SettingKey(
    "delivery.attempt_limit",
    "How many failed visits to a door use up the recipient's tries. The parcel can then go back.",
    WholeNumber(1, 10),
    3,
    in_use=True,
)
DELIVERY_LEFT_EARLY_COUNTS = SettingKey(
    "delivery.left_early_counts",
    "Whether a visit that the rider broke off, for rain or for want of time, uses up a try of the"
    " recipient.",
    Switch(),
    False,
    in_use=True,
)
DELIVERY_HOURS_BETWEEN_ATTEMPTS = SettingKey(
    "delivery.hours_between_attempts",
    "Failed visits less than this apart count as one.",
    WholeNumber(0, 72),
    4,
    in_use=True,
)
DELIVERY_REFUSED_GOES_BACK_MINUTES = SettingKey(
    "delivery.refused_goes_back_minutes",
    "How long a refused parcel stays where it is, in case the recipient changes their mind or"
    " never refused it. Then its way back is planned.",
    WholeNumber(0, 1440),
    60,
    in_use=True,
)
HOLDS_AGREE_WITHIN_HOURS = SettingKey(
    "holds.agree_within_hours",
    "How soon a second person has to agree that one parcel is on hold, before operations are told.",
    WholeNumber(1, 72),
    4,
    in_use=True,
)
HOLDS_REVIEW_EVERY_HOURS = SettingKey(
    "holds.review_every_hours",
    "How often somebody has to look at a hold again. It never ends by itself.",
    WholeNumber(1, 24 * 7),
    24,
    in_use=True,
)
TERMS_NOTICE_DAYS = SettingKey(
    "terms.notice_days",
    "How many days before new terms start sellers have to hear of them.",
    WholeNumber(1, 180),
    30,
    in_use=True,
)
CLAIMS_DECIDE_WITHIN_DAYS = SettingKey(
    "claims.decide_within_days",
    "Days from the last paper until a claim is decided.",
    WholeNumber(1, 30),
    7,
    in_use=True,
)
CLAIMS_PAY_WITHIN_DAYS = SettingKey(
    "claims.pay_within_days",
    "Days from the decision until a claim is paid.",
    WholeNumber(1, 30),
    7,
    in_use=True,
)
CLAIMS_ALARM_AFTER_DAYS = SettingKey(
    "claims.alarm_after_days",
    "Days after we were told when an unpaid claim raises an alarm.",
    WholeNumber(1, 89),
    60,
    in_use=True,
)
CLAIMS_WALL_AFTER_DAYS = SettingKey(
    "claims.wall_after_days",
    "Days after we were told by which a claim is paid at the latest.",
    WholeNumber(30, 90),
    90,
    in_use=True,
)
CLAIMS_MISSING_AFTER_HOURS = SettingKey(
    "claims.missing_after_hours",
    "Hours without any record of a parcel on its way until a claim opens by itself.",
    WholeNumber(24, 336),
    72,
    in_use=True,
)
CLAIMS_LOST_AFTER_WORKING_DAYS = SettingKey(
    "claims.lost_after_working_days",
    "Working days without any record until a parcel counts as lost.",
    WholeNumber(1, 60),
    15,
    in_use=True,
)
CLAIMS_SELLERS_TELL_WITHIN_DAYS = SettingKey(
    "claims.sellers_tell_within_days",
    "Days after a parcel ended in which a seller can report by itself. Our staff can always.",
    WholeNumber(7, 730),
    183,
    in_use=True,
)
INVITATIONS_VALID_DAYS = SettingKey(
    "invitations.valid_days",
    "How many days an invited person has to accept. After that somebody has to ask again.",
    WholeNumber(1, 60),
    7,
    in_use=True,
)
LIABILITY_CAP_AMOUNT = SettingKey(
    "liability.cap_amount",
    "The most paid for one lost or damaged parcel, in the quote currency. A parcel keeps the limit"
    " its quote named.",
    Amount(),
    "5000.00",
    in_use=True,
)
LOCATIONS_INTERIM_ACTIVATION = SettingKey(
    "locations.interim_activation",
    "Whether two people may open a location before its contract and compliance are on record.",
    Switch(),
    True,
    in_use=True,
)
GRANTS_LOCATION_WRONG_TRIES = SettingKey(
    "grants.location_wrong_tries",
    "How many wrong codes at one location, for any parcels, stop further tries for a while.",
    WholeNumber(10, 1000),
    60,
    in_use=True,
)
GRANTS_MAX_CODES = SettingKey(
    "grants.max_codes",
    "How many codes of one hand-off may have a wrong try before support has to check the person.",
    WholeNumber(1, 10),
    5,
    in_use=True,
)
GRANTS_MAX_TRIES = SettingKey(
    "grants.max_tries",
    "How many wrong codes lock a grant.",
    WholeNumber(3, 10),
    5,
    in_use=True,
)
GRANTS_OFFLINE_CAP_HOURS = SettingKey(
    "grants.offline_cap_hours",
    "The longest a code can be checked on a device without contact.",
    WholeNumber(1, 24 * 14),
    72,
    in_use=True,
)
GRANTS_ONLINE_CAP_HOURS = SettingKey(
    "grants.online_cap_hours",
    "How long a code works that only the server can check.",
    WholeNumber(1, 24 * 30),
    72,
    in_use=True,
)
GRANTS_PARCEL_WRONG_TRIES = SettingKey(
    "grants.parcel_wrong_tries",
    "How many wrong codes for one parcel, over all its codes, stop further tries for a while.",
    WholeNumber(3, 100),
    15,
    in_use=True,
)
GRANTS_SECOND_PERSON_ABOVE_VALUE = SettingKey(
    "grants.second_person_above_value",
    "Declared value, in the quote currency, above which a code past the limit takes two people.",
    Amount(),
    "5000.00",
    in_use=True,
)
GRANTS_SOURCE_WRONG_TRIES = SettingKey(
    "grants.source_wrong_tries",
    "How many wrong codes from one device or person stop further tries for a while.",
    WholeNumber(3, 500),
    20,
    in_use=True,
)
GRANTS_WRONG_TRIES_WINDOW_MINUTES = SettingKey(
    "grants.wrong_tries_window_minutes",
    "How long a wrong code counts towards the limits for a parcel, a location and a source.",
    WholeNumber(5, 24 * 60),
    60,
    in_use=True,
)
PAY_ON_DELIVERY_REMIND_SELLER_MINUTES = SettingKey(
    "pay_on_delivery.remind_seller_minutes",
    "How long after a recipient says they paid the seller is reminded to answer.",
    WholeNumber(1, 240),
    5,
    in_use=True,
)
PAY_ON_DELIVERY_WAIT_OR_LEAVE_MINUTES = SettingKey(
    "pay_on_delivery.wait_or_leave_minutes",
    "How long after a recipient says they paid they are told to wait or leave without the parcel."
    " Their time to collect then stands still until the seller answers.",
    WholeNumber(1, 24 * 60),
    15,
    in_use=True,
)
PAY_ON_DELIVERY_SUPPORT_AFTER_HOURS = SettingKey(
    "pay_on_delivery.support_after_hours",
    "How long after a recipient says they paid support takes over asking the seller.",
    WholeNumber(1, 24 * 14),
    24,
    in_use=True,
)
PAY_ON_DELIVERY_GIVE_UP_AFTER_DAYS = SettingKey(
    "pay_on_delivery.give_up_after_days",
    "How long support tries to reach a seller who does not answer. After that the time to collect"
    " goes on, and the parcel can go back.",
    WholeNumber(1, 60),
    7,
    in_use=True,
)
PAY_ON_DELIVERY_MAX_CLAIMS = SettingKey(
    "pay_on_delivery.max_claims",
    "How often a recipient can say that they paid for one parcel. After the last time the seller"
    " can still confirm it.",
    WholeNumber(1, 20),
    3,
    in_use=True,
)
PAY_ON_DELIVERY_COLLECT_AFTER_ANSWER_HOURS = SettingKey(
    "pay_on_delivery.collect_after_answer_hours",
    "The least time a recipient has to collect once the seller confirmed or waived the payment.",
    WholeNumber(1, 24 * 7),
    24,
    in_use=True,
)
PAY_ON_DELIVERY_SETTLE_AFTER_HOURS = SettingKey(
    "pay_on_delivery.settle_after_hours",
    "How long a seller has to pay back money for a parcel that ended without a delivery before"
    " support takes it over.",
    WholeNumber(1, 24 * 14),
    24,
    in_use=True,
)
PRICING_CURRENCY = SettingKey(
    "pricing.currency",
    "The currency every quote is made in.",
    CurrencyCode(),
    "KES",
    in_use=True,
)
PRICING_QUOTE_VALID_MINUTES = SettingKey(
    "pricing.quote_valid_minutes",
    "How long after it is made a quote may be booked.",
    WholeNumber(1, 24 * 60),
    30,
    in_use=True,
)
PICKUP_EXPIRY_GRACE_MINUTES = SettingKey(
    "pickup.expiry_grace_minutes",
    "How long a started handover holds off the pickup deadline.",
    WholeNumber(0, 120),
    15,
)
PICKUP_LOCKER_WINDOW_HOURS = SettingKey(
    "pickup.locker_window_hours",
    "Hours in service a parcel may wait in a locker.",
    WholeNumber(1, 24 * 30),
    48,
    DOWN_TO_LOCATION,
    in_use=True,
)
PICKUP_MINIMUM_NOTICE_HOURS = SettingKey(
    "pickup.minimum_notice_hours",
    "Opening hours a recipient has at least to collect, from the moment they are told.",
    WholeNumber(1, 24 * 30),
    24,
    DOWN_TO_LOCATION,
    in_use=True,
)
PICKUP_MORE_TIME_HOURS = SettingKey(
    "pickup.more_time_hours",
    "Opening hours a parcel waits longer each time its recipient asks for more time.",
    WholeNumber(1, 24 * 14),
    24,
    DOWN_TO_LOCATION,
    in_use=True,
)
PICKUP_MORE_TIME_TIMES = SettingKey(
    "pickup.more_time_times",
    "How often a recipient may ask for more time for one parcel. 0 stops it.",
    WholeNumber(0, 10),
    2,
    in_use=True,
)
PICKUP_STAFFED_WINDOW_HOURS = SettingKey(
    "pickup.staffed_window_hours",
    "Opening hours a parcel may wait at a point or desk.",
    WholeNumber(1, 24 * 30),
    48,
    DOWN_TO_LOCATION,
    in_use=True,
)

STAFF_FRESH_MINUTES = SettingKey(
    "staff.fresh_minutes",
    "How long ago staff may have signed in to add colleagues, change their roles or change a"
    " setting that takes two people.",
    WholeNumber(1, 60),
    15,
    in_use=True,
)
STAFF_IDLE_MINUTES = SettingKey(
    "staff.idle_minutes",
    "How long staff stay signed in without doing anything.",
    WholeNumber(5, 12 * 60),
    60,
    in_use=True,
)
STAFF_LOOKS_TOLD_AFTER = SettingKey(
    "staff.looks_told_after",
    "How many buyers one person of the staff sees in an hour before their colleagues are told: each"
    " name on a list, each parcel opened and each phone number shown.",
    WholeNumber(20, 5000),
    200,
    in_use=True,
)
STAFF_LOOKS_AT_MOST = SettingKey(
    "staff.looks_at_most",
    "The most buyers one person of the staff may see in an hour. A parcel they have open already"
    " goes on.",
    WholeNumber(50, 10_000),
    400,
    in_use=True,
)
PAPERS_MUST_LAST_DAYS = SettingKey(
    "papers.must_last_days",
    "How many days from now the permit of a place and the licence of a carrier must still count"
    " before a new parcel is taken, so that none is on its way when they end.",
    WholeNumber(0, 60),
    3,
    in_use=True,
)
PAPERS_TELL_BEFORE_DAYS = SettingKey(
    "papers.tell_before_days",
    "How long before it ends a paper is listed for whoever sees to the next one.",
    WholeNumber(1, 180),
    30,
    in_use=True,
)
PAPERS_CONFIRM_EVERY_DAYS = SettingKey(
    "papers.confirm_every_days",
    "How often somebody looks up with the issuer that a carrier's licence is still in force.",
    WholeNumber(1, 90),
    7,
    in_use=True,
)
PAPERS_MOTORCYCLE_CLASSES = SettingKey(
    "papers.motorcycle_classes",
    "The classes of licence that let somebody carry parcels on a motorcycle.",
    LicenceClasses(frozenset({"A1", "A2", "A3"})),
    "A3",
    in_use=True,
)
PAPERS_THREE_WHEELER_CLASSES = SettingKey(
    "papers.three_wheeler_classes",
    "The classes of licence that let somebody carry parcels on three wheels.",
    LicenceClasses(frozenset({"A2", "A3"})),
    "A3",
    in_use=True,
)
PAPERS_LIGHT_VEHICLE_CLASSES = SettingKey(
    "papers.light_vehicle_classes",
    "The classes of licence that let somebody carry parcels in a car or a van.",
    LicenceClasses(frozenset({"B1", "B2", "B3", "C1", "C"})),
    "B3",
    in_use=True,
)
STAFF_DAY_LOOKS_TOLD_AFTER = SettingKey(
    "staff.day_looks_told_after",
    "How many buyers one person of the staff sees in 24 hours before their colleagues are told.",
    WholeNumber(20, 20_000),
    600,
    in_use=True,
)
STAFF_DAY_LOOKS_AT_MOST = SettingKey(
    "staff.day_looks_at_most",
    "The most buyers one person of the staff may see in 24 hours.",
    WholeNumber(50, 40_000),
    1200,
    in_use=True,
)
SELLERS_MAX_DECLARED_VALUE = SettingKey(
    "sellers.max_declared_value",
    "The most a seller may declare one parcel to be worth, in the quote currency.",
    Amount(),
    "10000.00",
    PER_ORGANISATION,
    in_use=True,
)
SELLERS_PARCELS_PER_DAY = SettingKey(
    "sellers.parcels_per_day",
    "How many parcels a seller may book in one day.",
    WholeNumber(1, 100_000),
    10,
    PER_ORGANISATION,
    in_use=True,
)
SELLERS_STAFFED_FIRST_PARCELS = SettingKey(
    "sellers.staffed_first_parcels",
    "How many first parcels of a seller go through a staffed point that sees the contents."
    " 0 turns the rule off.",
    WholeNumber(0, 1000),
    3,
    PER_ORGANISATION,
    in_use=True,
)
GRANTS_HAND_ON_MINUTES = SettingKey(
    "grants.hand_on_minutes",
    "How long a rider's code to take parcels over from a colleague works.",
    WholeNumber(5, 24 * 60),
    120,
    in_use=True,
)
GRANTS_LOCKED_ANSWER_MINUTES = SettingKey(
    "grants.locked_answer_minutes",
    "How long support has to call a recipient whose code was locked by wrong tries.",
    WholeNumber(5, 24 * 60),
    60,
    in_use=True,
)
GRANTS_LOCKED_HOLDS_HOURS = SettingKey(
    "grants.locked_holds_hours",
    "The longest that a locked code keeps the time to collect from running out.",
    WholeNumber(1, 24 * 14),
    72,
    in_use=True,
)
POINTS_TERMS_NOTICE_DAYS = SettingKey(
    "points.terms_notice_days",
    "How long before a shop hears of new terms that are worse for it.",
    WholeNumber(0, 365),
    30,
    in_use=True,
)
RIDERS_EXPECTED_HAND_OFF_HOURS = SettingKey(
    "riders.expected_hand_off_hours",
    "By when a rider is expected to hand on what they took last. It stands in for a planned time"
    " until routes are planned.",
    WholeNumber(1, 72),
    6,
    in_use=True,
)
RIDERS_CALL_AFTER_MINUTES = SettingKey(
    "riders.call_after_minutes",
    "How long after the last expected hand-off a rider who has not been heard of is called.",
    WholeNumber(5, 24 * 60),
    45,
    in_use=True,
)
RIDERS_CALL_WITHIN_MINUTES = SettingKey(
    "riders.call_within_minutes",
    "How long somebody has to take up a silent rider before it is escalated.",
    WholeNumber(1, 24 * 60),
    15,
    in_use=True,
)
RIDERS_EMERGENCY_NUMBER = SettingKey(
    "riders.emergency_number",
    "The public emergency number to call last for a silent rider.",
    WholeNumber(100, 999_999),
    999,
    in_use=True,
)
DEVICES_HEAR_WITHIN_HOURS = SettingKey(
    "devices.hear_within_hours",
    "How soon a person whose phone was put on hold has to be heard.",
    WholeNumber(1, 24 * 7),
    24,
    in_use=True,
)
VISITS_WAIT_MINUTES = SettingKey(
    "visits.wait_minutes",
    "How long a rider waits at a door before nobody was there. A shorter wait is looked at by a"
    " person before it is paid.",
    WholeNumber(0, 60),
    8,
    in_use=True,
)
VISITS_CALLS = SettingKey(
    "visits.calls",
    "How often a rider who was given a number calls before nobody was there.",
    WholeNumber(0, 10),
    3,
    in_use=True,
)
VISITS_NEAR_METRES = SettingKey(
    "visits.near_metres",
    "How far from the place on the map a rider can be and still have been there.",
    WholeNumber(50, 10_000),
    300,
    in_use=True,
)
VISITS_ONE_STOP_METRES = SettingKey(
    "visits.one_stop_metres",
    "How close two places are to be one stop of a rider, which is paid once.",
    WholeNumber(0, 1_000),
    50,
    in_use=True,
)
VISITS_ONE_STOP_MINUTES = SettingKey(
    "visits.one_stop_minutes",
    "The longest pause between two parcels at one place that still makes them one stop.",
    WholeNumber(0, 240),
    30,
    in_use=True,
)
VISITS_FURTHER_PARCEL_ADDITION = SettingKey(
    "visits.further_parcel_addition",
    "What a rider gets on top for each further parcel of a stop that is paid once.",
    Amount(),
    "0.00",
)
WATCH_LATE_HOURS = SettingKey(
    "watch.late_hours",
    "How long after the expected hand-off a parcel with a rider becomes a task.",
    WholeNumber(0, 24 * 30),
    4,
    in_use=True,
)
WATCH_AT_HUB_HOURS = SettingKey(
    "watch.at_hub_hours",
    "How long nothing may happen to a parcel at a hub, or at a shop that is not its destination"
    " before somebody gets it as a task.",
    WholeNumber(1, 24 * 90),
    24,
    in_use=True,
)
WATCH_EXPIRED_HOURS = SettingKey(
    "watch.expired_hours",
    "How long nothing may happen to a parcel at a place after its time to collect ran out"
    " before somebody gets it as a task.",
    WholeNumber(1, 24 * 90),
    72,
    in_use=True,
)
WATCH_RETURNING_HOURS = SettingKey(
    "watch.returning_hours",
    "How long nothing may happen to a parcel on its way back to the seller"
    " before somebody gets it as a task.",
    WholeNumber(1, 24 * 90),
    72,
    in_use=True,
)
WATCH_DISPUTED_HOURS = SettingKey(
    "watch.disputed_hours",
    "How long nothing may happen to a parcel in dispute before somebody gets it as a task.",
    WholeNumber(1, 24 * 90),
    24,
    in_use=True,
)
WATCH_IN_CUSTODY_HOURS = SettingKey(
    "watch.in_custody_hours",
    "How long nothing may happen to a parcel in the platform's own care"
    " before somebody gets it as a task.",
    WholeNumber(1, 24 * 90),
    720,
    in_use=True,
)

MESSAGE_SETTINGS: tuple[SettingKey[Any], ...] = tuple(
    SettingKey(f"messages.{name}", description, rule, default, in_use=True)
    for name, description, rule, default in (
        (
            "swahili_first",
            "Whether a person who chose no language is written to in Swahili. Otherwise English.",
            Switch(),
            False,
        ),
        (
            "support_phone",
            "The number people can call, in every message and on the pages for recipients. Empty"
            " until there is one: no message then names a number.",
            SupportPhone(),
            "",
        ),
        ("support_opens_hour", "When support starts to answer calls.", WholeNumber(0, 23), 8),
        ("support_closes_hour", "When support stops answering calls.", WholeNumber(1, 24), 20),
        (
            "quiet_from_hour",
            "From this hour messages that can wait are kept until the quiet hours end. The same"
            " hour as quiet_until_hour means that there are none.",
            WholeNumber(0, 23),
            20,
        ),
        ("quiet_until_hour", "When the quiet hours end.", WholeNumber(0, 23), 8),
        (
            "code_report_seconds",
            "How long the report about a message with a code may take before the next provider"
            " sends the same code.",
            WholeNumber(30, 900),
            90,
        ),
        (
            "report_minutes",
            "How long the report about any other message may take.",
            WholeNumber(5, 24 * 60),
            60,
        ),
        (
            "most_sends",
            "How often one message may be handed to providers that may have delivered it.",
            WholeNumber(1, 6),
            3,
        ),
        (
            "provider_timeout_seconds",
            "How long a provider may take to answer.",
            WholeNumber(2, 10),
            7,
        ),
        (
            "alarm_after_minutes",
            "How long a message finds no way out before somebody gets an alarm.",
            WholeNumber(1, 120),
            5,
        ),
        (
            "take_over_minutes",
            "How long support has to reach a person whom no message reached.",
            WholeNumber(5, 24 * 60),
            60,
        ),
        (
            "expected_after_days",
            "How many working days after a parcel left its seller it is expected.",
            WholeNumber(0, 14),
            1,
        ),
        (
            "cut_off_hour",
            "A parcel left at this hour or later counts as left on the next working day.",
            WholeNumber(1, 23),
            17,
        ),
        (
            "late_from_hour",
            "From this hour of the expected day people are told that a parcel is late.",
            WholeNumber(1, 23),
            15,
        ),
        (
            "last_hour",
            "The same for a parcel that a rider is out with.",
            WholeNumber(1, 23),
            18,
        ),
        (
            "most_late_notices",
            "How often a recipient is told that the same parcel is late. After that only people"
            " call.",
            WholeNumber(1, 10),
            3,
        ),
        (
            "closed_days",
            "Days without deliveries besides Sundays, separated by spaces: 12-25 for every year,"
            " 2027-03-26 for one.",
            DayList(),
            "01-01 05-01 06-01 10-10 10-20 12-12 12-25 12-26",
        ),
    )
)

_KEYS: tuple[SettingKey[Any], ...] = (
    *MESSAGE_SETTINGS,
    APPROVALS_VALID_HOURS,
    BOOKINGS_PER_PERSON_PER_MINUTE,
    BOOKINGS_PER_SELLER_PER_MINUTE,
    BOOKINGS_PREPAY_REFUSALS_PER_DAY,
    CAPACITY_RESERVATION_HOURS,
    DELIVERY_ATTEMPT_LIMIT,
    DELIVERY_LEFT_EARLY_COUNTS,
    DELIVERY_REFUSED_GOES_BACK_MINUTES,
    DELIVERY_HOURS_BETWEEN_ATTEMPTS,
    LOCATIONS_INTERIM_ACTIVATION,
    SELLERS_MAX_DECLARED_VALUE,
    SELLERS_PARCELS_PER_DAY,
    SELLERS_STAFFED_FIRST_PARCELS,
    STAFF_FRESH_MINUTES,
    STAFF_IDLE_MINUTES,
    STAFF_DAY_LOOKS_AT_MOST,
    STAFF_DAY_LOOKS_TOLD_AFTER,
    STAFF_LOOKS_AT_MOST,
    STAFF_LOOKS_TOLD_AFTER,
    PAY_ON_DELIVERY_COLLECT_AFTER_ANSWER_HOURS,
    PAY_ON_DELIVERY_GIVE_UP_AFTER_DAYS,
    PAY_ON_DELIVERY_MAX_CLAIMS,
    PAY_ON_DELIVERY_REMIND_SELLER_MINUTES,
    PAY_ON_DELIVERY_SETTLE_AFTER_HOURS,
    PAY_ON_DELIVERY_SUPPORT_AFTER_HOURS,
    PAY_ON_DELIVERY_WAIT_OR_LEAVE_MINUTES,
    PRICING_CURRENCY,
    PRICING_QUOTE_VALID_MINUTES,
    CUSTODY_CLOCK_SKEW_MINUTES,
    CUSTODY_DECIDE_WITHIN_HOURS,
    CUSTODY_GAP_ALERT_HOURS,
    CUSTODY_PAPER_MAX_AGE_DAYS,
    CUSTODY_POSITION_DAYS,
    CUSTODY_PENDING_WINDOW_HOURS,
    CUSTODY_UNCONFIRMED_ALERT_HOURS,
    PICKUP_LOCKER_WINDOW_HOURS,
    PICKUP_MINIMUM_NOTICE_HOURS,
    PICKUP_MORE_TIME_HOURS,
    PICKUP_MORE_TIME_TIMES,
    PICKUP_STAFFED_WINDOW_HOURS,
    SettingKey(
        "grants.code_length",
        "How many digits a one-time code has.",
        WholeNumber(6, 10),
        6,
    ),
    GRANTS_LOCATION_WRONG_TRIES,
    GRANTS_HAND_ON_MINUTES,
    GRANTS_LOCKED_ANSWER_MINUTES,
    GRANTS_LOCKED_HOLDS_HOURS,
    DEVICES_HEAR_WITHIN_HOURS,
    POINTS_TERMS_NOTICE_DAYS,
    RIDERS_CALL_AFTER_MINUTES,
    RIDERS_CALL_WITHIN_MINUTES,
    RIDERS_EMERGENCY_NUMBER,
    RIDERS_EXPECTED_HAND_OFF_HOURS,
    VISITS_WAIT_MINUTES,
    VISITS_CALLS,
    VISITS_NEAR_METRES,
    VISITS_ONE_STOP_METRES,
    VISITS_ONE_STOP_MINUTES,
    VISITS_FURTHER_PARCEL_ADDITION,
    WATCH_LATE_HOURS,
    WATCH_AT_HUB_HOURS,
    WATCH_EXPIRED_HOURS,
    WATCH_RETURNING_HOURS,
    WATCH_DISPUTED_HOURS,
    WATCH_IN_CUSTODY_HOURS,
    GRANTS_MAX_CODES,
    GRANTS_MAX_TRIES,
    GRANTS_OFFLINE_CAP_HOURS,
    GRANTS_ONLINE_CAP_HOURS,
    GRANTS_PARCEL_WRONG_TRIES,
    GRANTS_SECOND_PERSON_ABOVE_VALUE,
    GRANTS_SOURCE_WRONG_TRIES,
    GRANTS_WRONG_TRIES_WINDOW_MINUTES,
    HOLDS_AGREE_WITHIN_HOURS,
    HOLDS_REVIEW_EVERY_HOURS,
    TERMS_NOTICE_DAYS,
    CLAIMS_DECIDE_WITHIN_DAYS,
    CLAIMS_PAY_WITHIN_DAYS,
    CLAIMS_ALARM_AFTER_DAYS,
    CLAIMS_WALL_AFTER_DAYS,
    CLAIMS_MISSING_AFTER_HOURS,
    CLAIMS_LOST_AFTER_WORKING_DAYS,
    CLAIMS_SELLERS_TELL_WITHIN_DAYS,
    INVITATIONS_VALID_DAYS,
    LIABILITY_CAP_AMOUNT,
    SettingKey(
        "locations.offline_after_minutes",
        "How long after its last contact a location is shown as offline.",
        WholeNumber(5, 24 * 60),
        30,
        DOWN_TO_LOCATION,
    ),
    SettingKey(
        "payment.callback_wait_seconds",
        "How long to wait for the provider before asking it.",
        WholeNumber(15, 600),
        90,
    ),
    SettingKey(
        "payment.unknown_deadline_hours",
        "How long a payment may stay unknown before finance gets a case.",
        WholeNumber(1, 24 * 7),
        24,
    ),
    PAPERS_CONFIRM_EVERY_DAYS,
    PAPERS_LIGHT_VEHICLE_CLASSES,
    PAPERS_MOTORCYCLE_CLASSES,
    PAPERS_MUST_LAST_DAYS,
    PAPERS_TELL_BEFORE_DAYS,
    PAPERS_THREE_WHEELER_CLASSES,
    PICKUP_EXPIRY_GRACE_MINUTES,
)


def registry_of(keys: Iterable[SettingKey[Any]]) -> Mapping[str, SettingKey[Any]]:
    found: dict[str, SettingKey[Any]] = {}
    for key in keys:
        if key.name in found:
            raise ValueError(f"{key.name} is registered twice")
        found[key.name] = key
    return MappingProxyType(dict(sorted(found.items())))


REGISTRY = registry_of(_KEYS)


def known(name: str) -> SettingKey[Any]:
    key = REGISTRY.get(name)
    if key is None:
        raise NotFound("There is no such setting.", code="unknown_setting")
    return key
