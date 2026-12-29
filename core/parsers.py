import json
import math
from datetime import datetime
from typing import Any

from core.events import Event, EventType


class ParseError(ValueError):
    """Raised when incoming event data cannot be parsed."""


def parse_timestamp(value: str) -> datetime:
    if not isinstance(value, str):
        raise ParseError("Timestamp must be a string")

    try:
        return datetime.fromisoformat(value)
    except ValueError as error:
        raise ParseError(f"Invalid timestamp: {value}") from error


def parse_json(line: str) -> dict[str, Any]:
    try:
        data = json.loads(line)
    except (json.JSONDecodeError, TypeError) as error:
        raise ParseError("Invalid JSON event") from error

    if not isinstance(data, dict):
        raise ParseError("Event must be a JSON object")

    return data


def build_event(
    data: dict[str, Any],
    event_type: EventType,
    source: str,
    environment: str,
) -> Event:
    try:
        optional_fields = {}

        if "id" in data:
            optional_fields["id"] = data["id"]

        if "received_time" in data:
            optional_fields["received_time"] = parse_timestamp(data["received_time"])

        return Event(
            source=data.get("source", source),
            service=data["service"],
            event_type=event_type,
            environment=data.get("environment", environment),
            severity=data["severity"],
            event_time=parse_timestamp(data["timestamp"]),
            message=data["message"],
            trace_id=data.get("trace_id"),
            metadata=data.get("metadata", {}),
            **optional_fields,
        )

    except KeyError as error:
        raise ParseError(f"Missing required field: {error}") from error

    except (TypeError, ValueError) as error:
        raise ParseError(str(error)) from error


def parse_json_log(
    line: str,
    source: str = "simulator",
    environment: str = "development",
) -> Event:
    data = parse_json(line)

    if "severity" not in data and "level" in data:
        data["severity"] = data["level"]

    return build_event(data, EventType.LOG, source, environment)


def parse_plain_text_log(
    line: str,
    source: str = "simulator",
    environment: str = "development",
) -> Event:
    if not isinstance(line, str):
        raise ParseError("Plain text log must be a string")

    parts = line.strip().split(maxsplit=3)

    if len(parts) != 4:
        raise ParseError("Invalid plain text log format")

    timestamp, service, severity, message = parts

    data = {
        "timestamp": timestamp,
        "service": service,
        "severity": severity,
        "message": message,
    }

    return build_event(data, EventType.LOG, source, environment)


def parse_structured_event(
    line: str,
    event_type: EventType,
    source: str = "simulator",
    environment: str = "development",
) -> Event:
    return build_event(parse_json(line), event_type, source, environment)


def parse_metric(line: str) -> Event:
    event = parse_structured_event(line, EventType.METRIC)

    name = event.metadata.get("metric_name")
    value = event.metadata.get("value")

    if not isinstance(name, str) or not name.strip():
        raise ParseError("Metric name is required")

    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or (isinstance(value, float) and not math.isfinite(value))
    ):
        raise ParseError("Metric value must be a finite number")

    return event


def parse_alert(line: str) -> Event:
    return parse_structured_event(line, EventType.ALERT)


def parse_deployment(line: str) -> Event:
    event = parse_structured_event(line, EventType.DEPLOYMENT)

    version = event.metadata.get("version")

    if not isinstance(version, str) or not version.strip():
        raise ParseError("Deployment version is required")

    return event
