from collections.abc import Collection
from uuid import UUID

from app.features.custody.domain.our_word import DeliveredByOurWord
from app.features.custody.ports import Telling, TimeToObject, WordsOfOurs
from app.shared.request_context import RequestContext
from easylocker_rules import Holder


class OurWord:
    """Whenever our staff write that the recipient has a parcel, the recipient hears of it."""

    def __init__(
        self, context: RequestContext, words: WordsOfOurs, time: TimeToObject, telling: Telling
    ) -> None:
        self._context = context
        self._words = words
        self._time = time
        self._telling = telling

    def given(
        self, parcel_id: UUID, cause_id: UUID, giver: Holder, people: Collection[UUID]
    ) -> None:
        now = self._context.now()
        word = DeliveredByOurWord.write(
            parcel_id, cause_id, giver, frozenset(people), now, self._time.until(now)
        )
        self._words.add(word)
        self._telling.you_have_it(word)

    def undo(self, parcel_id: UUID, to: Holder) -> None:
        word = self._words.lock_latest(parcel_id)
        if word is None:
            return
        before = word.version
        word.undo(to, self._context.now())
        self._words.save(word, before)
        self._telling.goes_on(parcel_id)
