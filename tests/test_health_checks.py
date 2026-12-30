from datetime import UTC

import pytest

from simulator.health_checks import check_baseline_health, check_health
from simulator.repair_actions import (
    add_capacity,
    clear_queue,
    restart_service,
)
from simulator.service_state import ServiceState


def test_healthy_service():
    service = ServiceState(name="payments")

    result = check_health(service)

    assert result.healthy is True
    assert result.reasons == []
    assert result.service == "payments"
    assert result.checked_at.tzinfo == UTC


@pytest.mark.parametrize(
    ("fields", "reason"),
    [
        (
            {"running": False},
            "Service is not running",
        ),
        (
            {"queue_size": 100},
            "Queue capacity reached",
        ),
        (
            {"error_rate": 10},
            "Error rate exceeds threshold",
        ),
        (
            {"response_time_ms": 1500},
            "Response time exceeds threshold",
        ),
    ],
)
def test_unhealthy_service(fields, reason):
    service = ServiceState(name="payments", **fields)

    result = check_health(service)

    assert result.healthy is False
    assert reason in result.reasons


def test_multiple_health_failures():
    service = ServiceState(
        name="payments",
        running=False,
        queue_size=100,
        error_rate=20,
        response_time_ms=2000,
    )

    result = check_health(service)

    assert result.healthy is False
    assert len(result.reasons) == 4


def test_health_threshold_boundary():
    service = ServiceState(
        name="payments",
        queue_size=99,
        error_rate=5,
        response_time_ms=1000,
    )

    assert check_health(service).healthy is True


def test_custom_health_thresholds():
    service = ServiceState(
        name="payments",
        error_rate=3,
        response_time_ms=500,
    )

    result = check_health(
        service,
        max_error_rate=2,
        max_response_time_ms=400,
    )

    assert result.healthy is False
    assert len(result.reasons) == 2


def test_restart_recovers_stopped_service():
    service = ServiceState(
        name="payments",
        running=False,
    )

    assert check_health(service).healthy is False

    restart_service(service)

    assert check_health(service).healthy is True


def test_restart_does_not_guarantee_recovery():
    service = ServiceState(
        name="payments",
        running=False,
        error_rate=25,
        response_time_ms=1500,
    )

    restart_service(service)

    assert service.running is True
    assert check_health(service).healthy is False


def test_recovery_after_metrics_improve():
    service = ServiceState(
        name="payments",
        error_rate=25,
        response_time_ms=1500,
    )

    assert check_health(service).healthy is False

    service.error_rate = 1
    service.response_time_ms = 200

    assert check_health(service).healthy is True


def test_capacity_repair_improves_health():
    service = ServiceState(
        name="payments",
        capacity=100,
        queue_size=100,
    )

    assert check_health(service).healthy is False

    add_capacity(service, 50)

    assert check_health(service).healthy is True


def test_clear_queue_improves_health():
    service = ServiceState(
        name="payments",
        queue_size=150,
    )

    assert check_health(service).healthy is False

    clear_queue(service)

    assert check_health(service).healthy is True


@pytest.mark.parametrize(
    "value",
    [-1, 101, float("nan"), float("inf")],
)
def test_invalid_error_rate(value):
    with pytest.raises(ValueError):
        ServiceState(
            name="payments",
            error_rate=value,
        )


@pytest.mark.parametrize(
    "value",
    [-1, float("nan"), float("inf")],
)
def test_invalid_response_time(value):
    with pytest.raises(ValueError):
        ServiceState(
            name="payments",
            response_time_ms=value,
        )


@pytest.mark.parametrize("value", [True, "high", None])
def test_invalid_metric_type(value):
    with pytest.raises(TypeError):
        ServiceState(
            name="payments",
            error_rate=value,
        )


@pytest.mark.parametrize(
    "value",
    [-1, 101, True, float("nan")],
)
def test_invalid_error_rate_threshold(value):
    service = ServiceState(name="payments")

    with pytest.raises(ValueError):
        check_health(
            service,
            max_error_rate=value,
        )


@pytest.mark.parametrize(
    "value",
    [0, -1, True, float("inf")],
)
def test_invalid_response_time_threshold(value):
    service = ServiceState(name="payments")

    with pytest.raises(ValueError):
        check_health(
            service,
            max_response_time_ms=value,
        )


def test_fixed_vs_baseline_health():
    service = ServiceState(
        name="payments",
        error_rate=4,
        response_time_ms=800,
    )

    fixed = check_health(service)

    baseline = check_baseline_health(
        service,
        baseline_error_rate=0.5,
        baseline_response_time_ms=100,
    )

    assert fixed.healthy is True
    assert baseline.healthy is False
    assert len(baseline.reasons) == 2


def test_healthy_baseline():
    service = ServiceState(
        name="payments",
        error_rate=1,
        response_time_ms=200,
    )

    result = check_baseline_health(
        service,
        baseline_error_rate=0.5,
        baseline_response_time_ms=100,
    )

    assert result.healthy is True


def test_zero_error_rate_baseline():
    service = ServiceState(
        name="payments",
        error_rate=0.5,
    )

    result = check_baseline_health(
        service,
        baseline_error_rate=0,
        baseline_response_time_ms=100,
    )

    assert result.healthy is True


def test_baseline_threshold_boundary():
    service = ServiceState(
        name="payments",
        error_rate=3,
        response_time_ms=300,
    )

    result = check_baseline_health(
        service,
        baseline_error_rate=1,
        baseline_response_time_ms=100,
    )

    assert result.healthy is True


def test_custom_baseline_multiplier():
    service = ServiceState(
        name="payments",
        response_time_ms=250,
    )

    result = check_baseline_health(
        service,
        baseline_error_rate=1,
        baseline_response_time_ms=100,
        multiplier=2,
    )

    assert result.healthy is False


@pytest.mark.parametrize(
    "value",
    [-1, 101, True, float("nan")],
)
def test_invalid_baseline_error_rate(value):
    with pytest.raises(ValueError):
        check_baseline_health(
            ServiceState(name="payments"),
            baseline_error_rate=value,
            baseline_response_time_ms=100,
        )


@pytest.mark.parametrize(
    "value",
    [0, -1, True, float("inf")],
)
def test_invalid_baseline_response_time(value):
    with pytest.raises(ValueError):
        check_baseline_health(
            ServiceState(name="payments"),
            baseline_error_rate=1,
            baseline_response_time_ms=value,
        )


@pytest.mark.parametrize(
    "value",
    [0, 1, -2, True, float("nan")],
)
def test_invalid_baseline_multiplier(value):
    with pytest.raises(ValueError):
        check_baseline_health(
            ServiceState(name="payments"),
            baseline_error_rate=1,
            baseline_response_time_ms=100,
            multiplier=value,
        )


def test_invalid_metrics_after_update():
    service = ServiceState(name="payments")
    service.error_rate = float("nan")

    with pytest.raises(ValueError):
        check_health(service)


def test_baseline_does_not_ignore_stopped_service():
    service = ServiceState(
        name="payments",
        running=False,
    )

    result = check_baseline_health(
        service,
        baseline_error_rate=1,
        baseline_response_time_ms=100,
    )

    assert result.healthy is False
    assert "Service is not running" in result.reasons
