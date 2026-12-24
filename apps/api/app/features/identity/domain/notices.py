from enum import Enum


class Notice(str, Enum):
    """A message to someone's own phone, for an outcome the answer itself must not give away."""

    PASSWORD_CHANGED = "password_changed"  # noqa: S105
    EMAIL_NOT_ACCEPTED = "email_not_accepted"

    @property
    def text(self) -> str:
        return _TEXTS[self]


_TEXTS = {
    Notice.PASSWORD_CHANGED: (
        "Your EasyLocker email and password were changed. If this was not you, contact support."
    ),
    Notice.EMAIL_NOT_ACCEPTED: (
        "Your EasyLocker email and password were not changed, because this email address cannot"
        " be used for your account. Try another address or contact support."
    ),
}
