"""Compare selected experiments to their independent and earlier controls."""

import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
K = HERE.parent / "20261222_contact_settling"
J = HERE.parent / "20261221_hillslope_study"


def read(d, name):
    with (d / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def check(d):
    old = {
        (r["id"], r["n"], r["loaded"]): r
        for r in read(K, "events")
        if r["route"] == "exact" and r["c"] == "0.375" and r["method"] == "wet"
    }
    data = read(d, "events")
    assert len(data) == 288
    mineral = read(d, "minerals")
    assert len(mineral) == 18 * len(data)
    for r in data:
        if r["route"] == "exact" and r["n"] != "640":
            base = old.pop((r["id"], r["n"], r["loaded"]))
            for k in ("det_kg", "dep_kg", "export_kg", "mobile_kg"):
                assert math.isclose(float(r[k]), float(base[k]), rel_tol=1e-7), (
                    r,
                    base,
                )
    assert not old
    water = read(d, "water")
    assert len(water) == 114
    prior = {
        (r["id"], r["forcing"], r["n"], r["c"]): r
        for r in read(J, "totals")
        if r["mode"] == "muscl" and r["aligned"] == "false"
    }
    for r in water:
        if r["forcing"] == "fan":
            t = prior[r["id"], r["forcing"], r["n"], r["c"]]
            assert math.isclose(float(r["mean_L1"]), float(t["mean_L1"]), rel_tol=1e-7)
        elif r["forcing"] == "shock":
            assert float(r["mean_L1"]) <= 1e-7
    groups = defaultdict(list)
    for row in read(d, "sections"):
        if row["phase"] == "0" and row["c"] == "0.375":
            groups[
                tuple(row[k] for k in ["id", "n", "route", "contact", "loaded"])
            ].append(row)
    ref = defaultdict(list)
    for row in read(J, "reference"):
        if row["forcing"] == "pulse":
            ref[row["id"]].append(row)
    assert len(groups) == 72

    def difference(a, b, key):
        assert (
            [int(x["section"]) for x in a]
            == [int(x["section"]) for x in b]
            == list(range(1, 21))
        )
        return math.fsum(
            abs(float(x[key]) - float(y[key])) for x, y in zip(a, b, strict=True)
        )

    def switches(a, b, key):
        return sum(
            (float(x[key]) > 0) != (float(y[key]) > 0)
            for x, y in zip(a, b, strict=True)
        )

    with (d / "spatial.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "id",
                "n",
                "route",
                "contact",
                "loaded",
                "reference",
                "potential_kg",
                "abs_potential_kg",
                "potential_switches",
                "abs_det_kg",
                "det_switches",
                "abs_dep_kg",
                "dep_switches",
                "abs_mobile_kg",
            ]
        )
        for key, a in groups.items():
            site, n, route, contact, loaded = key
            for label, other in [
                ("continuous", ref[site]),
                ("same_grid_exact", groups[site, n, "exact", "face", loaded]),
                (
                    "finer_grid",
                    groups.get((site, str(int(n) * 2), route, contact, loaded)),
                ),
            ]:
                if not other:
                    continue
                vals = [
                    math.fsum(float(r["potential_kg"]) for r in other),
                    difference(a, other, "potential_kg"),
                    switches(a, other, "potential_kg"),
                ]
                if label != "continuous":
                    for k in ("det_kg", "dep_kg"):
                        vals.extend([difference(a, other, k), switches(a, other, k)])
                    vals.append(difference(a, other, "mobile_kg"))
                else:
                    vals.extend([""] * 5)
                w.writerow([*key, label, *vals])
    flows = read(d, "cycle")
    fate = read(d, "fate")
    assert len(flows) == 882 and len(fate) == 10 * len(flows)
    # From a zero wetting front, invert the integrated Green-Ampt
    # relation. If the first substep cannot fill all room needed beyond
    # depression storage, some water must pass before eventual exhaustion.
    soil = {r["id"]: r for r in read(J, "inputs")}
    for r in flows:
        if r["phase"] != "loss" or r["limit"] != "at":
            continue
        site = soil[r["id"]]
        ks, suction = float(site["ks"]), float(site["suction"])
        depth = float(r["depth_m"])
        required = depth - float(r["depression_m"])
        elapsed = (required - suction * math.log1p(required / suction)) / ks
        rate = (
            0.03596318587850541 / (29.30675417834724 / 8)
            if r["id"] == "1641"
            else 0.03005799226877129
        )
        length = float(site["L"])
        speed = (float(site["alpha"]) ** 2 * rate * length / float(site["area"])) ** (
            1 / 3
        )
        dt = 0.375 * length / (32 * 1.5 * speed * int(r["parts"]))
        assert (float(r["out_m"]) > 0) == (dt < elapsed), r
    exhausted = {}
    for r in fate:
        if r["origin"] == "1" and r["limit"] in ("at", "above"):
            key = tuple(
                r[x] for x in ["id", "path", "limit", "parts", "rewet", "class"]
            )
            # Refinement can expose flow before infiltration has exhausted
            # the strip. No further donor export is possible after exhaustion.
            assert float(r["suspended_kg"]) == 0
            if r["phase"] == "loss":
                exhausted[key] = r["export_kg"], r["dep_kg"]
            assert exhausted[key] == (r["export_kg"], r["dep_kg"])
            if r["parts"] == "1" or r["path"] == "capture":
                assert float(r["export_kg"]) == 0 and r["initial_kg"] == r["dep_kg"]
    for source, fields in [
        (water, ["water_error", "rate_error", "max_lead_s"]),
        (data, ["source_error", "before_dep_kg", "early_cross_kg"]),
        (flows, ["water_error"]),
        (read(d, "geometry"), ["peak_stock_error", "peak_area_error"]),
    ]:
        print({key: max(float(r[key]) for r in source) for key in fields})


if __name__ == "__main__":
    check(Path(sys.argv[1]))
