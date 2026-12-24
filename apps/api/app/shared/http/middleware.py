import logging
import re
import time
from collections.abc import MutableMapping
from typing import Any
from uuid import uuid4

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Receive, Scope, Send

from app.shared.http.errors import error_response
from app.shared.logs import log_event, request_id_in_scope
from app.shared.redaction import redact_text

logger = logging.getLogger("app.http")

REQUEST_ID_HEADER = "X-Request-Id"
_ACCEPTABLE = re.compile(r"[A-Za-z0-9_-]{8,64}")


def request_id_from(headers: Headers) -> str:
    supplied = headers.get(REQUEST_ID_HEADER, "")
    if _ACCEPTABLE.fullmatch(supplied) and redact_text(supplied) == supplied:
        return supplied
    return uuid4().hex


class RequestEnvelope:
    """Gives every request an id, one log line, safe headers and an answer when it crashes."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request_id = request_id_from(Headers(scope=scope))
        scope.setdefault("state", {})["request_id"] = request_id
        token = request_id_in_scope.set(request_id)
        started = time.perf_counter()
        status: int | None = None

        async def send_with_headers(message: MutableMapping[str, Any]) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = MutableHeaders(scope=message)
                headers[REQUEST_ID_HEADER] = request_id
                headers["X-Content-Type-Options"] = "nosniff"
                headers.setdefault("Cache-Control", "no-store")
            await send(message)

        try:
            await self.app(scope, receive, send_with_headers)
        except Exception as error:
            log_event(logger, logging.ERROR, "request.crashed", failure=error)
            if status is not None:
                raise
            crashed = error_response(500, "internal_error", "Something went wrong on our side.")
            await crashed(scope, receive, send_with_headers)
        finally:
            route = scope.get("route")
            log_event(
                logger,
                logging.INFO,
                "request.finished",
                method=scope["method"],
                route=getattr(route, "path", "unmatched"),
                status_code=status,
                duration_ms=round((time.perf_counter() - started) * 1000, 1),
            )
            request_id_in_scope.reset(token)
