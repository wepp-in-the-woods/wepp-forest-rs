"""Check P2 depletion targets and steady hydraulics using full-history Rust traces."""
import argparse
import csv
import os
import re
import struct
import subprocess
from pathlib import Path

from replay import HERE, REPO


def real(number):
    return struct.pack("f", float(number))


def trace(folder, day):
    # Repeat the entire year from initialization for each selected date.
    result = subprocess.run(
        [REPO / "target/release/wepp-forest-rs", "run", "p2.run", "--trace", "1", day],
        cwd=folder / "rust/runs", stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        env={k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")},
        check=True, text=True, timeout=120,
    )
    line, = (s for s in result.stderr.splitlines() if s.startswith("Field {"))
    fields = dict(re.findall(r"(\w+): (?:Some\()?([.\de+-]+)", line))
    if "deficit: None" in line:
        fields["deficit"] = "0"
    return fields


def targets(log):
    """The Forest observation patch prints ROOT before DEPLET and DEF on exit."""
    result = {}
    for line in log.read_text().splitlines():
        words = line.split()
        if words[:1] == ["ROOT"]:
            day = words[1]
        elif words[:1] == ["DEF"] and float(words[-1]) > 0:
            assert day not in result
            result[day] = words[-1]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, help="furrow_parity.py output directory")
    parser.add_argument("--observed", action="store_true", help="also check furrow-stocks.diff logs")
    args = parser.parse_args()
    with (HERE / "furrow_matched.csv").open() as stream:
        expected = {(r["case"], r["day"]): r for r in csv.DictReader(stream)}
    assert len(expected) == 17
    cases = ["furrow-fixed", "furrow-depletion", "furrow-both"]
    if args.observed:
        cases.append("overlap")
    for case in cases:
        folder = args.work / case
        with (folder / "rust/daily.csv").open() as stream:
            days = [r["julian_day"] for r in csv.DictReader(stream) if float(r["irrigation_mm"])]
        if case != "overlap":
            assert set(days) == {d for c, d in expected if c == case}
        if args.observed:
            native = targets(folder / "forest/log")
            fixed = {"furrow-fixed": "180", "furrow-both": "180", "overlap": "150"}.get(case)
            assert set(native) == set(days) - {fixed}, (case, native, days)
        for day in days:
            row = trace(folder, day)
            if args.observed:
                assert real(row["deficit"]) == real(native.get(day, 0)), (case, day, row)
            if case == "overlap":
                continue
            reference = expected[case, day]
            for field, column in (("ks", "ks_m_s"), ("sm", "sm_m"), ("dtheta", "dtheta"),
                                  ("friction", "friction"), ("deficit", "deficit_m"),
                                  ("applied", "applied_m"), ("runoff", "runoff_m"),
                                  ("peak", "peak_m_s")):
                assert real(row[field]) == real(reference[column]), (case, day, field, row, reference)
        print(case, "applications checked", len(days))


if __name__ == "__main__":
    main()
