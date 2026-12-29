from collections.abc import Sequence
from datetime import time
from itertools import groupby
from types import MappingProxyType

from app.features.messages.domain.kinds import Language

SHORT = MappingProxyType(
    {
        Language.ENGLISH: ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
        Language.SWAHILI: ("Jtatu", "Jnne", "Jtano", "Alh", "Iju", "Jmosi", "Jpili"),
    }
)
EVERY_DAY = MappingProxyType({Language.ENGLISH: "every day", Language.SWAHILI: "kila siku"})
MOST_GROUPS = 2

Span = tuple[time, time]


def opening_words(week: Sequence[Sequence[Span]]) -> dict[str, str] | None:
    """The usual hours from Monday to Sunday, such as `Mon-Sat 8:00-19:00`, in each language. None
    when they do not fit into a few words: wrong hours are worse than none."""
    if len(week) != 7 or any(len(day) > 1 for day in week):
        return None
    groups = [
        (span, [day for day, _ in days])
        for span, days in groupby(
            ((day, spans[0] if spans else None) for day, spans in enumerate(week)),
            key=lambda item: item[1],
        )
        if span is not None
    ]
    if not 0 < len(groups) <= MOST_GROUPS:
        return None
    return {
        language.value: ", ".join(_said(span, days, language) for span, days in groups)
        for language in Language
    }


def _said(span: Span, days: Sequence[int], language: Language) -> str:
    opens, closes = (f"{moment.hour}:{moment:%M}" for moment in span)
    if span[1] == time(0):
        closes = "24:00"
    names = SHORT[language]
    if len(days) == 7:
        when = EVERY_DAY[language]
    elif len(days) == 1:
        when = names[days[0]]
    else:
        when = f"{names[days[0]]}-{names[days[-1]]}"
    return f"{when} {opens}-{closes}"
