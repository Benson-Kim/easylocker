import json
import re
from base64 import urlsafe_b64encode
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

import pytest

from app.features.pricing.domain import quoting
from app.features.pricing.domain.quoting import (
    AskedOption,
    DestinationKind,
    Handling,
    NotOffered,
    QuotedCarrier,
    QuotedOption,
    QuotedPlace,
    QuoteRequest,
)
from app.features.pricing.domain.rates import (
    CardKind,
    LegKind,
    Rate,
    RuleTerms,
    Service,
    make_rules,
)
from app.shared.errors import AppError, Conflict
from app.shared.money import Money
from easylocker_rules import ParcelSize

NOW = datetime(2030, 1, 15, 9, 0, tzinfo=timezone.utc)
LONGEST_OPTION_ID = 2600
"""What a booking accepts."""
CARRIER, OPERATOR, HOST = UUID(int=1), UUID(int=2), UUID(int=3)
K = LegKind
HUBS = {"cbd": UUID(int=21), "kisumu": UUID(int=22)}


def kes(amount: str) -> Money:
    return Money(Decimal(amount), "KES")


def terms(kind: LegKind, price: str, currency: str = "KES", **changes: object) -> RuleTerms:
    values: dict[str, object] = {
        "leg_kind": kind,
        "service": Service.NEXT_DAY,
        "weight_from_g": 0,
        "weight_to_g": 5000,
        "price": Money(Decimal(price), currency),
    }
    return RuleTerms(**{**values, **changes})  # type: ignore[arg-type]


def rate(
    kind: LegKind, price: str, payee: UUID = CARRIER, card: UUID | None = None, **changes: object
) -> Rate:
    return Rate(uuid4(), 1, card or payee, payee, terms(kind, price, **changes))


WAYS_BACK = [
    Rate(uuid4(), 1, CARRIER, CARRIER, terms(K.RETURN, "80.00", service=service, weight_to_g=10**6))
    for service in Service
]


def compose(request, place, rates, *rest):
    """With a price for every way back, which most of these tests are not about."""
    return composed(request, place, [*rates, *WAYS_BACK], *rest)


def composed(request, place, rates, *rest):
    """Everyone who has a rate has a licence too."""
    payees = {rate.payee_organisation_id for rate in rates}
    licensed = {payee: QuotedCarrier(payee, "Haraka", "CA/NAT/1") for payee in payees}
    return quoting.compose(request, place, rates, *rest, licensed)


FEE = rate(K.PLATFORM_FEE, "10.05", OPERATOR)


def parcel(weight_g: int = 1000) -> ParcelSize:
    return ParcelSize(300, 200, 100, weight_g)


def to_door(area: str = "CBD", weight_g: int = 1000) -> QuoteRequest:
    return QuoteRequest("CBD", parcel(weight_g), to_area=area)


def totals(request: QuoteRequest, *rates: Rate, place: QuotedPlace | None = None) -> list[str]:
    quote = compose(request, place, rates, HUBS, "KES", NOW)
    return [str(option.total.amount) for option in quote.options]


def test_a_price_is_the_exact_sum_of_its_lines() -> None:
    rates = [
        rate(K.COLLECT, "0.10"),
        rate(K.LINE_HAUL, "0.20"),
        rate(K.DOOR, "100.35"),
        FEE,
    ]

    [option] = compose(to_door("Kisumu"), None, rates, HUBS, "KES", NOW).options

    assert [line.kind for line in option.lines] == ["collect", "line_haul", "door", "platform_fee"]
    assert option.total == kes("110.70")
    assert option.total.amount == sum(line.amount.amount for line in option.lines)
    assert option.platform_fee == kes("10.05")
    assert [line.payee_organisation_id for line in option.lines] == [CARRIER] * 3 + [OPERATOR]
    assert [line.rule_id for line in option.lines] == [item.rule_id for item in rates]


