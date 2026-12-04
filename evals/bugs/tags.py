def add_tag(tag: str, tags: list[str] = []) -> list[str]:  # BUG
    """Add a tag to a list, or start a new list if none is given."""
    tags.append(tag)
    return tags
