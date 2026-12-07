from datetime import UTC, datetime


def utc_now() -> datetime:
    """Current UTC time without timezone, as stored in the database."""
    return datetime.now(UTC).replace(tzinfo=None)
