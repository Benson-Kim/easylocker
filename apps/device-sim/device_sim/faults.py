"""Switches that break one thing each.

Link faults wrap a link and can be stacked. Device faults are applied to a device or a locker.
Every random choice comes from the entropy the caller passes in.
"""

from collections import deque
from collections.abc import Callable, Sequence
from contextlib import suppress
from dataclasses import dataclass, replace
from typing import Generic, Protocol

from device_sim.clock import Clock, WorldClock
from device_sim.device import SimulatedDevice
from device_sim.entropy import SeededEntropy
from device_sim.errors import LinkUnreachableError, NoAnswerError
from device_sim.journal import PowerCut
from device_sim.locker import LockerController
from device_sim.transport import Link, RequestT, ResponseT
from device_sim.wire import DeviceEvent


class Trigger(Protocol):
    def fires(self) -> bool:
        """Called once per request."""


class Always:
    def fires(self) -> bool:
        return True


class OnCalls:
    """Fires on the numbered requests, counting from 1."""

    def __init__(self, *numbers: int) -> None:
        self._numbers = frozenset(numbers)
        self._count = 0

    def fires(self) -> bool:
        self._count += 1
        return self._count in self._numbers


class Chance:
    """Fires at random, repeatably for the same entropy."""

    def __init__(self, percent: int, entropy: SeededEntropy) -> None:
        self._percent = percent
        self._entropy = entropy

    def fires(self) -> bool:
        return self._entropy.below(100) < self._percent


def _send_unwatched(request: RequestT, forward: Callable[[RequestT], ResponseT]) -> None:
    """Send a copy nobody waits for, so losing it or its answer troubles no one."""
    with suppress(NoAnswerError, LinkUnreachableError):
        forward(request)


class LinkFault(Generic[RequestT, ResponseT]):
    """Changes how one request travels. The default is a perfect link."""

    def carry(self, request: RequestT, forward: Callable[[RequestT], ResponseT]) -> ResponseT:
        return forward(request)

    def release(self, forward: Callable[[RequestT], ResponseT]) -> None:
        """Deliver anything still held back."""


class DropAnswer(LinkFault[RequestT, ResponseT]):
    """The request arrives and its answer is lost."""

    def __init__(self, trigger: Trigger) -> None:
        self._trigger = trigger

    def carry(self, request: RequestT, forward: Callable[[RequestT], ResponseT]) -> ResponseT:
        response = forward(request)
        if self._trigger.fires():
            raise NoAnswerError("the answer was lost")
        return response


class Delay(LinkFault[RequestT, ResponseT]):
    """The request takes `by_ms` to arrive. The sender gives up waiting after `timeout_ms`."""

    def __init__(
        self, trigger: Trigger, clock: WorldClock, by_ms: int, timeout_ms: int = 30_000
    ) -> None:
        self._trigger = trigger
        self._clock = clock
        self._by_ms = by_ms
        self._timeout_ms = timeout_ms

    def carry(self, request: RequestT, forward: Callable[[RequestT], ResponseT]) -> ResponseT:
        if not self._trigger.fires():
            return forward(request)
        self._clock.advance(self._by_ms)
        response = forward(request)
        if self._by_ms >= self._timeout_ms:
            raise NoAnswerError("the answer came too late")
        return response


class Duplicate(LinkFault[RequestT, ResponseT]):
    """The same request arrives twice."""

    def __init__(self, trigger: Trigger) -> None:
        self._trigger = trigger

    def carry(self, request: RequestT, forward: Callable[[RequestT], ResponseT]) -> ResponseT:
        if self._trigger.fires():
            _send_unwatched(request, forward)
        return forward(request)


class Reorder(LinkFault[RequestT, ResponseT]):
    """A request is overtaken by the one sent after it. Its own answer is lost."""

    def __init__(self, trigger: Trigger) -> None:
        self._trigger = trigger
        self._held: deque[RequestT] = deque()

    def carry(self, request: RequestT, forward: Callable[[RequestT], ResponseT]) -> ResponseT:
        if self._trigger.fires():
            self._held.append(request)
            raise NoAnswerError("the request is still on its way")
        response = forward(request)
        self.release(forward)
        return response

    def release(self, forward: Callable[[RequestT], ResponseT]) -> None:
        while self._held:
            _send_unwatched(self._held.popleft(), forward)


