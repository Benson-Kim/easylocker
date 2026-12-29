"""What somebody is told after they said that our staff wrote something wrong down about them.

It is one of a few sentences and never typed, so it can be said in both languages, and no name, no
number and no words of a stranger can leave by SMS."""

from collections.abc import Mapping
from enum import Enum
from types import MappingProxyType

HOLDER_OBJECTS = "HOLDER_OBJECTS"
SELLER_DID_NOT_ASK = "SELLER_DID_NOT_ASK"
RECIPIENT_OBJECTS = "RECIPIENT_OBJECTS"
"""The detail of a task about something that our staff wrote down and the other side denies."""


class Answer(str, Enum):
    RECORD_FOUND = "record_found"
    SEEN_THERE = "seen_there"
    TAKER_DESCRIBED = "taker_described"
    FOUND_ELSEWHERE = "found_elsewhere"
    OUR_MISTAKE = "our_mistake"
    NOT_FOUND = "not_found"
    YOUR_SHOP_ASKED = "your_shop_asked"
    NOBODY_ASKED = "nobody_asked"


ANSWERS: Mapping[str, frozenset[Answer]] = MappingProxyType(
    {
        HOLDER_OBJECTS: frozenset(
            {
                Answer.RECORD_FOUND,
                Answer.SEEN_THERE,
                Answer.FOUND_ELSEWHERE,
                Answer.OUR_MISTAKE,
                Answer.NOT_FOUND,
            }
        ),
        RECIPIENT_OBJECTS: frozenset(
            {
                Answer.RECORD_FOUND,
                Answer.TAKER_DESCRIBED,
                Answer.FOUND_ELSEWHERE,
                Answer.OUR_MISTAKE,
                Answer.NOT_FOUND,
            }
        ),
        SELLER_DID_NOT_ASK: frozenset({Answer.YOUR_SHOP_ASKED, Answer.NOBODY_ASKED}),
    }
)

THEY_WERE_RIGHT = frozenset({Answer.FOUND_ELSEWHERE, Answer.OUR_MISTAKE})
"""Only true once the record says so too."""

THEY_DO_NOT_ANSWER = THEY_WERE_RIGHT | {Answer.NOT_FOUND}
"""Nobody is charged by our word alone, also when nobody knows where the parcel is."""
