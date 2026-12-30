from datetime import UTC, datetime, timedelta

import pytest

from core.incident_lifecycle import (
    execute_approved_repair,
    verify_recovery,
)
from core.incident_states import IncidentStatus
from core.incidents import Incident
from simulator.service_state import ServiceState


@pytest.fixture
def incident():
    incident = Incident(
        environment="development",
        started_at=datetime.now(UTC),
        first_service="payments",
    )

    incident.transition_to(
        IncidentStatus.INVESTIGATING,
        "Payment failures detected",
    )

    incident.transition_to(
        IncidentStatus.WAITING_APPROVAL,
        "Repair proposed",
    )

    return incident


@pytest.fixture
def service():
    return ServiceState(
        name="payments",
        running=False,
        version="2.3.0",
        previous_version="2.2.0",
        queue_size=50,
    )


def test_repair_without_approval(incident, service):
    with pytest.raises(PermissionError):
        execute_approved_repair(
            incident,
            service,
            "restart",
            approved=False,
        )

    assert service.restart_count == 0
    assert incident.status == IncidentStatus.WAITING_APPROVAL


@pytest.mark.parametrize("approval", [None, 1, "true"])
def test_invalid_approval(incident, service, approval):
    with pytest.raises(PermissionError):
        execute_approved_repair(
            incident,
            service,
            "restart",
            approved=approval,
        )

    assert service.restart_count == 0


@pytest.mark.parametrize(
    "action",
    ["restart", "rollback", "clear_queue", "add_capacity"],
)
def test_allowed_repair_actions(incident, service, action):
    result = execute_approved_repair(
        incident,
        service,
        action,
        approved=True,
        amount=50 if action == "add_capacity" else None,
    )

    assert result.action == action
    assert incident.status == IncidentStatus.CHECKING


def test_unsupported_action(incident, service):
    with pytest.raises(ValueError):
        execute_approved_repair(
            incident,
            service,
            "delete_service",
            approved=True,
        )

    assert incident.status == IncidentStatus.WAITING_APPROVAL


def test_wrong_service(incident):
    service = ServiceState(name="orders")

    with pytest.raises(ValueError):
        execute_approved_repair(
            incident,
            service,
            "restart",
            approved=True,
        )

    assert service.restart_count == 0


def test_repair_failure(incident, service):
    service.previous_version = None

    with pytest.raises(ValueError):
        execute_approved_repair(
            incident,
            service,
            "rollback",
            approved=True,
        )

    assert incident.status == IncidentStatus.WITH_PERSON


def test_successful_recovery(incident, service):
    execute_approved_repair(
        incident,
        service,
        "restart",
        approved=True,
    )

    # Simulate fresh post-repair metrics
    service.error_rate = 1
    service.response_time_ms = 200

    result = verify_recovery(
        incident,
        service,
        observed_at=datetime.now(UTC),
    )

    assert result.healthy is True
    assert incident.status == IncidentStatus.RECOVERED


def test_failed_recovery(incident, service):
    service.error_rate = 25

    execute_approved_repair(
        incident,
        service,
        "restart",
        approved=True,
    )

    result = verify_recovery(
        incident,
        service,
        observed_at=datetime.now(UTC),
    )

    assert result.healthy is False
    assert incident.status == IncidentStatus.INVESTIGATING


@pytest.mark.parametrize(
    "metric_time",
    ["missing", "old", "future", "naive"],
)
def test_invalid_metric_timestamp(
    incident,
    service,
    metric_time,
):
    execute_approved_repair(
        incident,
        service,
        "restart",
        approved=True,
    )

    timestamps = {
        "missing": None,
        "old": datetime.now(UTC) - timedelta(minutes=10),
        "future": datetime.now(UTC) + timedelta(minutes=10),
        "naive": datetime.now(UTC).replace(tzinfo=None),
    }

    result = verify_recovery(
        incident,
        service,
        observed_at=timestamps[metric_time],
    )

    assert result is None
    assert incident.status == IncidentStatus.WITH_PERSON


def test_invalid_health_metrics(incident, service):
    execute_approved_repair(
        incident,
        service,
        "restart",
        approved=True,
    )

    service.error_rate = float("nan")

    result = verify_recovery(
        incident,
        service,
        observed_at=datetime.now(UTC),
    )

    assert result is None
    assert incident.status == IncidentStatus.WITH_PERSON


def test_health_check_before_repair(incident, service):
    with pytest.raises(ValueError):
        verify_recovery(
            incident,
            service,
            observed_at=datetime.now(UTC),
        )


def test_duplicate_repair_execution(incident, service):
    execute_approved_repair(
        incident,
        service,
        "restart",
        approved=True,
    )

    with pytest.raises(ValueError):
        execute_approved_repair(
            incident,
            service,
            "restart",
            approved=True,
        )

    assert service.restart_count == 1


def test_complete_incident_lifecycle(incident, service):
    execute_approved_repair(
        incident,
        service,
        "restart",
        approved=True,
    )

    service.error_rate = 0
    service.response_time_ms = 100

    verify_recovery(
        incident,
        service,
        observed_at=datetime.now(UTC),
    )

    incident.transition_to(
        IncidentStatus.CLOSED,
        "Recovery verified and incident reviewed",
    )

    assert incident.status == IncidentStatus.CLOSED

    assert [change.new_status for change in incident.status_history] == [
        IncidentStatus.INVESTIGATING,
        IncidentStatus.WAITING_APPROVAL,
        IncidentStatus.REPAIRING,
        IncidentStatus.CHECKING,
        IncidentStatus.RECOVERED,
        IncidentStatus.CLOSED,
    ]

    assert all(change.reason for change in incident.status_history)


def test_logs_to_incident_recovery():
    from core.correlation import correlate_events
    from core.parsers import parse_plain_text_log

    events = []

    services = [
        ("payments", 40, "10:00:00"),
        ("orders", 15, "10:01:00"),
        ("gateway", 8, "10:02:00"),
    ]

    for service_name, count, time in services:
        for index in range(count):
            event = parse_plain_text_log(
                f"2026-12-29T{time}Z {service_name} ERROR Request {index} failed"
            )

            events.append(event)

    incidents = correlate_events(events)

    assert len(events) == 63
    assert len(incidents) == 1

    incident = incidents[0]

    assert len(incident.events) == 63
    assert len(incident.join_reasons) == 63
    assert incident.first_service == "payments"

    service = ServiceState(
        name="payments",
        running=False,
        error_rate=25,
        response_time_ms=1500,
    )

    incident.transition_to(
        IncidentStatus.INVESTIGATING,
        "Payments identified as possible first failing service",
    )

    incident.transition_to(
        IncidentStatus.WAITING_APPROVAL,
        "Payments restart proposed",
    )

    execute_approved_repair(
        incident,
        service,
        "restart",
        approved=True,
    )

    assert incident.status == IncidentStatus.CHECKING

    # Simulate fresh healthy metrics
    service.error_rate = 1
    service.response_time_ms = 200

    result = verify_recovery(
        incident,
        service,
        observed_at=datetime.now(UTC),
    )

    assert result.healthy is True
    assert incident.status == IncidentStatus.RECOVERED

    incident.transition_to(
        IncidentStatus.CLOSED,
        "Simulated recovery verified",
    )

    assert incident.status == IncidentStatus.CLOSED
