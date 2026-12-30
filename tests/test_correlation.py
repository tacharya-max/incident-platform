import pytest

from core.correlation import correlate_events
from core.parsers import parse_plain_text_log


def create_event(
    service="payments",
    message="Payment failed",
    minute=0,
    severity="ERROR",
    trace_id=None,
    environment="development",
):
    event = parse_plain_text_log(
        f"2026-12-29T10:{minute:02d}:00Z {service} {severity} {message}",
        environment=environment,
    )
    event.trace_id = trace_id
    return event


def test_empty_events():
    assert correlate_events([]) == []


@pytest.mark.parametrize("window", [0, -1])
def test_invalid_time_window(window):
    with pytest.raises(ValueError):
        correlate_events([], window_minutes=window)


def test_same_fingerprint():
    events = [
        create_event(message="Payment failed for user 101"),
        create_event(message="Payment failed for user 205", minute=1),
    ]

    incidents = correlate_events(events)

    assert len(incidents) == 1
    assert len(incidents[0].events) == 2
    assert incidents[0].join_reasons[events[1].id] == "Same fingerprint"


def test_same_trace_id():
    events = [
        create_event(trace_id="req-101"),
        create_event(
            service="email",
            message="Email failed",
            minute=1,
            trace_id="req-101",
        ),
    ]

    incidents = correlate_events(events)

    assert len(incidents) == 1
    assert incidents[0].join_reasons[events[1].id] == "Same trace ID"


def test_same_service():
    events = [
        create_event(message="Connection pool full"),
        create_event(message="Database timeout", minute=1),
    ]

    incidents = correlate_events(events)

    assert len(incidents) == 1
    assert incidents[0].join_reasons[events[1].id] == "Same service within time window"


def test_service_dependency():
    events = [
        create_event(),
        create_event(service="orders", message="Order failed", minute=1),
        create_event(service="gateway", message="Request failed", minute=2),
    ]

    incidents = correlate_events(events)

    assert len(incidents) == 1
    assert len(incidents[0].events) == 3
    assert incidents[0].first_service == "payments"


def test_unrelated_services():
    events = [
        create_event(),
        create_event(service="email", message="Email failed", minute=1),
    ]

    assert len(correlate_events(events)) == 2


def test_outside_time_window():
    events = [
        create_event(),
        create_event(minute=6),
    ]

    assert len(correlate_events(events)) == 2


def test_time_window_boundary():
    events = [
        create_event(),
        create_event(minute=5),
    ]

    assert len(correlate_events(events)) == 1


def test_duplicate_event():
    event = create_event()

    incidents = correlate_events([event, event])

    assert len(incidents) == 1
    assert len(incidents[0].events) == 1


def test_different_environments():
    events = [
        create_event(environment="production"),
        create_event(environment="development", minute=1),
    ]

    assert len(correlate_events(events)) == 2


@pytest.mark.parametrize("severity", ["INFO", "DEBUG", "WARNING"])
def test_normal_logs_do_not_create_incidents(severity):
    event = create_event(severity=severity)

    assert correlate_events([event]) == []


def test_unordered_events():
    events = [
        create_event(),
        create_event(service="orders", message="Order failed", minute=1),
        create_event(service="gateway", message="Request failed", minute=2),
    ]

    ordered = correlate_events(events)
    unordered = correlate_events(reversed(events))

    assert len(ordered) == len(unordered) == 1
    assert ordered[0].join_reasons == unordered[0].join_reasons
    assert ordered[0].first_service == unordered[0].first_service
    assert ordered[0].started_at == unordered[0].started_at


def test_first_failing_service_with_database():
    events = [
        create_event(),
        create_event(service="orders", message="Order failed", minute=1),
        create_event(service="database", message="Disk full", minute=2),
    ]

    incidents = correlate_events(events)

    assert len(incidents) == 1
    assert incidents[0].first_service == "database"


def test_multiple_failing_candidates():
    events = [
        create_event(trace_id="req-101"),
        create_event(
            service="email",
            message="Email failed",
            minute=1,
            trace_id="req-101",
        ),
    ]

    incidents = correlate_events(events)

    assert len(incidents) == 1
    assert incidents[0].first_service is None


