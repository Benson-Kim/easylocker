class UnlockCommandError(Exception):
    """Messages never carry a nonce."""

    code = "unlock_command_error"


class InvalidUnlockCommandError(UnlockCommandError):
    code = "invalid_unlock_command"


class AnswerMismatchError(UnlockCommandError):
    code = "answer_mismatch"


class NotSentError(UnlockCommandError):
    code = "not_sent"
