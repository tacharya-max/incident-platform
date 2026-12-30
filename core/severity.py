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

SYSLOG_SEVERITY_MAPPING = {
    0: "CRITICAL",
    1: "CRITICAL",
    2: "CRITICAL",
    3: "ERROR",
    4: "WARNING",
    5: "INFO",
    6: "INFO",
    7: "DEBUG",
}


def normalize_severity(
    value: str | int,
    *,
    numeric_format: str | None = None,
) -> str:
    if type(value) is int:
        if numeric_format != "syslog":
            raise TypeError("Numeric severity requires a supported format")

        if value not in SYSLOG_SEVERITY_MAPPING:
            raise ValueError(f"Unsupported numeric severity: {value}")

        return SYSLOG_SEVERITY_MAPPING[value]

    if not isinstance(value, str):
        raise TypeError("Severity must be a string or supported integer")

    value = value.strip().upper()

    if value not in SEVERITY_MAPPING:
        raise ValueError(f"Unsupported severity: {value}")

    return SEVERITY_MAPPING[value]
