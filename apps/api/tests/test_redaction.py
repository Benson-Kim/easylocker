import io
import json
import logging
import pickle
import time

import pytest

from app.shared.failures import describe_failure
from app.shared.logs import UNREDACTABLE, build_handler, log_event
from app.shared.redaction import MAX_TEXT, REDACTED, TOO_DEEP, TRUNCATED, redact, redact_text
from app.shared.secret import Secret
from app.shared.sensitive import is_sensitive_name


@pytest.mark.parametrize(
    ("text", "secret"),
    [
        ("your code is 483920", "483920"),
        ("code=AB12CD", "AB12CD"),
        ('{"otp": "9911"}', "9911"),
        ("sent 483920 to the rider", "483920"),
        ("password: hunter2!", "hunter2"),
        ("reset_token=abc.def-ghi", "abc.def"),
        ("Authorization: Bearer abcDEF123.xyz", "abcDEF123"),
        ("got eyJhbGciOi.eyJzdWIi.c2lnbmF0dXJl", "eyJzdWIi"),
        ("call +254712345678 now", "712345678"),
        ("call 0712 345 678 now", "345"),
        ("call 0712-345-678 now", "345"),
        ("pin A123456789Z filed", "123456789"),
        ("KRA P051234567X.", "051234567"),
        ("postgresql+psycopg://easylocker_app:s3cr3t@127.0.0.1/db", "s3cr3t"),
        ("code 123 456", "456"),
        ("sent 123 456 today", "123"),
        ("sent 1234-5678 today", "5678"),
        ("card 4111111111111111 used", "4111111111111111"),
        ("Authorization: Basic dXNlcjpwYXNz", "dXNlcjpwYXNz"),
        ("Cookie: a=b; session=xyz123", "xyz123"),
        ("call +254.712.345.678", "678"),
        ("call (0712) 345 678", "345"),
        ("filed A-123456789-Z", "123456789"),
        ('{"pickup_code":   "XK39PQ7M"}', "XK39PQ7M"),
        ("pickupCode=XK39PQ7M", "XK39PQ7M"),
        ("pickupcode=XK39PQ7M", "XK39PQ7M"),
        ("api_key=abcdef", "abcdef"),
        ("apikey: abcdef", "abcdef"),
        ("using sk_live_abcdef now", "abcdef"),
        ("GET /cb?token=abcdef&x=1", "abcdef"),
        ("write to jane@example.com", "jane"),
        ("password was hunter2", "hunter2"),
        ("DETAIL:  Failing row contains (Wanjiku Kamau, Moi Avenue)", "Wanjiku"),
        ("DETAIL: Key (phone)=(0712345678) already exists", "0712345678"),
    ],
)
def test_secrets_in_free_text_are_removed(text: str, secret: str) -> None:
    assert secret not in redact_text(text)
    assert REDACTED in redact_text(text)


@pytest.mark.parametrize(
    "text",
    [
        "request.finished",
        "3f2504e0-4f89-41d3-9a0c-0305e82c3301",
        "12345678-1234-4234-8234-123456789012",
        "2026-12-24T10:33:50.640123+00:00",
        "took 12.5 ms on attempt 3",
        "status_code=404 country_code=KE",
        "0123456789abcdef0123456789abcdef",
        'File "/srv/app/main.py", line 10432, in run',
        "token bucket is empty",
        "/notes/{note_id}",
    ],
)
def test_ordinary_text_survives(text: str) -> None:
    assert redact_text(text) == text


@pytest.mark.parametrize(
    "name",
    [
        "code",
        "pickup_code",
        "handoverCode",
        "phone",
        "recipient_phone",
        "tax_id",
        "Set-Cookie",
        "accessToken",
        "PIN",
        "password_hash",
        "Authorization",
        "pickupcode",
        "otpcode",
        "accesstoken",
        "apikey",
        "taxid",
        "key",
        "x-api-key",
        "session",
        "session_id",
        "jwt",
        "refresh",
        "mobile",
        "tel",
        "whatsapp",
        "id_number",
        "national_id",
        "passport",
        "private_key",
        "passwd",
        "pwd",
        "verification",
        "dsn",
        "database_url",
        "email",
        "delivery_address",
        "recipient_name",
    ],
)
def test_sensitive_names(name: str) -> None:
    assert is_sensitive_name(name)


@pytest.mark.parametrize(
    "name",
    [
        "status_code",
        "shipping",
        "barcode_kind",
        "route",
        "encoded",
        "country_code",
        "postcode",
        "plus_code",
        "template_key",
        "monkey",
        "telemetry",
        "consumer",
        "version",
    ],
)
def test_ordinary_names(name: str) -> None:
    assert not is_sensitive_name(name)


