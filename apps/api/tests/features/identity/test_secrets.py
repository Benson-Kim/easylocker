import io
import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from argon2 import PasswordHasher
from devdb.identity import ADMIN_EMAIL, ADMIN_PHONE, GOOD_PASSWORD, done

from app.features.identity.adapters.code_senders import ConsoleCodeSender
from app.features.identity.adapters.secrets import (
    Argon2Passwords,
    EncryptedTaxIds,
    KeyedCodes,
    RandomTokens,
    UnreadableTaxId,
)
from app.features.identity.domain.login_code import LoginCode
from app.features.identity.ports import SignInCode, TaxId
from app.shared.keys import KeyRing
from app.shared.secret import Secret

OLD, NEW = f"1:{'a' * 32}", f"2:{'b' * 32}"
INDEX_KEY = b"i" * 32
PIN = TaxId("KRA_PIN", Secret("P051234567X"))
NOW = datetime(2030, 1, 1, tzinfo=timezone.utc)


def tax_ids(keys=OLD):
    return EncryptedTaxIds(KeyRing.parse(keys), INDEX_KEY)


def test_a_tax_number_opens_only_for_its_own_organisation() -> None:
    owner, vault = uuid4(), tax_ids()
    sealed = vault.seal(owner, "KE", PIN)
    assert vault.open(owner, sealed) == PIN
    with pytest.raises(UnreadableTaxId):
        vault.open(uuid4(), sealed)


def test_a_changed_tax_number_is_noticed() -> None:
    owner, vault = uuid4(), tax_ids()
    sealed = vault.seal(owner, "KE", PIN)
    changed = bytearray(sealed.ciphertext)
    changed[-1] ^= 1
    with pytest.raises(UnreadableTaxId):
        vault.open(owner, replace(sealed, ciphertext=bytes(changed)))


def test_a_tax_number_survives_a_key_rotation_until_its_key_is_removed() -> None:
    owner = uuid4()
    sealed = tax_ids(OLD).seal(owner, "KE", PIN)
    rotated = tax_ids(f"{NEW},{OLD}")
    assert rotated.open(owner, sealed) == PIN
    again = rotated.seal(owner, "KE", PIN)
    assert again.blind_index == sealed.blind_index
    assert again.ciphertext != sealed.ciphertext
    with pytest.raises(UnreadableTaxId):
        tax_ids(NEW).open(owner, sealed)


def test_the_index_separates_countries_and_kinds() -> None:
    vault, owner = tax_ids(), uuid4()
    indexes = {
        vault.seal(owner, country, TaxId(kind, PIN.value)).blind_index
        for country, kind in (("KE", "KRA_PIN"), ("KE", "BUSINESS_REGISTRATION"), ("RO", "CUI"))
    }
    assert len(indexes) == 3


def test_a_short_tax_number_is_hidden_whole() -> None:
    vault, owner = tax_ids(), uuid4()
    sealed = vault.seal(owner, "KE", TaxId("BUSINESS_REGISTRATION", Secret("C.1234")))
    assert vault.masked(owner, sealed) == "•" * 6


def test_a_code_is_bound_to_its_row_its_person_and_a_key() -> None:
    codes, person, code_id = KeyedCodes(KeyRing.parse(OLD)), uuid4(), uuid4()
    code = Secret("123456")
    stored = LoginCode.issue(code_id, person, codes.sign(code_id, person, code), NOW)
    assert codes.matches(stored, code)
    assert not codes.matches(stored, Secret("123457"))
    assert not codes.matches(replace(stored, id=uuid4()), code)
    assert not codes.matches(replace(stored, user_id=uuid4()), code)
    assert KeyedCodes(KeyRing.parse(f"{NEW},{OLD}")).matches(stored, code)
    assert not KeyedCodes(KeyRing.parse(NEW)).matches(stored, code)


def test_no_code_matches_the_stand_in() -> None:
    codes = KeyedCodes(KeyRing.parse(OLD))
    decoy = LoginCode.decoy(uuid4(), uuid4(), NOW)
    assert not decoy.try_with(True, NOW)
    assert not codes.matches(decoy, Secret("000000"))


def test_codes_are_six_digits_and_tokens_are_long_and_different() -> None:
    codes = {KeyedCodes(KeyRing.parse(OLD)).new().reveal() for _ in range(200)}
    assert all(len(code) == 6 and code.isdigit() for code in codes)
    assert len(codes) > 190
    tokens = {RandomTokens().new()[0].reveal() for _ in range(200)}
    assert len(tokens) == 200
    assert min(len(token) for token in tokens) >= 43


def test_passwords_are_kept_as_argon2id() -> None:
    passwords = Argon2Passwords()
    stored = passwords.hash(Secret(GOOD_PASSWORD))
    assert stored.startswith("$argon2id$v=19$m=19456,t=2,p=1$")
    assert passwords.matches(stored, Secret(GOOD_PASSWORD))
    assert not passwords.matches(stored, Secret("wrong"))
    assert not passwords.matches(None, Secret(GOOD_PASSWORD))
    assert not passwords.matches("damaged", Secret(GOOD_PASSWORD))


def test_an_old_password_hash_is_strengthened_at_sign_in(service, member, query, database) -> None:
    weak = PasswordHasher(time_cost=1, memory_cost=8_192, parallelism=1).hash(GOOD_PASSWORD)
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute('UPDATE "user" SET password_hash = %s', (weak,))
    done(service.try_password(member.email, GOOD_PASSWORD))
    ((stored,),) = query(f"SELECT password_hash FROM \"user\" WHERE phone = '{member.phone}'")  # noqa: S608
    assert "m=19456" in stored


class Terminal(io.StringIO):
    def isatty(self) -> bool:
        return True


def test_the_console_shows_a_code_only_on_a_terminal() -> None:
    message = SignInCode(Secret(ADMIN_PHONE), Secret("483920"), timedelta(minutes=10))
    screen, collected = Terminal(), io.StringIO()
    for output in (screen, collected):
        sender = ConsoleCodeSender(output)
        sender.send(message, message_id=uuid4(), timeout=timedelta(seconds=1))
    assert "483920" in screen.getvalue()
    assert collected.getvalue() == ""


def test_no_code_token_password_or_contact_reaches_the_logs(capsys, service, admin, member) -> None:
    code = service.code_for(member.phone)
    done(service.try_password(member.email, GOOD_PASSWORD))
    service.try_password(ADMIN_EMAIL, "my wrong guess")
    service.try_code(member.phone, "918273")
    signed_in = done(service.try_code(member.phone, code))
    service.send("GET", "/session", token="stolen-token-value")  # noqa: S106
    done(service.send("GET", "/session", token=signed_in["token"]))
    pin = {"kind": "KRA_PIN", "value": "P051234567X"}
    seller = {"name": "Duka", "legal_type": "business", "phone": "0712345678", "tax_id": pin}
    done(admin.send("POST", "/organisations", seller))
    admin.send("POST", "/organisations", seller)

    captured = capsys.readouterr()
    lines = [json.loads(line) for line in captured.out.splitlines()]
    assert any(line["event"] == "request.finished" for line in lines)
    written = captured.out + captured.err
    for private in (
        code,
        "918273",
        signed_in["token"],
        admin.token,
        "stolen-token-value",
        GOOD_PASSWORD,
        "my wrong guess",
        ADMIN_EMAIL,
        ADMIN_PHONE,
        member.email,
        member.phone.removeprefix("+254"),
        "712000001",
        "712345678",
        "051234567",
    ):
        assert private not in written