class Offline(LinkFault[RequestT, ResponseT]):
    """Nothing leaves the sender from one moment until another."""

    def __init__(self, clock: Clock, from_ms: int, until_ms: int) -> None:
        self._clock = clock
        self._from_ms = from_ms
        self._until_ms = until_ms

    def carry(self, request: RequestT, forward: Callable[[RequestT], ResponseT]) -> ResponseT:
        if self._from_ms <= self._clock.now_ms() < self._until_ms:
            raise LinkUnreachableError("no network")
        return forward(request)


class ReplayOldest(LinkFault[RequestT, ResponseT]):
    """Someone who recorded the first request sends it again, before the current one."""

    def __init__(self, trigger: Trigger) -> None:
        self._trigger = trigger
        self._oldest: RequestT | None = None

    def carry(self, request: RequestT, forward: Callable[[RequestT], ResponseT]) -> ResponseT:
        if self._trigger.fires() and self._oldest is not None:
            _send_unwatched(self._oldest, forward)
        if self._oldest is None:
            self._oldest = request
        return forward(request)


class FaultyLink(Generic[RequestT, ResponseT]):
    """A link seen through a stack of faults. The first one is nearest the sender."""

    def __init__(
        self,
        inner: Link[RequestT, ResponseT],
        faults: Sequence[LinkFault[RequestT, ResponseT]],
    ) -> None:
        self._inner = inner
        self._faults = tuple(faults)

    def exchange(self, request: RequestT) -> ResponseT:
        return self._after(0)(request)

    def release(self) -> None:
        for position, fault in enumerate(self._faults):
            fault.release(self._after(position + 1))

    def _after(self, position: int) -> Callable[[RequestT], ResponseT]:
        if position == len(self._faults):
            return self._inner.exchange
        fault, forward = self._faults[position], self._after(position + 1)
        return lambda request: fault.carry(request, forward)


class DeviceFault(Protocol):
    def apply(self, device: SimulatedDevice) -> None: ...


@dataclass(frozen=True)
class SkipSequence:
    """The next event leaves a hole of `count` numbers before it."""

    count: int = 1

    def apply(self, device: SimulatedDevice) -> None:
        device.log.skip_numbers(self.count)


@dataclass(frozen=True)
class ShiftClock:
    """Positive sets the device clock forward, negative sets it back."""

    by_ms: int

    def apply(self, device: SimulatedDevice) -> None:
        device.clock.shift(self.by_ms)


def _a_minute_earlier(event: DeviceEvent) -> DeviceEvent:
    return replace(event, occurred_at_ms=event.occurred_at_ms - 60_000)


@dataclass(frozen=True)
class TamperStoredEvent:
    """Change an event in storage. Whoever does it does not have the signing key."""

    sequence: int
    change: Callable[[DeviceEvent], DeviceEvent] = _a_minute_earlier

    def apply(self, device: SimulatedDevice) -> None:
        device.log.alter(self.sequence, self.change)


@dataclass(frozen=True)
class LosePower:
    """Cut the power during a later write. The entropy decides how much of it survives."""

    point: PowerCut
    entropy: SeededEntropy
    writes_before: int = 0

    def apply(self, device: SimulatedDevice) -> None:
        device.flash.arm_cut(self.point, self.entropy, self.writes_before)


@dataclass(frozen=True)
class KeepTalkingWhenRevoked:
    """The device ignores the server telling it that it is revoked."""

    def apply(self, device: SimulatedDevice) -> None:
        device.ignores_revocation = True


@dataclass(frozen=True)
class RestoreStorage:
    """Put back an old copy of the device's storage, as a backup or a swapped card would."""

    old_copy: bytes

    def apply(self, device: SimulatedDevice) -> None:
        device.flash.replace_content(self.old_copy)
        device.reboot()


def clone_device(device: SimulatedDevice, entropy: SeededEntropy) -> SimulatedDevice:
    """Same key, same history so far. Whatever either records next forks the log."""
    return device.twin(entropy)


class LockerFault(Protocol):
    def apply(self, locker: LockerController) -> None: ...


@dataclass(frozen=True)
class JamLock:
    compartment_id: str
    jammed: bool = True

    def apply(self, locker: LockerController) -> None:
        locker.cabinet[self.compartment_id].jammed = self.jammed


@dataclass(frozen=True)
class FailDoorSensor:
    compartment_id: str
    failed: bool = True

    def apply(self, locker: LockerController) -> None:
        locker.cabinet[self.compartment_id].sensor_failed = self.failed


@dataclass(frozen=True)
class OpenUncommanded:
    compartment_id: str

    def apply(self, locker: LockerController) -> None:
        locker.force_door(self.compartment_id)
