import logging

from app.features.messages.wiring import language_of
from app.features.phone_menu.wiring import MenuSession, menu_sessions
from app.shared.errors import AppError, Conflict, NotFound
from app.shared.logs import log_event
from app.shared.uow import UnitOfWork
from ussd_gateway.flows import start, step
from ussd_gateway.gateway import Dialled
from ussd_gateway.turn import NotAChoiceError, Partners, Shown, Turn
from ussd_gateway.watch import MANY_CALLS, count_for_staff
from ussd_gateway.words import WORDS, screen

logger = logging.getLogger(__name__)

MOST_STEPS = 25


class AnotherPhoneError(Exception):
    """A step of somebody else's call. The reference alone lets nobody in."""


class Conversation:
    """Finds the call, reads what is new in it and shows the next screen, all in the transaction
    it is given. A step that was heard before gets the screen it got then."""

    def __init__(self, uow: UnitOfWork, provider: str, partners: Partners) -> None:
        self._uow = uow
        self._provider = provider
        self._partners = partners
        self._now = uow.context.now()

    def hear(self, dialled: Dialled) -> MenuSession:
        session = self._open(dialled)
        turn = Turn(self._uow, session, self._partners)
        if session.answer is None:
            count_for_staff(self._uow, self._partners.limiter, MANY_CALLS)
            return self._show(turn, start(turn), dialled.text)
        if session.has_ended:
            return session
        if session.is_over(self._now) or session.steps >= MOST_STEPS:
            return self._show(turn, Shown((turn.say("over"),)), dialled.text)
        typed = session.typed(dialled.text)
        if typed is None:
            menu_sessions(self._uow).save(session)
            return session
        try:
            shown = step(turn, typed)
        except NotAChoiceError:
            session.heard = dialled.text
            session.steps += 1
            menu_sessions(self._uow).save(session)
            return session
        return self._show(turn, shown, dialled.text)

    def refuse(self, dialled: Dialled, error: AppError) -> MenuSession:
        """After the step was undone. The call ends, because what it was about is not so."""
        session = self._open(dialled)
        if session.has_ended:
            return session
        turn = Turn(self._uow, session, self._partners)
        general = "changed" if isinstance(error, Conflict | NotFound) else "not_now"
        special = f"refused.{error.code}"
        name = special if special in WORDS else general
        return self._show(turn, Shown((turn.say(name), *turn.help())), dialled.text)

    def _open(self, dialled: Dialled) -> MenuSession:
        phone = dialled.phone.reveal()
        language = language_of(self._uow, dialled.phone).value
        new = MenuSession.open(
            self._provider, dialled.reference, phone, language, dialled.text, self._now
        )
        session = menu_sessions(self._uow).open(new)
        if session.phone != phone:
            raise AnotherPhoneError
        return session

    def _show(self, turn: Turn, shown: Shown, text: str) -> MenuSession:
        session = turn.session
        came_from = session.place
        session.show(screen(shown.lines), shown.place, self._now, text=text, facts=shown.facts)
        menu_sessions(self._uow).save(session)
        log_event(
            logger,
            logging.INFO,
            "ussd.step",
            call=str(session.id),
            step=session.steps,
            came_from=came_from,
            shows=shown.place,
            did_something=session.committed,
        )
        return session
