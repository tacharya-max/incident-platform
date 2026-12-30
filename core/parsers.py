import json
import math
from datetime import datetime
from typing import Any

from core.events import Event, EventType
from core.severity import normalize_severity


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
    *,
    clock_offset_seconds: float = 0,
    numeric_format: str | None = None,
) -> Event:
    try:
        optional_fields = {}

        if "id" in data:
            optional_fields["id"] = data["id"]

        if "received_time" in data:
            optional_fields["received_time"] = parse_timestamp(data["received_time"])

        severity = data["severity"]

        if type(severity) is int:
            severity = normalize_severity(
                severity,
                numeric_format=numeric_format,
            )

        return Event(
            source=data.get("source", source),
            service=data["service"],
            event_type=event_type,
            environment=data.get("environment", environment),
            severity=severity,
            event_time=parse_timestamp(data["timestamp"]),
            message=data["message"],
            trace_id=data.get("trace_id"),
            metadata=data.get("metadata", {}),
            clock_offset_seconds=clock_offset_seconds,
            **optional_fields,
        )

    except KeyError as error:
        raise ParseError(f"Missing required field: {error}") from error

    except (TypeError, ValueError, OverflowError) as error:
        raise ParseError(str(error)) from error


def parse_json_log(
    line: str,
    source: str = "simulator",
    environment: str = "development",
    *,
    clock_offset_seconds: float = 0,
    numeric_format: str | None = None,
) -> Event:
    data = parse_json(line)

    if "severity" not in data and "level" in data:
        data["severity"] = data["level"]

    return build_event(
        data,
        EventType.LOG,
        source,
        environment,
        clock_offset_seconds=clock_offset_seconds,
        numeric_format=numeric_format,
    )


def parse_plain_text_log(
    line: str,
    source: str = "simulator",
    environment: str = "development",
    *,
    clock_offset_seconds: float = 0,
    numeric_format: str | None = None,
) -> Event:
    if not isinstance(line, str):
        raise ParseError("Plain text log must be a string")

    parts = line.strip().split(maxsplit=3)

    if len(parts) != 4:
        raise ParseError("Invalid plain text log format")

    timestamp, service, severity, message = parts

    if severity.isascii() and severity.isdecimal():
        try:
            severity = int(severity)
        except ValueError as error:
            raise ParseError("Invalid numeric severity") from error

    data = {
        "timestamp": timestamp,
        "service": service,
        "severity": severity,
        "message": message,
    }

    return build_event(
        data,
        EventType.LOG,
        source,
        environment,
        clock_offset_seconds=clock_offset_seconds,
        numeric_format=numeric_format,
    )


def parse_structured_event(
    line: str,
    event_type: EventType,
    source: str = "simulator",
    environment: str = "development",
    *,
    clock_offset_seconds: float = 0,
    numeric_format: str | None = None,
) -> Event:
    return build_event(
        parse_json(line),
        event_type,
        source,
        environment,
        clock_offset_seconds=clock_offset_seconds,
        numeric_format=numeric_format,
    )


def parse_metric(
    line: str,
    *,
    clock_offset_seconds: float = 0,
    numeric_format: str | None = None,
) -> Event:
    event = parse_structured_event(
        line,
        EventType.METRIC,
        clock_offset_seconds=clock_offset_seconds,
        numeric_format=numeric_format,
    )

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


def parse_alert(
    line: str,
    *,
    clock_offset_seconds: float = 0,
    numeric_format: str | None = None,
) -> Event:
    return parse_structured_event(
        line,
        EventType.ALERT,
        clock_offset_seconds=clock_offset_seconds,
        numeric_format=numeric_format,
    )


def parse_deployment(
    line: str,
    *,
    clock_offset_seconds: float = 0,
    numeric_format: str | None = None,
) -> Event:
    event = parse_structured_event(
        line,
        EventType.DEPLOYMENT,
        clock_offset_seconds=clock_offset_seconds,
        numeric_format=numeric_format,
    )

    version = event.metadata.get("version")

    if not isinstance(version, str) or not version.strip():
        raise ParseError("Deployment version is required")

    return event


def parse_log_with_clock_offsets(
    line: str,
    clock_offsets: dict[str, float],
    *,
    source: str = "simulator",
    environment: str = "development",
    numeric_format: str | None = None,
) -> Event:
    data = parse_json(line)

    service = data.get("service")

    if not isinstance(service, str) or not service.strip():
        raise ParseError("Invalid service name")

    if "severity" not in data and "level" in data:
        data["severity"] = data["level"]

    offset = clock_offsets.get(service, 0)

    return build_event(
        data,
        EventType.LOG,
        source,
        environment,
        clock_offset_seconds=offset,
        numeric_format=numeric_format,
    )
