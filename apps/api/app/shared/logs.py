import json
import logging
import sys
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any

from app.shared.redaction import redact, redact_text

request_id_in_scope: ContextVar[str | None] = ContextVar("request_id", default=None)

_FORMATTER = logging.Formatter()


class RedactionFilter(logging.Filter):
    """Rewrites the record itself, so nothing after this filter sees the original values."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact_text(record.getMessage())
        record.args = None
        record.fields = redact(getattr(record, "fields", {}))
        if record.exc_info:
            record.exc_text = redact_text(_FORMATTER.formatException(record.exc_info))
            record.exc_info = None
        if record.stack_info:
            record.stack_info = redact_text(record.stack_info)
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            **getattr(record, "fields", {}),
            "time": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": record.getMessage(),
        }
        request_id = request_id_in_scope.get()
        if request_id is not None:
            entry["request_id"] = request_id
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
