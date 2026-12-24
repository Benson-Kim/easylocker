from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Annotated, Any

from fastapi import Depends, Header, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.shared.errors import Conflict, ValidationFailed
from app.shared.http.dependencies import CurrentContext, CurrentKernel
from app.shared.http.errors import error_response, status_of
from app.shared.http.kernel import Kernel, context_for
from app.shared.idempotency import (
    WriteRequest,
    hash_request,
    person_scope,
    public_scope,
    run_once,
)
from app.shared.outcomes import Refused
from app.shared.request_context import Actor, ActorKind, RequestContext
from app.shared.uow import UnitOfWork

WRITE_ENTRY = "is_write_entry"

Work = Callable[[UnitOfWork], Any]
Permit = Callable[[UnitOfWork], object]

IdempotencyKey = Annotated[str, Header(min_length=16, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")]


@dataclass(frozen=True)
class Replay:
    """What a repeated request gets back.

    stored keeps the whole body, and is refused for bodies with sensitive fields. rebuilt keeps
    only what keep returns, such as an id, and loads the rest again. withheld keeps nothing and
    tells the caller the request already succeeded: use it for one-time secrets.
    """

    keep: Callable[[Any], Mapping[str, Any]] | None = None
    load: Callable[[UnitOfWork, Mapping[str, Any]], Any] | None = None
    whole: bool = False

    @classmethod
    def stored(cls) -> "Replay":
        return cls(whole=True)

    @classmethod
    def rebuilt(
        cls,
        keep: Callable[[Any], Mapping[str, Any]],
        load: Callable[[UnitOfWork, Mapping[str, Any]], Any],
    ) -> "Replay":
        return cls(keep=keep, load=load)

    @classmethod
    def withheld(cls) -> "Replay":
        return cls()


STORED = Replay.stored()


def _body(result: Any, view: type[BaseModel]) -> Any:
    return view.model_validate(result, from_attributes=True).model_dump(mode="json")


def _refusal(status_code: int, code: str, message: str, replayed: bool = False) -> JSONResponse:
    return error_response(status_code, code, message, headers=_replay_header(replayed))


def _replay_header(replayed: bool) -> dict[str, str]:
    return {"Idempotency-Replayed": "true"} if replayed else {}


class _KeyedWrites:
    def __init__(self, kernel: Kernel, context: RequestContext, request: WriteRequest) -> None:
        self._kernel = kernel
        self._context = context
        self._request = request

    def _run(
        self,
        work: Work,
        view: type[BaseModel],
        status_code: int,
        replay: Replay,
        permit: Permit | None,
    ) -> JSONResponse:
        fresh: list[Any] = []

        def record() -> Mapping[str, Any]:
            result = work(uow)
            if isinstance(result, Refused):
                error = result.error
                return {
                    "status_code": status_of(error),
                    "refusal": error.code,
                    "message": error.message,
                }
            body = _body(result, view)
            fresh.append(body)
            kept: dict[str, Any] = {"status_code": status_code}
            if replay.whole:
                kept["body"] = body
            elif replay.keep:
                kept["kept"] = dict(replay.keep(result))
            return kept

        with self._kernel.transactions.begin(self._context) as uow:
            if permit is not None:
                permit(uow)
            outcome = run_once(uow.session, self._request, self._context.now(), record)
            stored = outcome.record
            if "refusal" in stored:
                return _refusal(
                    stored["status_code"], stored["refusal"], stored["message"], outcome.replayed
                )
            if fresh:
                body = fresh[0]
            elif "body" in stored:
                body = stored["body"]
            elif replay.load and "kept" in stored:
                body = _body(replay.load(uow, stored["kept"]), view)
            else:
                raise Conflict(
                    "This request already succeeded. Its response is not kept.",
                    code="response_not_kept",
                )
        headers = _replay_header(outcome.replayed)
        return JSONResponse(body, stored["status_code"], headers=headers)


class Writes(_KeyedWrites):
    """Writes by a signed-in person: one transaction, once per idempotency key.

    permit runs on every call, before a stored response is replayed. It raises when the person
    may no longer do this.
    """

    def run(
        self,
        work: Work,
        *,
        permit: Permit,
        view: type[BaseModel],
        status_code: int = 200,
        replay: Replay = STORED,
    ) -> JSONResponse:
        return self._run(work, view, status_code, replay, permit)


class PublicWrites(_KeyedWrites):
    """Writes by someone who is not signed in, such as registering or asking for a code."""

    def run(
        self,
        work: Work,
        *,
        view: type[BaseModel],
        status_code: int = 200,
        replay: Replay = STORED,
    ) -> JSONResponse:
        return self._run(work, view, status_code, replay, None)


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

    def answer(self, result: Any, *, view: type[BaseModel], status_code: int = 200) -> JSONResponse:
        if isinstance(result, Refused):
            error = result.error
            return _refusal(status_of(error), error.code, error.message)
        return JSONResponse(_body(result, view), status_code)


async def _write_request(request: Request, key: str, scope: str) -> WriteRequest:
    try:
        body = await request.json() if await request.body() else None
    except (ValueError, RecursionError):
        raise ValidationFailed("The request body is not valid JSON.") from None
    path, query = request.url.path, request.url.query
    return WriteRequest(key, scope, hash_request(request.method, path, query, body))


async def signed_in_writes(
    request: Request,
    context: CurrentContext,
    kernel: CurrentKernel,
    idempotency_key: IdempotencyKey,
) -> Writes:
    scope = person_scope(context.actor)
    return Writes(kernel, context, await _write_request(request, idempotency_key, scope))


async def public_writes(
    request: Request, kernel: CurrentKernel, idempotency_key: IdempotencyKey
) -> PublicWrites:
    context = context_for(request, kernel, Actor.anonymous())
    scope = public_scope(request.scope["route"].path)
    return PublicWrites(kernel, context, await _write_request(request, idempotency_key, scope))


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
