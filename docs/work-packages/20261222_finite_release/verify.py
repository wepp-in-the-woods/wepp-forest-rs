"""Check and reduce the scratch tables. Recheck saved evidence without a build."""

import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

from flush import CASES
from run_release import CONFIGS, EXTRA, OLD, RULES, collect, sweep

sys.path.insert(0, str(OLD))
from check import TOL, amount, flows, key, reconcile, same, stocks

read = sweep.read
HERE = Path(__file__).resolve().parent
PHASES = ("first", "gap", "second", "tail")


def unit(d):
    rows = read(d / "controls.csv")
    tests = {(r["test"], r["rule"], int(r["parts"])): r for r in rows}
    assert len(rows) == len(tests) == 175
    for (name, rule, n), r in tests.items():
        v, t, feed, bed, x, f, end, out = [float(r[z]) for z in list(r)[3:]]
        assert min(v, t, feed, bed, x, f, end, out) >= 0
        same(bed, end + x)
        same(out, v * feed + x + f)
        room = max(0.0, v * (1 - feed))
        assert x + f <= room * (1 + TOL)
        if rule != "Instant":
            assert x + f <= t * (1 + TOL)
        if not room or not bed or not t or rule == "Retain":
            assert x == 0
        if rule == "Finite":
            expected = 0 if not v else min(bed, room * -math.expm1(-t / v))
            same(x, expected)
        if rule == "Instant":
            same(x, min(bed, room) if t else 0)
        if name in ("split", "compete") and rule != "Clipped":
            for field in ("release_kg", "fresh_kg", "closing_kg", "out_kg"):
                assert math.isclose(
                    float(r[field]),
                    float(tests[name, rule, 1][field]),
                    rel_tol=TOL,
                    abs_tol=n * math.ulp(bed),
                )
        if name == "compete" and rule in ("Class", "Finite"):
            same(x + f, 1 - math.exp(-1))
        if name.startswith("restart"):
            ref = tests["continuous" + name[-1], rule, 1]
            assert list(r.values())[1:] == list(ref.values())[1:]
    # Clear carrier, s5=1/2 empties at common effort 1/8, s4=1/4
    # at 1/4. Active share falls from 1 to 1/2 then 1/4.
    spent = -math.log(7 / 8) - 2 * math.log((13 / 16) / (7 / 8))
    exact = 1 - (13 / 16) * math.exp(-(1 - spent) / 4)
    assert math.isclose(
        float(tests["split", "Class", 1]["release_kg"]), exact, rel_tol=1e-14
    )
    assert (
        float(tests["split", "Clipped", 1]["release_kg"])
        < float(tests["split", "Clipped", 64]["release_kg"])
        < exact
    )
    print(len(rows), "parcel checks. Exact sorted release", exact)


