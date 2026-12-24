from dataclasses import dataclass
from datetime import timedelta


@dataclass(frozen=True)
class Limit:
    """At most count attempts in any stretch of time as long as per."""

    name: str
    count: int
    per: timedelta

    def when_counting_alone(self) -> "Limit":
        """Each server counts only what it sees while the shared counter is unreachable, so each
        allows half."""
        return Limit(self.name, max(1, self.count // 2), self.per)


SIGN_INS_PER_ADDRESS = Limit("sign_in.address", 60, timedelta(minutes=5))
PASSWORDS_PER_ACCOUNT = Limit("password.account", 10, timedelta(minutes=15))
CODES_TRIED_PER_ACCOUNT = Limit("code.account", 10, timedelta(minutes=15))
CODE_REQUESTS_PER_ADDRESS = Limit("code_request.address", 30, timedelta(minutes=10))
CODE_REQUESTS_CLOSE_TOGETHER = Limit("code_request.pause", 1, timedelta(seconds=30))
CODE_REQUESTS_PER_ACCOUNT = Limit("code_request.account", 5, timedelta(hours=1))
