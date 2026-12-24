from app.shared.ports import Topic

DEVICE_KEY_LOST = Topic("device.key_lost")
"""A phone lost its key and its record was retired. The payload says which events never came."""
