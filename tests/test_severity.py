import json

import pytest

from core.log_validator import validate_log
from core.parsers import (
    ParseError,
    parse_alert,
    parse_deployment,
    parse_json_log,
    parse_log_with_clock_offsets,
    parse_metric,
    parse_plain_text_log,
)
from core.severity import normalize_severity


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("debug", "DEBUG"),
        ("info", "INFO"),
        ("information", "INFO"),
        ("warn", "WARNING"),
        ("warning", "WARNING"),
        ("err", "ERROR"),
        ("error", "ERROR"),
        ("fatal", "CRITICAL"),
        ("critical", "CRITICAL"),
        (" ERROR ", "ERROR"),
    ],
)
def test_normalize_severity(value, expected):
    assert normalize_severity(value) == expected


@pytest.mark.parametrize("value", ["XYZ", "", "   "])
def test_unknown_severity(value):
    with pytest.raises(ValueError):
        normalize_severity(value)


@pytest.mark.parametrize("value", [None, 123, True])
def test_invalid_severity_type(value):
    with pytest.raises(TypeError):
        normalize_severity(value)


def test_parser_severity_normalization():
    data = {
        "timestamp": "2026-12-29T10:00:00Z",
        "service": "payments",
        "level": "err",
        "message": "Payment failed",
    }

    event = parse_json_log(json.dumps(data))

    assert event.severity == "ERROR"


def test_parser_rejects_unknown_severity():
    data = {
        "timestamp": "2026-12-29T10:00:00Z",
        "service": "payments",
        "level": "XYZ",
        "message": "Payment failed",
    }

    with pytest.raises(ParseError):
        parse_json_log(json.dumps(data))


def test_validator_accepts_severity_alias():
    data = {
        "timestamp": "2026-12-29T10:00:00Z",
        "service": "payments",
        "level": "warn",
        "message": "Payment slow",
    }

    assert validate_log(data) is True


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0, "CRITICAL"),
        (1, "CRITICAL"),
        (2, "CRITICAL"),
        (3, "ERROR"),
        (4, "WARNING"),
        (5, "INFO"),
        (6, "INFO"),
        (7, "DEBUG"),
    ],
)
def test_syslog_severity_mapping(value, expected):
    assert normalize_severity(value, numeric_format="syslog") == expected


@pytest.mark.parametrize("value", [-1, 8, 100])
def test_invalid_syslog_severity(value):
    with pytest.raises(ValueError):
        normalize_severity(value, numeric_format="syslog")


@pytest.mark.parametrize("numeric_format", [None, "unknown"])
def test_unsupported_numeric_format(numeric_format):
    with pytest.raises(TypeError):
        normalize_severity(4, numeric_format=numeric_format)


@pytest.mark.parametrize("value", [True, False, 4.5, None])
def test_invalid_numeric_severity_type(value):
    with pytest.raises(TypeError):
        normalize_severity(value, numeric_format="syslog")


def create_numeric_log(**overrides):
    data = {
        "timestamp": "2026-12-30T10:03:00Z",
        "service": "payments",
        "severity": 4,
        "message": "Payment service slow",
        "metadata": {
            "metric_name": "cpu_usage",
            "value": 95,
            "version": "2.3.0",
        },
    }

    data.update(overrides)

    return json.dumps(data)


@pytest.mark.parametrize(
    "parser",
    [
        parse_json_log,
        parse_metric,
        parse_alert,
        parse_deployment,
    ],
)
def test_parser_accepts_numeric_severity(parser):
    event = parser(
        create_numeric_log(),
        numeric_format="syslog",
    )

    assert event.severity == "WARNING"


def test_plain_text_numeric_severity():
    event = parse_plain_text_log(
        "2026-12-30T10:00:00Z payments 4 Payment slow",
        numeric_format="syslog",
    )

    assert event.severity == "WARNING"


def test_parser_rejects_untrusted_numeric_format():
    with pytest.raises(ParseError):
        parse_json_log(create_numeric_log(numeric_format="syslog"))


def test_numeric_severity_with_clock_correction():
    event = parse_log_with_clock_offsets(
        create_numeric_log(),
        {"payments": 180},
        numeric_format="syslog",
    )

    assert event.severity == "WARNING"
    assert event.event_time.isoformat() == ("2026-12-30T10:00:00+00:00")


def test_validator_numeric_severity():
    data = json.loads(create_numeric_log())
    data["level"] = 4

    assert validate_log(data, numeric_format="syslog") is True
    assert validate_log(data) is False
