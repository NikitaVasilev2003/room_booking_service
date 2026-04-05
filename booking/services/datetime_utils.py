from datetime import UTC, datetime


def as_utc(dt: datetime) -> datetime:
    """SQLite может вернуть naive datetime — трактуем как UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)
