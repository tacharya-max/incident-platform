import json
from datetime import UTC, datetime

import pytest

from core.events import EventType
from core.parsers import (
    ParseError,
    parse_alert,
    parse_deployment,
    parse_json_log,
    parse_metric,
    parse_plain_text_log,
)


def create_data(**overrides):
    data = {
        "timestamp": "2026-12-29T10:00:00Z",
        "service": "payments",
        "severity": "ERROR",
        "message": "Payment failed",
    }

    data.update(overrides)
    return data


def test_json_log():
    event = parse_json_log(json.dumps(create_data()))

    assert event.service == "payments"
    assert event.event_type == EventType.LOG
    assert event.severity == "ERROR"
    assert event.message == "Payment failed"
    assert event.event_time == datetime(2026, 12, 29, 10, tzinfo=UTC)


def test_json_log_with_level():
    data = create_data()
    data.pop("severity")
    data["level"] = "WARNING"

    event = parse_json_log(json.dumps(data))

    assert event.severity == "WARNING"


def test_plain_text_log():
    line = "2026-12-29T10:00:00Z orders ERROR Order failed"

    event = parse_plain_text_log(line)

    assert event.service == "orders"
    assert event.event_type == EventType.LOG
    assert event.severity == "ERROR"
    assert event.message == "Order failed"


def test_metric():
    data = create_data(
        message="CPU usage high",
        metadata={"metric_name": "cpu_usage", "value": 95},
    )

    event = parse_metric(json.dumps(data))

    assert event.event_type == EventType.METRIC
    assert event.metadata["value"] == 95


def test_alert():
    data = create_data(
        message="Connection pool full",
        metadata={"alert_code": "ERR_POOL_57"},
    )

    event = parse_alert(json.dumps(data))

    assert event.event_type == EventType.ALERT
    assert event.metadata["alert_code"] == "ERR_POOL_57"


def test_deployment():
    data = create_data(
        severity="INFO",
        message="New version deployed",
        metadata={"version": "2.3"},
    )

    event = parse_deployment(json.dumps(data))

    assert event.event_type == EventType.DEPLOYMENT
    assert event.metadata["version"] == "2.3"


def test_optional_fields():
    data = create_data(
        id="event-001",
        trace_id="trace-123",
        source="monitoring",
        environment="production",
        received_time="2026-12-29T10:01:00Z",
    )

    event = parse_json_log(json.dumps(data))

    assert event.id == "event-001"
    assert event.trace_id == "trace-123"
    assert event.source == "monitoring"
    assert event.environment == "production"
    assert event.received_time == datetime(2026, 12, 29, 10, 1, tzinfo=UTC)


@pytest.mark.parametrize(
    "parser",
    [parse_json_log, parse_metric, parse_alert, parse_deployment],
)
@pytest.mark.parametrize("line", ["", "{invalid}", "[]", "null"])
def test_invalid_json(parser, line):
    with pytest.raises(ParseError):
        parser(line)


@pytest.mark.parametrize(
    "field",
    ["timestamp", "service", "severity", "message"],
)
def test_missing_required_field(field):
    data = create_data()
    data.pop(field)

    with pytest.raises(ParseError, match=field):
        parse_json_log(json.dumps(data))


@pytest.mark.parametrize(
    "timestamp",
    ["invalid-date", "2026-12-29T10:00:00", 123],
)
def test_invalid_timestamp(timestamp):
    data = create_data(timestamp=timestamp)

    with pytest.raises(ParseError):
        parse_json_log(json.dumps(data))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("service", ""),
        ("message", 123),
        ("severity", ""),
        ("metadata", []),
        ("trace_id", 123),
    ],
)
def test_invalid_field_values(field, value):
    data = create_data(**{field: value})

    with pytest.raises(ParseError):
        parse_json_log(json.dumps(data))


@pytest.mark.parametrize(
    "line",
    ["", "invalid log", "2026-12-29T10:00:00Z orders ERROR"],
)
def test_invalid_plain_text_log(line):
    with pytest.raises(ParseError):
        parse_plain_text_log(line)


@pytest.mark.parametrize(
    "value",
    [None, "95", True, float("nan"), float("inf")],
)
def test_invalid_metric_value(value):
    data = create_data(metadata={"metric_name": "cpu_usage", "value": value})

    with pytest.raises(ParseError, match="Metric value"):
        parse_metric(json.dumps(data))


def test_missing_metric_name():
    data = create_data(metadata={"value": 95})

    with pytest.raises(ParseError, match="Metric name"):
        parse_metric(json.dumps(data))


@pytest.mark.parametrize("version", [None, "", 123])
def test_invalid_deployment_version(version):
    data = create_data(metadata={"version": version})

    with pytest.raises(ParseError, match="Deployment version"):
        parse_deployment(json.dumps(data))
