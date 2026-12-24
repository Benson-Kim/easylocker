import io
import json
import logging

import pytest

from app.shared.logs import build_handler, log_event
from app.shared.redaction import REDACTED, is_sensitive_name, redact, redact_text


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
    ],
)
def test_sensitive_names(name: str) -> None:
    assert is_sensitive_name(name)


@pytest.mark.parametrize("name", ["status_code", "shipping", "barcode_kind", "route", "encoded"])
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
