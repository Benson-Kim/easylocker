from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from app.features.messages.wiring import Language, MessagePartners, contact_now
from app.features.phone_menu.wiring import MenuSession
from app.shared.secret import Secret
from app.shared.uow import UnitOfWork
from ussd_gateway.words import Extra, Line, say


@dataclass(frozen=True)
class Shown:
    """`place` names the step that reads what is typed next. Without one the call is over."""

    lines: tuple[Line, ...]
    place: str | None = None
    facts: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Turn:
    """One step, in one transaction."""

    uow: UnitOfWork
    session: MenuSession
    messages: MessagePartners

    @property
    def phone(self) -> Secret:
        return Secret(self.session.phone)

    @property
    def language(self) -> Language:
        return Language(self.session.language)

    @property
    def facts(self) -> Mapping[str, Any]:
        return self.session.facts

    def say(self, name: str, **fields: object) -> str:
        return say(self.language, name, **fields)

    def help(self) -> tuple[Line, ...]:
        phone = contact_now(self.uow.session, self.uow.context.now()).phone
        return (Extra(self.say("help", phone=phone)),) if phone else ()

    def once(self) -> None:
        """Before the one effect of a call."""
        self.session.commit()


class NotAChoiceError(Exception):
    """The same question is asked again."""


def chosen(typed: str, count: int) -> int:
    """The place in a list of what was typed, from 0."""
    typed = typed.strip()
    if not typed.isdecimal() or len(typed) > 2 or not 1 <= int(typed) <= count:
        raise NotAChoiceError
    return int(typed) - 1
