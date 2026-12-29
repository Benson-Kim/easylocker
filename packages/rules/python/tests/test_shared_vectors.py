import json
from collections.abc import Callable, Iterator
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from typing import Any

import pytest

import easylocker_rules as rules

VECTOR_DIR = Path(__file__).resolve().parents[2] / "vectors"


def _fit(data: dict[str, Any]) -> list[str]:
    parcel, limit = rules.ParcelSize(**data["parcel"]), rules.ParcelSize(**data["limit"])
    problems = list(rules.fit_problems(parcel, limit))
    assert rules.parcel_fits(parcel, limit) is (not problems)
    return problems


def _generate(data: dict[str, Any]) -> str:
    draws = iter(data["draws"])
    return rules.generate_tracking_number(lambda _limit: next(draws))


def _entry(data: dict[str, Any]) -> rules.CodeEntry:
    return rules.CodeEntry(data["code"], data["phone_suffix"])


def _armed(data: dict[str, Any]) -> rules.ArmedGrant:
    return rules.ArmedGrant(rules.GrantTerms(**data["terms"]), data["verifier"])


def _state(data: dict[str, Any]) -> rules.VerifierState:
    uses = {grant_id: rules.GrantUse(**use) for grant_id, use in data["uses"].items()}
    return rules.VerifierState(**data | {"uses": uses})


def _plain_state(state: rules.VerifierState) -> dict[str, Any]:
    return {
        "last_seen_ms": state.last_seen_ms,
        "keypad_misses": state.keypad_misses,
        "keypad_locked_until_ms": state.keypad_locked_until_ms,
        "uses": {grant_id: asdict(use) for grant_id, use in state.uses.items()},
    }


def _make_verifier(data: dict[str, Any]) -> str:
    key = bytes.fromhex(data["device_key_hex"])
    return rules.make_verifier(key, rules.GrantTerms(**data["terms"]), _entry(data))


def _verify(data: dict[str, Any]) -> dict[str, Any]:
    result = rules.verify_handover_code(
        bytes.fromhex(data["device_key_hex"]),
        _armed(data["grant"]),
        _entry(data),
        _state(data["state"]),
        data["now_ms"],
    )
    return {"outcome": result.outcome, "state": _plain_state(result.state)}


def _verify_keypad(data: dict[str, Any]) -> dict[str, Any]:
    result = rules.verify_keypad_entry(
        bytes.fromhex(data["device_key_hex"]),
        [_armed(grant) for grant in data["grants"]],
        _entry(data),
        _state(data["state"]),
        data["now_ms"],
        rules.KeypadLimit(**data["limit"]),
    )
    return {
        "outcome": result.outcome,
        "grant_id": result.grant_id,
        "state": _plain_state(result.state),
    }


def _identifier(data: dict[str, Any]) -> dict[str, Any] | None:
    found = rules.normalise_identifier(**data)
    return None if found is None else asdict(found)


def _with_holders(data: dict[str, Any]) -> dict[str, Any]:
    return data | {key: rules.Holder(**data[key]) for key in ("from_holder", "to_holder")}


def _event(data: dict[str, Any]) -> rules.CustodyEvent:
    return rules.CustodyEvent(**_with_holders(data))


def _device(data: dict[str, Any]) -> rules.Device:
    return rules.Device(**data | {"compartment_ids": frozenset(data["compartment_ids"])})


def _parcel(data: dict[str, Any]) -> rules.Parcel:
    delivery = data["delivery"]
    if delivery:
        releasing = rules.Holder(**delivery["from_holder"])
        delivery = rules.Delivery(**delivery | {"from_holder": releasing})
    return rules.Parcel(**data | {"holder": rules.Holder(**data["holder"]), "delivery": delivery})


def _context(data: dict[str, Any]) -> rules.CustodyContext:
    applied = data["applied_handover"]
    return rules.CustodyContext(
        device=_device(data["device"]),
        parcel=_parcel(data["parcel"]) if data["parcel"] else None,
        leg_kind=data["leg_kind"],
        grant=rules.Grant(**data["grant"]) if data["grant"] else None,
        paper_code_valid=data["paper_code_valid"],
        applied_handover=rules.AppliedHandover(**_with_holders(applied)) if applied else None,
        settings=rules.CustodySettings(**data["settings"]),
    )


def _decision(decision: rules.Decision) -> dict[str, Any]:
    return asdict(decision) | {"flags": list(decision.flags)}


def _judge(data: dict[str, Any]) -> dict[str, Any]:
    event = _event(data["event"]) if data["event"] else None
    receipt = rules.Receipt(**data["receipt"])
    return _decision(rules.judge_event(event, receipt, _context(data["context"])))


def _rejudge(data: dict[str, Any]) -> dict[str, Any]:
    return _decision(
        rules.rejudge_pending_event(
            _event(data["event"]),
            rules.Receipt(**data["receipt"]),
            _context(data["context"]),
            data["now_ms"],
        )
    )


