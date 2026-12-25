from app.shared.ports import Topic

DEVICE_REVOKED = Topic("device.revoked")
"""A person took the device out of use: it is lost, stolen or not needed any more."""

DEVICE_KEY_LOST = Topic("device.key_lost")
"""A phone lost its key and its record was retired. The payload says which events never came."""
