from app.shared.ports import Topic

OUT_OF_SERVICE = Topic("location.out_of_service")
"""It may not be able to hand parcels over for now. The subject is the location, and the payload
names the outage. Not sent for a location that is only out of contact."""

TERMS_WILL_CHANGE = Topic("location.terms_will_change")
"""Two people agreed to new terms. The payload names the host, whose people have to hear of it."""

BACK_IN_SERVICE = Topic("location.back_in_service")
"""As above, once it is over, whatever began it."""
