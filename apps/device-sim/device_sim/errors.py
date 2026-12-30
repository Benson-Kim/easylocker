class SimulatorError(Exception):
    """Base of every error the simulator raises on purpose."""


class PowerLostError(SimulatorError):
    """The device lost power. Nothing works until it is rebooted."""


class LinkUnreachableError(SimulatorError):
    """The request never left the sender."""


class NoAnswerError(SimulatorError):
    """The request was sent and no answer came. It may or may not have arrived."""


class BatchRefusedError(SimulatorError):
    """The batch as a whole is not acceptable, so no event in it was stored."""


class WrongReporterError(SimulatorError):
    """This device may not record that event."""


class MessageRefusedError(SimulatorError):
    """A message from the platform failed its signature, address or order check."""


class NotCanonicalError(SimulatorError, ValueError):
    """The value has no canonical form, so it can be neither signed nor checked."""


class UnreadableMessageError(SimulatorError):
    """A signed message does not have the fields its format names."""


class PublishedKeyError(SimulatorError):
    """The private half of this key is public, so it proves nothing about a device."""
