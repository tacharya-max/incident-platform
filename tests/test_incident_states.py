from datetime import UTC, datetime

import pytest

from core.incident_states import IncidentStatus
from core.incidents import Incident


@pytest.fixture
def incident():
    return Incident(
        environment="development",
        started_at=datetime.now(UTC),
    )


def test_initial_status(incident):
    assert incident.status == IncidentStatus.OPEN
    assert incident.status_history == []


def test_valid_transition(incident):
    incident.transition_to(
        IncidentStatus.INVESTIGATING,
        "Investigating errors",
    )

    assert incident.status == IncidentStatus.INVESTIGATING


def test_complete_incident_lifecycle(incident):
    states = [
        IncidentStatus.INVESTIGATING,
        IncidentStatus.WAITING_APPROVAL,
        IncidentStatus.REPAIRING,
        IncidentStatus.CHECKING,
        IncidentStatus.RECOVERED,
        IncidentStatus.CLOSED,
    ]

    for status in states:
        incident.transition_to(status, f"Moving to {status}")

    assert incident.status == IncidentStatus.CLOSED
    assert len(incident.status_history) == 6


@pytest.mark.parametrize(
    "status",
    [
        IncidentStatus.REPAIRING,
        IncidentStatus.RECOVERED,
        IncidentStatus.CLOSED,
        IncidentStatus.OPEN,
    ],
)
def test_invalid_transition(incident, status):
    with pytest.raises(ValueError, match="Invalid transition"):
        incident.transition_to(status, "Invalid change")

    assert incident.status == IncidentStatus.OPEN
    assert incident.status_history == []


@pytest.mark.parametrize("reason", ["", "   ", None, 123])
def test_invalid_reason(incident, reason):
    with pytest.raises(ValueError, match="reason is required"):
        incident.transition_to(
            IncidentStatus.INVESTIGATING,
            reason,
        )

    assert incident.status == IncidentStatus.OPEN
    assert incident.status_history == []


def test_invalid_status_type(incident):
    with pytest.raises(TypeError):
        incident.transition_to("invalid", "Testing")


def test_status_history(incident):
    incident.transition_to(
        IncidentStatus.INVESTIGATING,
        "Investigating errors",
    )

    change = incident.status_history[0]

    assert change.previous_status == IncidentStatus.OPEN
    assert change.new_status == IncidentStatus.INVESTIGATING
    assert change.reason == "Investigating errors"
    assert change.changed_at.tzinfo == UTC


def test_human_escalation(incident):
    incident.transition_to(
        IncidentStatus.WITH_PERSON,
        "Manual investigation required",
    )

    assert incident.status == IncidentStatus.WITH_PERSON


def test_resume_after_human_escalation(incident):
    incident.transition_to(
        IncidentStatus.WITH_PERSON,
        "Human intervention required",
    )

    incident.transition_to(
        IncidentStatus.INVESTIGATING,
        "Investigation resumed",
    )

    assert incident.status == IncidentStatus.INVESTIGATING


def test_failed_repair_returns_to_investigation(incident):
    states = [
        IncidentStatus.INVESTIGATING,
        IncidentStatus.WAITING_APPROVAL,
        IncidentStatus.REPAIRING,
        IncidentStatus.CHECKING,
    ]

    for status in states:
        incident.transition_to(status, "Processing incident")

    incident.transition_to(
        IncidentStatus.INVESTIGATING,
        "Health check failed",
    )

    assert incident.status == IncidentStatus.INVESTIGATING


def test_closed_incident_cannot_reopen(incident):
    states = [
        IncidentStatus.INVESTIGATING,
        IncidentStatus.WAITING_APPROVAL,
        IncidentStatus.REPAIRING,
        IncidentStatus.CHECKING,
        IncidentStatus.RECOVERED,
        IncidentStatus.CLOSED,
    ]

    for status in states:
        incident.transition_to(status, "Processing incident")

    with pytest.raises(ValueError):
        incident.transition_to(
            IncidentStatus.OPEN,
            "Reopening incident",
        )


def test_direct_status_assignment_rejected(incident):
    with pytest.raises(AttributeError):
        incident.status = IncidentStatus.CLOSED


def test_history_isolation(incident):
    another_incident = Incident(
        environment="development",
        started_at=datetime.now(UTC),
    )

    incident.transition_to(
        IncidentStatus.INVESTIGATING,
        "Investigating errors",
    )

    assert another_incident.status_history == []
