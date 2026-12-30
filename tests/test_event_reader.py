import json
from functools import partial
from types import GeneratorType

import pytest

from core.event_reader import read_events
from core.parsers import (
    parse_log_with_clock_offsets,
    parse_plain_text_log,
)


def create_log(service="payments"):
    return json.dumps(
        {
            "timestamp": "2026-12-29T10:00:00Z",
            "service": service,
            "level": "ERROR",
            "message": "Service failed",
        }
    )


def test_valid_events(tmp_path):
    source = tmp_path / "events.jsonl"
    rejected = tmp_path / "rejected.jsonl"

    source.write_text(
        create_log() + "\n" + create_log("orders") + "\n",
        encoding="utf-8",
    )

    events = list(read_events(source, rejected))

    assert len(events) == 2
    assert events[0].service == "payments"
    assert events[1].service == "orders"
    assert rejected.read_text(encoding="utf-8") == ""


def test_invalid_event_does_not_stop_processing(tmp_path):
    source = tmp_path / "events.jsonl"
    rejected = tmp_path / "rejected.jsonl"

    source.write_text(
        create_log() + "\ninvalid json\n" + create_log("orders") + "\n",
        encoding="utf-8",
    )

    events = list(read_events(source, rejected))

    assert len(events) == 2
    assert events[1].service == "orders"

    record = json.loads(rejected.read_text(encoding="utf-8"))

    assert record["line_number"] == 2
    assert record["raw_data"] == "invalid json"
    assert record["reason"]


def test_generator_behavior(tmp_path):
    source = tmp_path / "events.jsonl"
    rejected = tmp_path / "rejected.jsonl"

    source.write_text(create_log(), encoding="utf-8")

    events = read_events(source, rejected)

    assert isinstance(events, GeneratorType)
    assert next(events).service == "payments"

    with pytest.raises(StopIteration):
        next(events)


def test_empty_file(tmp_path):
    source = tmp_path / "empty.jsonl"
    rejected = tmp_path / "rejected.jsonl"

    source.touch()

    assert list(read_events(source, rejected)) == []


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        list(
            read_events(
                tmp_path / "missing.jsonl",
                tmp_path / "rejected.jsonl",
            )
        )


def test_same_input_and_output(tmp_path):
    source = tmp_path / "events.jsonl"
    source.write_text(create_log(), encoding="utf-8")

    with pytest.raises(ValueError, match="must be different"):
        list(read_events(source, source))


def test_invalid_utf8(tmp_path):
    source = tmp_path / "events.jsonl"
    rejected = tmp_path / "rejected.jsonl"

    source.write_bytes(b"\xff\xfe\n" + create_log().encode("utf-8"))

    events = list(read_events(source, rejected))

    assert len(events) == 1

    record = json.loads(rejected.read_text(encoding="utf-8"))

    assert record["line_number"] == 1
    assert record["reason"]


def test_custom_parser(tmp_path):
    source = tmp_path / "events.txt"
    rejected = tmp_path / "rejected.jsonl"

    source.write_text(
        "2026-12-29T10:00:00Z orders ERROR Order failed",
        encoding="utf-8",
    )

    events = list(read_events(source, rejected, parse_plain_text_log))

    assert len(events) == 1
    assert events[0].service == "orders"


def test_rejected_records_are_preserved(tmp_path):
    source = tmp_path / "events.jsonl"
    rejected = tmp_path / "rejected.jsonl"

    source.write_text("invalid log\n", encoding="utf-8")

    list(read_events(source, rejected))
    list(read_events(source, rejected))

    records = rejected.read_text(encoding="utf-8").splitlines()

    assert len(records) == 2


def test_service_wise_clock_correction(tmp_path):
    source = tmp_path / "events.jsonl"
    rejected = tmp_path / "rejected.jsonl"

    source.write_text(
        "\n".join(
            [
                create_log("payments"),
                create_log("orders"),
                create_log("gateway"),
            ]
        ),
        encoding="utf-8",
    )

    offsets = {
        "payments": 180,
        "orders": -120,
    }

    parser = partial(
        parse_log_with_clock_offsets,
        clock_offsets=offsets,
    )

    events = list(read_events(source, rejected, parser))

    assert len(events) == 3

    assert events[0].event_time.isoformat() == ("2026-12-29T09:57:00+00:00")

    assert events[1].event_time.isoformat() == ("2026-12-29T10:02:00+00:00")

    assert events[2].event_time.isoformat() == ("2026-12-29T10:00:00+00:00")

    assert rejected.read_text(encoding="utf-8") == ""
