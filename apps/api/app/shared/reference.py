import hashlib

ALPHABET = "23456789ABCDEFGHJKMNPQRSTVWXYZ"
GROUP = 4
LENGTH = 8


def reference_for(request_id: str) -> str:
    """What a person quotes to support, such as "E9TR 4K7M". The same request id always gives the
    same reference, so every log line of a request and of the messages it caused carries it."""
    number = int.from_bytes(hashlib.sha256(request_id.encode()).digest(), "big")
    letters = []
    for _ in range(LENGTH):
        number, index = divmod(number, len(ALPHABET))
        letters.append(ALPHABET[index])
    return f"{''.join(letters[:GROUP])} {''.join(letters[GROUP:])}"
