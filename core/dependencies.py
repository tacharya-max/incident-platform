import json
from pathlib import Path


def load_dependencies() -> dict[str, list[str]]:
    path = Path(__file__).resolve().parent.parent / "simulator" / "dependencies.json"

    with path.open(encoding="utf-8") as file:
        return json.load(file)


def are_services_related(
    first: str,
    second: str,
    dependencies: dict[str, list[str]],
) -> bool:
    return second in dependencies.get(first, []) or first in dependencies.get(
        second, []
    )
