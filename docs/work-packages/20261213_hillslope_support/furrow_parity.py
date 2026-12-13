"""Compare full P2 histories with Forest after its daily IRRUND correction."""
import argparse
import csv
import datetime
import math
from pathlib import Path

from furrow import CASES, read_rows
from replay import REPO, ROOT, compare, execute
from sprinkler import FIELDS, check_export, check_tile


def check_history(folder, name, writer):
    with (folder / "rust/daily.csv").open() as stream:
        daily = {(int(r["ofe"]), int(r["simulation_year"]), int(r["julian_day"])): r
                 for r in csv.DictReader(stream)}
    assert set(daily) == {(1, 1, d) for d in range(1, 366)}
    water = list(read_rows(folder / "forest/output/H2.wat.dat"))
    applied = set()
    for key, row in daily.items():
        depth = float(row.get("irrigation_mm", 0))
        if depth:
            applied.add(key[2])
        q = float(row["runoff_mm"])
        assert q >= 0 and depth >= 0
        if name != "control":
            rain, snow, tail = [float(row[k + "_runoff_mm"]) for k in ("rain", "snow", "irrigation")]
            assert min(rain, snow, tail) >= 0 and tail <= depth
            assert abs(rain + snow + tail - q) < 1e-5
            if key[2] in (347, 349):
                assert depth == rain == tail == 0 and snow == q > 0
        if name == "overlap" and key[2] == 150:
            assert abs(depth - 1000 * 0.001 * 3600 / (135.9 * 1.2)) < 1e-5 and q == 0
        if key[2] == 180 and name in ("furrow-fixed", "furrow-both"):
            assert abs(depth - 1000 * 0.001 * 3600 / (135.9 * 1.2)) < 1e-5
            assert abs(float(row["liquid_input_mm"]) - depth - 0.30) < 1e-5
            assert q == 0
    assert applied == {int(r[1]) for r in water if float(r[18]) > 0}, (name, applied)
    if name in ("control", "low"):
        assert not applied
    events = {}
    for r in read_rows(folder / "forest/output/H2.element.dat"):
        ofe, dom, month, year = map(int, r[:4])
        key = ofe, year, datetime.date(year, month, dom).timetuple().tm_yday
        assert key not in events
        events[key] = r
    assert set(events) <= set(daily)
    assert {k for k, r in daily.items() if float(r["runoff_mm"])} == {
        k for k, r in events.items() if float(r[5])}
    # ELEMENT omits dry days. The compared fields are all zero on those days.
    fields = {"peak_mm_h": 7, "sed_leave_kg_m": 23}
    if name != "control":
        fields.update(rain_runoff_mm=24, snow_runoff_mm=25, irrigation_runoff_mm=None)
    for field, idx in fields.items():
        pairs = {}
        for key, row in daily.items():
            v = events.get(key)
            value = 0.
            if v:
                value = float(v[idx]) if idx else float(v[5]) - float(v[24]) - float(v[25])
                if key[2] in (347, 349):
                    assert float(v[5]) == float(v[25]) > 0 and float(v[24]) == 0
            actual = float(row[field])
            assert math.isfinite(actual) and actual >= 0 and value >= 0
            if not v:
                assert actual == 0
            pairs[key] = (actual, value)
        difference = lambda k: abs(pairs[k][0] - pairs[k][1])
        worst = max(pairs, key=difference)
        sums = [math.fsum(values) for values in zip(*pairs.values())]
        writer.writerow([name, field, len(pairs), *worst, *pairs[worst],
                         round(difference(worst), 10), *map(lambda x: round(x, 10), sums)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("forest", type=Path)
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True)
    rust = REPO / "target/release/wepp-forest-rs"
    with (ROOT / "inventory.csv").open() as stream:
        inventory = {r["run"]: r for r in csv.DictReader(stream)}
    with (work / "furrow_parity.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow("case field rows ofe year day rust forest max_abs rust_sum forest_sum".split())
        for name in [*CASES, "low", "overlap"]:
            case = {"overlap": "furrow-both", "low": "furrow-depletion"}.get(name, name)
            row = inventory[f"management/release_audit/{case}/p2.run"]

            def prepare(run):
                if name == "overlap":
                    path = run.parent / "furrow.fix"
                    text = path.read_text()
                    assert text.count("1 180 1") == 1
                    path.write_text(text.replace("1 180 1", "1 150 1"))
                if name == "low":
                    path = run.parent / "furrow.dep"
                    text = path.read_text()
                    assert text.count("0.003 3600 1 0.5") == 1
                    path.write_text(text.replace("0.003 3600 1 0.5", "0.001 3600 1 1"))

            for model, binary in (("rust", rust), ("forest", args.forest.resolve())):
                status = execute(work / name / model, row, binary, "", model == "forest", prepare)
                if status != "ok":
                    raise RuntimeError(f"{name} {model} failed with {status}")
            check_export(rust, work / name / "rust")
            with (work / name / "rust/boundary.csv").open() as boundary:
                assert all(None not in r for r in csv.DictReader(boundary))
            if name != "control":
                print(name, end=" ")
                check_tile(work / name / "rust")
            for field, index in FIELDS.items():
                if name != "control" or field != "irrigation_mm":
                    writer.writerow([name, field, *compare(work / name, row, field, index)])
            check_history(work / name, name, writer)


if __name__ == "__main__":
    main()
