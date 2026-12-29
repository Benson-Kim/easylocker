"""An exact position beside a signed event. The event holds only this hash of it, so the position
can be deleted later and the event still proves itself."""

import hashlib
import re
from dataclasses import dataclass, field

from easylocker_rules.checks import require_integer
from easylocker_rules.errors import InvalidRuleInputError
from easylocker_rules.signed_event import LARGEST_INTEGER, canonical_json

POSITION_DOMAIN = "easylocker/position/v1"
MOST_LATITUDE = 900_000_000
MOST_LONGITUDE = 1_800_000_000
_SALT = re.compile(r"[0-9a-f]{32}")


@dataclass(frozen=True)
class SaltedPosition:
    """The salt is 16 random bytes, new for every event. With it anybody can try out positions
    against the hash, so it lives and dies with the position."""

    lat_e7: int = field(repr=False)
    lon_e7: int = field(repr=False)
    accuracy_m: int
    salt: str = field(repr=False)

    def __post_init__(self) -> None:
        require_integer(self.lat_e7, -MOST_LATITUDE, MOST_LATITUDE)
        require_integer(self.lon_e7, -MOST_LONGITUDE, MOST_LONGITUDE)
        require_integer(self.accuracy_m, 0, LARGEST_INTEGER)
        if not isinstance(self.salt, str) or _SALT.fullmatch(self.salt) is None:
            raise InvalidRuleInputError("a salt is 16 bytes in lower-case hexadecimal")


def position_hash(position: SaltedPosition) -> str:
    body = {
        "accuracy_m": int(position.accuracy_m),
        "lat_e7": int(position.lat_e7),
        "lon_e7": int(position.lon_e7),
        "salt": position.salt,
    }
    return hashlib.sha256(POSITION_DOMAIN.encode() + b"\n" + canonical_json(body)).hexdigest()
