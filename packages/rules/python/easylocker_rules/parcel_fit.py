from dataclasses import dataclass
from typing import Literal

from easylocker_rules.checks import require_integer

FitProblem = Literal["TOO_LARGE", "TOO_HEAVY"]


@dataclass(frozen=True)
class ParcelSize:
    length_mm: int
    width_mm: int
    height_mm: int
    weight_g: int

    def __post_init__(self) -> None:
        for value in (self.length_mm, self.width_mm, self.height_mm, self.weight_g):
            require_integer(value, minimum=1)

    def sorted_sides(self) -> list[int]:
        return sorted((self.length_mm, self.width_mm, self.height_mm))


def fit_problems(parcel: ParcelSize, limit: ParcelSize) -> tuple[FitProblem, ...]:
    problems: list[FitProblem] = []
    sides = zip(parcel.sorted_sides(), limit.sorted_sides(), strict=True)
    if any(side > allowed for side, allowed in sides):
        problems.append("TOO_LARGE")
    if parcel.weight_g > limit.weight_g:
        problems.append("TOO_HEAVY")
    return tuple(problems)


def parcel_fits(parcel: ParcelSize, limit: ParcelSize) -> bool:
    return not fit_problems(parcel, limit)
