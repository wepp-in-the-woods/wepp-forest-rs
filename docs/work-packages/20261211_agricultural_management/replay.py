"""Replay the pinned single-OFE agricultural management corpus with the Rust CLI."""
import argparse
import calendar
import csv
import math
import subprocess
import zipfile
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent


def check_daily(path, years):
    expected = ((1, year, day) for year in range(1, years + 1)
                for day in range(1, 366 + calendar.isleap(year)))
    with path.open() as stream:
        rows = csv.DictReader(stream)
        for key in expected:
            row = next(rows, None)
            if row is None:
                raise ValueError(f"missing daily row at {key}")
            actual = tuple(int(row[k]) for k in ("ofe", "simulation_year", "julian_day"))
            if actual != key or not all(math.isfinite(float(v)) for v in row.values()):
                raise ValueError(f"invalid daily row at {key}")
        if next(rows, None) is not None:
            raise ValueError("extra daily rows")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new directory for decks and outputs")
    parser.add_argument("--binary", type=Path,
                        default=PACKAGE.parents[2] / "target/release/wepp-forest-rs")
    args = parser.parse_args()
    binary = args.binary.resolve(strict=True)
    args.destination.mkdir(parents=True, exist_ok=False)
    failed = 0
    with (PACKAGE / "baseline.csv").open() as manifest, zipfile.ZipFile(PACKAGE / "inputs.zip") as inputs:
        for case in csv.DictReader(manifest):
            name = case["management"]
            years = int(case["years"])
            root = args.destination / Path(name).stem
            runs = root / "runs"
            runs.mkdir(parents=True)
            (root / "output").mkdir()
            for member in inputs.namelist():
                if member.startswith("donor/"):
                    (runs / Path(member).name).write_bytes(inputs.read(member))
            (runs / "p2.man").write_bytes(inputs.read("Agriculture/" + name))
            control = runs / "p2.run"
            lines = control.read_text().splitlines()
            assert lines[-3:] == ["0", "30", "0"]
            lines[-2] = str(years)
            control.write_text("\n".join(lines) + "\n")
            daily = root / "daily.csv"
            with daily.open("w") as stream:
                run = subprocess.run([binary, "run", "p2.run"], cwd=runs, stdout=stream,
                                     stderr=subprocess.PIPE, text=True)
            (root / "rust.log").write_text(run.stderr)
            error = ""
            if run.returncode:
                error = run.stderr.strip() or f"exit {run.returncode}"
            if not error:
                try:
                    check_daily(daily, years)
                except (ValueError, KeyError, TypeError) as exc:
                    error = str(exc)
            if error:
                failed += 1
            print(f"{name}: {error or 'complete'}")
    return int(failed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
