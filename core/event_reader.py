import json
from collections.abc import Callable, Iterator
from pathlib import Path

from core.events import Event
from core.parsers import ParseError, parse_json_log


def read_events(
    input_path: str | Path,
    rejected_path: str | Path,
    parser: Callable[[str], Event] = parse_json_log,
) -> Iterator[Event]:
    input_path = Path(input_path)
    rejected_path = Path(rejected_path)

    if not input_path.is_file():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    if input_path.resolve() == rejected_path.resolve():
        raise ValueError("Input and rejected files must be different")

    if rejected_path.exists() and input_path.samefile(rejected_path):
        raise ValueError("Input and rejected files must be different")

    rejected_path.parent.mkdir(parents=True, exist_ok=True)

    with (
        input_path.open("rb") as source_file,
        rejected_path.open("a", encoding="utf-8") as rejected_file,
    ):
        for line_number, raw_line in enumerate(source_file, start=1):
            try:
                line = raw_line.decode("utf-8").strip()
                event = parser(line)

            except (ParseError, UnicodeDecodeError) as error:
                rejected_record = {
                    "file": str(input_path),
                    "line_number": line_number,
                    "raw_data": raw_line.decode("utf-8", errors="replace").rstrip(
                        "\r\n"
                    ),
                    "reason": str(error),
                }

                rejected_file.write(json.dumps(rejected_record) + "\n")
                rejected_file.flush()
                continue

            yield event
