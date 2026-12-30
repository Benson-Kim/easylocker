from typing import Protocol, TypeVar

from device_sim.messages import CommandReply, DeviceCommand
from device_sim.requests import SyncRequest
from device_sim.wire import BatchAck

RequestT = TypeVar("RequestT")
ResponseT = TypeVar("ResponseT")
_RequestIn = TypeVar("_RequestIn", contravariant=True)
_ResponseOut = TypeVar("_ResponseOut", covariant=True)


class Link(Protocol[_RequestIn, _ResponseOut]):
    """One request, one response.

    Raises LinkUnreachableError when the request never left and NoAnswerError when nobody
    can tell whether it arrived.
    """

    def exchange(self, request: _RequestIn) -> _ResponseOut: ...


SyncLink = Link[SyncRequest, BatchAck]
CommandLink = Link[DeviceCommand, CommandReply]