def _effective_time(data: dict[str, Any]) -> int | None:
    return rules.effective_time_ms(**data | {"receipt": rules.Receipt(**data["receipt"])})


def _judge_envelope(data: dict[str, Any]) -> dict[str, Any] | None:
    decision = rules.judge_envelope(rules.Receipt(**data["receipt"]), _device(data["device"]))
    return None if decision is None else _decision(decision)


def _credential(data: dict[str, Any]) -> dict[str, Any] | None:
    credential = rules.credential_for(**data)
    if credential is None:
        return None
    return asdict(credential) | {"reporters": list(credential.reporters)}


def _canonical(data: dict[str, Any]) -> dict[str, Any]:
    text = rules.canonical_json(rules.read_json(data["json"]))
    return {"canonical": text.decode(), "sha256": sha256(text).hexdigest()}


def _read_event(data: dict[str, Any]) -> dict[str, Any]:
    key = rules.PublicKey.from_hex(data["alg"], data["public_key"])
    try:
        event = rules.read_event(rules.read_json(data["event_json"]))
    except rules.InvalidRuleInputError:
        event = None
    if event is None:
        return {"accepted": False, "reason": "MALFORMED", "hash": None}
    if not event.is_signed_by(key):
        return {"accepted": False, "reason": "BAD_SIGNATURE", "hash": None}
    return {"accepted": True, "reason": None, "hash": event.hash}


def _visit(data: dict[str, Any]) -> dict[str, Any]:
    facts = rules.VisitFacts(**data["facts"]) if data["facts"] else None
    terms = rules.VisitTerms(**data["terms"])
    judged = rules.judge_visit(data["reason"], facts, data["said_paid"], terms)
    return {"part": judged.part, "missing": list(judged.missing)}


RUNNERS: dict[str, Callable[[dict[str, Any]], Any]] = {
    "fit_problems": _fit,
    "generate_tracking_number": _generate,
    "find_tracking_number": lambda data: rules.find_tracking_number(**data),
    "parse_tracking_number": lambda data: rules.parse_tracking_number(**data),
    "make_verifier": _make_verifier,
    "verify_handover_code": _verify,
    "normalise_phone": lambda data: rules.normalise_phone(**data),
    "phone_suffix": lambda data: rules.phone_suffix(**data),
    "normalise_identifier": _identifier,
    "identifier_kinds": lambda data: list(rules.identifier_kinds(**data)),
    "verify_keypad_entry": _verify_keypad,
    "judge_envelope": _judge_envelope,
    "effective_time_ms": _effective_time,
    "credential_for": _credential,
    "judge_event": _judge,
    "rejudge_pending_event": _rejudge,
    "canonical_json": _canonical,
    "read_event": _read_event,
    "judge_visit": _visit,
    "position_hash": lambda data: rules.position_hash(rules.SaltedPosition(**data)),
}


def _vector_files() -> list[tuple[str, dict[str, Any]]]:
    return [
        (str(path.relative_to(VECTOR_DIR)), json.loads(path.read_text(encoding="utf-8")))
        for path in sorted(VECTOR_DIR.rglob("*.json"))
    ]


def _our_files() -> list[tuple[str, dict[str, Any]]]:
    return [(name, content) for name, content in _vector_files() if "python" in content["runtimes"]]


def _cases() -> Iterator[Any]:
    for name, content in _our_files():
        for case in content["cases"]:
            yield pytest.param(content["rule"], case, id=f"{name}: {case['name']}")


@pytest.mark.parametrize(("rule", "case"), list(_cases()))
def test_vector(rule: str, case: dict[str, Any]) -> None:
    if case["expected"] == {"error": "INVALID_INPUT"}:
        with pytest.raises(rules.InvalidRuleInputError):
            RUNNERS[rule](case["input"])
    else:
        assert RUNNERS[rule](case["input"]) == case["expected"]


def test_every_rule_has_vectors_and_no_file_is_empty() -> None:
    assert {content["rule"] for _, content in _our_files()} == set(RUNNERS)
    assert all(content["cases"] for _, content in _vector_files())


def test_every_published_key_is_known() -> None:
    published = {
        case["expected"]["key_id"]
        for _, content in _vector_files()
        if content["rule"] == "sign_event"
        for case in content["cases"]
    }
    assert published == rules.PUBLISHED_TEST_KEY_IDS


@pytest.mark.parametrize(
    ("alg", "text"),
    [
        ("ed25519", "ab" * 31),
        ("ed25519", "AB" * 32),
        ("p256", "04" + "00" * 64),
        ("p256", "ab" * 32),
        ("none", "ab" * 32),
    ],
)
def test_an_unusable_public_key_is_refused(alg: Any, text: str) -> None:
    with pytest.raises(rules.InvalidRuleInputError):
        rules.PublicKey.from_hex(alg, text)
