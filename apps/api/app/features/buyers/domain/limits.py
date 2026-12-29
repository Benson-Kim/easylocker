from datetime import timedelta

from app.shared.limits import Limit

TRIES_FROM_ONE_PLACE = (
    Limit("way_in.place", 5, timedelta(minutes=15)),
    Limit("way_in.place.day", 6, timedelta(days=1)),
)
"""For one number from one address. Fewer in a day than a number has, so that one stranger cannot
use them all up and lock its buyer out."""

TRIES_PER_NUMBER = Limit("way_in.number", 10, timedelta(days=1))
"""Counted by the number that was typed, whether or not it exists. Four digits have 10,000 values,
so somebody who found a label has 1 chance in 1,000 a day. This is what protects a parcel. The
limits for an address only make it slow to try many."""

OPENER_TRIES = (
    Limit("way_in.opener", 5, timedelta(minutes=15)),
    Limit("way_in.opener.day", 10, timedelta(days=1)),
)
"""For whoever opened a link of the parcel first, apart from what strangers use up. Counted for the
parcel, so that more links bring no more tries."""

WRONG_FROM_AN_ADDRESS = Limit("way_in.address", 60, timedelta(minutes=10))
WRONG_IN_A_FLOOD = Limit("way_in.address", 15, timedelta(minutes=10))
ONE_LOOK = Limit("way_in.one_look", 1, timedelta(minutes=10))
"""What an address that is used up still has for each number. Thousands of people share one address
of a mobile network, and whoever types the right digits at once is not the one who guesses."""

FLOOD_FROM = Limit("way_in.wrong", 3000, timedelta(minutes=10))
"""Wrong tries by everybody together. Above it each address has fewer, and staff are told. It never
closes the way in: then a few addresses could keep every buyer out."""
FLOOD_TOLD = Limit("way_in.told", 1, timedelta(hours=1))

CODES_AGAIN = (
    Limit("buyers.code", 3, timedelta(hours=1)),
    Limit("buyers.code.day", 6, timedelta(days=1)),
)
"""For a parcel, whoever asks and from wherever. Each one costs money and wakes somebody's phone.
What staff send again is counted apart, so that nobody can use it up."""

CHECKS_PER_PARCEL = Limit("buyers.phone_check", 3, timedelta(days=1))
CHECKS_FROM_THE_WAY_IN = Limit("buyers.phone_check.way_in", 2, timedelta(days=1))
"""Of the three. Whoever holds a label can ask for these, and must leave the recipient one."""
CHECK_ANSWERS = Limit("buyers.phone_check.answers", 5, timedelta(minutes=10))
"""For whoever asked, whether or not anything was sent, so that the answers never tell."""

CHANGES_OF_COLLECTOR = Limit("buyers.collector", 6, timedelta(days=1))
"""Each one sends an SMS."""

REQUESTS = Limit("way_in.requests", 1200, timedelta(minutes=5))
"""From one address, whatever was sent. It protects the server, not the parcels."""

LINKS_PER_PARCEL = Limit("way_in.links", 10, timedelta(days=1))

REPORTS_PER_PARCEL = Limit("buyers.reports", 5, timedelta(days=1))
WORDS_PER_PARCEL = Limit("buyers.report_words", 30, timedelta(days=1))
PHOTOS_PER_PARCEL = Limit("buyers.photos", 30, timedelta(days=1))
"""What a parcel's page may write. Each photo is up to 3 MB, and each report wakes somebody."""
