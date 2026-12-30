from dataclasses import dataclass, field


@dataclass(frozen=True)
class NamedPerson:
    """Whom to call about somebody who fell silent at work."""

    name: str = field(repr=False)
    phone: str = field(repr=False)
