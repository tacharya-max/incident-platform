import json

import pytest

from core.log_validator import validate_log
from core.parsers import ParseError, parse_json_log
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
