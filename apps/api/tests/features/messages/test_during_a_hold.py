"""Every kind of message either asks whether its parcel is on hold, or says why it need not."""

from app.features.messages.domain.kinds import (
    MAY_GO_OUT_DURING_A_HOLD,
    NOT_DURING_A_HOLD,
    Kind,
)


def test_each_kind_asks_for_the_hold_or_says_why_not() -> None:
    listed = [*NOT_DURING_A_HOLD, *MAY_GO_OUT_DURING_A_HOLD]
    missing = set(Kind) - set(listed)
    assert not missing, (
        f"{sorted(kind.value for kind in missing)}: put it into NOT_DURING_A_HOLD, or into"
        " MAY_GO_OUT_DURING_A_HOLD with the reason"
    )
    assert len(listed) == len(set(listed))
    assert all(len(reason) > 20 for reason in MAY_GO_OUT_DURING_A_HOLD.values())
