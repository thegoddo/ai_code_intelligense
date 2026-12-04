def find_index(numbers: list[int], target: int) -> int | None:
    """Return the position of target in a sorted list, or None if it's missing."""
    low, high = 0, len(numbers) - 1
    while low <= high:
        middle = (low + high) // 2
        if numbers[middle] == target:
            return middle
        if numbers[middle] < target:
            low = middle + 1
        else:
            high = middle - 1
    return None
