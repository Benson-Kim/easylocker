import re

from app.shared.errors import ValidationFailed

A_NUMBER = re.compile(r"(?:\d[\s.-]?){7,}")


def refuse_numbers_in(text: str) -> None:
    """For what people type about a parcel or a person. A phone beside it would be read by
    everybody who may read the text, and nobody would write down that they did."""
    if A_NUMBER.search(text):
        raise ValidationFailed(
            "Leave phone numbers and codes out of the text.", code="number_in_text"
        )
