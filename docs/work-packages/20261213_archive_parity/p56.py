"""Inspect the P56 storm with the largest runoff in each full replay."""
import csv
from pathlib import Path
import struct
import sys


def storm(log):
    events = []
    event = None
    with log.open() as stream:
        for line in stream:
            parts = line.translate(str.maketrans("[],", "   ")).split()
            if not parts or parts[0] not in {"W", "A", "T", "P", "SHORT", "L"}:
                continue
            tag = parts[0]
            if tag == "W":
                event = {"SHORT": []}
            if event is None:
                continue
            values = list(map(float, parts[1:]))
            if tag == "SHORT":
                event[tag].append(values)
            else:
                event[tag] = values
            if tag == "L":
                assert len(values) == 101
                events.append(event)
                event = None
    return max(events, key=lambda e: e["W"][0])


def inspect(work):
    native = storm(work / "parent-obs/543/forest/log")
    profiles = [native]
    for revision in ("parent", "revised"):
        directory = work / f"{revision}-obs/543/rust"
        with (directory / "daily.csv").open() as stream:
            row = max(csv.DictReader(stream), key=lambda r: float(r["runoff_mm"]))
        assert [row[k] for k in ("ofe", "simulation_year", "julian_day")] == ["1", "18", "269"]
        print(revision, "18/269 sediment (kg/m)", row["sed_leave_kg_m"])
        event = storm(directory / "log")
        # W begins with runoff (m), peak (m/s) and effective duration (s).
        assert struct.pack("3f", *event["W"][:3]) == struct.pack("3f", *native["W"][:3])
        assert event["P"][2] == native["P"][2] == 0  # no interrill supply
        profiles.append(event)

    active = [r for r in native["SHORT"] if r[8] > 0]
    assert len(active) == 7
    print("x_begin x_end load_in load_out max_stage_stiffness")
    for xb, xe, a, b, c, atc, btc, ctc, eta, tc, _, kt, _, _, start, end, ndep in active:
        assert not ndep and end > start
        # Forest runge.for, RUNCOEF at each distinct RK stage.
        stiffness = []
        for x in (xb, (xb + xe) / 2, xe):
            shear = max(0, (a * x + b) * x + c) ** 0.666667
            capacity = kt * ((atc * x + btc) * x + ctc)
            assert capacity > 0
            stiffness.append((xe - xb) * eta * max(0, shear - tc) / capacity)
        print(xb, xe, start, end, max(stiffness))
    print("x Forest parent revised")
    for i, loads in enumerate(zip(*(e["L"] for e in profiles))):
        print(f"{i / 100:.2f}", *loads)


if __name__ == "__main__":
    inspect(Path(sys.argv[1]))
