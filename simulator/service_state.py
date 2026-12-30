import math
from dataclasses import dataclass


@dataclass
class ServiceState:
    name: str
    version: str = "1.0.0"
    previous_version: str | None = None
    running: bool = True
    capacity: int = 100
    queue_size: int = 0
    restart_count: int = 0
    error_rate: float = 0.0
    response_time_ms: float = 100.0

    def __post_init__(self) -> None:
        for name in ("name", "version"):
            value = getattr(self, name)

            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")

        if self.previous_version is not None and (
            not isinstance(self.previous_version, str)
            or not self.previous_version.strip()
        ):
            raise ValueError("Invalid previous version")

        if not isinstance(self.running, bool):
            raise TypeError("running must be a boolean")

        for name in ("capacity", "queue_size", "restart_count"):
            value = getattr(self, name)

            if type(value) is not int:
                raise TypeError(f"{name} must be an integer")

            if value < 0:
                raise ValueError(f"{name} cannot be negative")

        if self.capacity == 0:
            raise ValueError("Capacity must be positive")

        for name in ("error_rate", "response_time_ms"):
            value = getattr(self, name)

            if type(value) not in (int, float):
                raise TypeError(f"{name} must be a number")

            if not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be a finite non-negative number")

        if self.error_rate > 100:
            raise ValueError("Error rate cannot exceed 100 percent")
