from datetime import datetime

from core.severity import normalize_severity


def validate_log(log):
    if not isinstance(log, dict):
        return False

    required_fields = ["timestamp", "service", "level", "message"]

    for field in required_fields:
        if not isinstance(log.get(field), str):
            return False

        if not log[field].strip():
            return False

    try:
        normalize_severity(log["level"])

        timestamp = datetime.fromisoformat(log["timestamp"])

        if timestamp.utcoffset() is None:
            return False

    except (TypeError, ValueError):
        return False

    return True
