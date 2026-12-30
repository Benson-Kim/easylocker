from dataclasses import dataclass
from typing import Literal, get_args

from easylocker_rules.checks import require_flag, require_integer, require_member

VisitReason = Literal[
    "NOT_FOUND",
    "NOT_ANSWERING",
    "REFUSED",
    "UNSAFE",
    "CLOSED",
    "PAYMENT_NOT_ANSWERED",
    "LEFT_EARLY",
]
Part = Literal["DONE", "NOT_DONE", "UNCLEAR"]
Missing = Literal["LEFT_EARLY", "NO_CLAIM", "NOT_SAID", "WAIT", "CALLS", "FAR"]

NEEDS_A_WAIT = ("NOT_ANSWERING", "PAYMENT_NOT_ANSWERED")
NEEDS_CALLS = ("NOT_ANSWERING", "NOT_FOUND")


@dataclass(frozen=True)
class VisitFacts:
    """What a phone measured and what its rider said. A distance nobody could measure is None."""

    waited_ms: int
    calls: int
    has_number: bool
    distance_m: int | None = None
    accuracy_m: int | None = None
    met: bool = False
    """Asked for a refusal only: whether the recipient stood in front of the rider."""

    def __post_init__(self) -> None:
        require_integer(self.waited_ms)
        require_integer(self.calls)
        require_flag(self.has_number)
        require_flag(self.met)
        for value in (self.distance_m, self.accuracy_m):
            if value is not None:
                require_integer(value)


@dataclass(frozen=True)
class VisitTerms:
    wait_ms: int
    calls: int
    seller_answer_ms: int
    near_m: int

    def __post_init__(self) -> None:
        for value in (self.wait_ms, self.calls, self.seller_answer_ms, self.near_m):
            require_integer(value)


@dataclass(frozen=True)
class VisitJudgement:
    part: Part
    missing: tuple[Missing, ...] = ()


def judge_visit(
    reason: VisitReason, facts: VisitFacts | None, said_paid: bool, terms: VisitTerms
) -> VisitJudgement:
    """Whether a rider did their part at a door that stayed shut. Whatever is missing is a question
    for a person, never an answer against the rider. Only a visit that the rider broke off is
    settled here. Danger asks for nothing."""
    require_member(reason, get_args(VisitReason))
    require_flag(said_paid)
    if reason == "UNSAFE":
        return VisitJudgement("DONE")
    if reason == "LEFT_EARLY":
        return VisitJudgement("NOT_DONE", ("LEFT_EARLY",))
    missing: list[Missing] = []
    if reason == "PAYMENT_NOT_ANSWERED" and not said_paid:
        missing.append("NO_CLAIM")
    if facts is None:
        missing.append("NOT_SAID")
    else:
        missing.extend(_missing(reason, facts, terms))
    return VisitJudgement("UNCLEAR" if missing else "DONE", tuple(missing))


def _missing(reason: VisitReason, facts: VisitFacts, terms: VisitTerms) -> list[Missing]:
    missing: list[Missing] = []
    wait = terms.wait_ms if reason == "NOT_ANSWERING" else terms.seller_answer_ms
    if reason in NEEDS_A_WAIT and facts.waited_ms < wait:
        missing.append("WAIT")
    calls = terms.calls if reason in NEEDS_CALLS else min(1, terms.calls)
    asks_for_calls = reason in NEEDS_CALLS or reason == "CLOSED"
    if asks_for_calls and facts.has_number and facts.calls < calls:
        missing.append("CALLS")
    if reason == "REFUSED" and not facts.met and facts.calls < calls:
        missing.append("CALLS")
    if reason != "NOT_FOUND" and _is_far(facts, terms):
        missing.append("FAR")
    return missing


def _is_far(facts: VisitFacts, terms: VisitTerms) -> bool:
    """The phone's own doubt about where it is counts for the rider."""
    if facts.distance_m is None:
        return False
    return facts.distance_m - (facts.accuracy_m or 0) > terms.near_m
