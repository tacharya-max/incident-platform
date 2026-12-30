from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any

from simulator.service_state import ServiceState


@dataclass
class ActionResult:
    service: str
    action: str
    before: dict[str, Any]
    after: dict[str, Any]
    performed_at: datetime = field(default_factory=lambda: datetime.now(UTC))


def create_result(
    service: ServiceState,
    action: str,
    before: dict[str, Any],
) -> ActionResult:
    return ActionResult(
        service=service.name,
        action=action,
        before=before,
        after=asdict(service),
    )


def restart_service(service: ServiceState) -> ActionResult:
    before = asdict(service)

    service.running = True
    service.restart_count += 1

    return create_result(service, "restart", before)


def rollback_service(service: ServiceState) -> ActionResult:
    if service.previous_version is None:
        raise ValueError("No previous version available")

    if service.version == service.previous_version:
        raise ValueError("Service is already on the target version")

    before = asdict(service)

    service.version = service.previous_version
    service.previous_version = None

    return create_result(service, "rollback", before)


def add_capacity(
    service: ServiceState,
    amount: int,
) -> ActionResult:
    if type(amount) is not int or amount <= 0:
        raise ValueError("Capacity amount must be a positive integer")

    before = asdict(service)

    service.capacity += amount

    return create_result(service, "add_capacity", before)


def clear_queue(service: ServiceState) -> ActionResult:
    before = asdict(service)

    service.queue_size = 0

    return create_result(service, "clear_queue", before)
