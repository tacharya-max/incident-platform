from datetime import datetime


def validate_log(log):
    if not isinstance(log, dict):
        return False

    required_fields = [
        "timestamp", "service", "level", "message"
    ]

    for field in required_fields:
        if not isinstance(log.get(field), str):
            return False

        if not log[field].strip():
            return False

    if log["level"] not in ["INFO", "WARNING", "ERROR", "DEBUG", "CRITICAL"]:
        return False

    try:
        timestamp = datetime.fromisoformat(log["timestamp"])

        if timestamp.tzinfo is None:
            return False

    except ValueError:
        return False

    return True