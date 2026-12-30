from app.shared.ports import Topic

RESERVATION_EXPIRED = Topic("capacity.reservation_expired")
"""The subject is the parcel, which stays what it was. Its place is free for others."""
