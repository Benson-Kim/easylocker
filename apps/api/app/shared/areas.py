"""The areas a parcel can be collected from or delivered to. A new area is added here."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from app.shared.errors import ValidationFailed


def area_key(name: str) -> str:
    """Two spellings of an area that differ only in case or spacing are the same area."""
    return " ".join(name.split()).casefold()


@dataclass(frozen=True)
class Area:
    """town groups the areas one hub can serve without a trip between hubs."""

    name: str
    town: str


_BY_TOWN = {
    "Nairobi": (
        "Buruburu",
        "Dagoretti",
        "Donholm",
        "Eastleigh",
        "Embakasi",
        "Gigiri",
        "Githurai",
        "Hurlingham",
        "Industrial Area",
        "Kahawa",
        "Karen",
        "Kasarani",
        "Kawangware",
        "Kilimani",
        "Kileleshwa",
        "Langata",
        "Lavington",
        "Nairobi CBD",
        "Ngara",
        "Pangani",
        "Parklands",
        "Pipeline",
        "Roysambu",
        "Ruaraka",
        "Ruaka",
        "South B",
        "South C",
        "Umoja",
        "Upper Hill",
        "Utawala",
        "Westlands",
    ),
    "Eldoret": ("Eldoret",),
    "Kiambu": ("Kiambu",),
    "Kikuyu": ("Kikuyu",),
    "Kisumu": ("Kisumu",),
    "Kitengela": ("Kitengela",),
    "Machakos": ("Machakos",),
    "Mombasa": ("Bamburi", "Likoni", "Mombasa", "Nyali"),
    "Nakuru": ("Nakuru",),
    "Ngong": ("Ngong",),
    "Nyeri": ("Nyeri",),
    "Rongai": ("Rongai",),
    "Ruiru": ("Ruiru",),
    "Thika": ("Thika",),
}

AREAS: Mapping[str, Area] = MappingProxyType(
    {area_key(name): Area(name, town) for town, names in _BY_TOWN.items() for name in names}
)


def known_area(name: str) -> Area:
    found = AREAS.get(area_key(name))
    if found is None:
        raise ValidationFailed(
            "We do not know that area. Choose one from the list.", code="unknown_area"
        )
    return found


def same_town(name: str) -> frozenset[str]:
    """The keys of every area in its town. An area that is not listed stands alone."""
    key = area_key(name)
    if key not in AREAS:
        return frozenset({key})
    return frozenset(other for other, area in AREAS.items() if area.town == AREAS[key].town)
