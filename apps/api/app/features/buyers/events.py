from app.shared.ports import Topic

PHONE_CHECK_ASKED = Topic("buyers.phone_check_asked")
"""Somebody asked for the code that proves a phone. Names the check and not whether there is such a
parcel: that is found out where nobody waits for an answer and can measure how long it took."""
