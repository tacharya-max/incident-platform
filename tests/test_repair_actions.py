from datetime import UTC

import pytest

from simulator.repair_actions import (
    add_capacity,
    clear_queue,
    restart_service,
    rollback_service,
)
from simulator.service_state import ServiceState


@pytest.fixture
def service():
    return ServiceState(
        name="payments",
        version="2.3.0",
        previous_version="2.2.0",
        running=False,
        capacity=100,
        queue_size=50,
    )


def test_restart_service(service):
    result = restart_service(service)

    assert service.running is True
    assert service.restart_count == 1
    assert result.action == "restart"
    assert result.before["running"] is False
    assert result.after["running"] is True


def test_restart_running_service(service):
    service.running = True

    restart_service(service)

    assert service.running is True
    assert service.restart_count == 1


def test_rollback_service(service):
    result = rollback_service(service)

    assert service.version == "2.2.0"
    assert service.previous_version is None
    assert result.before["version"] == "2.3.0"
    assert result.after["version"] == "2.2.0"


def test_rollback_without_previous_version(service):
    service.previous_version = None

    with pytest.raises(ValueError):
        rollback_service(service)

    assert service.version == "2.3.0"


def test_rollback_to_same_version(service):
    service.previous_version = service.version

    with pytest.raises(ValueError):
        rollback_service(service)


def test_add_capacity(service):
    result = add_capacity(service, 50)

    assert service.capacity == 150
    assert result.before["capacity"] == 100
    assert result.after["capacity"] == 150


@pytest.mark.parametrize("amount", [-50, 0, 1.5, "50", None, True])
def test_invalid_capacity_amount(service, amount):
    with pytest.raises(ValueError):
        add_capacity(service, amount)

    assert service.capacity == 100


def test_clear_queue(service):
    result = clear_queue(service)

    assert service.queue_size == 0
    assert result.before["queue_size"] == 50
    assert result.after["queue_size"] == 0


def test_clear_empty_queue(service):
    service.queue_size = 0

    result = clear_queue(service)

    assert result.before["queue_size"] == 0
    assert result.after["queue_size"] == 0


def test_action_result_details(service):
    result = restart_service(service)

    assert result.service == "payments"
    assert result.action == "restart"
    assert result.performed_at.tzinfo == UTC


def test_action_result_snapshot(service):
    first_result = add_capacity(service, 50)

    add_capacity(service, 100)

    assert service.capacity == 250
    assert first_result.before["capacity"] == 100
    assert first_result.after["capacity"] == 150


def test_service_isolation(service):
    orders = ServiceState(name="orders")

    add_capacity(service, 50)

    assert orders.capacity == 100


@pytest.mark.parametrize(
    "fields",
    [
        {"name": ""},
        {"version": ""},
        {"previous_version": ""},
        {"capacity": -100},
        {"capacity": 0},
        {"queue_size": -50},
        {"restart_count": -1},
    ],
)
def test_invalid_service_values(fields):
    data = {"name": "payments"}
    data.update(fields)

    with pytest.raises(ValueError):
        ServiceState(**data)


@pytest.mark.parametrize(
    "fields",
    [
        {"capacity": "100"},
        {"capacity": True},
        {"queue_size": 1.5},
        {"restart_count": None},
        {"running": "true"},
    ],
)
def test_invalid_service_types(fields):
    with pytest.raises(TypeError):
        ServiceState(name="payments", **fields)
