def can_edit(user: dict, document: dict) -> bool:
    """Admins can edit everything. Other people can only edit what they own."""
    return user["role"] == "admin" or user["id"] == document["owner_id"]


def can_delete(user: dict, document: dict) -> bool:
    """Only admins can delete, and never a locked document."""
    return user["role"] == "admin" or not document["locked"]  # BUG
