from uuid import UUID

from app.features.identity.domain.staff_notice import StaffNotice
from app.features.identity.policy import IdentityPolicy
from app.features.identity.ports import StaffNotices
from app.shared.errors import NotFound, Unauthenticated
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext


class StaffNoticeCommands:
    def __init__(
        self,
        context: RequestContext,
        notices: StaffNotices,
        audit: AuditTrail,
        policy: IdentityPolicy,
    ) -> None:
        self._context = context
        self._notices = notices
        self._audit = audit
        self._policy = policy

    def permit(self) -> None:
        self._policy.approve_staff(self._context.actor)

    def see(self, notice_id: UUID, version: int) -> StaffNotice:
        self.permit()
        person_id = self._context.actor.id
        if person_id is None:
            raise Unauthenticated
        notice = self._notices.find_locked(notice_id)
        if notice is None:
            raise NotFound("Notice not found.")
        notice.see(person_id, version, self._context.now())
        self._notices.save(notice, version)
        self._audit.record(
            AuditRecord(
                "staff.notice_seen",
                Subject("staff_notice", notice.id),
                {"kind": notice.kind.value, "person_id": str(notice.person_id)},
                version=notice.version,
            )
        )
        return notice