def test_strongest_matching_rule():
    events = [
        create_event(trace_id="req-101"),
        create_event(
            service="email",
            message="Email delivery failed",
            minute=1,
        ),
        create_event(
            service="email",
            message="Email delivery failed",
            minute=2,
            trace_id="req-101",
        ),
    ]

    incidents = correlate_events(events)

    assert len(incidents) == 2
    assert len(incidents[0].events) == 1
    assert len(incidents[1].events) == 2
    assert incidents[1].join_reasons[events[2].id] == "Same fingerprint"


def test_group_63_events():
    events = [create_event(message=f"Payment failed for user {i}") for i in range(40)]

    events.extend(
        create_event(
            service="orders",
            message=f"Order failed for user {i}",
            minute=1,
        )
        for i in range(15)
    )

    events.extend(
        create_event(
            service="gateway",
            message=f"Request failed for user {i}",
            minute=2,
        )
        for i in range(8)
    )

    incidents = correlate_events(events)

    assert len(incidents) == 1
    assert len(incidents[0].events) == 63
    assert len(incidents[0].join_reasons) == 63
    assert incidents[0].first_service == "payments"


def test_warning_alert_creates_incident():
    from core.events import EventType

    event = create_event(severity="WARNING")
    event.event_type = EventType.ALERT

    incidents = correlate_events([event])

    assert len(incidents) == 1
    assert incidents[0].first_service is None


def test_incident_rejects_different_environment():
    incident = correlate_events([create_event()])[0]
    event = create_event(environment="production")

    with pytest.raises(ValueError):
        incident.add_event(event, "Test reason")


def test_incident_requires_join_reason():
    incident = correlate_events([create_event()])[0]
    event = create_event(minute=1)

    with pytest.raises(ValueError):
        incident.add_event(event, "")


def test_fixed_vs_growing_window():
    events = [create_event(minute=minute) for minute in [0, 4, 8, 12, 16]]

    fixed = correlate_events(events, window_mode="fixed")
    growing = correlate_events(events, window_mode="growing")

    assert len(fixed) == 3
    assert len(growing) == 1
    assert len(growing[0].events) == 5


def test_growing_window_breaks_after_gap():
    events = [create_event(minute=minute) for minute in [0, 4, 10]]

    incidents = correlate_events(
        events,
        window_mode="growing",
    )

    assert len(incidents) == 2


def test_growing_window_max_duration():
    events = [create_event(minute=minute) for minute in range(0, 41, 5)]

    incidents = correlate_events(
        events,
        window_mode="growing",
        max_duration_minutes=30,
    )

    assert len(incidents) == 2
    assert len(incidents[0].events) == 7
    assert len(incidents[1].events) == 2


def test_growing_window_unrelated_services():
    events = [
        create_event(service="payments", minute=0),
        create_event(service="email", minute=4),
    ]

    incidents = correlate_events(
        events,
        window_mode="growing",
    )

    assert len(incidents) == 2


def test_growing_window_different_environments():
    events = [
        create_event(environment="production"),
        create_event(environment="development", minute=4),
    ]

    incidents = correlate_events(
        events,
        window_mode="growing",
    )

    assert len(incidents) == 2


def test_growing_window_unordered_events():
    events = [create_event(minute=minute) for minute in [0, 4, 8, 12]]

    ordered = correlate_events(
        events,
        window_mode="growing",
    )

    unordered = correlate_events(
        reversed(events),
        window_mode="growing",
    )

    assert len(ordered) == len(unordered) == 1
    assert ordered[0].join_reasons == unordered[0].join_reasons


@pytest.mark.parametrize("mode", ["unknown", "", None])
def test_invalid_window_mode(mode):
    with pytest.raises(ValueError):
        correlate_events([], window_mode=mode)


@pytest.mark.parametrize("duration", [0, -1, True, 2.5])
def test_invalid_max_duration(duration):
    with pytest.raises(ValueError):
        correlate_events(
            [],
            window_mode="growing",
            max_duration_minutes=duration,
        )


def test_max_duration_smaller_than_window():
    with pytest.raises(ValueError):
        correlate_events(
            [],
            window_minutes=5,
            window_mode="growing",
            max_duration_minutes=3,
        )
