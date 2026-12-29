import pytest

from core.fingerprints import generate_fingerprint, normalize_message
from core.parsers import parse_plain_text_log


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("Payment failed for user 123", "payment failed for user num"),
        ("CPU usage 95.5", "cpu usage num"),
        ("  Payment   FAILED  ", "payment failed"),
        ("ERR_POOL_57", "err_pool_57"),
        (
            "Request 550e8400-e29b-41d4-a716-446655440000 failed",
            "request uuid failed",
        ),
        (
            "Failed at 2026-12-29T10:00:00Z",
            "failed at timestamp",
        ),
    ],
)
def test_normalize_message(message, expected):
    assert normalize_message(message) == expected


def test_same_problem_same_fingerprint():
    first = generate_fingerprint(
        "payments", "development", "log", "Payment failed for user 101"
    )

    second = generate_fingerprint(
        "payments", "development", "log", "Payment failed for user 205"
    )

    assert first == second


@pytest.mark.parametrize(
    ("service", "environment", "event_type", "message"),
    [
        ("orders", "development", "log", "Payment failed"),
        ("payments", "production", "log", "Payment failed"),
        ("payments", "development", "alert", "Payment failed"),
        ("payments", "development", "log", "Database failed"),
    ],
)
def test_different_events_have_different_fingerprints(
    service, environment, event_type, message
):
    first = generate_fingerprint("payments", "development", "log", "Payment failed")

    second = generate_fingerprint(service, environment, event_type, message)

    assert first != second


def test_different_error_codes():
    first = generate_fingerprint("payments", "development", "log", "ERR_POOL_57")

    second = generate_fingerprint("payments", "development", "log", "ERR_POOL_58")

    assert first != second


def test_fingerprint_format():
    fingerprint = generate_fingerprint(
        "payments", "development", "log", "Payment failed"
    )

    assert len(fingerprint) == 64
    assert all(char in "0123456789abcdef" for char in fingerprint)


def test_event_fingerprint_integration():
    first = parse_plain_text_log(
        "2026-12-29T10:00:00Z payments ERROR Payment failed for user 101"
    )

    second = parse_plain_text_log(
        "2026-12-29T10:01:00Z payments ERROR Payment failed for user 205"
    )

    assert first.fingerprint == second.fingerprint
    assert first.id != second.id
