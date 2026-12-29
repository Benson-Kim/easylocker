from app.shared.ports import Topic

CODE_DUE = Topic("messages.code_due")
"""A message with a code can be sent now. It has a lane of its own, so nothing else delays it."""

MESSAGE_DUE = Topic("messages.message_due")
"""Any other message can be sent now."""

REPORT_DUE = Topic("messages.report_due")
"""The time for the provider's report is over. Names the attempt."""

HEARD_LATE = Topic("messages.heard_late")
"""A recipient got the code long after we had it for them. The subject is the parcel."""

NOT_TOLD = Topic("messages.not_told")
"""A message about the parcel that is named reached nobody, or nobody knows. A person has to take
over, and until when is in it."""
