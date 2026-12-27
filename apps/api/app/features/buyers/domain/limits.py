from datetime import timedelta

from app.shared.limits import Limit

TRIES_PER_ADDRESS = Limit("way_in.address", 300, timedelta(minutes=5))
"""Mobile networks share addresses, so this stops floods only. The limits below do the real work."""

TRIES_FROM_ONE_PLACE = Limit("way_in.place", 5, timedelta(minutes=15))
TRIES_PER_NUMBER = Limit("way_in.number", 10, timedelta(days=1))
"""Counted by the number that was typed, whether or not it exists. Four digits have 10,000 values,
so somebody who found a label has 1 chance in 1,000 a day."""

OPENER_TRIES = (
    Limit("way_in.opener", 5, timedelta(minutes=15)),
    Limit("way_in.opener.day", 10, timedelta(days=1)),
)
"""For whoever opened a link of the parcel first, apart from what strangers use up. Counted for the
parcel, so that more links bring no more tries."""

WRONG_OVERALL = Limit("way_in.wrong", 3000, timedelta(minutes=10))
"""Wrong tries by everybody together. Above it somebody is searching, and the way in rests."""

LINKS_PER_PARCEL = Limit("way_in.links", 10, timedelta(days=1))
