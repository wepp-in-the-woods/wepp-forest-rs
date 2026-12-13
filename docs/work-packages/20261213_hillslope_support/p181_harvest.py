"""Replay all 17 P181 seasons, including harvest and spring planting."""
import argparse
import csv
import datetime
import math
import re
import subprocess
from pathlib import Path

from replay import ROOT, REPO, execute


def cover(deck):
    path = deck.with_suffix(".man")
    text = path.read_text()
    initial = "1.10000 0.00000 200 92"
    assert text.count(initial) == 1
    path.write_text(text.replace(initial, "1.10000 0.20000 200 92"))


def season(folder, row, forest, rust, prepare, hydrology):
    native_status = execute(folder / "forest", row, forest, "", True, prepare)
    rust_status = execute(folder / "rust", row, rust, "", False, prepare)
    if (native_status, rust_status) != ("ok", "ok"):
        raise RuntimeError((native_status, rust_status))
    runs = folder / "rust/runs"
    result = subprocess.run([rust, "run", "p181.run", "--output", "harvest"],
                            cwd=runs, text=True, capture_output=True, timeout=300)
    result.check_returncode()
    grain = {}
    for event in csv.DictReader(result.stdout.splitlines()):
        key = int(event["ofe"]), 2007 + int(event["simulation_year"]), int(event["julian_day"])
        assert key not in grain
        grain[key] = float(event["harvested_kg_m2"])
    logs = (folder / "forest/log").read_text().split("SIMULATION YEAR =")[1:]
    assert len(logs) == 17
    native_grain = {}
    for year, log in enumerate(logs, 2008):
        assert int(log.split()[0]) == year - 2007
        for d, o, v in re.findall(
                r"ANNUAL CROP HARVEST DATE\s+(\d+) -- plane\s+(\d+) yield\s+([.\d]+)", log):
            key = int(o), year, int(d)
            assert key not in native_grain
            native_grain[key] = float(v)
    assert len(grain) == len(native_grain) == 279
    yield "grain_kg_m2", grain, native_grain

    with (folder / "rust/daily.csv").open() as stream:
        daily = {}
        for r in csv.DictReader(stream):
            key = int(r["ofe"]), 2007 + int(r["simulation_year"]), int(r["julian_day"])
            assert key not in daily
            daily[key] = r
    output = folder / "forest/output"
    wat, sed = {}, {}
    with (output / "H181.wat.dat").open() as stream:
        for line in stream:
            v = line.split()
            if v and v[0].isdigit():
                key = int(v[0]), int(v[2]), int(v[1])
                assert key not in wat
                wat[key] = v
    with (output / "H181.element.dat").open() as stream:
        for line in stream:
            v = line.split()
            if v and v[0].isdigit():
                year = 2007 + int(v[3])
                day = datetime.date(year, int(v[2]), int(v[1])).timetuple().tm_yday
                key = int(v[0]), year, day
                assert key in wat and key not in sed
                sed[key] = float(v[23])
    assert len(daily) == 117990 and daily.keys() == wat.keys()
    fields = [("runoff_mm", 5), ("soil_water_total_mm", 20)]
    if hydrology:
        fields.extend([
            ("precipitation_mm", 3), ("liquid_input_mm", 4), ("snow_water_mm", 15),
            ("transpiration_mm", 6), ("deep_percolation_mm", 9), ("lateral_flow_mm", 12),
            ("surface_runon_mm", 10), ("subsurface_runon_mm", 11),
        ])
        # P181 uses EVAPPM, which includes residue interception in Es.
        assert all(float(v[8]) == 0 for v in wat.values())
        fields.append(("evaporation_mm", 7))
        yield "outlet_runoff_mm", {
            k: float(r["runoff_mm"]) for k, r in daily.items() if k[0] == 19
        }, {k: float(v[5]) for k, v in wat.items() if k[0] == 19}
    for field, index in fields:
        yield field, {k: float(r[field]) for k, r in daily.items()}, {k: float(v[index]) for k, v in wat.items()}
    yield "sed_leave_kg_m", {k: float(r["sed_leave_kg_m"]) for k, r in daily.items()}, {
        k: sed.get(k, 0.) for k in daily}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("forest", type=Path)
    parser.add_argument("--rust", type=Path, default=REPO / "target/release/wepp-forest-rs")
    parser.add_argument("--hydrology", action="store_true", help="include outlet and WAT components")
    args = parser.parse_args()
    with (ROOT / "inventory.csv").open() as stream:
        row, = (r for r in csv.DictReader(stream) if r["run"] == "hangman/hybrid/p181.run")
    work = args.work.resolve()
    work.mkdir(parents=True)
    with (work / "metrics.csv").open("w", newline="") as metrics, (work / "grain.csv").open("w", newline="") as events:
        summary = csv.writer(metrics, lineterminator="\n")
        grain = csv.writer(events, lineterminator="\n")
        summary.writerow("case field rows ofe year day rust forest max_abs rust_sum forest_sum".split())
        grain.writerow("case ofe year day rust_kg_m2 forest_kg_m2".split())
        for name, prepare in (("stock", None), ("cover", cover)):
            for field, a, b in season(work / name, row, args.forest.resolve(), args.rust.resolve(), prepare, args.hydrology):
                assert a.keys() == b.keys()
                assert all(math.isfinite(a[k]) and math.isfinite(b[k]) for k in a)
                if field == "grain_kg_m2":
                    grain.writerows([name, *k, a[k], b[k]] for k in a)
                k = max(a, key=lambda k: abs(a[k] - b[k]))
                summary.writerow([name, field, len(a), *k, a[k], b[k], round(abs(a[k]-b[k]), 9),
                                  math.fsum(a.values()), math.fsum(b.values())])


if __name__ == "__main__":
    main()
