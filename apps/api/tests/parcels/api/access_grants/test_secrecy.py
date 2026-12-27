import io
import logging
from contextlib import suppress
from datetime import timedelta
from uuid import UUID, uuid4

import pytest
from devdb.callers import TEST_KEYS
from devdb.written import without_random

from app.features.access_grants.adapters import ConsoleCodeNotifier, PlatformSigner
from app.features.access_grants.consumers import NoCodeNotifier, delivery_from_settings
from app.features.access_grants.wiring import issuing
from app.shared.errors import AppError

TABLES = ("access_grant", "grant_batch", "grant_batch_item", "grant_rejection")
WRITTEN = ("audit_entry", "outbox", "idempotency_record")


def test_code_absent_from_logs_and_rows(
    parcel, codes, staff, seller, inbox, query, caplog, capfd
) -> None:
    caplog.set_level(logging.DEBUG)
    record = parcel("AT_POINT")
    codes.follow(record)
    codes.deliver()
    row = codes.live(record, "handover")
    device_id = codes.devices.enrol()
    made = codes.arm(device_id, row, record)
    codes.redeem(row, "000000")
    support = staff("support")
    support.send("POST", f"/access-grants/{row.id}/resend", {"reason": "lost"})
    codes.deliver()
    version = codes.rows(record)[0].version
    body = {"version": version, "reason": "not_working"}
    assert support.send("POST", f"/access-grants/{row.id}/replace", body).status_code == 201
    codes.deliver()
    new = codes.live(record, "handover")
    errors = []
    for wrong in ("12", "abcdef"):
        with suppress(AppError):
            codes.redeem(new, wrong)
        try:
            codes.redeem(new, wrong)
        except AppError as error:
            errors.append(repr(error) + str(error))
    codes.redeem(new, codes.code_of(new))

    secrets = {row.verifier.hex(), new.verifier.hex()}
    secrets |= {made.batch.batch.arm[0].verifier, codes.devices.keys[device_id].hex(), "g" * 32}
    assert len(inbox.codes) == 3
    written = {table: str(query(f"SELECT * FROM {table}")) for table in WRITTEN}  # noqa: S608
    out = capfd.readouterr()
    places = {
        **written,
        "logs": caplog.text + out.out + out.err,
        "errors": " ".join(errors),
        "repr": repr([made, made.batch.batch.arm, inbox.messages, codes.tools, codes.signer]),
    }
    for place, text in places.items():
        assert not [secret for secret in secrets if secret in text], place
        assert not [code for code in inbox.codes if code in without_random(text)], place
    for table in TABLES:
        content = str(query(f"SELECT t::text FROM {table} t"))  # noqa: S608
        assert not [code for code in inbox.codes if f",{code}," in content], table


def test_rollback_sends_nothing(parcel, codes, inbox, begin) -> None:
    record = parcel("READY")
    with suppress(RuntimeError), codes.begin() as uow:
        issuing(uow, codes.tools).follow(UUID(record.id))
        raise RuntimeError
    codes.deliver()

    assert (codes.rows(record), inbox.messages) == ([], [])


def test_the_code_is_sent_again_unchanged_when_the_provider_fails(parcel, codes, inbox) -> None:
    record = parcel("READY")
    codes.follow(record)
    inbox.broken = True
    with pytest.raises(TimeoutError):
        codes.deliver()
    inbox.broken = False
    codes.deliver()

    assert inbox.codes == [codes.code_of(codes.live(record, "collect"))]


class Terminal(io.StringIO):
    def isatty(self) -> bool:
        return True


def test_the_console_shows_a_code_only_to_a_person(parcel, codes, inbox, caplog) -> None:
    caplog.set_level(logging.DEBUG)
    record = parcel("AT_POINT")
    codes.follow(record)
    codes.deliver()
    ((_, message),) = inbox.messages
    seen, piped = Terminal(), io.StringIO()
    for output in (seen, piped):
        ConsoleCodeNotifier(output).send(message, message_id=uuid4(), timeout=timedelta(seconds=1))

    assert message.code.reveal() in seen.getvalue()
    assert piped.getvalue() == ""
    assert message.code.reveal() not in without_random(caplog.text)


def test_a_worker_without_a_provider_does_not_start(monkeypatch) -> None:
    """Codes would be made and never arrive."""
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://app:x@localhost/x")
    for name, value in {**TEST_KEYS, "environment": "production"}.items():
        monkeypatch.setenv(name.upper(), value)
    delivery_from_settings.cache_clear()
    with pytest.raises(NoCodeNotifier):
        delivery_from_settings()


def test_the_signer_names_its_public_key() -> None:
    first, second = PlatformSigner(b"a" * 32), PlatformSigner(b"b" * 32)
    assert first.key_id != second.key_id
    assert "a" * 32 not in repr(first)
