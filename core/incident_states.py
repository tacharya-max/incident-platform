from enum import StrEnum


class IncidentStatus(StrEnum):
    OPEN = "open"
    INVESTIGATING = "investigating"
    WAITING_APPROVAL = "waiting_approval"
    REPAIRING = "repairing"
    CHECKING = "checking"
    RECOVERED = "recovered"
    CLOSED = "closed"
    WITH_PERSON = "with_person"


ALLOWED_TRANSITIONS = {
    IncidentStatus.OPEN: {
        IncidentStatus.INVESTIGATING,
        IncidentStatus.WITH_PERSON,
    },
    IncidentStatus.INVESTIGATING: {
        IncidentStatus.WAITING_APPROVAL,
        IncidentStatus.WITH_PERSON,
    },
    IncidentStatus.WAITING_APPROVAL: {
        IncidentStatus.REPAIRING,
        IncidentStatus.WITH_PERSON,
    },
    IncidentStatus.REPAIRING: {
        IncidentStatus.CHECKING,
        IncidentStatus.WITH_PERSON,
    },
    IncidentStatus.CHECKING: {
        IncidentStatus.RECOVERED,
        IncidentStatus.INVESTIGATING,
        IncidentStatus.WITH_PERSON,
    },
    IncidentStatus.RECOVERED: {
        IncidentStatus.CLOSED,
        IncidentStatus.WITH_PERSON,
    },
    IncidentStatus.CLOSED: set(),
    IncidentStatus.WITH_PERSON: {
        IncidentStatus.INVESTIGATING,
    },
}


def can_transition(
    current_status: IncidentStatus,
    next_status: IncidentStatus,
) -> bool:
    return next_status in ALLOWED_TRANSITIONS.get(current_status, set())
