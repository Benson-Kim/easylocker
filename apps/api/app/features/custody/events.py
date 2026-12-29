from app.shared.ports import Topic

TAKEN_BY_ANOTHER = Topic("custody.taken_by_another")
"""Somebody else than its recipient collected a parcel, with the right code. Says whom the phone
took them for, and never a name."""
