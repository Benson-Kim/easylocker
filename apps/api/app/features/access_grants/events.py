from app.shared.ports import Topic

CODE_READY = Topic("access_grants.code_ready")
"""A code waits to be sent to the party that holds it. Names the grant and never the code."""

GRANTS_NEEDED = Topic("access_grants.needed")
"""A parcel lost a grant it may still need, because it expired or its device was lost."""
