"""Check source CSV filenames and headers without changing or downloading data."""

import argparse
import csv
from pathlib import Path

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[1] / "data"

REQUIRED_COLUMNS: dict[str, set[str]] = {
    "races.csv": {"raceId", "year", "circuitId"},
    "circuits.csv": {"circuitId", "name"},
    "drivers.csv": {"driverId", "driverRef"},
    "constructors.csv": {"constructorId", "name"},
    "lap_times.csv": {"raceId", "driverId", "lap", "milliseconds"},
    "pit_stops.csv": {"raceId", "driverId", "stop", "lap", "milliseconds"},
    "results.csv": {"raceId", "driverId", "constructorId", "statusId"},
    "status.csv": {"statusId", "status"},
}


def check_headers(data_dir: Path) -> list[str]:
    """Return problems; an empty list means headers pass, not that data is valid."""
    errors: list[str] = []
    for filename, required in REQUIRED_COLUMNS.items():
        path = data_dir / filename
        if not path.is_file():
            errors.append(f"Missing file: {path}")
            continue
        try:
            with path.open(encoding="utf-8-sig", newline="") as handle:
                columns = next(csv.reader(handle), [])
        except (OSError, UnicodeError, csv.Error) as exc:
            errors.append(f"Cannot read {filename}: {exc}")
            continue
        missing = sorted(required.difference(columns))
        if missing:
            errors.append(f"{filename}: missing columns {', '.join(missing)}")
        if len(columns) != len(set(columns)):
            errors.append(f"{filename}: duplicate column names")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check Formula AI CSV files and headers")
    parser.add_argument(
        "--data-dir", type=Path, default=DEFAULT_DATA_DIR,
        help="CSV directory (default: the repository's data/ folder)",
    )
    args = parser.parse_args(argv)
    errors = check_headers(args.data_dir)
    if errors:
        print("Data is not ready:")
        for error in errors:
            print(f"  - {error}")
        return 1
    print("Required CSV files and headers are present.")
    print("Row quality, coverage, joins and feature timing still require the data audit.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
