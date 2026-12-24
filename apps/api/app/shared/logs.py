import json
import logging
import sys
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any

from app.shared.failures import describe_failure
from app.shared.redaction import redact, redact_text
from app.shared.reference import reference_for

UNREDACTABLE = "[unredactable]"

request_id_in_scope: ContextVar[str | None] = ContextVar("request_id", default=None)


class RedactionFilter(logging.Filter):
    """Rewrites the record itself, so nothing after this filter sees the original values.

    It never raises. What cannot be redacted is dropped.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        failure = record.exc_info[1] if record.exc_info else None
        try:
            message = redact_text(record.getMessage())
            fields = redact(getattr(record, "fields", None) or {})
            described = describe_failure(failure) if failure else None
            stack = redact_text(record.stack_info) if record.stack_info else None
        except Exception:
            message, fields, stack = UNREDACTABLE, {}, None
            described = type(failure).__name__ if failure else None
        record.msg = message
        record.args = None
        record.fields = fields
        record.exc_info = None
        record.exc_text = described
        record.stack_info = stack
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            **getattr(record, "fields", {}),
            "time": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": record.msg,
        }
        request_id = request_id_in_scope.get()
        if request_id is not None:
            entry["request_id"] = request_id
            entry["reference"] = reference_for(request_id)
        if record.exc_text:
            entry["exception"] = record.exc_text
        if record.stack_info:
            entry["stack"] = record.stack_info
        return json.dumps(entry, default=str)


def log_event(
    logger: logging.Logger,
    level: int,
    event: str,
    *,
    failure: BaseException | None = None,
    **fields: Any,
) -> None:
    logger.log(level, event, exc_info=failure, extra={"fields": fields})


def build_handler(stream: Any = None) -> logging.Handler:
    handler = logging.StreamHandler(stream or sys.stdout)
    handler.addFilter(RedactionFilter())
    handler.setFormatter(JsonFormatter())
    return handler


def configure_logging() -> None:
    root = logging.getLogger()
    root.handlers = [build_handler()]
    root.setLevel(logging.INFO)
    for name in ("uvicorn", "uvicorn.error"):
        server = logging.getLogger(name)
        server.handlers = []
        server.propagate = True
    logging.getLogger("uvicorn.access").disabled = True
    for client in ("httpx", "httpx2", "httpcore", "httpcore2"):
        logging.getLogger(client).setLevel(logging.WARNING)
