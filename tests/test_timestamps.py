from datetime import UTC, datetime

import pytest

from core.parsers import ParseError, parse_json_log
from core.timestamps import (
    calculate_time_difference,
    correct_clock_offset,
    has_suspicious_clock_skew,
    normalize_timestamp,
)


@pytest.mark.parametrize(
    "timestamp",
    [
        "2026-12-29T15:30:00+05:30",
        "2026-12-29T05:00:00-05:00",
        "2026-12-29T10:00:00Z",
    ],
)
def test_normalize_timestamp(timestamp):
    result = normalize_timestamp(datetime.fromisoformat(timestamp))

    assert result == datetime(2026, 12, 29, 10, tzinfo=UTC)
    assert result.tzinfo == UTC


def test_timestamp_without_timezone():
    timestamp = datetime.fromisoformat("2026-12-29T10:00:00")

    with pytest.raises(ValueError, match="timezone"):
        normalize_timestamp(timestamp)


def test_time_difference():
    event_time = datetime.fromisoformat("2026-12-29T10:00:00Z")
    received_time = datetime.fromisoformat("2026-12-29T10:00:05Z")

    assert calculate_time_difference(event_time, received_time) == 5


@pytest.mark.parametrize(
    ("timestamp", "expected"),
    [
        ("2026-12-29T10:03:00Z", True),
        ("2026-12-29T10:00:30Z", False),
        ("2026-12-29T10:01:00Z", False),
        ("2026-12-29T09:50:00Z", False),
    ],
)
def test_clock_skew_detection(timestamp, expected):
    event_time = datetime.fromisoformat(timestamp)
    received_time = datetime.fromisoformat("2026-12-29T10:00:00Z")

    assert has_suspicious_clock_skew(event_time, received_time) is expected


@pytest.mark.parametrize(
    ("timestamp", "offset"),
    [
        ("2026-12-29T10:03:00Z", 180),
        ("2026-12-29T09:57:00Z", -180),
        ("2026-12-29T10:00:00Z", 0),
    ],
)
def test_clock_offset_correction(timestamp, offset):
    result = correct_clock_offset(datetime.fromisoformat(timestamp), offset)

    assert result == datetime(2026, 12, 29, 10, tzinfo=UTC)


def test_invalid_tolerance():
    timestamp = datetime.now(UTC)

    with pytest.raises(ValueError, match="Tolerance"):
        has_suspicious_clock_skew(timestamp, timestamp, -1)


def test_parser_timestamp_normalization():
    event = parse_json_log(
        """
        {
            "service": "payments",
            "level": "ERROR",
            "message": "Payment failed",
            "timestamp": "2026-12-29T15:30:00+05:30",
            "received_time": "2026-12-29T15:31:00+05:30"
        }
        """
    )

    assert event.event_time == datetime(2026, 12, 29, 10, tzinfo=UTC)

    assert event.received_time == datetime(2026, 12, 29, 10, 1, tzinfo=UTC)

    assert event.event_time.tzinfo == UTC
    assert event.received_time.tzinfo == UTC

    assert event.original_event_time.isoformat() == ("2026-12-29T15:30:00+05:30")


def create_clock_test_log(**overrides):
    import json

    data = {
        "service": "payments",
        "severity": "ERROR",
        "timestamp": "2026-12-30T10:03:00Z",
        "received_time": "2026-12-30T10:00:02Z",
        "message": "Payment failed",
    }

    data.update(overrides)

    return json.dumps(data)


def test_parser_corrects_positive_offset():
    event = parse_json_log(
        create_clock_test_log(),
        clock_offset_seconds=180,
    )

    assert event.event_time.isoformat() == ("2026-12-30T10:00:00+00:00")
    assert event.original_event_time.isoformat() == ("2026-12-30T10:03:00+00:00")
    assert event.clock_skew_detected is True


def test_parser_corrects_negative_offset():
    event = parse_json_log(
        create_clock_test_log(timestamp="2026-12-30T09:57:00Z"),
        clock_offset_seconds=-180,
    )

    assert event.event_time.isoformat() == ("2026-12-30T10:00:00+00:00")


def test_suspicious_timestamp_without_known_offset():
    event = parse_json_log(create_clock_test_log())

    assert event.clock_skew_detected is True
    assert event.event_time == event.original_event_time


def test_late_event_is_not_clock_skew():
    event = parse_json_log(create_clock_test_log(timestamp="2026-12-30T09:50:00Z"))

    assert event.clock_skew_detected is False
    assert event.event_time == event.original_event_time


def test_untrusted_clock_offset_is_ignored():
    event = parse_json_log(
        create_clock_test_log(clock_offset_seconds=999),
        clock_offset_seconds=180,
    )

    assert event.clock_offset_seconds == 180
    assert event.event_time.isoformat() == ("2026-12-30T10:00:00+00:00")


@pytest.mark.parametrize(
    "offset",
    [None, "180", True, float("nan"), float("inf")],
)
def test_invalid_clock_offset(offset):
    with pytest.raises(ParseError, match="Clock offset"):
        parse_json_log(
            create_clock_test_log(),
            clock_offset_seconds=offset,
        )
