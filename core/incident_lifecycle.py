from datetime import UTC, datetime, timedelta

from core.incident_states import IncidentStatus
from core.incidents import Incident
from simulator.health_checks import HealthResult, check_health
from simulator.repair_actions import (
    ActionResult,
    add_capacity,
    clear_queue,
    restart_service,
    rollback_service,
)
from simulator.service_state import ServiceState


def execute_approved_repair(
    incident: Incident,
    service: ServiceState,
    action: str,
    *,
    approved: bool,
    amount: int | None = None,
) -> ActionResult:
    if incident.status != IncidentStatus.WAITING_APPROVAL:
        raise ValueError("Incident is not waiting for approval")

    if approved is not True:
        raise PermissionError("Human approval is required")

    if incident.first_service != service.name:
        raise ValueError("Repair service does not match incident")

    actions = {
        "restart": restart_service,
        "rollback": rollback_service,
        "clear_queue": clear_queue,
    }

    if action not in actions and action != "add_capacity":
        raise ValueError("Unsupported repair action")

    if action == "add_capacity" and (type(amount) is not int or amount <= 0):
        raise ValueError("Invalid capacity amount")

    incident.transition_to(
        IncidentStatus.REPAIRING,
        f"Approved action: {action} on {service.name}",
    )

    try:
        if action == "add_capacity":
            result = add_capacity(service, amount)
        else:
            result = actions[action](service)

    except Exception:
        incident.transition_to(
            IncidentStatus.WITH_PERSON,
            "Repair execution failed",
        )
        raise

    incident.transition_to(
        IncidentStatus.CHECKING,
        "Repair executed, waiting for health verification",
    )

    return result


def verify_recovery(
    incident: Incident,
    service: ServiceState,
    *,
    observed_at: datetime | None,
) -> HealthResult | None:
    if incident.status != IncidentStatus.CHECKING:
        raise ValueError("Incident is not ready for health verification")

    if incident.first_service != service.name:
        raise ValueError("Health check service does not match incident")

    repair_completed_at = incident.status_history[-1].changed_at
    now = datetime.now(UTC)

    if (
        not isinstance(observed_at, datetime)
        or observed_at.utcoffset() is None
        or observed_at < repair_completed_at
        or observed_at > now
        or now - observed_at > timedelta(minutes=5)
    ):
        incident.transition_to(
            IncidentStatus.WITH_PERSON,
            "Fresh health metrics are unavailable",
        )
        return None

    try:
        result = check_health(service)

    except (TypeError, ValueError, OverflowError):
        incident.transition_to(
            IncidentStatus.WITH_PERSON,
            "Invalid health metrics",
        )
        return None

    if result.healthy:
        incident.transition_to(
            IncidentStatus.RECOVERED,
            "Post-repair health check passed",
        )
    else:
        incident.transition_to(
            IncidentStatus.INVESTIGATING,
            "; ".join(result.reasons),
        )

    return result
