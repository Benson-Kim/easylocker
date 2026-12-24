from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from app.features.pricing.domain.quoting import (
    DestinationKind,
    Handling,
    NotOffered,
    QuotedPlace,
    QuoteRequest,
    compose,
    expiry_of,
)
from app.features.pricing.domain.rates import (
    CardKind,
    LegKind,
    Rate,
    RuleTerms,
    Service,
    make_rules,
)
from app.shared.errors import AppError
from app.shared.money import Money
from easylocker_rules import ParcelSize

NOW = datetime(2030, 1, 15, 9, 0, tzinfo=timezone.utc)
CARRIER, OPERATOR, HOST = UUID(int=1), UUID(int=2), UUID(int=3)
K = LegKind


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


FEE = rate(K.PLATFORM_FEE, "10.05", OPERATOR)


def parcel(weight_g: int = 1000) -> ParcelSize:
    return ParcelSize(300, 200, 100, weight_g)


def to_door(area: str = "CBD", weight_g: int = 1000) -> QuoteRequest:
    return QuoteRequest("CBD", parcel(weight_g), to_area=area)


def totals(request: QuoteRequest, *rates: Rate, place: QuotedPlace | None = None) -> list[str]:
    quote = compose(request, place, rates, "KES", NOW)
    return [str(option.total.amount) for option in quote.options]


def test_a_price_is_the_exact_sum_of_its_lines() -> None:
    rates = [
        rate(K.COLLECT, "0.10"),
        rate(K.LINE_HAUL, "0.20"),
        rate(K.DOOR, "100.35"),
        FEE,
    ]

    [option] = compose(to_door("Kisumu"), None, rates, "KES", NOW).options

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
    quote = compose(to_door("Kisumu"), None, [rate(K.DOOR, "50.00"), FEE], "KES", NOW)

    assert quote.options == ()
    assert {(item.service, item.reason) for item in quote.missing} == {
        (service, NotOffered.NO_RATE) for service in Service
    }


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
        compose(to_door(), None, order, "KES", NOW).options[0]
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

    point = compose(request, place(DestinationKind.POINT, kes("20.00")), rates, "KES", NOW)
    locker = compose(request, place(DestinationKind.LOCKER), rates, "KES", NOW)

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

    gone = compose(heavy, None, [FEE], "KES", NOW).missing
    small = compose(heavy, place(DestinationKind.LOCKER), [FEE], "KES", NOW).missing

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


@pytest.mark.parametrize(
    "option_id", ["", "-", "x", "1-2", f"9{'9' * 40}-{'a' * 64}", f"²-{'a' * 64}"]
)
def test_an_id_that_is_not_an_option_is_refused(option_id: str) -> None:
    with pytest.raises(AppError) as refused:
        expiry_of(option_id, NOW, timedelta(minutes=30))
    assert refused.value.code == "invalid_quote_option"


def test_a_client_cannot_extend_a_quote() -> None:
    later = int((NOW + timedelta(minutes=31)).timestamp())

    with pytest.raises(AppError) as refused:
        expiry_of(f"{later}-{'a' * 64}", NOW, timedelta(minutes=30))
    assert refused.value.code == "invalid_quote_option"
