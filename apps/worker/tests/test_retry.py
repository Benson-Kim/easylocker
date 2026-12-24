from datetime import datetime, timedelta, timezone

import pytest

from worker.retry import RetryBudget, RetryPolicy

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


def test_policy_gives_up_at_the_limit() -> None:
    policy = RetryPolicy(max_attempts=3)

    assert [policy.exhausted(attempts) for attempts in (2, 3, 4)] == [False, True, True]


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
