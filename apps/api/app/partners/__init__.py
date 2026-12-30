"""The one place that decides who answers what the parcels and custody features ask of other
features. The answers are the same in every environment."""

from collections.abc import Callable
from functools import lru_cache

from app.features.access_grants.wiring import (
    AccessGrantTools,
    GrantKeys,
    PlatformSigner,
    SupplyPartners,
    grants_for_custody,
)
from app.features.buyers.wiring import BuyerPartners
from app.features.capacity.wiring import capacity_commands
from app.features.custody.wiring import CustodyPartners, objecting
from app.features.devices.wiring import DeviceRegistry
from app.features.identity.ports import Codes
from app.features.identity.wiring import sign_in_codes, tell_staff_of_many_phone_checks
from app.features.messages.ports import PhoneChecks
from app.features.messages.wiring import MessagePartners
from app.features.number_changes.commands.changing import ChangingNumbers
from app.features.number_changes.wiring import NumberChangePartners, changing
from app.features.parcels.ports import Objections
from app.features.parcels.queries import number_ends
from app.features.parcels.wiring import ParcelPartners
from app.features.pay_on_delivery.wiring import CounterPartners, PayeePartners, claiming
from app.features.settings.queries import SqlSettingValues
from app.features.settings.wiring import setting_commands
from app.partners.answering import PeopleWhoAnswer, holders_spoken_for
from app.partners.booking import BookableQuotes
from app.partners.buyers import (
    CodesForBuyers,
    DeniedDeliveries,
    LivePhoneChecks,
    MessagesOfRecipients,
    MoreTimeForBuyers,
    NewsForRecipients,
    NumberChangesOfBuyers,
    ParcelsOfBuyers,
    RefusedParcels,
)
from app.partners.custody import ParcelFacts, ParcelsForCustody
from app.partners.devices import (
    AnsweredBySellers,
    ColleaguesOfRiders,
    RegisteredDevices,
    asks_to_hand_on,
    asks_what_is_paid,
    sender_of,
    speaks_for,
)
from app.partners.messages import (
    NewsOfOurWord,
    NoPhoneChecks,
    ParcelStories,
    RecipientsOfParcels,
    TimeToObject,
    WhatIsTrue,
)
from app.partners.not_built import NoCompartments, NoPaperCodes
from app.partners.numbers import (
    ApprovedNumbers,
    CodesOfNumbers,
    NumbersOfParcels,
    PeopleWithPhones,
    ToldPhones,
    WaitOfNumbers,
)
from app.partners.organisations import (
    ApprovedCustody,
    ApprovedDecisions,
    IdentityParties,
    NamesOfHolders,
    NoFlaggedRecipients,
    PeopleOfSupport,
    RegisteredRiders,
    RegisteredSellers,
    RidersAndPlaces,
)
from app.partners.own_parcels import is_own_parcel
from app.partners.payments import (
    AdministratorsOfSellers,
    AnswerersOfSellers,
    KnownPayments,
    PaymentsOnDelivery,
    StandingOfPayments,
)
from app.partners.places import (
    DirectoryOfPlaces,
    FaultsOfPlaces,
    HeldPlaces,
    MoreTimeAtPlaces,
    OccupiedPlaces,
    OutagesOfPlaces,
)
from app.partners.returns import PricedReturns
from app.partners.seller_rules import LimitsAsSettings, RulesFromSettings, VisitsFromSettings
from app.partners.watching import LockedCodes, WatchedParcels, WatchedRiders
from app.shared.keys import KeyRing
from app.shared.settings import CodeSettings
from app.shared.uow import UnitOfWork


def _objections(uow: UnitOfWork) -> Objections:
    return objecting(uow, CUSTODY_PARTNERS)


def _numbers(uow: UnitOfWork) -> ChangingNumbers:
    return changing(uow, NUMBER_CHANGE_PARTNERS)


PARCEL_PARTNERS = ParcelPartners(
    quotes=BookableQuotes,
    capacity=lambda uow: HeldPlaces(capacity_commands(uow)),
    locations=DirectoryOfPlaces,
    standings=lambda session: NoFlaggedRecipients(),
    parties=IdentityParties,
    return_legs=PricedReturns,
    riders=RegisteredRiders,
    sellers=RegisteredSellers,
    rules=RulesFromSettings,
    limit_changes=lambda uow: LimitsAsSettings(
        SqlSettingValues(uow.session), setting_commands(uow), uow.context.now()
    ),
    pay_on_delivery=PaymentsOnDelivery,
    payment_standings=StandingOfPayments,
    codes=LockedCodes,
    visit_rules=VisitsFromSettings,
    arrivals=lambda uow: OccupiedPlaces(uow.session, capacity_commands(uow), uow.context.now()),
    outages=OutagesOfPlaces,
    more_time=MoreTimeAtPlaces,
    is_own=is_own_parcel,
    objections=_objections,
    numbers=_numbers,
)
PAYEE_PARTNERS = PayeePartners(administrators=AdministratorsOfSellers)
COUNTER_PARTNERS = CounterPartners(sender=asks_what_is_paid, holder=speaks_for)

