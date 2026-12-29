from app.shared.ports import Topic

CODE_READY = Topic("access_grants.code_ready")
"""A code waits to be sent to the party that holds it. Names the grant and never the code."""

CODE_LOCKED = Topic("access_grants.code_locked")
"""Too many wrong codes were typed for the parcel that is named. No code opens it until a person has
checked who is asking."""

GRANTS_NEEDED = Topic("access_grants.needed")
"""A parcel lost a grant it may still need, because it expired or its device was lost."""

HAND_ON_READY = Topic("access_grants.hand_on_ready")
"""A rider wants to give parcels to a colleague, who is sent one code for all of them."""
