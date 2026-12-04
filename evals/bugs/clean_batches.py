from collections.abc import Iterator


def split_batches(items: list[str], size: int) -> Iterator[list[str]]:
    """Yield the items in groups. The last group may be smaller."""
    if size < 1:
        raise ValueError("size must be at least 1")
    for start in range(0, len(items), size):
        yield items[start : start + size]
