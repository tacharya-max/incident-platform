from datetime import UTC, datetime, timedelta


def normalize_timestamp(value: datetime) -> datetime:
    """Convert a timezone-aware timestamp to UTC."""
    if value.utcoffset() is None:
        raise ValueError("Timestamp must include timezone information")

    return value.astimezone(UTC)


def calculate_time_difference(
    event_time: datetime,
    received_time: datetime,
) -> float:
    """Return the time difference in seconds."""
    event_time = normalize_timestamp(event_time)
    received_time = normalize_timestamp(received_time)

    return (received_time - event_time).total_seconds()


def has_suspicious_clock_skew(
    event_time: datetime,
    received_time: datetime,
    tolerance_seconds: int = 60,
) -> bool:
    """Detect events recorded unusually far in the future."""
    if tolerance_seconds < 0:
        raise ValueError("Tolerance cannot be negative")

    difference = calculate_time_difference(event_time, received_time)

    return difference < -tolerance_seconds


def correct_clock_offset(
    event_time: datetime,
    offset_seconds: float,
) -> datetime:
    """Correct a known service clock offset."""
    event_time = normalize_timestamp(event_time)

    return event_time - timedelta(seconds=offset_seconds)
