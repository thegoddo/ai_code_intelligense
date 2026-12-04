def average(numbers: list[float]) -> float:
    """Return the average, or 0 for an empty list."""
    total = 0.0
    for number in numbers:
        total += number
    return total / len(numbers)  # BUG
