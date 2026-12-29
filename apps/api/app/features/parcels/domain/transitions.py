from collections.abc import Mapping
from types import MappingProxyType
from typing import Literal, get_args

from app.features.parcels.domain.errors import IllegalParcelTransitionError
from easylocker_rules.custody import TERMINAL_STATES, MovementKind, ParcelState

CommandName = Literal[
    "confirm_fee",
    "cancel",
    "recipient_refuse",
    "correct_recipient_phone",
    "assign_leg",
    "reassign_leg",
    "fail_leg",
    "start_final_leg",
    "record_failed_attempt",
    "record_late_visit",
    "give_a_try_back",
    "accept_redelivery",
    "refuse",
    "answer_refusal",
    "redirect",
    "open_dispute",
    "attach_case",
    "resolve_dispute",
    "expire",
    "extend_deadline",
    "pause_deadline",
    "plan_return",
    "dispose",
    "decide_claim",
    "seize",
]
Command = CommandName | MovementKind

_NOT_COLLECTED: frozenset[ParcelState] = frozenset({"BOOKED", "READY"})
_WAITING: frozenset[ParcelState] = frozenset({"AT_POINT", "IN_LOCKER"})
_ON_THE_WAY: frozenset[ParcelState] = frozenset({"IN_TRANSIT", "AT_HUB"})
_NOT_TERMINAL: frozenset[ParcelState] = frozenset(get_args(ParcelState)) - TERMINAL_STATES
_LEGS_CAN_CHANGE: frozenset[ParcelState] = _ON_THE_WAY | {
    "READY",
    "EXPIRED",
    "RETURNING",
    "IN_CUSTODY",
}

ALLOWED_STATES: Mapping[Command, frozenset[ParcelState]] = MappingProxyType(
    {
        "confirm_fee": frozenset({"BOOKED"}),
        "cancel": _NOT_COLLECTED,
        "recipient_refuse": _NOT_COLLECTED,
        "correct_recipient_phone": _NOT_COLLECTED | _ON_THE_WAY,
        "assign_leg": _LEGS_CAN_CHANGE,
        "reassign_leg": _LEGS_CAN_CHANGE,
        "fail_leg": _LEGS_CAN_CHANGE,
        "start_final_leg": frozenset({"IN_TRANSIT"}),
        "record_failed_attempt": frozenset({"OUT_FOR_DELIVERY", "IN_TRANSIT"}),
        "record_late_visit": _ON_THE_WAY | {"OUT_FOR_DELIVERY"},
        "give_a_try_back": _ON_THE_WAY | {"OUT_FOR_DELIVERY"},
        "accept_redelivery": _ON_THE_WAY | {"EXPIRED"},
        "refuse": _WAITING | _ON_THE_WAY | {"OUT_FOR_DELIVERY", "EXPIRED"},
        "answer_refusal": _ON_THE_WAY | {"EXPIRED"},
        "redirect": frozenset({"IN_TRANSIT"}),
        "open_dispute": _WAITING | {"OUT_FOR_DELIVERY"},
        "attach_case": frozenset({"DISPUTED"}),
        "resolve_dispute": frozenset({"DISPUTED"}),
        "expire": _WAITING,
        "extend_deadline": _WAITING,
        "pause_deadline": _WAITING | {"DISPUTED"},
        "plan_return": _ON_THE_WAY | {"EXPIRED", "RETURNING", "IN_CUSTODY"},
        "dispose": frozenset({"IN_CUSTODY"}),
        "decide_claim": _NOT_TERMINAL,
        "seize": _NOT_TERMINAL - _NOT_COLLECTED,
        "COLLECT": _NOT_COLLECTED,
        "TRANSFER": _ON_THE_WAY
        | {"OUT_FOR_DELIVERY", "AT_POINT", "EXPIRED", "DISPUTED", "RETURNING"},
        "DEPOSIT": frozenset({"IN_TRANSIT"}),
        "HANDOVER": _ON_THE_WAY | _WAITING | {"OUT_FOR_DELIVERY", "EXPIRED"},
        "PUT_BACK": frozenset({"DELIVERED"}),
        "RETURN": _NOT_TERMINAL - _NOT_COLLECTED,
        "RETURN_HANDOVER": _ON_THE_WAY | {"AT_POINT", "EXPIRED", "RETURNING"},
        "TAKE_CUSTODY": frozenset({"EXPIRED", "RETURNING"}),
    }
)


ALSO_ON_HOLD: frozenset[CommandName] = frozenset(
    {
        "confirm_fee",
        "correct_recipient_phone",
        "record_failed_attempt",
        "refuse",
        "answer_refusal",
        "open_dispute",
        "attach_case",
        "pause_deadline",
        "seize",
    }
)
"""What was seen or said is written down. Nothing else happens to a parcel that is on hold."""

GIVES_IT_OUT: frozenset[MovementKind] = frozenset({"HANDOVER", "RETURN_HANDOVER"})


def require_allowed(state: ParcelState, command: Command) -> None:
    if state not in ALLOWED_STATES[command]:
        raise IllegalParcelTransitionError(state, command)
