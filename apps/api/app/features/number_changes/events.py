from app.shared.ports import Topic

CHANGE_WRITTEN = Topic("number_change.written")
"""Somebody wrote down another number for a recipient. The seller has to say yes to it."""

CHANGE_STARTED = Topic("number_change.started")
"""Two people agreed. Whoever has the number until now and the seller hear of it at once."""

GIVEN_TO_EARLIER_NUMBER = Topic("number_change.given_to_earlier_number")
"""The parcel went out with the code of the number that two people had just called wrong, from a
phone that had not heard of it yet."""

CHANGE_OBJECTED = Topic("number_change.objected")
"""Somebody says that it is not right, so a third person looks at it."""
