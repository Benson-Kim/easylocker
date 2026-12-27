from app.shared.ports import Topic

DEVICE_REVOKED = Topic("device.revoked")
"""A person took the device out of use: it is lost, stolen or not needed any more."""

DEVICE_SUSPENDED = Topic("device.suspended")
"""It is on hold. The payload names the person and the reason, and says whether somebody else may
have it, so that its codes have to stop working. What was typed is not in it."""

DEVICE_REACTIVATED = Topic("device.reactivated")

DEVICE_KEY_LOST = Topic("device.key_lost")
"""A phone lost its key and its record was retired. The payload says which events never came."""
