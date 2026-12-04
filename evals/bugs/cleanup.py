def remove_expired(sessions: dict[str, int], now: int) -> None:
    """Delete every session whose expiry time has passed."""
    for key, expires_at in sessions.items():
        if expires_at <= now:
            del sessions[key]  # BUG
