import logging
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Annotated, Any, TypeVar

from fastapi import Depends, Header, Request
from fastapi.dependencies.models import Dependant
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm import Session
from starlette.routing import BaseRoute

from app.shared.audit import save_of
from app.shared.errors import (
    AppError,
    Conflict,
    StaleVersion,
    TooManyRequests,
    Unavailable,
    ValidationFailed,
)
from app.shared.failures import database_facts
from app.shared.http.batches import Apply, Event, EventOutcome, EventResult, Quarantine, outcome_of
from app.shared.http.dependencies import CurrentContext, CurrentKernel, ExpectedOrganisation
from app.shared.http.errors import (
    Clash,
    SavedBy,
    app_error_response,
    error_response,
    retry_header,
    status_of,
)
from app.shared.http.kernel import Kernel, context_for
from app.shared.http.views import render, sensitive_fields
from app.shared.idempotency import (
    RETENTION,
    WriteRequest,
    canonical_request,
    give_up,
    person_scope,
    public_scope,
    run_once,
)
from app.shared.logs import log_event
from app.shared.outcomes import Refused
from app.shared.ports import Subject
from app.shared.request_context import Actor, ActorKind, RequestContext
from app.shared.sensitive import SensitiveValue
from app.shared.uow import UnitOfWork

logger = logging.getLogger(__name__)

REPLAY = "replay"
WRITE_ENTRY = "is_write_entry"

Work = Callable[[UnitOfWork], Any]
Permit = Callable[[UnitOfWork], object]
Reload = Callable[[UnitOfWork, Mapping[str, Any]], Any]