@pytest.mark.parametrize(
    ("weight_g", "expected"),
    [(1, ["60.05"]), (1000, ["60.05"]), (1001, ["90.05"]), (5000, ["90.05"]), (5001, [])],
)
def test_weight_bands_include_their_upper_end(weight_g: int, expected: list[str]) -> None:
    light = rate(K.DOOR, "50.00", weight_to_g=1000)
    heavy = rate(K.DOOR, "80.00", weight_from_g=1000)

    assert totals(to_door(weight_g=weight_g), light, heavy, FEE) == expected


def test_a_leg_without_a_rate_is_never_free() -> None:
    quote = compose(to_door("Kisumu"), None, [rate(K.DOOR, "50.00"), FEE], HUBS, "KES", NOW)

    assert quote.options == ()
    assert {(item.service, item.reason) for item in quote.missing} == {
        (service, NotOffered.NO_RATE) for service in Service
    }


@pytest.mark.parametrize("priced_from", [None, "CBD", "Kisumu"])
def test_a_route_that_a_parcel_cannot_come_home_from_is_not_sold(priced_from) -> None:
    rates = [rate(kind, "50.00") for kind in (K.COLLECT, K.LINE_HAUL, K.DOOR)] + [FEE]
    if priced_from:
        rates.append(rate(K.RETURN, "80.00", zone_from=priced_from))

    quote = composed(to_door("Kisumu"), None, rates, HUBS, "KES", NOW)

    assert quote.options == ()
    reasons = {item.service: item.reason for item in quote.missing}
    assert reasons[Service.NEXT_DAY] is NotOffered.NO_WAY_BACK
    with pytest.raises(Conflict) as refused:
        quoting.pick(quote, Service.NEXT_DAY)
    assert refused.value.code == "no_way_back"


def test_no_platform_fee_means_no_offer() -> None:
    assert totals(to_door(), rate(K.DOOR, "50.00")) == []


def test_a_card_uses_its_most_exact_rule_and_the_cheapest_card_wins() -> None:
    exact = rate(K.DOOR, "70.00", zone_from=" cbd", zone_to="CBD ")
    anywhere = rate(K.DOOR, "40.00")
    rival = rate(K.DOOR, "65.00", uuid4())

    assert totals(to_door(), exact, anywhere, FEE) == ["80.05"]
    assert totals(to_door(), exact, anywhere, rival, FEE) == ["75.05"]


def test_zones_that_do_not_match_do_not_price() -> None:
    assert totals(to_door(), rate(K.DOOR, "40.00", zone_to="Westlands"), FEE) == []


def test_a_tie_is_settled_the_same_way_every_time() -> None:
    rates = [rate(K.DOOR, "50.00", UUID(int=number)) for number in range(9, 4, -1)] + [FEE]

    answers = {
        compose(to_door(), None, order, HUBS, "KES", NOW).options[0]
        for order in (rates, rates[::-1], rates[3:] + rates[:3])
    }

    assert len(answers) == 1
    assert answers.pop().lines[0].payee_organisation_id == UUID(int=5)


def test_rates_in_another_currency_are_not_mixed_in() -> None:
    dollars = rate(K.DOOR, "1.00", currency="USD")

    assert totals(to_door(), dollars, FEE) == []


def place(kind: DestinationKind, commission: Money | None = None) -> QuotedPlace:
    handling = Handling(HOST, commission, UUID(int=9), 4) if commission else None
    return QuotedPlace(UUID(int=8), kind, HOST, "CBD", parcel(5000), handling)


def test_a_point_is_paid_by_its_terms_and_a_locker_by_its_host_s_card() -> None:
    request = QuoteRequest("CBD", parcel(), location_id=UUID(int=8))
    rates = [
        rate(K.COLLECT, "30.00"),
        rate(K.LOCKER_HANDLING, "5.00", uuid4()),
        rate(K.LOCKER_HANDLING, "15.00", HOST),
        FEE,
    ]

    point = compose(request, place(DestinationKind.POINT, kes("20.00")), rates, HUBS, "KES", NOW)
    locker = compose(request, place(DestinationKind.LOCKER), rates, HUBS, "KES", NOW)

    handling = point.options[0].lines[1]
    assert (handling.kind, handling.payee_organisation_id) == ("point_handling", HOST)
    assert (handling.rule_id, handling.rule_version) == (UUID(int=9), 4)
    assert point.options[0].total == kes("60.05")
    assert locker.options[0].total == kes("55.05")
    assert locker.options[0].lines[1].payee_organisation_id == HOST


