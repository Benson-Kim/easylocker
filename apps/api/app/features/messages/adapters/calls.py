"""One bounded HTTP call to a provider."""

import json
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

import httpx2

from app.features.messages.domain.failure import Failure
from app.features.messages.domain.message import NoAnswer, Refused

LARGEST_ANSWER = 64 * 1024
MOST_CONNECTIONS = 20


@dataclass(frozen=True)
class Replied:
    status_code: int
    body: Any = field(repr=False)


def new_client(transport: httpx2.BaseTransport | None = None) -> httpx2.Client:
    """Follows no redirect: an answer that sends us elsewhere would take the message with it."""
    return httpx2.Client(
        transport=transport,
        follow_redirects=False,
        limits=httpx2.Limits(max_connections=MOST_CONNECTIONS),
    )


def call(
    client: httpx2.Client,
    method: str,
    url: str,
    *,
    headers: Mapping[str, str],
    timeout: timedelta,
    data: Mapping[str, str] | None = None,
    content: Any = None,
    params: Mapping[str, str] | None = None,
) -> Replied | Refused | NoAnswer:
    """Refused when the request never left, NoAnswer when the provider may have acted on it.
    `timeout` holds for the whole call, however slowly the answer drips in."""
    seconds = timeout.total_seconds()
    ends_at = time.monotonic() + seconds
    try:
        with client.stream(
            method,
            url,
            headers=dict(headers),
            timeout=seconds,
            data=data,
            json=content,
            params=params,
        ) as response:
            body = b""
            for chunk in response.iter_bytes():
                body += chunk
                if len(body) > LARGEST_ANSWER or time.monotonic() > ends_at:
                    return NoAnswer()
    except (httpx2.ConnectError, httpx2.ConnectTimeout, httpx2.PoolTimeout):
        return Refused(Failure.UNREACHABLE)
    except httpx2.HTTPError:
        return NoAnswer()
    return Replied(response.status_code, _json_of(body))


def refusal_of(status_code: int) -> Refused | NoAnswer | None:
    """What a status code alone says. A server error may have come after the message went out."""
    if status_code in {401, 403}:
        return Refused(Failure.NOT_ALLOWED)
    if status_code == 402:
        return Refused(Failure.NO_CREDIT)
    if status_code >= 500:
        return NoAnswer(Failure.PROVIDER_FAULT)
    if status_code >= 300:
        return Refused(Failure.PROVIDER_FAULT)
    return None


def _json_of(body: bytes) -> Any:
    try:
        return json.loads(body)
    except (ValueError, RecursionError):
        return None