IdempotencyKey = Annotated[str, Header(min_length=16, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")]


@dataclass(frozen=True)
class Replay:
    """What a repeated request gets back.

    stored keeps the whole body, and is refused for bodies with sensitive fields. rebuilt keeps
    only what keep returns, such as an id, and loads the rest again, with load or with the reload
    given to run when loading needs something the application built at startup. withheld keeps
    nothing and tells the caller the request already succeeded: use it for one-time secrets.
    """

    keep: Callable[[Any], Mapping[str, Any]] | None = None
    load: Reload | None = None
    whole: bool = False

    @classmethod
    def stored(cls) -> "Replay":
        return cls(whole=True)

    @classmethod
    def rebuilt(
        cls,
        keep: Callable[[Any], Mapping[str, Any]],
        load: Reload | None = None,
    ) -> "Replay":
        return cls(keep=keep, load=load)

    @classmethod
    def withheld(cls) -> "Replay":
        return cls()


STORED = Replay.stored()
Endpoint = TypeVar("Endpoint", bound=Callable[..., Any])


def replays(replay: Replay) -> Callable[[Endpoint], Endpoint]:
    """Declares what a route's repeated request gets back. Routes without it store the response."""

    def declare(endpoint: Endpoint) -> Endpoint:
        endpoint.__dict__[REPLAY] = replay
        return endpoint

    return declare


def _replay_of(endpoint: object) -> Replay:
    declared: Replay = getattr(endpoint, REPLAY, STORED)
    return declared


def refuse_unstorable_views(routes: Iterable[BaseRoute]) -> None:
    """Fails at startup, and names the fields, when a route would store a code or a phone number."""
    for route in routes:
        if not isinstance(route, APIRoute) or not _replay_of(route.endpoint).whole:
            continue
        keyed = any(item.call in {signed_in_writes, public_writes} for item in _needs(route))
        fields = sensitive_fields(route.response_model) if keyed else []
        if fields:
            raise SensitiveValue(
                f"{route.path} would store {', '.join(fields)}: declare it with @replays"
            )


def _needs(route: APIRoute) -> Iterator[Dependant]:
    waiting = [route.dependant]
    while waiting:
        current = waiting.pop()
        yield current
        waiting += current.dependencies


@dataclass(frozen=True)
class Latest:
    """How to answer a stale write: which record it was, and how this caller reads it."""

    subject: Subject
    load: Callable[[Session], Any]


def _replay_header(replayed: bool) -> dict[str, str]:
    return {"Idempotency-Replayed": "true"} if replayed else {}


class _KeyedWrites:
    def __init__(
        self, kernel: Kernel, context: RequestContext, request: WriteRequest, replay: Replay
    ) -> None:
        self._kernel = kernel
        self.names_of = kernel.names_of
        self.is_own = kernel.is_own
        self.context = context
        self._request = request
        self._replay = replay

    def _run(
        self,
        work: Work,
        view: type[BaseModel],
        status_code: int,
        permit: Permit | None,
        reload: Reload | None,
    ) -> JSONResponse:
        now = self.context.now()
        replay = self._replay
        load = reload or replay.load
        fresh: list[Any] = []

        def record() -> Mapping[str, Any]:
            result = work(uow)
            if isinstance(result, Refused):
                return _refusal_record(result.error, now)
            body = render(result, view, now)
            fresh.append(body)
            kept: dict[str, Any] = {"status_code": status_code}
            if replay.whole:
                kept["body"] = body
            elif replay.keep:
                kept["kept"] = dict(replay.keep(result))
            return kept

        with self._kernel.transactions.begin(self.context) as uow:
            if permit is not None:
                permit(uow)
            outcome = run_once(uow.session, self._request, now, record, expiry=_expiry)
            stored = outcome.record
            if "refusal" in stored:
                return _stored_refusal(stored, now, outcome.replayed)
            if fresh:
                body = fresh[0]
            elif "body" in stored:
                body = stored["body"]
            elif load and "kept" in stored:
                body = render(load(uow, stored["kept"]), view, now)
            else:
                raise Conflict(
                    "This request already succeeded. Its response is not kept.",
                    code="response_not_kept",
                )
        headers = _replay_header(outcome.replayed)
        return JSONResponse(body, stored["status_code"], headers=headers)


def _refusal_record(error: AppError, now: datetime) -> dict[str, Any]:
    record = {"status_code": status_of(error), "refusal": error.code, "message": error.message}
    if error.retry_after is not None:
        record["retry_at"] = (now + error.retry_after).isoformat()
    return record


def _stored_refusal(stored: Mapping[str, Any], now: datetime, replayed: bool) -> JSONResponse:
    retry_at = stored.get("retry_at")
    wait = datetime.fromisoformat(retry_at) - now if retry_at else None
    headers = {**_replay_header(replayed), **retry_header(wait)}
    return error_response(
        stored["status_code"], stored["refusal"], stored["message"], headers=headers
    )


def _expiry(record: Mapping[str, Any], now: datetime) -> datetime:
    """A refusal that ends is forgotten when it ends, so the same key can then succeed."""
    retry_at = record.get("retry_at")
    return datetime.fromisoformat(retry_at) if retry_at else now + RETENTION


class Writes(_KeyedWrites):
    """Writes by a signed-in person: one transaction, once per idempotency key.

    permit runs on every call, before a stored response is replayed. It raises when the person
    may no longer do this. latest is needed when the work can raise StaleVersion: the answer then
    carries the record as it is now.
    """

    def run(
        self,
        work: Work,
        *,
        permit: Permit,
        view: type[BaseModel],
        status_code: int = 200,
        latest: Latest | None = None,
        reload: Reload | None = None,
    ) -> JSONResponse:
        try:
            return self._run(work, view, status_code, permit, reload)
        except StaleVersion as stale:
            if latest is None:
                log_event(logger, logging.ERROR, "write.stale_without_latest")
                raise
            return self._stale(stale, latest, view)

    def _stale(self, stale: StaleVersion, latest: Latest, view: type[BaseModel]) -> JSONResponse:
        """Read after the refused write rolled back, so it shows what others have saved."""
        now = self.context.now()

        def clash(session: Session) -> Clash:
            values = render(latest.load(session), view, now)
            save = save_of(session, latest.subject, values["version"])
            return Clash(
                version=values["version"],
                values=values,
                saved_at=save.saved_at if save else None,
                saved_by=SavedBy(
                    kind=save.actor_kind, role=save.actor_role, organisation_id=save.organisation_id
                )
                if save
                else None,
            )

        log_event(logger, logging.INFO, "request.refused", reason=stale.code)
        found = self._kernel.read(clash)
        return error_response(status_of(stale), stale.code, stale.message, clash=found)


class PublicWrites(_KeyedWrites):
    """Writes by someone who is not signed in, such as registering or asking for a code."""

    def run(
        self,
        work: Work,
        *,
        view: type[BaseModel],
        status_code: int = 200,
        reload: Reload | None = None,
        whose: str | None = None,
    ) -> JSONResponse:
        """`whose` keeps the keys of one visitor apart from those of all others."""
        if whose is not None:
            self._request = replace(self._request, scope=f"{self._request.scope}:{whose}")
        return self._run(work, view, status_code, None, reload)

    def give_up(self, uow: UnitOfWork, key: str, path: str, whose: str) -> bool:
        """What became of an earlier write to `path` whose answer was lost: True when it was done,
        and otherwise it never will be. `whose` as it was given to run."""
        asked = replace(self._request, key=key, scope=f"{public_scope(path)}:{whose}", content=b"")
        return give_up(uow.session, asked, self.context.now())


class EventIntake:
    """Writes by a device or a provider. There is no idempotency key: the event's own number or
    reference is unique in the feature's table, and a repeat must be a harmless no-op there."""

    def __init__(self, kernel: Kernel, context: RequestContext) -> None:
        self._kernel = kernel
        self.context = context

    def apply(self, work: Work) -> Any:
        """One transaction. Call it once per event, so a bad event does not undo the others. A
        Refused result commits and is returned."""
        with self._kernel.transactions.begin(self.context) as uow:
            return work(uow)

    def apply_each(
        self, events: Iterable[Event], work: Apply[Event], quarantine: Quarantine[Event]
    ) -> list[EventResult]:
        """One transaction and one result per event, in order, so a bad event stops nothing.

        An event that work raises on is given to quarantine, with a reason code, in a transaction
        of its own. quarantine must keep it in a form the database cannot refuse, such as bytes.
        When the service itself is unwell nothing is quarantined: the error ends the request, and
        the device sends the batch again.
        """
        return [self._apply_one(event, work, quarantine) for event in events]

    def _apply_one(
        self, event: Event, work: Apply[Event], quarantine: Quarantine[Event]
    ) -> EventResult:
        try:
            return outcome_of(self.apply(lambda uow: work(uow, event)))
        except (Unavailable, TooManyRequests):
            raise
        except AppError as error:
            code, facts = error.code, {}
        except (DataError, IntegrityError) as error:
            code, facts = "unstorable", database_facts(error)
        log_event(logger, logging.WARNING, "event.quarantined", reason=code, **facts)
        self.apply(lambda uow: quarantine(uow, event, code))
        return EventResult(EventOutcome.QUARANTINED, code=code)

    def answer(self, result: Any, *, view: type[BaseModel], status_code: int = 200) -> JSONResponse:
        if isinstance(result, Refused):
            return app_error_response(result.error)
        return JSONResponse(render(result, view, self.context.now()), status_code)


async def _write_request(request: Request, kernel: Kernel, key: str, scope: str) -> WriteRequest:
    try:
        body = await request.json() if await request.body() else None
    except (ValueError, RecursionError):
        raise ValidationFailed("The request body is not valid JSON.") from None
    path, query = request.url.path, request.url.query
    content = canonical_request(request.method, path, query, body)
    return WriteRequest(key, scope, content, kernel.hasher)


async def signed_in_writes(
    request: Request,
    context: CurrentContext,
    kernel: CurrentKernel,
    idempotency_key: IdempotencyKey,
    x_expected_organisation: ExpectedOrganisation = None,
) -> Writes:
    scope = person_scope(context.actor)
    sent = await _write_request(request, kernel, idempotency_key, scope)
    return Writes(kernel, context, sent, _replay_of(request.scope["route"].endpoint))


async def public_writes(
    request: Request, kernel: CurrentKernel, idempotency_key: IdempotencyKey
) -> PublicWrites:
    context = context_for(request, kernel, Actor.anonymous())
    scope = public_scope(request.scope["route"].path)
    sent = await _write_request(request, kernel, idempotency_key, scope)
    return PublicWrites(kernel, context, sent, _replay_of(request.scope["route"].endpoint))


def event_intake_from(authenticate: Callable[..., Actor]) -> Callable[..., EventIntake]:
    """The dependency for one kind of sender. authenticate proves who is calling and returns a
    device or provider actor."""

    def event_intake(
        request: Request, kernel: CurrentKernel, actor: Annotated[Actor, Depends(authenticate)]
    ) -> EventIntake:
        if actor.kind not in {ActorKind.DEVICE, ActorKind.PROVIDER}:
            raise TypeError("event intake is for devices and providers")
        return EventIntake(kernel, context_for(request, kernel, actor))

    event_intake.__dict__[WRITE_ENTRY] = True
    return event_intake


signed_in_writes.__dict__[WRITE_ENTRY] = True
public_writes.__dict__[WRITE_ENTRY] = True


def is_write_entry(dependency: object) -> bool:
    return getattr(dependency, WRITE_ENTRY, False) is True


SignedInWrites = Annotated[Writes, Depends(signed_in_writes)]
AnonymousWrites = Annotated[PublicWrites, Depends(public_writes)]
