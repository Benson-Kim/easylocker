from app.features.messages.wiring import Language, choose_language
from ussd_gateway.turn import Turn


def switch(turn: Turn) -> None:
    """Also for the messages to this phone. The menu goes on in the other language."""
    other = {Language.ENGLISH: Language.SWAHILI, Language.SWAHILI: Language.ENGLISH}
    language = other[turn.language]
    choose_language(turn.uow, turn.phone, language)
    turn.session.language = language.value
