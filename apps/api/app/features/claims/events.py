from app.shared.ports import Topic

CLAIM_PAYABLE = Topic("claims.payable")
"""Something of it is to be paid. Its subject is the claim. Ask payable_now() for what is left, and
again in the moment the money is sent."""
