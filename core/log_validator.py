from datetime import datetime

from core.severity import normalize_severity


def validate_log(log, *, numeric_format=None):
    if not isinstance(log, dict):
        return False

    required_fields = ["timestamp", "service", "message"]

    for field in required_fields:
        if not isinstance(log.get(field), str):
            return False

        if not log[field].strip():
            return False

    try:
        normalize_severity(
            log.get("level"),
            numeric_format=numeric_format,
        )

        timestamp = datetime.fromisoformat(log["timestamp"])

        if timestamp.utcoffset() is None:
            return False

    except (TypeError, ValueError):
        return False

    return True
