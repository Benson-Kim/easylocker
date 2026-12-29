"""Drives the buyer's way in through its routes, for tests."""

from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient
from httpx2 import Response


@dataclass
class Browser:
    """One browser of somebody without an account. It keeps the token it was last given."""

    client: TestClient
    token: str | None = field(default=None, repr=False)

    def send(self, method: str, path: str, body: Any = None, *, key: str | None = None) -> Response:
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        if method != "GET":
            headers["Idempotency-Key"] = key or uuid4().hex
        return self.client.request(method, f"/my-parcel{path}", json=body, headers=headers)

    def _entering(self, path: str, body: Any) -> Response:
        response = self.send("POST", path, body)
        if response.is_success and response.json().get("visit_token"):
            self.token = response.json()["visit_token"]
        return response

    def open(self, number: str, digits: str) -> Response:
        return self._entering("/open", {"number": number, "digits": digits})

    def open_link(self, link_token: str) -> Response:
        return self._entering("/link", {"link_token": link_token})

    def give(self, digits: str) -> Response:
        return self.send("POST", "/digits", {"digits": digits})

    @property
    def standing(self) -> str:
        response = self.send("GET", "")
        assert response.status_code == 200, response.text  # noqa: S101
        standing: str = response.json()["standing"]
        return standing
