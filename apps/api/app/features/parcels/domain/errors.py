"""Every error belongs to one of three families, and each asks for a different reaction.

`InvalidParcelDataError`: the caller's input is wrong. Tell whoever sent it.
`RefusedError`: a business rule says no. For a custody event, store a conflict for a person.
`SystemFaultError`: our own code or data is wrong or out of date. Roll back, never store a
conflict. Judge a `StaleDecisionError` again; retry and alert on the others.
"""


class ParcelError(Exception):
    """Base of every error of the parcel domain. Messages carry no personal data."""


class InvalidParcelDataError(ParcelError, ValueError):
    pass


class PhoneNotConfirmedError(InvalidParcelDataError):
    pass


class ProhibitedItemsNotAcceptedError(InvalidParcelDataError):
    pass


class SystemFaultError(ParcelError):
    pass


class StaleDecisionError(SystemFaultError):
    """The holder changed after the event was judged."""


class DecisionMismatchError(SystemFaultError):
    """Values that belong to different events, parcels or decisions were put together."""


class MissingFactError(SystemFaultError):
    def __init__(self, fact: str) -> None:
        super().__init__(f"a required fact was not supplied: {fact}")
        self.fact = fact


class NaiveTimeError(SystemFaultError):
    pass


class BrokenRecordError(SystemFaultError):
    """A stored or computed parcel breaks an invariant."""


class RefusedError(ParcelError):
    pass


class QuoteExpiredError(RefusedError):
    pass


class ParcelDoesNotFitError(RefusedError):
    def __init__(self, problems: tuple[str, ...]) -> None:
        super().__init__(f"the parcel does not fit: {', '.join(problems)}")
        self.problems = problems


class ContentsRefusedError(RefusedError):
    def __init__(self, categories: tuple[str, ...]) -> None:
        super().__init__(f"the parcel holds goods we do not carry: {', '.join(categories)}")
        self.categories = categories


class RefusedGoodsListChangedError(RefusedError):
    def __init__(self, current: int) -> None:
        super().__init__("the list of refused goods has changed")
        self.current = current


class IllegalTransitionError(RefusedError):
    subject = "subject"

    def __init__(self, state: str, command: str) -> None:
        super().__init__(f"{command} is not possible while the {self.subject} is {state}")
        self.state = state
        self.command = command


class IllegalParcelTransitionError(IllegalTransitionError):
    subject = "parcel"


class IllegalLegTransitionError(IllegalTransitionError):
    subject = "leg"


class GuardRefusedError(RefusedError):
    """The state allows the command, but a fact it depends on does not hold."""


class PaymentOutstandingError(GuardRefusedError):
    def __init__(self, due: str) -> None:
        super().__init__(f"payment is outstanding: {due}")
        self.due = due


class ContentsNotSeenError(GuardRefusedError):
    """One of a seller's first parcels, and nobody at a staffed point has seen what is in it."""


class UnknownLegError(GuardRefusedError):
    pass


class LegOutOfOrderError(GuardRefusedError):
    pass


class DeliveryJobNotAcceptedError(GuardRefusedError):
    pass


class FinalLegStartedError(GuardRefusedError):
    pass


class RecipientRefusedError(GuardRefusedError):
    pass


class AlreadyRefusedError(GuardRefusedError):
    """It was written down before. The first word stands."""


class NoCapacityError(GuardRefusedError):
    pass


class NoOpenLegError(GuardRefusedError):
    pass


class ReturnNotAllowedError(GuardRefusedError):
    pass


class CaseMismatchError(GuardRefusedError):
    pass


class DeadlineNotReachedError(GuardRefusedError):
    pass


class HandoverInProgressError(GuardRefusedError):
    pass


class DeadlinePausedError(GuardRefusedError):
    """The recipient waits for somebody's answer, so their time to collect stands still."""


class ParcelOnHoldError(GuardRefusedError):
    """It does not move until people end the hold."""


class TimeOwedError(GuardRefusedError):
    """It was on hold, and its recipient was not given that time back yet."""


class ExtensionRefusedError(GuardRefusedError):
    pass


class DoorEvidenceError(GuardRefusedError):
    pass


class ApprovalMissingError(GuardRefusedError):
    pass


class DisposalNotAllowedError(GuardRefusedError):
    pass


class WrongPartyError(GuardRefusedError):
    """The event names a recipient, seller or place that is not this parcel's."""
