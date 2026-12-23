"""Reconcile all tables independently of the Rust accounting."""

import math
import sys
from collections import defaultdict
from pathlib import Path

from collect import comparisons
from sweep import HERE, LOCAL, RULES, local_check, matrix, read

TOL = 1e-7
fields = ["id", "loss", "sequence", "n", "c", "erosion", "strip", "rule", "phase"]
stocks = [
    "input_kg",
    "det_kg",
    "dep_kg",
    "out_kg",
    "mobile_kg",
    "held_kg",
    "stranded_kg",
]
flows = [
    "capture_kg",
    "direct_kg",
    "drain_kg",
    "release_held_kg",
    "release_stranded_kg",
]


def same(a, b):
    assert math.isclose(float(a), float(b), rel_tol=TOL), (a, b)


def key(r):
    return tuple(r[k] for k in fields)


def amount(r, cols):
    return math.fsum(float(r[k]) for k in cols)


def reconcile(r):
    same(amount(r, stocks[:2]), amount(r, stocks[2:]))
    for k, v in r.items():
        if k.endswith(("_kg", "_m3")):
            assert float(v) >= 0 and math.isfinite(float(v)), (k, r)
    if "capture_kg" in r:
        same(r["capture_kg"], amount(r, ["held_kg", "drain_kg", "release_held_kg"]))
        same(
            amount(r, ["direct_kg", "drain_kg"]),
            amount(r, ["stranded_kg", "release_stranded_kg"]),
        )


def check(d):
    local_check(d)
    # In the absence of local detachment or release, proportional
    # partition, advection and settling cannot enrich any class beyond
    # its inlet concentration. Initial patch water is clear.
    inlet = {}
    for site in read(HERE.parent / "20261221_hillslope_study" / "inputs.csv"):
        concentration = 0.6589020236634798 / 0.03596318587850541
        inlet[site["id"]] = [
            concentration * float(f) for f in site["particles"].split()[2::8]
        ]
        assert len(inlet[site["id"]]) == 5
    rrows = read(d / "results.csv")
    results = {key(r): r for r in rrows}
    phases = ["first", "gap", "second", "tail"]
    configs = list(matrix())
    expected = {
        (*map(str, config[:6]), strip, rule, phase)
        for config in [LOCAL, *configs]
        for strip in (["201", "256"] if config == LOCAL else ["0"])
        for rule in RULES
        for phase in phases
    }
    assert len(results) == len(rrows) and set(results) == expected
    water = {}
    for r in read(d / "water.csv"):
        k = tuple(r[x] for x in fields[:5] + ["phase"])
        assert k not in water
        water[k] = r
        same(
            r["water_in_m3"],
            amount(r, ["entry_m3", "mobile_m3", "retained_m3", "out_m3"]),
        )
    assert len(water) == len(configs) * 2
    totals = defaultdict(dict)
    for r in read(d / "balance.csv"):
        reconcile(r)
        origin = r["origin"]
        if origin == "2" and r["phase"] in ["first", "gap"]:
            assert float(r["input_kg"]) == 0
        if origin != "3":
            assert float(r["det_kg"]) == 0
        if origin == "3" and r["strip"] == "0":
            assert float(r["input_kg"]) == 0
        rows = totals[key(r)]
        label = (int(origin), int(r["class"]))
        assert label not in rows
        rows[label] = r
    peaks = {key(r): r for r in read(d / "peaks.csv")}
    for k, r in results.items():
        reconcile(r)
        assert set(totals[k]) == {(j, i) for j in range(1, 4) for i in range(1, 6)}
        for field in stocks + flows:
            same(r[field], math.fsum(float(x[field]) for x in totals[k].values()))
        ref = results[(*k[:-2], "Passive", k[-1])]
        assert r["water_m3"] == ref["water_m3"] and r["input_kg"] == ref["input_kg"]
        if r["strip"] == "0":
            same(r["water_m3"], water[(*k[:5], k[-1])]["out_m3"])
        if r["erosion"] == "off":
            assert float(r["det_kg"]) == 0
            if r["rule"] == "Retain":
                w = water[(*k[:5], k[-1])]
                for j, bound in enumerate(inlet[k[0]], 1):
                    for field, vol in [
                        ("mobile_kg", "mobile_m3"),
                        ("held_kg", "retained_m3"),
                        ("out_kg", "out_m3"),
                    ]:
                        observed = math.fsum(
                            float(totals[k][tag, j][field]) for tag in (1, 2, 3)
                        )
                        assert observed <= bound * float(w[vol]) * (1 + TOL), (
                            k,
                            field,
                            j,
                            observed,
                            bound,
                        )
        if r["loss"] == "sealed":
            assert all(r[x] == ref[x] for x in r if x != "rule")
        if r["rule"] in ("Passive", "Retain"):
            assert amount(r, flows[-2:]) == 0
        if r["rule"] == "Ponded":
            assert float(r["release_stranded_kg"]) == 0
        s = peaks[k]
        assert float(s["ratio"]) == float(r["peak_ratio"])
        assert float(s["release_kg"]) <= float(s["stock_kg"])
        if float(s["release_kg"]) > 0:
            assert s["dry"] == "1" or (s["empty"] == "1" and s["rule"] == "Refill")
        assert 0 <= float(r["error"]) <= TOL
        stamps = [float(r[x + "_s"]) for x in ("first", "p01", "p50", "p99", "last")]
        assert stamps == sorted(stamps) and (stamps[0] >= 0) == (float(r["out_kg"]) > 0)
    grouped = defaultdict(list)
    for r in read(d / "history.csv"):
        reconcile(r)
        grouped[key(r)].append(r)
    assert set(grouped) == expected
    for k, rows in grouped.items():
        assert (
            len(rows)
            == {
                "first": 16,
                "second": 16,
                "gap": 64 if k[2] == "late" else 4,
                "tail": 32,
            }[k[-1]]
        )
        assert all(results[k][x] == v for x, v in rows[-1].items())
        ref = grouped[(*k[:-2], "Passive", k[-1])]
        for a, b in zip(rows, ref, strict=True):
            assert a["end_s"] == b["end_s"] and a["water_m3"] == b["water_m3"]
    for r in read(d / "local.csv"):
        same(
            amount(
                r,
                [
                    "opening_kg",
                    "opening_held_kg",
                    "opening_stranded_kg",
                    "in_kg",
                    "det_kg",
                ],
            ),
            amount(r, stocks[2:]),
        )
    pairs = read(d / "paired.csv")
    assert len(pairs) == 4 * len(configs)
    for r in pairs:
        if r["loss"] == "sealed":
            assert float(r["max_out_gap_kg"]) == float(r["max_dep_gap_kg"]) == 0
    diffs = read(d / "refinement.csv")
    assert len(diffs) == 10 * len(list(comparisons()))
    for r in diffs:

        def endpoint(prefix, r=r):
            k = (
                "1641",
                "pond",
                "short",
                r[prefix + "n"],
                r[prefix + "c"],
                r["erosion"],
                "0",
                r["rule"],
                "tail",
            )
            return float(results[k][r["quantity"] + "_kg"])

        same(r["end_delta_kg"], endpoint("next_") - endpoint(""))
        assert 0 <= float(r["mean_gap_kg"]) <= float(r["max_gap_kg"])
    print(len(configs), "planes, 2 isolated strips,", len(results), "phase balances")
    print(
        "Maximum relative errors",
        max(float(r["error"]) for r in rrows),
        max(float(r["water_error"]) for r in water.values()),
    )


if __name__ == "__main__":
    check(Path(sys.argv[1]))
