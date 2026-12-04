def get_page(items: list[str], page: int, size: int) -> list[str]:
    """Return one page of items. The first page is page 1."""
    start = page * size  # BUG
    return items[start : start + size]
