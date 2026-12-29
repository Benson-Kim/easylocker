"""The network repeats, delays and loses steps. None of that may choose for anybody."""

from datetime import datetime, timedelta, timezone

import pytest

from app.features.phone_menu.domain.session import LASTS, AlreadyDoneError, MenuSession

NOW = datetime(2030, 1, 15, 9, tzinfo=timezone.utc)


def session(text: str = "") -> MenuSession:
    opened = MenuSession.open("one", "reference", "+254712345678", "en", text, NOW)
    opened.show("menu", "start", NOW, text=text)
    return opened


def test_only_what_is_new_is_read() -> None:
    call = session()
    assert call.typed("2") == "2"
    call.show("list", "which", NOW, text="2")
    assert call.typed("2*1") == "1"


@pytest.mark.parametrize("text", ["2", "", "3", "3*1", "22", "2*1*1"])
def test_a_repeat_a_late_step_and_a_gap_answer_nothing(text) -> None:
    call = session()
    call.show("sure?", "sure", NOW, text="2")
    assert call.typed(text) is None


def test_after_a_gap_the_next_step_counts_from_there() -> None:
    call = session()
    assert call.typed("2*1") is None
    assert call.typed("2*1*3") == "3"


def test_what_is_dialled_behind_the_code_chooses_nothing() -> None:
    call = session("2*1*1")
    assert call.typed("2*1*1") is None
    assert call.typed("2*1*1*3") == "3"


def test_nothing_is_read_after_the_end() -> None:
    call = session()
    call.show("done", None, NOW, text="1")
    assert call.has_ended
    assert call.typed("1*1") is None


def test_a_call_has_one_effect_and_a_length() -> None:
    call = session()
    call.commit()
    with pytest.raises(AlreadyDoneError):
        call.commit()
    assert not call.is_over(NOW + LASTS - timedelta(seconds=1))
    assert call.is_over(NOW + LASTS)
    assert "712345678" not in repr(call)
