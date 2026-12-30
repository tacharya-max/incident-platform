import json
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

OUTPUT_DIR = Path("data/scenarios")
SEED = 42

FAILURES = [
    ("connection_pool_full", "payments", "ERR_POOL_57 connection pool full"),
    ("memory_leak", "orders", "Memory limit exceeded"),
    ("disk_full", "database", "Disk space exhausted"),
    ("bad_configuration", "gateway", "Invalid configuration"),
    ("slow_database", "database", "Database response timeout"),
    ("expired_certificate", "users", "Certificate expired"),
    ("bad_deployment", "payments", "Application startup failed"),
    ("network_loss", "search", "Network connection lost"),
    ("high_traffic", "gateway", "Request capacity exceeded"),
    ("stuck_queue", "email", "Queue processing stalled"),
]


def generate_scenarios():
    rng = random.Random(SEED)

    dependencies = json.loads(Path("simulator/dependencies.json").read_text())

    scenarios = []

    for failure, service, message in FAILURES:
        for variation in range(1, 5):
            scenario_id = f"{failure}-{variation}"

            start = datetime(2026, 12, 29, 10, 0, tzinfo=UTC)

            affected_services = [
                name for name, targets in dependencies.items() if service in targets
            ]

            events = []

            for index in range(63):
                affected = service

                if index >= 40 and affected_services:
                    affected = rng.choice(affected_services)

                event_message = (
                    message if affected == service else f"{service} dependency failed"
                )

                event = {
                    "id": f"{scenario_id}-{index}",
                    "service": affected,
                    "timestamp": (start + timedelta(seconds=index * 3)).isoformat(),
                    "severity": "ERROR",
                    "message": (f"{event_message} request {index}"),
                    "environment": "development",
                }

                events.append(event)

            # Add repeated events.
            events.extend(dict(event) for event in events[:variation])

            # Add malformed input.
            events.append({"service": service})

            # Simulate out-of-order arrival.
            rng.shuffle(events)

            scenarios.append(
                {
                    "scenario_id": scenario_id,
                    "events": events,
                    "expected": {
                        "incident_count": 1,
                        "event_count": 63,
                        "first_service": service,
                        "real_cause": failure,
                    },
                }
            )

    rng.shuffle(scenarios)

    return scenarios[:28], scenarios[28:]


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    development, locked = generate_scenarios()

    for name, scenarios in [
        ("development", development),
        ("locked", locked),
    ]:
        inputs = [
            {
                "scenario_id": item["scenario_id"],
                "events": item["events"],
            }
            for item in scenarios
        ]

        answers = {item["scenario_id"]: item["expected"] for item in scenarios}

        (OUTPUT_DIR / f"{name}.json").write_text(json.dumps(inputs, indent=2))

        (OUTPUT_DIR / f"{name}_answers.json").write_text(json.dumps(answers, indent=2))

        print(f"{name}: {len(scenarios)} scenarios")


if __name__ == "__main__":
    main()