def test_a_point_without_terms_in_the_currency_is_not_offered() -> None:
    request = QuoteRequest("CBD", parcel(), location_id=UUID(int=8))
    rates = [rate(K.COLLECT, "30.00"), FEE]

    for commission in (None, Money(Decimal(1), "USD")):
        assert totals(request, *rates, place=place(DestinationKind.POINT, commission)) == []


def test_a_location_that_cannot_take_the_parcel_says_why() -> None:
    heavy = QuoteRequest("CBD", parcel(5001), location_id=UUID(int=8))

    gone = compose(heavy, None, [FEE], HUBS, "KES", NOW).missing
    small = compose(heavy, place(DestinationKind.LOCKER), [FEE], HUBS, "KES", NOW).missing

    assert [item.reason for item in gone] == [NotOffered.LOCATION_UNAVAILABLE]
    assert [item.reason for item in small] == [NotOffered.PARCEL_TOO_BIG]


@pytest.mark.parametrize(
    ("kind", "rules", "code"),
    [
        (CardKind.PARTY, [terms(K.PLATFORM_FEE, "1.00")], "leg_not_allowed"),
        (CardKind.PLATFORM, [terms(K.DOOR, "1.00")], "leg_not_allowed"),
        (
            CardKind.PARTY,
            [terms(K.DOOR, "1.00", currency="USD")],
            "mixed_currencies",
        ),
        (
            CardKind.PARTY,
            [
                terms(K.DOOR, "1.00", zone_to="CBD"),
                terms(K.COLLECT, "1.00"),
                terms(K.DOOR, "2.00", zone_to=" cbd", weight_from_g=4999, weight_to_g=9000),
            ],
            "overlapping_rules",
        ),
    ],
)
def test_impossible_rule_sets_are_refused(
    kind: CardKind, rules: list[RuleTerms], code: str
) -> None:
    with pytest.raises(AppError) as refused:
        make_rules(kind, "KES", rules)
    assert refused.value.code == code


def test_bands_that_meet_do_not_overlap() -> None:
    rules = [
        terms(K.DOOR, "1.00", weight_to_g=1000),
        terms(K.DOOR, "2.00", weight_from_g=1000),
        terms(K.DOOR, "3.00", zone_to="CBD"),
        terms(K.DOOR, "3.00", service=Service.STANDARD),
    ]

    assert len(make_rules(CardKind.PARTY, "KES", rules)) == 4


def test_one_hub_for_both_areas_has_no_leg_between_hubs() -> None:
    request, only = to_door("Westlands"), UUID(int=21)
    rates = [rate(K.COLLECT, "10.00"), rate(K.LINE_HAUL, "20.00"), rate(K.DOOR, "50.00"), FEE]

    [option] = compose(request, None, rates, {"cbd": only, "westlands": only}, "KES", NOW).options

    assert [line.kind for line in option.lines] == ["collect", "door", "platform_fee"]
    assert option.total == kes("70.05")


@pytest.mark.parametrize("hubs", [{}, {"cbd": UUID(int=21)}, {"kisumu": UUID(int=22)}])
def test_areas_without_a_route_are_not_offered(hubs: dict[str, UUID]) -> None:
    rates = [rate(K.COLLECT, "10.00"), rate(K.LINE_HAUL, "20.00"), rate(K.DOOR, "50.00"), FEE]

    quote = compose(to_door("Kisumu"), None, rates, hubs, "KES", NOW)

    assert quote.options == ()
    assert [item.reason for item in quote.missing] == [NotOffered.NO_ROUTE]


def one_option(request: QuoteRequest, expires_at: datetime = NOW) -> QuotedOption:
    rates = [rate(K.COLLECT, "10.00"), rate(K.LINE_HAUL, "20.00"), rate(K.DOOR, "50.00"), FEE]
    [option] = compose(request, None, rates, HUBS, "KES", expires_at).options
    return option


HALF_AN_HOUR = timedelta(minutes=30)


