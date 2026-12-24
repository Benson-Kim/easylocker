class AccessGrantError(Exception):
    """Messages never carry a code, a phone suffix or a verifier."""

    code = "access_grant_error"


class InvalidGrantError(AccessGrantError):
    code = "invalid_grant"


class GrantNotLiveError(AccessGrantError):
    code = "grant_not_live"


class GrantAlreadyUsedError(AccessGrantError):
    code = "grant_already_used"


class TooManyCodesError(AccessGrantError):
    code = "too_many_codes"


class DeviceUseRefusedError(AccessGrantError):
    code = "device_use_refused"
