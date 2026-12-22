"""Independent checks on the saved ledgers, forcing and control travel times."""

import csv
import math
import sys
from pathlib import Path

from run import matrix, references

HERE = Path(__file__).resolve().parent
J = HERE.parent / "20261221_hillslope_study"
TOL = 1e-7


def read(folder, name):
    with (folder / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def index(folder, name, fields="phase"):
    rows = read(folder, name)
    keys = ["id", "loss", "sequence", "n", "c", "panels", *fields.split()]
    table = {tuple(row[k] for k in keys): row for row in rows}
    assert len(table) == len(rows)
    return table


def same(a, b):
    assert math.isclose(a, b, rel_tol=TOL), (a, b)


def summed(r, names):
    return math.fsum(float(r[x]) for x in names.split())


def budgets(r, flow=True):
    same(summed(r, "input_kg det_kg"), summed(r, "dep_kg export_kg suspended_kg"))
    if flow:
        same(
            float(r.get("water_in_m3", r.get("in_m3"))),
            summed(r, "entry_m3 retained_m3 mobile_m3 out_m3"),
        )


def check(d):
    configs = list(matrix())
    params = {r["id"]: r for r in read(J, "inputs")}
    events = index(d, "events")
    origins = index(d, "origins", "phase origin")
    zones = index(d, "zones", "phase section")
    solids = index(d, "solids")
    timing = index(d, "timing", "section kind origin")
    classes = index(d, "classes", "origin class")
    refs = index(d, "upwind")
    exposure = index(d, "exposure")
    for group, count in [
        (events, 4),
        (exposure, 2),
        (origins, 12),
        (zones, 16),
        (timing, 24),
        (classes, 15),
        (solids, 4),
    ]:
        assert len(group) == len(configs) * count
    assert len(refs) == 4 * len(list(references()))
    for group in [events, origins, zones]:
        for row in group.values():
            budgets(row)
    for row in classes.values():
        budgets(row, False)
    q_errors = []
    travel_errors = []
    for config in configs:
        site, path, seq, n, c, _ = config
        key = tuple(map(str, config))
        p = params[str(site)]
        Q = (
            0.03596318587850541 / (29.30675417834724 / 8)
            if site == 1641
            else 0.03005799226877129
        )
        L = float(p["L"])
        width = float(p["area"]) / L
        speed = (float(p["alpha"]) ** 2 * Q / width) ** (1 / 3)
        travel = L / speed
        for phase in ["first", "gap", "second", "tail"]:
            label = (*key, phase)
            row = events[label]
            assert float(row["max_cfl"]) <= 1
            for k in ["water_error", "mineral_error"]:
                assert 0 <= float(row[k]) <= TOL
            for k in ["out_m3", "export_kg"]:
                amount = float(row[k])
                assert math.isfinite(amount) and amount >= 0
                assert 0 <= float(solids[label]["dense_" + k]) <= amount * (1 + TOL)
            if phase == "gap":
                x = exposure[label]
                same(
                    float(x["history_m3"]),
                    summed(x, "still_history_m3 active_history_m3"),
                )
            if phase == "tail":
                for tag in range(1, 4):
                    for kind, field in [("water", "out_m3"), ("mineral", "export_kg")]:
                        t = timing[*key, "4", kind, str(tag)]
                        assert (float(t["first_s"]) >= 0) == (
                            float(origins[*label, str(tag)][field]) > 0
                        )
                        assert int(t["censored"]) == int(t["last_s"] == row["end_s"])
            if seq == "patch":
                H = Q / (width * speed)
                D = (
                    float(p["depression"])
                    if path == "profile"
                    else H / 2
                    if path in ("pond", "both")
                    else 0
                )
                same(
                    float(origins[*label, "3"]["water_in_m3"]), width * L * (H + D) / 4
                )
            assert float(row["wet_m"]) <= L * (1 + TOL)
            for j in ("1", "2", "3"):
                origin = origins[*label, j]
                if j != "3":
                    supply = (
                        2 * travel * Q
                        if j == "1" or phase in ("second", "tail")
                        else 0.0
                    )
                    same(float(origin["water_in_m3"]), supply)
                    same(
                        float(origin["input_kg"]),
                        supply * 0.6589020236634798 / 0.03596318587850541,
                    )
                if phase == "tail":
                    for k in (
                        "input_kg",
                        "det_kg",
                        "dep_kg",
                        "export_kg",
                        "suspended_kg",
                    ):
                        same(
                            math.fsum(
                                float(classes[*key, j, str(t)][k]) for t in range(1, 6)
                            ),
                            float(origin[k]),
                        )
            if label in refs:
                ref = refs[label]
                same(
                    summed(ref, "entry_m3 retained_m3 mobile_m3 out_m3"),
                    float(row["water_in_m3"]),
                )
                same(
                    summed(ref, "dep_kg export_kg suspended_kg"),
                    float(row["input_kg"]) + float(ref["det_kg"]),
                )
            if seq in ("forget", "erase", "donor"):
                base = events[key[0], path, "short", *key[3:], phase]
                for k in [
                    "water_in_m3",
                    "entry_m3",
                    "retained_m3",
                    "mobile_m3",
                    "out_m3",
                ]:
                    if phase in ("first", "gap") or seq == "donor":
                        assert base[k] == row[k]
                if seq == "donor":
                    assert float(row["det_kg"]) == 0
                if phase in ("first", "gap") and seq != "donor":
                    assert all(base[k] == row[k] for k in base if k != "sequence")
        for j in range(1, 5):
            for kind in ("water", "mineral"):
                for tag in ("1", "2", "3"):
                    t = timing[*key, str(j), kind, tag]
                    times = [
                        float(t[x])
                        for x in ("first_s", "p01_s", "p50_s", "p99_s", "last_s")
                    ]
                    assert times == sorted(times)
                    if tag == "2" and times[0] >= 0:
                        assert times[0] > float(events[*key, "gap"]["end_s"])
            if path in ("sealed", "storage"):
                # A plateau of height H advancing over virgin ground fills H+D.
                # Measure during the first input, before the cutoff wave exists.
                z = zones[*key, "first", str(j)]
                front = travel * j / 4 * (1.5 if path == "storage" else 1)
                expected = Q * (2 * travel - front)
                error = abs(float(z["out_m3"]) - expected) / (Q * 2 * travel)
                assert error <= TOL
                q_errors.append(error)
                dt = 2 * travel / math.ceil(3 * n / c)
                offset = (float(z["first_s"]) - front) / dt
                # Each first transfer is posted at the end of its containing
                # interval. Include arithmetic uncertainty at coincident edges.
                assert -TOL <= offset <= 1 + TOL, (key, j, offset)
                travel_errors.append(offset)
    trace = read(d, "trace")
    match = ("1641", "pond", "short", "256", "0.375", "1")
    same(
        max(float(r["stock_ratio"]) for r in trace),
        max(
            float(solids[*match, x]["peak_ratio"])
            for x in ("first", "gap", "second", "tail")
        ),
    )
    for k, src in [("out_m3", "out_m3"), ("export_kg", "out_kg")]:
        same(
            float(events[*match, "tail"][k]),
            math.fsum(float(r[src]) for r in trace if r["strip"] == "256"),
        )
    for r in trace:
        same(
            summed(r, "opening_kg in_kg det_kg"), summed(r, "out_kg dep_kg closing_kg")
        )
    print(len(configs), "coupled and", len(refs) // 4, "upwind controls")
    print(
        len(q_errors),
        "jump comparisons, max volume error",
        max(q_errors),
        "first transfers in steps",
        min(travel_errors),
        max(travel_errors),
    )
    for k in ("water_error", "mineral_error", "max_cfl"):
        print(k, max(float(r[k]) for r in events.values()))


if __name__ == "__main__":
    check(Path(sys.argv[1]))
