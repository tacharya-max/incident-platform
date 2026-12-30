import hashlib
import json
import re


def normalize_message(message: str) -> str:
    message = message.strip().lower()

    # Preserve HTTP status codes
    message = re.sub(
        r"\b(http(?:\s+status)?(?:\s+code)?)[\s:=]+([1-5]\d{2})\b",
        r"\1 status_\2",
        message,
    )

    # Replace UUIDs
    message = re.sub(
        r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-"
        r"[0-9a-f]{4}-[0-9a-f]{12}\b",
        "uuid",
        message,
    )

    # Replace ISO timestamps
    message = re.sub(
        r"\b\d{4}-\d{2}-\d{2}[t ]\d{2}:\d{2}:\d{2}"
        r"(?:\.\d+)?(?:z|[+-]\d{2}:\d{2})?\b",
        "timestamp",
        message,
    )

    # Replace standalone numbers
    message = re.sub(
        r"\b\d+(?:\.\d+)?\b",
        "num",
        message,
    )

    return " ".join(message.split())


def generate_fingerprint(
    service: str,
    environment: str,
    event_type: str,
    message: str,
) -> str:
    data = [
        service,
        environment,
        event_type,
        normalize_message(message),
    ]

    payload = json.dumps(data)

    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
