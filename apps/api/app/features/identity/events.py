from app.shared.ports import Topic

SIGN_IN_CODE_REQUESTED = Topic("identity.sign_in_code_requested")
ROLE_ENDED = Topic("identity.role_ended")
"""A person lost a role in an organisation, which the payload names. They may have others."""

NOTICE_DUE = Topic("identity.notice_due")
