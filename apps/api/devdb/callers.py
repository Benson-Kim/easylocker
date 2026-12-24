from typing import Any
from uuid import UUID, uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response

from app.main import create_app
from app.shared.clock import Clock
from app.shared.errors import Unauthenticated
from app.shared.request_context import Actor
from app.shared.secret import Secret
from app.shared.settings import Settings
from devdb.fixtures import Database
from devdb.sample.consumers import SAMPLE_CONSUMERS
from devdb.sample.router import router

STUB = "stub"


def stub_sign_in(token: Secret | None) -> Actor:
    """Believes the caller. For tests of the kernel, which need a person but no accounts. It lives
    here, where running code cannot import it."""
    parts = token.reveal().split(".") if token else []
    if len(parts) != 4 or parts[0] != STUB:
        raise Unauthenticated
    return Actor.person(UUID(parts[1]), UUID(parts[2]), role=parts[3] or None)


TEST_KEYS = {
    name: f"1:{letter * 32}"
    for name, letter in {
        "request_hash_keys": "t",
        "login_code_keys": "c",
        "grant_code_keys": "g",
        "tax_id_keys": "x",
        "tax_id_index_key": "i",
        "device_verifier_keys": "v",
        "platform_signing_key": "p",
    }.items()
}


class Caller:
    """A signed-in person, as far as stub_sign_in is concerned."""

    def __init__(self, client: TestClient, organisation_id: str | None = None) -> None:
        self.client = client
        self.organisation_id = organisation_id or str(uuid4())
        self.user_id = str(uuid4())
        self.role = ""

    @property
    def headers(self) -> dict[str, str]:
        parts = (STUB, self.user_id, self.organisation_id, self.role)
        return {"Authorization": f"Bearer {'.'.join(parts)}"}

    def get(self, path: str, **options: Any) -> Response:
        return self.client.get(path, headers=self.headers, **options)

    def send(self, method: str, path: str, body: Any = None, *, key: str | None = None) -> Response:
        headers = {**self.headers, "Idempotency-Key": key or uuid4().hex}
        return self.client.request(method, path, json=body, headers=headers)

    def write_note(self, title: str = "Gate code changed", body: str = "Use the side door") -> Any:
        response = self.send("POST", "/notes", {"title": title, "body": body})
        response.raise_for_status()
        return response.json()


def sample_app(database: Database, clock: Clock | None = None, **overrides: Any) -> FastAPI:
    """The real application with the sample feature mounted."""
    return create_app(
        settings_for(database, **overrides),
        clock,
        routers=[router],
        consumers=SAMPLE_CONSUMERS,
        authenticate=stub_sign_in,
    )


def settings_for(database: Database, **overrides: Any) -> Settings:
    values = {
        "database_url": database.app_url,
        "redis_url": "redis://localhost:1/0",
        "environment": "test",
        **TEST_KEYS,
    }
    return Settings(_env_file=None, **{**values, **overrides})