def test_nested_fields_are_redacted_by_name_and_by_shape() -> None:
    fields = {"parcel": {"pickup_code": 4839, "notes": ["ring 0712345678"], "count": 3}}

    assert redact(fields) == {
        "parcel": {"pickup_code": REDACTED, "notes": [f"ring {REDACTED}"], "count": 3}
    }


def test_the_handler_writes_redacted_json() -> None:
    stream = io.StringIO()
    logger = logging.Logger("test")
    logger.addHandler(build_handler(stream))

    logger.warning("sent %s to %s", "483920", "+254712345678")
    try:
        raise ValueError("bad code 483920")
    except ValueError as error:
        log_event(logger, logging.ERROR, "handover.failed", failure=error, code="483920", tries=2)

    first, second = (json.loads(line) for line in stream.getvalue().splitlines())
    assert first["event"] == f"sent {REDACTED} to {REDACTED}"
    assert (second["event"], second["code"], second["tries"]) == ("handover.failed", REDACTED, 2)
    assert "ValueError" in second["exception"]
    assert "483920" not in stream.getvalue()


@pytest.mark.parametrize(
    "hostile",
    [
        "a-" * 50_000,
        "a_" * 50_000,
        "code " * 20_000,
        "1 " * 50_000,
        "1.(" * 30_000,
        "a@" * 50_000,
        "://" * 30_000,
        "a:b" * 30_000,
        '"' * 100_000,
        "ey" + "a." * 50_000,
        "DETAIL:" * 10_000,
        "0" * 100_000,
        " " * 100_000,
        "code" * 25_000,
    ],
)
def test_redaction_time_is_linear(hostile: str) -> None:
    started = time.process_time()
    cleaned = redact_text(hostile)

    assert time.process_time() - started < 0.2
    assert len(cleaned) < MAX_TEXT * 4


def logged(emit) -> tuple[str, list[dict]]:
    stream = io.StringIO()
    logger = logging.Logger("test")
    logger.addHandler(build_handler(stream))
    emit(logger)
    return stream.getvalue(), [json.loads(line) for line in stream.getvalue().splitlines()]


def nested(depth: int) -> dict:
    value: dict = {}
    for _ in range(depth):
        value = {"inner": value}
    return value


def test_logging_never_raises_on_cycle_or_depth() -> None:
    cycle: dict = {"tries": 2}
    cycle["again"] = cycle

    def emit(logger) -> None:
        log_event(logger, logging.INFO, "cycle", x=cycle)
        log_event(logger, logging.INFO, "deep", x=nested(5_000))
        log_event(logger, logging.INFO, "wide", x=list(range(100_000)))

    text, lines = logged(emit)
    assert [line["event"] for line in lines] == ["cycle", "deep", "wide"]
    assert TOO_DEEP in text
    assert TRUNCATED in text
    assert len(text) < 20_000


class Unprintable:
    def __str__(self) -> str:
        raise RuntimeError("483920")

    __repr__ = __str__


def test_what_cannot_be_redacted_is_dropped() -> None:
    def emit(logger) -> None:
        log_event(logger, logging.INFO, "odd", x=Unprintable())
        logger.info("%s", Unprintable())
        logger.info("%d parcels", "many")
        log_event(logger, logging.ERROR, "failed", failure=ValueError(Unprintable()))

    text, lines = logged(emit)
    assert [line["event"] for line in lines[:3]] == [UNREDACTABLE] * 3
    assert len(lines) == 4
    assert "483920" not in text


def test_a_secret_shows_itself_only_when_asked() -> None:
    secret = Secret("XK39PQ7M")
    text, _ = logged(lambda logger: log_event(logger, logging.INFO, f"issued {secret}", x=[secret]))

    assert "XK39PQ7M" not in f"{secret} {secret!r} {[secret]} {secret:>20} {text}"
    assert secret.reveal() == "XK39PQ7M"
    assert secret == Secret("XK39PQ7M")
    assert secret != Secret("other")
    with pytest.raises(TypeError):
        json.dumps(secret)
    with pytest.raises(TypeError):
        pickle.dumps(secret)


def test_a_failure_keeps_its_line_numbers_and_causes() -> None:
    def outer() -> None:
        try:
            raise KeyError("code 483920")
        except KeyError as error:
            raise RuntimeError("outer failed") from error

    with pytest.raises(RuntimeError) as caught:
        outer()

    described = describe_failure(caught.value)
    line = caught.value.__traceback__.tb_next.tb_lineno
    assert f"line {line}" in described
    assert "RuntimeError: outer failed" in described
    assert "KeyError" in described
    assert "483920" not in described
