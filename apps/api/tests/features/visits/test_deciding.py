"""Somebody of support who also rides does not decide that they are paid."""

from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.features.visits.domain import Stop, Tries, Visit, Whose
from app.shared.errors import Forbidden
from easylocker_rules import VisitJudgement

NOW = datetime(2030, 3, 4, 8, tzinfo=timezone.utc)


def test_nobody_decides_about_their_own_visit() -> None:
    rider = uuid4()
    visit = Visit.judged(
        uuid4(),
        Whose(uuid4(), uuid4(), rider, uuid4()),
        Stop("NOT_ANSWERING", NOW),
        Tries.USED,
        VisitJudgement("UNCLEAR", ("WAIT",)),
        NOW,
    )

    with pytest.raises(Forbidden) as refused:
        visit.decide(
            1,
            is_due=True,
            was_there=True,
            reason="I was there",
            by=rider,
            is_paid_with_another=False,
            now=NOW,
        )

    assert refused.value.code == "not_for_yourself"
    assert (visit.pay.value, visit.version) == ("LOOK", 1)
