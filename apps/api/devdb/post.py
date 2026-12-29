"""Everybody's phone, and the two companies that write to it. The worker is the real one."""

from collections.abc import Callable
from datetime import timedelta
from typing import Any
from uuid import UUID

from app.features.access_grants.consumers import GrantDelivery, access_grant_consumers
from app.features.access_grants.events import CODE_LOCKED
from app.features.buyers.consumers import buyer_consumers
from app.features.custody.consumers import custody_consumers
from app.features.devices.consumers import device_consumers
from app.features.identity.consumers import notice_consumer, sign_in_code_consumer
from app.features.identity.events import ROLE_ENDED
from app.features.identity.queries import staff_hold
from app.features.locations.consumers import location_consumers
from app.features.messages.consumers import message_consumers
from app.features.messages.domain.failure import Failure
from app.features.messages.domain.kinds import Kind, Language
from app.features.messages.domain.message import Report
from app.features.messages.events import NOT_TOLD
from app.features.messages.fakes import ScriptedProvider, Taken
from app.features.messages.ports import Preference
from app.features.messages.wiring import (
    MessageDesk,
    choose_for_recipient,
    message_jobs,
    show_sent_to_recipient,
    take_report,
)
from app.features.number_changes.consumers import number_change_consumers
from app.features.number_changes.events import (
    CHANGE_OBJECTED,
    CHANGE_WRITTEN,
    GIVEN_TO_EARLIER_NUMBER,
)
from app.features.number_changes.wiring import number_change_jobs
from app.features.parcels.consumers import parcel_consumers, recipient_consumers
from app.features.parcels.domain.transitions import ALLOWED_STATES
from app.features.parcels.domain.values import ConfirmedPhone
from app.features.parcels.events import PARCEL_CHANGED
from app.features.parcels.wiring import journal, parcels
from app.features.pay_on_delivery.consumers import pay_on_delivery_consumers
from app.partners import message_partners
from app.partners.messages import (
    PaymentMessages,
    QueuedCodes,
    QueuedNumberNotices,
    QueuedParcelNotices,
    QueuedSignInMessages,
    heard_late,
)
from app.partners.payments import AnswerersOfSellers
from app.shared.consumers import Consumers, Lane
from app.shared.request_context import Actor, RequestContext
from app.shared.uow import Transactions, UnitOfWork
from devdb.identity import Service, done
from devdb.telling import OpenedCodes
from worker.delivery import LaneWorker

REPORT_SECRET = "r" * 40


class _Both:
    """The code goes to the test's inbox as well, so that a test can type it."""

    def __init__(self, uow: UnitOfWork, opened: OpenedCodes | None) -> None:
        self._opened = opened
        self._queued = QueuedCodes(uow)

    def code_ready(self, grant_id: UUID, *, event_id: UUID) -> None:
        if self._opened:
            self._opened.code_ready(grant_id, event_id=event_id)
        self._queued.code_ready(grant_id, event_id=event_id)

    def bundle_ready(self, bundle: UUID, *, event_id: UUID) -> None:
        if self._opened:
            self._opened.bundle_ready(bundle, event_id=event_id)
        self._queued.bundle_ready(bundle, event_id=event_id)

    def locked(self, parcel_id: UUID, *, event_id: UUID) -> None:
        self._queued.locked(parcel_id, event_id=event_id)


