from dataclasses import dataclass, field
from datetime import datetime
from uuid import uuid4

from core.events import Event


@dataclass
class Incident:
    environment: str
    started_at: datetime

    id: str = field(default_factory=lambda: str(uuid4()))
    status: str = "open"
    events: list[Event] = field(default_factory=list)
    join_reasons: dict[str, str] = field(default_factory=dict)
    first_service: str | None = None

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
