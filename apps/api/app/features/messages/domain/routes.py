"""Which provider sends a message next, and when a person has to take over."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from app.features.messages.domain.failure import Failure
from app.features.messages.domain.message import OutgoingMessage

FAULTS_IN_A_ROW = 3
REST = timedelta(minutes=1)
DISTRUST = timedelta(minutes=15)
FEWEST_TO_JUDGE = 10
SHARE_THAT_ARRIVES = 0.5
PHONE_OFF_WAIT = timedelta(minutes=30)
LONGEST_FOR_A_SECOND = timedelta(minutes=10)
"""Once one provider took it, nobody waits longer than this for another that is down."""


@dataclass
class Route:
    """What we know of one provider now. It rests after faults of its own. When its messages do not
    arrive it is not trusted for a while, and used only if there is no other."""

    provider: str
    faults: int = 0
    rests_until: datetime | None = None
    distrusted_until: datetime | None = None
    because: Failure | None = None

    def is_resting(self, now: datetime) -> bool:
        return self.rests_until is not None and now < self.rests_until

    def is_distrusted(self, now: datetime) -> bool:
        return self.distrusted_until is not None and now < self.distrusted_until

    def failed(self, because: Failure, now: datetime) -> None:
        """One more fault. After a rest the first fault is enough for another."""
        self.faults += 1
        self.because = because
        if self.faults >= FAULTS_IN_A_ROW:
            self.rests_until = now + REST

    def worked(self) -> bool:
        """False when nothing was wrong with it."""
        if not self.faults:
            return False
        self.faults, self.rests_until = 0, None
        if self.distrusted_until is None:
            self.because = None
        return True

    def judge(self, arrived: int, judged: int, now: datetime) -> bool:
        """Of its latest messages whose time for a report is over. Whether it lost our trust."""
        if judged < FEWEST_TO_JUDGE or arrived / judged >= SHARE_THAT_ARRIVES:
            return False
        if self.is_distrusted(now):
            return False
        self.distrusted_until, self.because = now + DISTRUST, Failure.NO_REPORT
        return True


class Next(Enum):
    SEND = "send"
    WAIT = "wait"
    GIVE_UP = "give_up"


@dataclass(frozen=True)
class Step:
    what: Next
    provider: str | None = None
    after: timedelta = timedelta(0)


def next_step(
    message: OutgoingMessage, routes: Sequence[Route], now: datetime, *, most_sends: int
) -> Step:
    """`routes` are those that serve this number, the preferred one first.

    Each provider has one try that left it. After a fault of one, the other has its turn. Only a
    phone that was off gets the message again later, because it says that the number is right.
    """
    if message.sends >= most_sends or not routes:
        return Step(Next.GIVE_UP)
    tried = {attempt.provider for attempt in message.attempts if attempt.is_final_for_its_route}
    fresh = [route for route in routes if route.provider not in tried]
    if fresh:
        ready = [route for route in fresh if not route.is_resting(now)]
        if not ready:
            return _wait_for_a_route(message, now)
        refused = Counter(attempt.provider for attempt in message.attempts)
        best = min(
            ready,
            key=lambda route: (
                route.is_distrusted(now),
                refused[route.provider],
                routes.index(route),
            ),
        )
        return Step(Next.SEND, best.provider)
    return _again_later(message, routes, now)


def _wait_for_a_route(message: OutgoingMessage, now: datetime) -> Step:
    left = [attempt for attempt in message.attempts if attempt.left_the_provider]
    if left and now - left[0].started_at > LONGEST_FOR_A_SECOND:
        return Step(Next.GIVE_UP)
    return Step(Next.WAIT, after=REST)


def _again_later(message: OutgoingMessage, routes: Sequence[Route], now: datetime) -> Step:
    left = [attempt for attempt in message.attempts if attempt.left_the_provider]
    if not left or left[-1].because is not Failure.PHONE_OFF:
        return Step(Next.GIVE_UP)
    last = left[-1]
    due = (last.reported_at or last.started_at) + PHONE_OFF_WAIT
    if now < due:
        return Step(Next.WAIT, after=due - now)
    ready = [route for route in routes if not route.is_resting(now)]
    if not ready:
        return Step(Next.WAIT, after=REST)
    return Step(Next.SEND, ready[0].provider)