class Post:
    def __init__(self, service: Service, inbox: Any = None, checks: Any = None) -> None:
        self.service = service
        self.one = ScriptedProvider("one")
        self.two = ScriptedProvider("two", names_attempts_itself=False, can_be_asked=True)
        self.providers = [self.one, self.two]
        state = service.app.state
        state.message_desk = MessageDesk(self.providers, REPORT_SECRET, ["DUKA", "DUKA2"])
        tools = state.access_grant_tools
        if checks is not None:
            state.message_partners = message_partners(
                lambda: tools, lambda: service.identity.codes, checks
            )
        partners = state.message_partners

        def told(uow: UnitOfWork) -> _Both:
            return _Both(uow, OpenedCodes(uow, tools, inbox) if inbox else None)

        self.consumers = Consumers(
            [
                *buyer_consumers(lambda: state.buyer_partners),
                sign_in_code_consumer(QueuedSignInMessages),
                notice_consumer(QueuedSignInMessages),
                *device_consumers(),
                *location_consumers(),
                *parcel_consumers(state.parcel_partners, QueuedParcelNotices),
                *recipient_consumers(state.parcel_partners, QueuedParcelNotices),
                *custody_consumers(
                    state.custody_partners,
                    code_locked=CODE_LOCKED,
                    not_told=NOT_TOLD,
                    number_asked=CHANGE_WRITTEN,
                    number_objected=CHANGE_OBJECTED,
                    given_to_earlier_number=GIVEN_TO_EARLIER_NUMBER,
                    role_ended=ROLE_ENDED,
                    still_hold=staff_hold,
                ),
                *access_grant_consumers(lambda: GrantDelivery(tools, told)),
                *pay_on_delivery_consumers(
                    AnswerersOfSellers,
                    lambda work: PaymentMessages(work, partners, lambda: self.providers),
                ),
                *number_change_consumers(QueuedNumberNotices),
                *message_consumers(
                    partners,
                    lambda: self.providers,
                    parcel_changed=PARCEL_CHANGED,
                    heard_late=heard_late,
                ),
            ]
        )
        self.jobs = {job.name.removeprefix("messages."): job for job in message_jobs(partners)}
        [self.numbers] = number_change_jobs(state.number_change_partners)

    def work(self) -> None:
        """The worker, until nothing is due."""
        transactions = Transactions(self.service.kernel.transactions.sessions, self.consumers)
        workers = [
            LaneWorker(transactions, self.consumers, self.service.clock, lane=lane)
            for lane in (Lane.DEFAULT, Lane.CODE, Lane.MESSAGE)
        ]
        while any([worker.deliver_next() for worker in workers]):
            pass

    def after(self, **time: Any) -> None:
        self.service.clock.advance(timedelta(**time))
        self.work()

    def run(self, job: str) -> int:
        found = self.jobs[job].run(self.service.kernel.transactions, self.service.clock)
        self.work()
        return found

    def let_numbers_go_on(self) -> int:
        moved = self.numbers.run(self.service.kernel.transactions, self.service.clock)
        self.work()
        return moved

    def report(
        self, provider: ScriptedProvider, reference: str, because: Failure | None = None
    ) -> bool:
        """What the provider says, past the route."""
        context = RequestContext(Actor.provider(provider.name), "report", self.service.clock)
        with self.service.kernel.transactions.begin(context) as uow:
            return take_report(uow, provider.name, Report(reference, because))

    def _with(self, work: Callable[[UnitOfWork, Any], Any]) -> Any:
        """What the pages of a recipient do once they let them in."""
        context = RequestContext(Actor.system(), "recipient", self.service.clock)
        with self.service.kernel.transactions.begin(context) as uow:
            return work(uow, self.service.app.state.message_partners)

    def sent(self, parcel: str) -> list[str]:
        found = self._with(lambda uow, with_: show_sent_to_recipient(uow, with_, UUID(parcel)))
        return [item.kind for item in found]

    def choose(self, parcel: str, language: Language, *stopped: Kind) -> Preference:
        chosen: Preference = self._with(
            lambda uow, with_: choose_for_recipient(uow, with_, UUID(parcel), language, stopped)
        )
        return chosen

    def correct_phone(self, parcel: str, number: str) -> None:
        def work(uow: UnitOfWork, _: Any) -> None:
            saved = parcels(uow)
            found = saved.get_for_custody(UUID(parcel))
            assert found is not None  # noqa: S101
            phone = ConfirmedPhone.from_entries(number, number, "KE")
            has_left = found.status not in ALLOWED_STATES["correct_recipient_phone"]
            give = found.change_recipient_phone if has_left else found.correct_recipient_phone
            give(phone, uow.context.now())
            saved.save(found)
            journal(uow).record("parcel.phone_corrected", found)

        self._with(work)

    def arrive(self, provider: ScriptedProvider | None = None) -> None:
        """Whatever was taken so far reaches its phone, and the provider says so."""
        for given in [provider] if provider else [self.one, self.two]:
            for message in given.taken:
                self.report(given, message.reference)
        self.work()

    @property
    def taken(self) -> list[Taken]:
        return [*self.one.taken, *self.two.taken]

    def to(self, phone_ends_in: str) -> list[str]:
        return [message.text for message in self.taken if message.to.endswith(phone_ends_in)]

    def clear(self) -> None:
        for provider in (self.one, self.two):
            provider.taken.clear()

    def rows(self, person: Any, path: str = "/messages", keep: Callable[..., bool] = bool) -> Any:
        return [item for item in done(person.get(path))["items"] if keep(item)]
