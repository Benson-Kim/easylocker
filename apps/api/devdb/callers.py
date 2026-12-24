from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient
from httpx2 import Response

from app.shared.settings import Settings
from devdb.fixtures import Database


class Caller:
    """A signed-in person, as far as the stub actor is concerned."""

    def __init__(self, client: TestClient, organisation_id: str | None = None) -> None:
        self.client = client
        self.organisation_id = organisation_id or str(uuid4())
        self.headers = {
            "X-Stub-User": str(uuid4()),
            "X-Stub-Organisation": self.organisation_id,
        }

    def get(self, path: str, **options: Any) -> Response:
        return self.client.get(path, headers=self.headers, **options)

    def send(self, method: str, path: str, body: Any = None, *, key: str | None = None) -> Response:
        headers = {**self.headers, "Idempotency-Key": key or uuid4().hex}
        return self.client.request(method, path, json=body, headers=headers)

    def write_note(self, title: str = "Gate code changed", body: str = "Use the side door") -> Any:
        response = self.send("POST", "/notes", {"title": title, "body": body})
        response.raise_for_status()
        return response.json()


def settings_for(database: Database, **overrides: Any) -> Settings:
    values = {
        "database_url": database.app_url,
        "redis_url": "redis://localhost:1/0",
        "environment": "test",
        "stub_actor_enabled": True,
    }
    return Settings(_env_file=None, **{**values, **overrides})
