"""A provider that does what real ones do on a bad day, one message after the other."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import timedelta
from itertools import count

from app.features.messages.domain.failure import Failure
from app.features.messages.domain.message import Accepted, Answer, NoAnswer, Refused, Report
from app.features.messages.ports import Sms, UnreadableReport
from app.shared.secret import Secret


@dataclass(frozen=True)
class Taken:
    """What the provider was given. `reference` is what its report will name."""

    to: str = field(repr=False)
    text: str = field(repr=False)
    reference: str


@dataclass
class ScriptedProvider:
    """`script` holds what the next messages meet: an answer, or a function that gives one, so
    that something can happen while the provider is being called. After that everything is taken.

    It is honest about nothing else: a test decides which reports come, when, how often and in
    which order, whatever became of the message.
    """

    name: str
    names_attempts_itself: bool = True
    can_be_asked: bool = False
    prefixes: Sequence[str] = ("+",)
    script: list[Answer | Callable[[Sms], Answer]] = field(default_factory=list)
    always: Answer | None = None
    known: dict[str, Report] = field(default_factory=dict)
    taken: list[Taken] = field(default_factory=list)
    calls: int = 0
    asked: int = 0
    _numbers: count = field(default_factory=lambda: count(1))  # type: ignore[type-arg]

    def serves(self, phone: Secret) -> bool:
        return phone.reveal().startswith(tuple(self.prefixes))

    def send(self, sms: Sms, timeout: timedelta) -> Answer:
        self.calls += 1
        step = self.script.pop(0) if self.script else self.always
        answer = step(sms) if callable(step) else step
        if isinstance(answer, Refused):
            return answer
        own = f"{self.name}-{next(self._numbers)}" if self.names_attempts_itself else None
        reference = own or str(sms.reference)
        self.taken.append(Taken(sms.to.reveal(), sms.text.reveal(), reference))
        return answer if isinstance(answer, NoAnswer) else Accepted(own)

    def ask(self, reference: str, timeout: timedelta) -> Report | None:
        self.asked += 1
        return self.known.get(reference)

    def read(self, body: bytes, signature: str | None) -> Sequence[Report]:
        """`reference` or `reference failure` on each line."""
        reports = []
        for line in body.decode().splitlines():
            reference, _, failure = line.partition(" ")
            if not reference:
                raise UnreadableReport
            reports.append(Report(reference, Failure(failure) if failure else None))
        return reports

    @property
    def texts(self) -> list[str]:
        return [message.text for message in self.taken]
