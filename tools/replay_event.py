"""Compare the P23 Rust event with the pinned Forest capture."""
import csv
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "examples/p23-day94"

def main():
    output = subprocess.check_output(
        ["cargo", "run", "--quiet", "--release", "--locked", "--", "event"],
        cwd=ROOT, text=True,
    )
    intervals, daily = output.split("storm_mm,wat_q_mm\n")
    maximum = 0.0
    first = None
    with (CASE / "intervals.csv").open() as source:
        for rust, forest in zip(csv.DictReader(intervals.splitlines()), csv.DictReader(source), strict=True):
            time = float(forest["time_s"])
            if abs(float(rust["time_s"]) - time) > 0.0001:
                raise SystemExit(f"Interval mismatch at {time} s: Rust {rust['time_s']} s")
            for field in ("liquid_m", "infiltration_m", "excess_m"):
                actual = float(rust[field]) * 1000
                expected = float(forest[field]) * 1000
                difference = abs(actual - expected)
                maximum = max(maximum, difference)
                if not difference <= 0.00005 and first is None:
                    first = f"{time} s {field}: Rust {actual} mm, Forest {expected} mm"
    expected_daily = next(csv.DictReader((CASE / "daily.csv").read_text().splitlines()))
    for (field, expected), actual in zip(expected_daily.items(), daily.strip().split(","), strict=True):
        difference = abs(float(actual) - float(expected))
        maximum = max(maximum, difference)
        print(f"{field}: Rust {actual}, Forest {expected}")
        if not difference <= 0.00005 and first is None:
            first = f"{field}: Rust {actual} mm, Forest {expected} mm"
    print(f"Maximum absolute depth difference {maximum:.9g} mm")
    print(f"First material divergence: {first or 'none'}")
    if first:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
