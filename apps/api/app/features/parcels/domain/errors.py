class ParcelError(Exception):
    """Base of every refusal by the parcel domain. Messages carry no personal data."""


class InvalidParcelDataError(ParcelError, ValueError):
    pass


class PhoneNotConfirmedError(InvalidParcelDataError):
    pass


class ProhibitedItemsNotAcceptedError(InvalidParcelDataError):
    pass


class QuoteExpiredError(ParcelError):
    pass


class ParcelDoesNotFitError(ParcelError):
    def __init__(self, problems: tuple[str, ...]) -> None:
        super().__init__(f"the parcel does not fit: {', '.join(problems)}")
        self.problems = problems


class IllegalParcelTransitionError(ParcelError):
    def __init__(self, state: str, command: str) -> None:
        super().__init__(f"{command} is not possible while the parcel is {state}")
        self.state = state
        self.command = command


class IllegalLegTransitionError(ParcelError):
    def __init__(self, state: str, command: str) -> None:
        super().__init__(f"{command} is not possible while the leg is {state}")
        self.state = state
        self.command = command


class GuardRefusedError(ParcelError):
    """The state allows the command, but a fact it depends on does not hold."""


class PaymentOutstandingError(GuardRefusedError):
    def __init__(self, due: str) -> None:
        super().__init__(f"payment is outstanding: {due}")
        self.due = due


class MissingFactError(GuardRefusedError):
    def __init__(self, fact: str) -> None:
        super().__init__(f"a required fact was not supplied: {fact}")
        self.fact = fact


class UnknownLegError(GuardRefusedError):
    pass


class LegOutOfOrderError(GuardRefusedError):
    pass


class DeliveryJobNotAcceptedError(GuardRefusedError):
    pass


class FinalLegStartedError(GuardRefusedError):
    pass


class NoCapacityError(GuardRefusedError):
    pass


class AttemptsRemainingError(GuardRefusedError):
    pass


class DeadlineNotReachedError(GuardRefusedError):
    pass


class HandoverInProgressError(GuardRefusedError):
    pass


class ExtensionRefusedError(GuardRefusedError):
    pass


class DoorEvidenceError(GuardRefusedError):
    pass


class DisposalNotAllowedError(GuardRefusedError):
    pass


class CustodyMismatchError(GuardRefusedError):
    """The decision was not an acceptance, or was made about another parcel or an older holder."""
