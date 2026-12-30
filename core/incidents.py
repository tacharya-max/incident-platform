from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

from core.events import Event
from core.incident_states import IncidentStatus, can_transition


@dataclass(frozen=True)
class StatusChange:
    previous_status: IncidentStatus
    new_status: IncidentStatus
    reason: str
    changed_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass
class Incident:
    environment: str
    started_at: datetime
    id: str = field(default_factory=lambda: str(uuid4()))
    events: list[Event] = field(default_factory=list)
    join_reasons: dict[str, str] = field(default_factory=dict)
    first_service: str | None = None

    _status: IncidentStatus = field(
        default=IncidentStatus.OPEN,
        init=False,
        repr=False,
    )

    status_history: list[StatusChange] = field(
        default_factory=list,
        init=False,
    )

    @property
    def status(self) -> IncidentStatus:
        return self._status

    def transition_to(
        self,
        next_status: IncidentStatus,
        reason: str,
    ) -> None:
        if not isinstance(next_status, IncidentStatus):
            raise TypeError("Invalid incident status")

        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Status change reason is required")

        if not can_transition(self._status, next_status):
            raise ValueError(f"Invalid transition: {self._status} -> {next_status}")

        change = StatusChange(
            previous_status=self._status,
            new_status=next_status,
            reason=reason.strip(),
        )

        self.status_history.append(change)
        self._status = next_status

    def add_event(self, event: Event, reason: str) -> bool:
        if event.environment != self.environment:
            raise ValueError("Event environment does not match incident")

        if event.id in self.join_reasons:
            return False

        if not reason.strip():
            raise ValueError("Join reason is required")

        self.events.append(event)
        self.join_reasons[event.id] = reason
        self.started_at = min(self.started_at, event.event_time)

        return True
