SEVERITY_MAPPING = {
    "DEBUG": "DEBUG",
    "INFO": "INFO",
    "INFORMATION": "INFO",
    "WARN": "WARNING",
    "WARNING": "WARNING",
    "ERR": "ERROR",
    "ERROR": "ERROR",
    "FATAL": "CRITICAL",
    "CRITICAL": "CRITICAL",
}


def normalize_severity(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("Severity must be a string")

    value = value.strip().upper()

    if value not in SEVERITY_MAPPING:
        raise ValueError(f"Unsupported severity: {value}")

    return SEVERITY_MAPPING[value]
