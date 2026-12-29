from datetime import UTC, datetime
from uuid import UUID

import pytest

from core.events import Event, EventType


def create_event(**overrides):
    data = {
        "source": "simulator",
        "service": "payments",
        "event_type": EventType.LOG,
        "environment": "development",
        "severity": "ERROR",
        "event_time": datetime.now(UTC),
        "message": "Payment failed",
    }

    data.update(overrides)
    return Event(**data)


def test_valid_event():
    event = create_event()

    assert event.service == "payments"
    assert event.event_type == EventType.LOG
    assert event.severity == "ERROR"
    assert event.message == "Payment failed"


def test_event_id_generation():
    first = create_event()
    second = create_event()

    assert UUID(first.id).version == 4
    assert first.id != second.id


def test_received_time():
    before = datetime.now(UTC)
    event = create_event()
    after = datetime.now(UTC)

    assert before <= event.received_time <= after
    assert event.received_time.tzinfo == UTC


@pytest.mark.parametrize("event_type", list(EventType))
def test_supported_event_types(event_type):
    event = create_event(event_type=event_type)

    assert event.event_type == event_type


@pytest.mark.parametrize(
    "field",
    ["id", "source", "service", "environment", "severity", "message"],
)
def test_empty_required_fields(field):
    with pytest.raises(ValueError, match=field):
        create_event(**{field: "   "})


@pytest.mark.parametrize(
    "field",
    ["id", "source", "service", "environment", "severity", "message"],
)
def test_invalid_field_types(field):
    with pytest.raises(TypeError, match=field):
        create_event(**{field: 123})


def test_invalid_event_type():
    with pytest.raises(TypeError, match="Invalid event type"):
        create_event(event_type="unknown")


@pytest.mark.parametrize("field", ["event_time", "received_time"])
def test_timestamp_without_timezone(field):
    with pytest.raises(ValueError, match="timezone"):
        create_event(**{field: datetime(2026, 12, 29, 10, 0)})


@pytest.mark.parametrize("field", ["event_time", "received_time"])
def test_invalid_timestamp_type(field):
    with pytest.raises(TypeError, match=field):
        create_event(**{field: "invalid-date"})


@pytest.mark.parametrize("field", ["trace_id", "fingerprint"])
def test_empty_optional_fields(field):
    with pytest.raises(ValueError, match=field):
        create_event(**{field: ""})


@pytest.mark.parametrize("field", ["trace_id", "fingerprint"])
def test_invalid_optional_field_types(field):
    with pytest.raises(TypeError, match=field):
        create_event(**{field: 123})


def test_optional_fields():
    event = create_event()

    assert event.trace_id is None
    assert event.fingerprint is not None
    assert len(event.fingerprint) == 64
    assert event.metadata == {}


def test_invalid_metadata():
    with pytest.raises(TypeError, match="metadata"):
        create_event(metadata=[])


def test_metadata_isolation():
    first = create_event()
    second = create_event()

    first.metadata["error_code"] = "ERR_101"

    assert second.metadata == {}
