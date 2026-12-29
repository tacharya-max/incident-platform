import pytest

from core.log_validator import validate_log
from simulator.generate_logs import generate_log


def test_valid_log():
    log = generate_log("payments", "INFO", "Payment successful")
    assert validate_log(log) is True


def test_missing_field():
    log = generate_log("payments", "INFO", "Payment successful")
    del log["timestamp"]
    assert validate_log(log) is False


@pytest.mark.parametrize(
    "field, value",
    [
        ("service", ""),
        ("level", "INVALID"),
        ("timestamp", "invalid-date"),
        ("timestamp", "2026-12-28T12:00:00"),
        ("message", 123),
        ("message", "   "),
    ],
)
def test_invalid_fields(field, value):
    log = generate_log("payments", "INFO", "Payment successful")
    log[field] = value
    assert validate_log(log) is False


def test_invalid_log_type():
    assert validate_log(None) is False
