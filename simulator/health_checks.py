import math
from dataclasses import dataclass, field
from datetime import UTC, datetime

from simulator.service_state import ServiceState


@dataclass
class HealthResult:
    service: str
    healthy: bool
    reasons: list[str]
    checked_at: datetime = field(default_factory=lambda: datetime.now(UTC))


def check_health(
    service: ServiceState,
    *,
    max_error_rate: float = 5.0,
    max_response_time_ms: float = 1000.0,
) -> HealthResult:
    if (
        type(max_error_rate) not in (int, float)
        or not math.isfinite(max_error_rate)
        or not 0 <= max_error_rate <= 100
    ):
        raise ValueError("Invalid error rate threshold")

    if (
        type(max_response_time_ms) not in (int, float)
        or not math.isfinite(max_response_time_ms)
        or max_response_time_ms <= 0
    ):
        raise ValueError("Invalid response time threshold")

    # Validate current state because metrics can change
    service.__post_init__()

    reasons = []

    if not service.running:
        reasons.append("Service is not running")

    if service.queue_size >= service.capacity:
        reasons.append("Queue capacity reached")

    if service.error_rate > max_error_rate:
        reasons.append("Error rate exceeds threshold")

    if service.response_time_ms > max_response_time_ms:
        reasons.append("Response time exceeds threshold")

    return HealthResult(
        service=service.name,
        healthy=not reasons,
        reasons=reasons,
    )


def check_baseline_health(
    service: ServiceState,
    *,
    baseline_error_rate: float,
    baseline_response_time_ms: float,
    multiplier: float = 3.0,
) -> HealthResult:
    if (
        type(baseline_error_rate) not in (int, float)
        or not math.isfinite(baseline_error_rate)
        or not 0 <= baseline_error_rate <= 100
    ):
        raise ValueError("Invalid baseline error rate")

    if (
        type(baseline_response_time_ms) not in (int, float)
        or not math.isfinite(baseline_response_time_ms)
        or baseline_response_time_ms <= 0
    ):
        raise ValueError("Invalid baseline response time")

    if (
        type(multiplier) not in (int, float)
        or not math.isfinite(multiplier)
        or multiplier <= 1
    ):
        raise ValueError("Multiplier must be greater than one")

    max_error_rate = min(
        100,
        max(1.0, baseline_error_rate * multiplier),
    )

    max_response_time_ms = baseline_response_time_ms * multiplier

    return check_health(
        service,
        max_error_rate=max_error_rate,
        max_response_time_ms=max_response_time_ms,
    )
