from uuid import UUID

from app.features.payments.commands import refusals
from app.features.payments.domain.matching import (
    AnsweredError,
    Finding,
    NotForThisPersonError,
    SettledElsewhereError,
)
from app.features.payments.policy import PaymentPolicy
from app.features.payments.ports import Matches
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from app.shared.uninvolved import Uninvolved


class MatchDesk:
    """A person of finance looks at what differs. Money that nobody owns is settled where it is."""

    def __init__(
        self,
        context: RequestContext,
        policy: PaymentPolicy,
        matches: Matches,
        audit: AuditTrail,
        uninvolved: Uninvolved,
    ) -> None:
        self._context = context
        self._policy = policy
        self._matches = matches
        self._audit = audit
        self._uninvolved = uninvolved

    def permit(self) -> None:
        self._policy.settle(self._context.actor)

    def look(self, difference_id: UUID, finding: Finding) -> None:
        self.permit()
        person = self._context.actor.id
        difference = self._matches.lock(difference_id)
        if difference is None or person is None:
            raise refusals.not_found()
        if difference.bill_id is not None:
            self._uninvolved.require(Subject("fee_bill", difference.bill_id), person)
        try:
            difference.look(finding, person, self._context.now())
        except AnsweredError:
            raise refusals.already_settled() from None
        except SettledElsewhereError:
            raise refusals.place_or_return_it() from None
        except NotForThisPersonError:
            raise refusals.somebody_else_looks() from None
        self._matches.save(difference)
        facts = {"kind": difference.kind.value, "finding": finding.value}
        subject = Subject("match_difference", difference_id)
        self._audit.record(AuditRecord("match_difference.looked_at", subject, facts))
