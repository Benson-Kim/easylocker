from app.shared.ports import Topic

PARCEL_CHANGED = Topic("parcel.changed")
"""Something about the parcel is different. A listener reads the parcel as it is now."""

PARCEL_CANCELLED = Topic("parcel.cancelled")
