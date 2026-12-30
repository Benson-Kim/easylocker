from app.shared.ports import Topic

PARCEL_CHANGED = Topic("parcel.changed")
"""Something about the parcel is different. A listener reads the parcel as it is now."""

PLACE_NEWS = Topic("parcel.place_news")
"""The place where it waits cannot be relied on, or can again. For its recipient."""

MORE_TIME_GIVEN = Topic("parcel.more_time_given")
"""Its recipient asked for more time to collect it and got it. For its recipient."""

PARCEL_REFUSED = Topic("parcel.refused")
"""Its recipient saw it and does not want it."""

PARCEL_DISPUTED = Topic("parcel.disputed")
"""Somebody said that something is wrong with it, or it was put back after a delivery."""

PARCEL_SEALED = Topic("parcel.sealed")
"""It was booked as goods that stay shut until they are paid. Its recipient has to know first."""

PARCEL_CANCELLED = Topic("parcel.cancelled")
