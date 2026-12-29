from app.shared.ports import Topic

HOLD_CHANGED = Topic("hold.changed")
"""It began to stop parcels, or stopped doing so. A listener reads the hold as it is now."""

HOLD_OVERDUE = Topic("hold.overdue")
"""Nobody agreed to it, or looked at it again, in time."""
