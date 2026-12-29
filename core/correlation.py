from collections.abc import Iterable
from datetime import timedelta

from core.dependencies import are_services_related, load_dependencies
from core.events import Event, EventType
from core.incidents import Incident

MATCH_PRIORITY = {
    "Same fingerprint": 1,
    "Same trace ID": 2,
    "Same service within time window": 3,
    "Service dependency": 4,
}


def is_incident_event(event: Event) -> bool:
    return event.severity in {"ERROR", "CRITICAL"} or (
        event.event_type == EventType.ALERT and event.severity == "WARNING"
    )


def find_join_reason(
    event: Event,
    incident: Incident,
    dependencies: dict[str, list[str]],
) -> str | None:
    if event.fingerprint and any(
        existing.fingerprint == event.fingerprint for existing in incident.events
    ):
        return "Same fingerprint"

    if event.trace_id and any(
        existing.trace_id == event.trace_id for existing in incident.events
    ):
        return "Same trace ID"

    if any(existing.service == event.service for existing in incident.events):
        return "Same service within time window"

    for existing in incident.events:
        if are_services_related(
            event.service,
            existing.service,
            dependencies,
        ):
            return f"Service dependency: {event.service} and {existing.service}"

    return None


def identify_first_failing_service(
    incident: Incident,
    dependencies: dict[str, list[str]],
) -> str | None:
    unhealthy_services = {
        event.service
        for event in incident.events
        if event.severity in {"ERROR", "CRITICAL"}
    }

    candidates = [
        service
        for service in unhealthy_services
        if not any(
            dependency in unhealthy_services
            for dependency in dependencies.get(service, [])
        )
    ]

    if len(candidates) != 1:
        return None

    return candidates[0]


def correlate_events(
    events: Iterable[Event],
    window_minutes: int = 5,
) -> list[Incident]:
    if window_minutes <= 0:
        raise ValueError("Time window must be positive")

    dependencies = load_dependencies()

    incidents: list[Incident] = []
    window = timedelta(minutes=window_minutes)

    sorted_events = sorted(
        (event for event in events if is_incident_event(event)),
        key=lambda event: (event.event_time, event.id),
    )

    processed_ids: set[str] = set()

    for event in sorted_events:
        if event.id in processed_ids:
            continue

        processed_ids.add(event.id)

        best_incident = None
        best_reason = None
        best_priority = float("inf")

        for incident in incidents:
            if event.environment != incident.environment:
                continue

            if event.event_time - incident.started_at > window:
                continue

            reason = find_join_reason(event, incident, dependencies)

            if reason is None:
                continue

            priority = MATCH_PRIORITY[reason.split(":")[0]]

            if priority < best_priority:
                best_incident = incident
                best_reason = reason
                best_priority = priority

        if best_incident is not None and best_reason is not None:
            best_incident.add_event(event, best_reason)

        else:
            incident = Incident(
                environment=event.environment,
                started_at=event.event_time,
            )

            incident.add_event(event, "Initial event")
            incidents.append(incident)

    for incident in incidents:
        incident.first_service = identify_first_failing_service(incident, dependencies)

    return incidents
