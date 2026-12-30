from typing import Literal

SealedGoods = Literal["COSMETICS", "UNDERWEAR", "FOOD_SUPPLEMENTS", "HYGIENE"]
"""Goods that nobody else can use once they were opened. Only these stay shut until the recipient
has paid, when the seller said so at booking. Every other parcel may be opened first."""

NAMES: dict[SealedGoods, str] = {
    "COSMETICS": "cosmetics",
    "UNDERWEAR": "underwear",
    "FOOD_SUPPLEMENTS": "food supplements",
    "HYGIENE": "personal hygiene goods",
}