PARCEL_FACTS = ParcelFacts(
    payments=KnownPayments,
    claims=lambda uow: claiming(uow, AnswerersOfSellers(uow)),
    places=lambda uow: OccupiedPlaces(uow.session, capacity_commands(uow), uow.context.now()),
    sites=lambda session: NoCompartments(),
    approvals=ApprovedCustody,
    visits=VisitsFromSettings,
    return_legs=PricedReturns,
    numbers=_numbers,
)


def custody_partners(tools: Callable[[], AccessGrantTools]) -> CustodyPartners:
    return CustodyPartners(
        parcels=lambda uow: ParcelsForCustody(uow, PARCEL_FACTS),
        grants=lambda uow: grants_for_custody(uow, tools()),
        papers=lambda session: NoPaperCodes(),
        compartments=lambda session: NoCompartments(),
        two_people=ApprovedDecisions,
        holders=RidersAndPlaces,
        faults=FaultsOfPlaces,
        names=NamesOfHolders,
        watched=WatchedParcels,
        people=WatchedRiders,
        colleagues=PeopleOfSupport,
        is_own=is_own_parcel,
        answering=PeopleWhoAnswer,
        spoken_for=holders_spoken_for,
        number_ends=number_ends,
        time_to_object=TimeToObject,
        telling=NewsOfOurWord,
    )


@lru_cache
def grant_tools_from_settings() -> AccessGrantTools:
    """For the worker, which has no application to ask."""
    return AccessGrantTools(GrantKeys(CodeSettings().grant_code_key_ring))


CUSTODY_PARTNERS = custody_partners(grant_tools_from_settings)


def number_change_partners(tools: Callable[[], AccessGrantTools]) -> NumberChangePartners:
    return NumberChangePartners(
        parcels=NumbersOfParcels,
        people=PeopleWithPhones,
        two_people=ApprovedNumbers,
        codes=lambda uow: CodesOfNumbers(uow, tools),
        earlier=ToldPhones,
        waits=WaitOfNumbers,
    )


NUMBER_CHANGE_PARTNERS = number_change_partners(grant_tools_from_settings)


def buyer_partners(
    tools: Callable[[], AccessGrantTools], messages: MessagePartners
) -> BuyerPartners:
    return BuyerPartners(
        seen=ParcelsOfBuyers,
        codes=lambda uow: CodesForBuyers(uow, tools()),
        refuses=RefusedParcels,
        tells=NewsForRecipients,
        chooses=lambda uow: MessagesOfRecipients(uow, messages),
        more_time=lambda uow: MoreTimeForBuyers(uow, PARCEL_PARTNERS),
        number_changes=lambda uow: NumberChangesOfBuyers(uow, number_change_partners(tools)),
        denies=lambda uow: DeniedDeliveries(uow, custody_partners(tools)),
        tell_staff_of_many_checks=tell_staff_of_many_phone_checks,
    )


def live_checks(keys: Callable[[], KeyRing]) -> Callable[[UnitOfWork], PhoneChecks]:
    return lambda uow: LivePhoneChecks(uow, keys())


def supply_partners(registry: DeviceRegistry, signing_secret: bytes) -> SupplyPartners:
    return SupplyPartners(
        sender=sender_of,
        register=lambda uow: RegisteredDevices(registry, uow),
        payments=AnsweredBySellers,
        signer=PlatformSigner(signing_secret),
        asks_to_hand_on=asks_to_hand_on,
        colleagues=ColleaguesOfRiders,
    )


@lru_cache
def sign_in_codes_from_settings() -> Codes:
    return sign_in_codes(CodeSettings().login_code_key_ring)


def message_partners(
    tools: Callable[[], AccessGrantTools],
    codes: Callable[[], Codes],
    phone_checks: Callable[[UnitOfWork], PhoneChecks] = NoPhoneChecks,
) -> MessagePartners:
    return MessagePartners(
        facts=lambda uow: WhatIsTrue(uow, tools(), codes(), phone_checks(uow)),
        parcels=ParcelStories,
        recipients=RecipientsOfParcels,
    )


MESSAGE_PARTNERS = message_partners(
    grant_tools_from_settings,
    sign_in_codes_from_settings,
    live_checks(lambda: CodeSettings().login_code_key_ring),
)
BUYER_PARTNERS = buyer_partners(grant_tools_from_settings, MESSAGE_PARTNERS)
