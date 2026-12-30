from dataclasses import dataclass

from app.shared.errors import AppError


@dataclass(frozen=True)
class Refused:
    """A refusal whose side records must survive, such as a counted wrong code.

    Returning it commits the transaction and answers with the error. Raising the error instead
    rolls everything back.
    """

    error: AppError