def check(d, full):
    unit(d)
    configs = [sweep.LOCAL, *CONFIGS]
    expected = {
        (*map(str, c[:6]), strip, rule, phase)
        for c in configs
        for strip in (["201", "256"] if c == sweep.LOCAL else ["0"])
        for rule in RULES
        for phase in PHASES
    }
    results = read(d / "results.csv")
    by = {key(r): r for r in results}
    assert set(by) == expected and len(by) == len(results)
    reference = {key(r): r for r in read(OLD / "results.csv") if r["rule"] in RULES}
    assert all(by[k] == r for k, r in reference.items())
    water = read(d / "water.csv")
    assert water[: len(read(OLD / "water.csv"))] == read(OLD / "water.csv")
    assert len(water) == len(CONFIGS) * 2
    bywater = {}
    for r in water:
        k = tuple(r[t] for t in ["id", "loss", "sequence", "n", "c", "phase"])
        bywater[k] = r
        same(
            r["water_in_m3"],
            amount(r, ["entry_m3", "retained_m3", "mobile_m3", "out_m3"]),
        )
        if k[2] in ("clear", "clear8"):
            ref = bywater[(*k[:2], "short" if k[2] == "clear" else "late", *k[3:])]
            assert all(r[f] == ref[f] for f in r if f != "sequence")
    for k, r in by.items():
        reconcile(r)
        ref = by[(*k[:-2], "Retain", k[-1])]
        assert all(r[t] == ref[t] for t in ["water_m3", "input_kg", "end_s"])
        if k[6] == "0":
            same(r["water_m3"], bywater[(*k[:5], k[-1])]["out_m3"])
        if k[5] == "off":
            assert float(r["det_kg"]) == 0
        assert float(r["release_held_kg"]) == 0 and 0 <= float(r["error"]) <= TOL
        if k[1] == "sealed":
            assert all(r[f] == ref[f] for f in r if f != "rule")
        stamps = [float(r[t + "_s"]) for t in ["first", "p01", "p50", "p99", "last"]]
        assert stamps == sorted(stamps) and (stamps[0] >= 0) == (float(r["out_kg"]) > 0)
    totals = defaultdict(dict)
    for r in read(d / "balance.csv"):
        reconcile(r)
        if r["origin"] != "3":
            assert float(r["det_kg"]) == 0
        if r["origin"] == "2" and r["sequence"].startswith("clear"):
            assert float(r["input_kg"]) == 0
        tag = (int(r["origin"]), int(r["class"]))
        assert tag not in totals[key(r)]
        totals[key(r)][tag] = r
    assert set(totals) == {k for k in by if full or k[-1] == "tail"}
    for k, classes in totals.items():
        assert set(classes) == {(s, c) for s in range(1, 4) for c in range(1, 6)}
        for field in stocks + flows:
            same(by[k][field], math.fsum(float(r[field]) for r in classes.values()))
    if full:
        for name in ("local", "history", "balance", "peaks"):
            old = [r for r in read(OLD / (name + ".csv")) if r["rule"] in RULES]
            now = [
                r
                for r in read(d / (name + ".csv"))
                if r["rule"] in ("Passive", "Retain")
            ]
            assert now[: len(old)] == old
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
        for r in read(d / "history.csv"):
            reconcile(r)
    for r in read(d / "peaks.csv"):
        assert by[key(r)]["peak_ratio"] == r["ratio"]
    flush = read(d / "flush.csv")
    grouped = defaultdict(dict)
    for r in flush:
        reconcile(r)
        group = (r["sequence"], int(r["n"]), float(r["c"]))
        assert r["det_kg"] == "0" and float(r["error"]) <= TOL
        assert r["id"] == "1641" and r["loss"] == "pond" and r["phase"] == "tail"
        grouped[group][r["rule"]] = r
        if r["sequence"] == "clear":
            same(
                r["water_m3"],
                by[
                    (
                        "1641",
                        "pond",
                        "short",
                        r["n"],
                        r["c"],
                        "off",
                        "0",
                        "Retain",
                        "tail",
                    )
                ]["water_m3"],
            )
    assert len(flush) == len(CASES) * len(RULES) and set(grouped) == set(CASES)
    for rows in grouped.values():
        assert set(rows) == set(RULES)
        for k in ["input_kg", "water_m3", "end_s"]:
            assert len({r[k] for r in rows.values()}) == 1
    print(
        len(grouped),
        "clean refinement cases. Maximum source/class error",
        max(float(r["error"]) for r in flush),
    )
    restart = read(d / "restart.csv")
    assert len(restart) == 10
    for r in restart:
        assert float(r["release_kg"]) == int(r["contacts"]) == 0
        if r["rule"] != "Passive":
            assert float(r["stranded_kg"]) > 0
    for name, count in (("refinement", 10), ("gross", 3)):
        rows = read(d / (name + ".csv"))
        assert len(rows) == count * len(list(collect.comparisons()))
        for r in rows:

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
                return float(by[k][r.get("quantity", "release_stranded") + "_kg"])

            same(r["end_delta_kg"], endpoint("next_") - endpoint(""))
            assert float(r["max_gap_kg"]) >= abs(float(r["end_delta_kg"]))
    assert len(read(d / "paired.csv")) == len(CONFIGS) * 4
    print(
        len(CONFIGS),
        "planes including",
        len(EXTRA),
        "clear follow-ups.",
        len(by),
        "phase totals,",
        len(reference),
        "old matches,",
        len(totals) * 15,
        "class balances",
    )
    print(
        "Maximum mineral and water errors",
        max(float(r["error"]) for r in results),
        max(float(r["water_error"]) for r in water),
    )


def compact(d):
    for name in ("balance", "peaks"):
        path = d / (name + ".csv")
        rows = [r for r in read(path) if r["phase"] == "tail"]
        with path.open("w") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    path = Path(sys.argv[1])
    if "--reduce" in sys.argv:
        check(path, True)
        compact(path)
    check(path, False)
