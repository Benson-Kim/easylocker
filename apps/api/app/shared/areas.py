def area_key(name: str) -> str:
    """Two spellings of an area that differ only in case or spacing are the same area."""
    return " ".join(name.split()).casefold()
