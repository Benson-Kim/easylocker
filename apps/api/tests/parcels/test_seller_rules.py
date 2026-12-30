from datetime import datetime, timedelta, timezone

import pytest

from app.features.parcels.domain.errors import ContentsRefusedError, RefusedGoodsListChangedError
from app.features.parcels.domain.refused_goods import CURRENT_LIST, LISTS, RefusedGoodsAnswer
from app.features.parcels.domain.seller_limits import SellerRecord

NOW = datetime(2030, 1, 31, 9, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    ("days", "delivered", "earned"),
    [(30, 30, True), (29.99, 30, False), (30, 29, False), (400, 0, False)],
)
def test_limits_are_earned_by_time_and_deliveries_together(
    days: float, delivered: int, earned: bool
) -> None:
    record = SellerRecord(NOW - timedelta(days=days), delivered)

    assert record.may_have_limits_raised(NOW) is earned


def test_a_seller_that_is_not_active_has_earned_nothing() -> None:
    assert not SellerRecord(None, 1000).may_have_limits_raised(NOW)


def test_the_first_list_holds_what_was_decided() -> None:
    assert LISTS[1] == ("CASH", "MEDICINES", "ALCOHOL", "TOBACCO", "PERISHABLES")


@pytest.mark.parametrize("category", LISTS[CURRENT_LIST])
def test_every_category_is_refused(category) -> None:
    with pytest.raises(ContentsRefusedError) as refused:
        RefusedGoodsAnswer.of(CURRENT_LIST, [category]).require_none()
    assert refused.value.categories == (category,)


def test_an_answer_to_another_list_does_not_count() -> None:
    with pytest.raises(RefusedGoodsListChangedError):
        RefusedGoodsAnswer.of(CURRENT_LIST + 1, []).require_none()
