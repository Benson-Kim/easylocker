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
