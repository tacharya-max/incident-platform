import json
from datetime import datetime, timezone


def generate_log(service, level, message):
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": service,
        "level": level,
        "message": message
    }


def main():
    logs = [
        generate_log("payments", "INFO", "Payment successful"),
        generate_log("payments", "ERROR", "Payment failed"),
        generate_log("orders", "INFO", "Order created"),
        generate_log("orders", "ERROR", "Order processing failed")
    ]

    for log in logs:
        print(json.dumps(log))


if __name__ == "__main__":
    main()