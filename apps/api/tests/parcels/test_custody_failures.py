import pytest

from app.features.parcels.domain import errors
from app.features.parcels.domain.custody_failures import (
    JudgeAgain,
    RetryAndAlert,
    StoreConflict,
    after_failure,
)


def every(kind: type[errors.ParcelError]) -> list[type[errors.ParcelError]]:
    return [kind, *(found for child in kind.__subclasses__() for found in every(child))]


def made(kind: type[errors.ParcelError]) -> errors.ParcelError:
    """Skips the arguments, which the mapping does not read."""
    return kind.__new__(kind)


@pytest.mark.parametrize("kind", every(errors.RefusedError))
def test_a_refusal_becomes_a_conflict_that_names_the_rule(kind) -> None:
    outcome = after_failure(made(kind))

    assert outcome == StoreConflict(kind.__name__.removesuffix("Error"))
    assert outcome.reason == "WRONG_STATE"


@pytest.mark.parametrize("kind", every(errors.SystemFaultError))
def test_a_fault_of_ours_never_becomes_a_conflict(kind) -> None:
    expected = JudgeAgain() if kind is errors.StaleDecisionError else RetryAndAlert()

    assert after_failure(made(kind)) == expected


@pytest.mark.parametrize("kind", every(errors.InvalidParcelDataError))
def test_stored_data_that_cannot_be_read_is_a_fault_of_ours(kind) -> None:
    assert after_failure(made(kind)) == RetryAndAlert()


def test_every_parcel_error_has_an_outcome() -> None:
    covered = {errors.ParcelError}
    for kind in (errors.RefusedError, errors.SystemFaultError, errors.InvalidParcelDataError):
        covered |= set(every(kind))

    assert set(every(errors.ParcelError)) == covered
