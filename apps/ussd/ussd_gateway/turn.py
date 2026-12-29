from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from typing import Any
from zoneinfo import ZoneInfo

from app.features.buyers.wiring import BuyerPartners
from app.features.messages.wiring import Language, MessagePartners, contact_now, in_words
from app.features.phone_menu.wiring import MenuSession
from app.features.settings.domain.registry import SettingKey
from app.features.settings.queries import SqlSettingValues
from app.shared.limits import RateLimiter
from app.shared.secret import Secret
from app.shared.uow import UnitOfWork
from ussd_gateway.watch import MANY_ANSWERS, count_for_staff
from ussd_gateway.words import Extra, Line, say

ZONE = ZoneInfo("Africa/Nairobi")


@dataclass(frozen=True)
class Partners:
    """What the commands and queries need that the menu has not."""

    messages: MessagePartners
    buyers: BuyerPartners
    limiter: RateLimiter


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
    partners: Partners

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

    def when(self, moment: date) -> str:
        """The day, and the time when there is one."""
        return in_words(moment, self.language, ZONE) or ""

    def help(self) -> tuple[Line, ...]:
        phone = contact_now(self.uow.session, self.uow.context.now()).phone
        return (Extra(self.say("help", phone=phone)),) if phone else ()

    def once(self) -> None:
        """Before the one effect of a call."""
        self.session.commit()

    def is_on(self, switch: SettingKey[bool]) -> bool:
        """Asked again before the effect: it can be switched off in the middle of a call."""
        return SqlSettingValues(self.uow.session).value(switch, self.uow.context.now())

    def count_answer(self) -> None:
        count_for_staff(self.uow, self.partners.limiter, MANY_ANSWERS)


class NotAChoiceError(Exception):
    """The same question is asked again."""


def chosen(typed: str, count: int) -> int:
    """The place in a list of what was typed, from 0."""
    typed = typed.strip()
    if not typed.isdecimal() or len(typed) > 2 or not 1 <= int(typed) <= count:
        raise NotAChoiceError
    return int(typed) - 1
