import math
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from core.fingerprints import generate_fingerprint
from core.severity import normalize_severity
from core.timestamps import (
    correct_clock_offset,
    has_suspicious_clock_skew,
    normalize_timestamp,
)


class EventType(StrEnum):
    LOG = "log"
    METRIC = "metric"
    ALERT = "alert"
    DEPLOYMENT = "deployment"


@dataclass(slots=True)
class Event:
    source: str
    service: str
    event_type: EventType
    environment: str
    severity: str
    event_time: datetime
    message: str

    id: str = field(default_factory=lambda: str(uuid4()))
    received_time: datetime = field(default_factory=lambda: datetime.now(UTC))
    trace_id: str | None = None
    fingerprint: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    clock_offset_seconds: float = 0
    original_event_time: datetime = field(init=False)
    clock_skew_detected: bool = field(init=False)

    def __post_init__(self) -> None:
        required_fields = (
            "id",
            "source",
            "service",
            "environment",
            "severity",
            "message",
        )

        for name in required_fields:
            value = getattr(self, name)

            if not isinstance(value, str):
                raise TypeError(f"{name} must be a string")

            if not value.strip():
                raise ValueError(f"{name} must be a non-empty string")

        if not isinstance(self.event_type, EventType):
            raise TypeError("Invalid event type")

        for name in ("event_time", "received_time"):
            value = getattr(self, name)

            if not isinstance(value, datetime):
                raise TypeError(f"{name} must be a datetime")

            if value.utcoffset() is None:
                raise ValueError(f"{name} must include timezone information")

        for name in ("trace_id", "fingerprint"):
            value = getattr(self, name)

            if value is not None and not isinstance(value, str):
                raise TypeError(f"{name} must be a string or None")

            if isinstance(value, str) and not value.strip():
                raise ValueError(f"{name} must be a non-empty string")

        if not isinstance(self.metadata, dict):
            raise TypeError("metadata must be a dictionary")

        if (
            isinstance(self.clock_offset_seconds, bool)
            or not isinstance(self.clock_offset_seconds, (int, float))
            or not math.isfinite(self.clock_offset_seconds)
        ):
            raise ValueError("Clock offset must be a finite number")

        self.original_event_time = self.event_time

        self.event_time = normalize_timestamp(self.event_time)
        self.received_time = normalize_timestamp(self.received_time)

        self.clock_skew_detected = has_suspicious_clock_skew(
            self.event_time,
            self.received_time,
        )

        self.event_time = correct_clock_offset(
            self.event_time,
            self.clock_offset_seconds,
        )

        self.severity = normalize_severity(self.severity)

        self.fingerprint = generate_fingerprint(
            service=self.service,
            environment=self.environment,
            event_type=self.event_type.value,
            message=self.message,
        )
