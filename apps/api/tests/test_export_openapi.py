import json
import socket
from typing import Any

import pytest

from app.export_openapi import render
from app.main import create_app


def test_export_is_sorted_and_repeatable_without_settings_or_network(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refuse(*_: Any) -> None:
        raise AssertionError("the export opened a connection")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("REDIS_URL", raising=False)

    first = render(create_app())
    document = json.loads(first)

    assert render(create_app()) == first
    assert first == json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    assert "/health/live" in document["paths"]
