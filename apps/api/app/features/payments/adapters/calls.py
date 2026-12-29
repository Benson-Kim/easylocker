"""One bounded HTTP call to a provider."""

import json
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

import httpx2

LARGEST_ANSWER = 1024 * 1024
MOST_CONNECTIONS = 20


@dataclass(frozen=True)
class Replied:
    status_code: int
    body: Mapping[str, Any] = field(repr=False)


@dataclass(frozen=True)
class NeverLeft:
    """The provider was not reached, so it cannot have done anything."""


@dataclass(frozen=True)
class NoReply:
    """It may have acted on it."""


Reply = Replied | NeverLeft | NoReply


def new_client(transport: httpx2.BaseTransport | None = None) -> httpx2.Client:
    """Follows no redirect: an answer that sends us elsewhere would take the request with it."""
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
    content: Mapping[str, Any] | None = None,
) -> Reply:
    """`timeout` holds for the whole call, however slowly the answer drips in."""
    seconds = timeout.total_seconds()
    ends_at = time.monotonic() + seconds
    try:
        with client.stream(
            method, url, headers=dict(headers), timeout=seconds, json=content
        ) as response:
            body = b""
            for chunk in response.iter_bytes():
                body += chunk
                if len(body) > LARGEST_ANSWER or time.monotonic() > ends_at:
                    return NoReply()
    except (httpx2.ConnectError, httpx2.ConnectTimeout, httpx2.PoolTimeout):
        return NeverLeft()
    except httpx2.HTTPError:
        return NoReply()
    return Replied(response.status_code, read_object(body))


def read_object(body: bytes) -> Mapping[str, Any]:
    """Empty when it is no JSON object."""
    try:
        found = json.loads(body, parse_float=str, parse_int=str)
    except (ValueError, RecursionError):
        return {}
    return found if isinstance(found, dict) else {}
