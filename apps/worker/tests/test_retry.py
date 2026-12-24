from datetime import datetime, timedelta, timezone

import pytest

from app.shared.retry import RetryPolicy
from worker.retry import RetryBudget

START = datetime(2030, 1, 1, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    ("attempts", "jitter", "seconds"),
    [(1, 0.0, 1), (1, 1.0, 2), (2, 1.0, 4), (3, 0.5, 6), (9, 1.0, 300), (500, 0.0, 150)],
)
def test_delay_doubles_up_to_the_cap_with_jitter(
    attempts: int, jitter: float, seconds: float
) -> None:
    policy = RetryPolicy(jitter=lambda: jitter)

    assert policy.delay(attempts) == timedelta(seconds=seconds)


def test_an_attempt_limit_ends_the_retries() -> None:
    policy = RetryPolicy(max_attempts=3)
    young = timedelta(0)

    assert [policy.exhausted(attempts, young) for attempts in (2, 3, 4)] == [False, True, True]


def test_the_window_ends_the_retries_only_after_a_few_attempts() -> None:
    policy = RetryPolicy(give_up_after=timedelta(hours=1))

    assert not policy.exhausted(50, timedelta(minutes=59))
    assert policy.exhausted(5, timedelta(hours=1))
    assert not policy.exhausted(4, timedelta(days=3))


def test_a_policy_may_never_give_up() -> None:
    assert not RetryPolicy(give_up_after=None).exhausted(10_000, timedelta(days=365))


def test_budget_runs_out_and_refills_with_time() -> None:
    budget = RetryBudget(per_minute=2)
    for _ in range(2):
        assert budget.allows_retry(START)
        budget.spend()

    assert not budget.allows_retry(START + timedelta(seconds=29))
    assert budget.allows_retry(START + timedelta(seconds=30))


def test_budget_never_saves_up_more_than_a_minute() -> None:
    budget = RetryBudget(per_minute=1)
    budget.allows_retry(START)
    assert budget.allows_retry(START + timedelta(hours=1))
    budget.spend()

    assert not budget.allows_retry(START + timedelta(hours=1))


def test_budget_survives_a_clock_that_steps_back() -> None:
    budget = RetryBudget(per_minute=1)
    budget.allows_retry(START)
    budget.spend()

    assert not budget.allows_retry(START - timedelta(hours=1))
