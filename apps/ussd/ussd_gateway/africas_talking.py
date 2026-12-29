import re
from collections.abc import Mapping

from app.shared.secret import Secret
from easylocker_rules import normalise_phone
from ussd_gateway.gateway import Dialled, UnreadableCall

_REFERENCE = re.compile(r"[A-Za-z0-9_.:-]{8,128}")
LONGEST_TEXT = 500


class AfricasTalking:
    """Form fields with each step, and an answer that starts with CON while the call goes on and
    with END when it is over. Nothing in a call is signed."""

    name = "africastalking"

    def read(self, sent: Mapping[str, str]) -> Dialled:
        reference, text = sent.get("sessionId", ""), sent.get("text", "")
        if not _REFERENCE.fullmatch(reference) or len(text) > LONGEST_TEXT:
            raise UnreadableCall
        return Dialled(reference, _phone(sent.get("phoneNumber", "")), text)

    def answer(self, screen: str, *, goes_on: bool) -> str:
        return f"{'CON' if goes_on else 'END'} {screen}"


def _phone(given: str) -> Secret:
    """A plus that was sent without being escaped arrives as a space."""
    digits = given.strip().removeprefix("+")
    number = normalise_phone(f"+{digits}", "KE") if digits.isdecimal() else None
    if number is None:
        raise UnreadableCall
    return Secret(number)
