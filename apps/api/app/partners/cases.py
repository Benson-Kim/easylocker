"""Joins the reports of buyers to the parcel, to the tasks of support and to messages."""

from collections.abc import Callable
from datetime import date, datetime, time, timedelta
from uuid import UUID

from app.features.cases.domain.case import Case, CaseKind, Entry, Trouble
from app.features.custody.commands.alerts import Alerts
from app.features.custody.wiring import CustodyPartners, alerts
from app.features.identity.queries import holders_of
from app.features.messages.wiring import About, Draft, Kind, late_rules, tell
from app.features.parcels.queries import parcels_to_tell_about, phones_corrected_at
from app.shared.access import Permission
from app.shared.uow import UnitOfWork

SATURDAY = 5
PROBLEMS = {
    CaseKind.NOT_RECEIVED: {"en": "they did not get it", "sw": "hakukipata"},
    CaseKind.WRONG_OR_EMPTY: {"en": "it is wrong or empty", "sw": "si sahihi au ni kitupu"},
    CaseKind.DAMAGED: {"en": "it is damaged", "sw": "kimeharibika"},
    CaseKind.NOT_ORDERED: {"en": "they did not order it", "sw": "hakukiagiza"},
    Trouble.SELLER_SAYS_NO: {
        "en": "they paid and you say no",
        "sw": "amelipa, nawe unasema hapana",
    },
    Trouble.SELLER_IS_SILENT: {
        "en": "they paid and you do not answer",
        "sw": "amelipa, nawe hujibu",
    },
}


class AroundCases:
    """Saturday is a day for deliveries, but nobody promises that somebody reads reports then."""

    def __init__(self, uow: UnitOfWork, custody: Callable[[], CustodyPartners]) -> None:
        self._uow = uow
        self._custody = custody

    def corrected_at(self, parcel_id: UUID) -> datetime | None:
        return phones_corrected_at(self._uow.session, [parcel_id]).get(parcel_id)

    def read_by(self, now: datetime, working_days: int) -> datetime:
        """The same hour of a later working day. What comes on a free day counts from the end of
        it."""
        calendar = late_rules(self._uow.session, now).calendar
        local = now.astimezone(calendar.zone)

        def is_free(day: date) -> bool:
            return day.weekday() >= SATURDAY or not calendar.is_one(day)

        day, at = local.date(), local.time()
        if is_free(day):
            at = time.max
        for _ in range(working_days):
            day += timedelta(days=1)
            while is_free(day):
                day += timedelta(days=1)
        return datetime.combine(day, at, calendar.zone)

    def opened(self, case: Case) -> None:
        """Whoever pays for goods that were lost or broken is asked from here too, once a claim
        can be started without a person of support."""
        self._tell(case, Kind.REPORT_TAKEN, f"case:{case.id}:taken", case.due_at)
        if case.is_for_the_seller:
            self._tell_the_seller(case)
        self.waits_for_us(case)

    def waits_for_us(self, case: Case) -> None:
        if case.due_at is not None:
            self._tasks().buyer_report(case.parcel_id, case.kind.value, case.due_at)

    def rests(self, case: Case) -> None:
        self._tasks().buyer_answered(case.parcel_id)

    def asked(self, case: Case, entry: Entry) -> None:
        self._tell(case, Kind.REPORT_QUESTION, f"case:{entry.id}", case.waits_until)

    def answered(self, case: Case, entry: Entry) -> None:
        self._tell(case, Kind.REPORT_ANSWERED, f"case:{entry.id}", case.waits_until)

    def _tasks(self) -> Alerts:
        return alerts(self._uow, self._custody())

    def _tell(self, case: Case, kind: Kind, key: str, until: datetime | None) -> None:
        corrected = self.corrected_at(case.parcel_id)
        if corrected is not None and case.created_at < corrected:
            return
        report = f"{case.reference[:4]} {case.reference[4:]}"
        fields = {"case": str(case.id), "report": report, "until": until}
        tell(self._uow, Draft(key, kind, About(parcel_id=case.parcel_id), fields))

    def _tell_the_seller(self, case: Case) -> None:
        [parcel] = parcels_to_tell_about(self._uow.session, [case.parcel_id]).values()
        problem = PROBLEMS[case.trouble or case.kind]
        people = holders_of(self._uow.session, parcel.seller_id, Permission.USERS_MANAGE)
        for person_id in people or (None,):
            about = About(case.parcel_id, (), parcel.seller_id, person_id)
            key = f"case:{case.id}:seller:{person_id}"
            tell(self._uow, Draft(key, Kind.REPORTED_BY_BUYER, about, {"problem": problem}))
