import argparse
import json
from pathlib import Path

from core.correlation import correlate_events
from core.parsers import ParseError, parse_json_log

DATA_DIR = Path("data/scenarios")
RESULT_DIR = Path("eval/results")


def evaluate_scenario(scenario, expected):
    events = []
    rejected = 0

    for raw_event in scenario["events"]:
        try:
            events.append(parse_json_log(json.dumps(raw_event)))
        except ParseError:
            rejected += 1

    incidents = correlate_events(events)

    grouped_events = [event for incident in incidents for event in incident.events]

    first_service = incidents[0].first_service if len(incidents) == 1 else None

    checks = {
        "incident_count": (len(incidents) == expected["incident_count"]),
        "event_count": (len(grouped_events) == expected["event_count"]),
        "first_service": (first_service == expected["first_service"]),
        "invalid_input": rejected == 1,
    }

    return {
        "scenario_id": scenario["scenario_id"],
        "passed": all(checks.values()),
        "checks": checks,
        "actual_incidents": len(incidents),
        "actual_events": len(grouped_events),
        "actual_first_service": first_service,
        "rejected_events": rejected,
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--split",
        choices=["development", "locked"],
        default="development",
    )

    args = parser.parse_args()

    scenarios = json.loads((DATA_DIR / f"{args.split}.json").read_text())

    answers = json.loads((DATA_DIR / f"{args.split}_answers.json").read_text())

    results = [
        evaluate_scenario(
            scenario,
            answers[scenario["scenario_id"]],
        )
        for scenario in scenarios
    ]

    total = len(results)
    passed = sum(result["passed"] for result in results)

    check_scores = {
        name: round(
            100 * sum(result["checks"][name] for result in results) / total,
            2,
        )
        for name in results[0]["checks"]
    }

    report = {
        "split": args.split,
        "total_scenarios": total,
        "passed": passed,
        "failed": total - passed,
        "scenario_pass_rate": round(100 * passed / total, 2),
        "check_scores": check_scores,
        "results": results,
    }

    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    output = RESULT_DIR / f"stage_1_{args.split}.json"

    output.write_text(json.dumps(report, indent=2))

    print(f"Scenarios: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")

    for name, score in check_scores.items():
        print(f"{name}: {score}%")

    print(f"Report saved: {output}")


if __name__ == "__main__":
    main()