@pytest.mark.parametrize("area", ["CBD", "Kasarani \u2013 Mwiki", "\U0001f600" * 200])
def test_an_option_id_says_what_was_asked(area: str) -> None:
    asked = QuoteRequest(area, parcel(), to_area=area)
    option = one_option(asked, NOW + HALF_AN_HOUR)

    read = AskedOption.read(option.id, NOW, HALF_AN_HOUR)

    assert (read.request, read.service, read.total) == (asked, option.service, option.total)
    assert read.expires_at == option.expires_at
    assert len(option.id) <= LONGEST_OPTION_ID
    assert re.fullmatch(r"[A-Za-z0-9_-]+", option.id)


def forged(**changes: Any) -> str:
    facts = {
        "expires": int((NOW + HALF_AN_HOUR).timestamp()),
        "from": "CBD",
        "to": "CBD",
        "location": None,
        "service": "next_day",
        "size": [300, 200, 100, 1000],
        "amount": "1.00",
        "currency": "KES",
        **changes,
    }
    raw = json.dumps(list(facts.values()), separators=(",", ":"))
    return "a" * 64 + urlsafe_b64encode(raw.encode()).decode().rstrip("=")


def test_a_well_formed_id_can_be_written_by_anyone() -> None:
    """So nothing in it may be trusted, and every forged one below differs from it in one way."""
    assert AskedOption.read(forged(), NOW, HALF_AN_HOUR).total == kes("1.00")


@pytest.mark.parametrize(
    "option_id",
    [
        "",
        "-",
        "a" * 64,
        "a" * 64 + "x",
        "a" * 64 + "[" * 2000,
        "a" * 64 + urlsafe_b64encode(b"[" * 1500).decode(),
        forged(expires=9 * 10**40),
        forged(expires="9"),
        forged(**{"from": "C\0BD"}),
        forged(**{"from": "\ud800"}),
        forged(**{"from": " "}),
        forged(**{"from": "x" * 201}),
        forged(**{"from": 7}),
        forged(to=None),
        forged(location="00000000-0000-0000-0000-000000000008"),
        forged(to=None, location="{00000000000000000000000000000008}"),
        forged(service="free"),
        forged(size=[300, 200, 100]),
        forged(size=[300, 200, 100, 10**20]),
        forged(size=[10**20, 200, 100, 1000]),
        forged(size=[300, 200, 100, -1]),
        forged(size=[300, 200, 100, True]),
        forged(amount="NaN"),
        forged(amount="1e999999999"),
        forged(amount=1),
        forged(currency="kes"),
        forged(extra=1),
    ],
)
def test_an_id_that_is_not_an_option_is_refused(option_id: str) -> None:
    with pytest.raises(AppError) as refused:
        AskedOption.read(option_id, NOW, HALF_AN_HOUR)
    assert refused.value.code == "invalid_quote_option"


def test_a_client_cannot_extend_a_quote() -> None:
    later = int((NOW + timedelta(minutes=31)).timestamp())

    with pytest.raises(AppError) as refused:
        AskedOption.read(forged(expires=later), NOW, HALF_AN_HOUR)
    assert refused.value.code == "invalid_quote_option"


def test_only_a_carrier_with_a_licence_is_offered_there_or_back() -> None:
    other = uuid4()
    rates = [rate(K.DOOR, "50.00"), rate(K.DOOR, "70.00", other), FEE, *WAYS_BACK]
    licence = {CARRIER: QuotedCarrier(CARRIER, "Haraka", "CA/NAT/1")}

    def quote(licensed, rates=rates):
        return quoting.compose(to_door(), None, rates, HUBS, "KES", NOW, licensed)

    [option] = quote(licence).options
    assert [one.name for one in option.carriers] == ["Haraka"]
    assert option.total == kes("60.05")

    for licensed in ({}, {other: QuotedCarrier(other, "Pepe", "CA/NAT/2")}):
        found = quote(licensed)
        assert found.options == ()
        assert NotOffered.NO_LICENSED_CARRIER in {one.reason for one in found.missing}
        with pytest.raises(AppError) as refused:
            quoting.pick(found, Service.NEXT_DAY)
        assert refused.value.code == "no_licensed_carrier"
