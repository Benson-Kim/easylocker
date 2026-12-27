from app.shared.ports import Topic

PARCEL_CHANGED = Topic("parcel.changed")
"""Something about the parcel is different. A listener reads the parcel as it is now."""

PLACE_NEWS = Topic("parcel.place_news")
"""The place where it waits cannot be relied on, or can again. For its recipient."""

PARCEL_CANCELLED = Topic("parcel.cancelled")
