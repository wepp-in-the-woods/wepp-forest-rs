"""Audit the rectangular admission experiment using the previous section ledger."""

import csv
import json
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from history import EDGES, inspect
from study import FRONT

# isort: split
# study installs the frozen analytical-front package and its dependencies.
from reduce import (
    BASE,
    DIVISORS,
    GRIDS,
    budget,
    capture,
    check_return,
    reference,
    summarize,
    write,
)

MODES = ("point", "flux", "first", "section", "all")
CLOCKS = (375, 750)
METRICS = (
    "above_m2_s",
    "potential_kg",
    "detached_kg",
    "deposit_kg",
    "exported_kg",
    "local_export_kg",
    "storage_kg",
    "toe_L1_over_V",
    "mean_L1_over_V",
)
IDS = ("fixture", "mode", "n", "clock")


def key(row):
    label, mode = row["fixture"].split("-")
    return label, mode, row["n"], row["hz"]


def identification(k):
    return dict(zip(IDS, k, strict=True))


def filename(folder, k):
    return folder / "1641/observer/runs" / ("-".join(map(str, k)) + ".bin")


def compare_controls(totals, zones):
    with (FRONT / "total.csv").open() as f:
        previous = {
            (r["fixture"], int(r["n"])): r for r in csv.DictReader(f) if r["hz"] == "64"
        }
    with (BASE / "trial.csv").open() as f:
        pulses = {
            int(r["n"]): r
            for r in csv.DictReader(f)
            if r["fixture"] == "tail" and r["mode"] == "pulse" and r["hz"] == "64"
        }
    fields = {
        "above_m2_s": "above_m2_s",
        "peak_Pa": "peak_Pa",
        "detached_kg": "rill_kg",
        "deposit_kg": "deposited_kg",
        "exported_kg": "exported_kg",
        "storage_kg": "closing_kg",
        "outlet_m3": "toe_m3",
        "storage_m3": "closing_m3",
    }
    for (label, mode, n, c), t in totals.items():
        if c != 64:
            continue
        if mode == "pulse":
            for field, old in fields.items():
                budget(t[field], float(pulses[n][old]))
        else:
            for field in (*fields, "potential_kg", "local_export_kg"):
                assert t[field] == float(previous[label, n][field]), (label, n, field)
    with (FRONT / "zone.csv").open() as f:
        for row in csv.DictReader(f):
            if row["hz"] == "64" and int(row["n"]) <= 160:
                current = zones[row["fixture"], "point", int(row["n"]), 64][
                    int(row["section"]) - 1
                ]
                for field in row:
                    if field.startswith(("input", "new", "out", "deposit", "mobile")):
                        assert current[field] == float(row[field])


def deltas(totals, groups):
    for k, t in sorted(totals.items()):
        label, mode, n, c = k
        if c == 64:
            continue
        for axis, prev in [
            ("space", (label, mode, n // 2, c)),
            ("time", (label, mode, n, 750) if c == 375 else None),
            ("treatment", (label, "flux", n, c) if mode != "flux" else None),
        ]:
            if prev not in totals:
                continue
            row = {"axis": axis, **identification(k)}
            for field in METRICS:
                row[field] = t[field] - totals[prev][field]
            for field in ("above_m2_s", "detached_kg"):
                row["switch_" + field] = sum(
                    (r[field] > 0) != (s[field] > 0)
                    for r, s in zip(groups[k], groups[prev], strict=True)
                )
            yield row


def reduce_runs(folder, dest):
    data = capture(folder)
    a, b = data["ANCHOR"]
    (law,) = data["LAW"]
    (ret,) = data["RETURN"]
    check_return(ret, b)
    ref = reference(a, law, {r["slope"]: r for r in data["ROOT"]})
    totals = {key(r): r for r in data["TOTAL"]}
    groups = defaultdict(list)
    for z in data["ZONE"]:
        groups[key(z)].append(z)
    expected = {
        (label, m, n, c)
        for label in DIVISORS
        for m in MODES
        for n in GRIDS
        for c in CLOCKS
    }
    expected.update(
        (label, "point", n, 64) for label in DIVISORS for n in GRIDS if n <= 160
    )
    expected.update(("loaded", "pulse", n, 64) for n in GRIDS if n <= 160)
    assert len(data["TOTAL"]) == len(expected) and expected == set(totals) == set(
        groups
    )
    for k, t in totals.items():
        for r in [t, *groups[k]]:
            del r["fixture"], r["n"], r["hz"]
            r.update(identification(k))
        summarize(t, groups[k], ref, a)
        if k[1] == "pulse":
            # The pulse control has no rectangular analytical reference.
            for r in [t, *groups[k]]:
                for f in (
                    "reference_m2_s",
                    "reference_potential_kg",
                    "hydraulic_gap_kg",
                    "iterative_m2_s",
                    "wrong_sections",
                    "exact_sections",
                ):
                    if f in r:
                        r[f] = ""
    compare_controls(totals, groups)
    jobs = []
    for k in sorted(totals):
        label, m, n, c = k
        path = filename(folder, k)
        if m == "point" and c != 64:
            assert (
                path.read_bytes()
                == filename(folder, (label, "flux", n, c)).read_bytes()
            )
        if label == "clear":
            assert (
                path.read_bytes() == filename(folder, ("loaded", m, n, c)).read_bytes()
            )
        jobs.append((k, path, a, a["slot_s"] / DIVISORS[label]))
    charts = {"edges": EDGES, "series": {}}
    with ProcessPoolExecutor(8) as workers:
        for k, metrics, plot in workers.map(inspect, jobs):
            t = totals[k]
            for z, detail in zip(groups[k], metrics, strict=True):
                budget(z["outlet_m3"], detail["history_m3"])
                z.update(detail)
            t["nominal_s"] = metrics[0]["nominal_s"]
            t["steps"] = metrics[0]["steps"]
            t["mean_L1_over_V"] = sum(m["L1_over_V"] for m in metrics) / 20
            t["toe_L1_over_V"] = metrics[-1]["L1_over_V"]
            t["prefront_m3"] = metrics[-1]["prefront_m3"]
            if plot:
                charts["series"]["-".join(map(str, k))] = plot
    # Compare every recorded field except treatment identifiers.
    for k in sorted(totals):
        label, m, n, c = k
        if c == 64:
            continue
        for other in (
            ["flux"]
            if m == "point"
            else ["section"]
            if m == "first" and n == 20
            else []
        ):
            j = label, other, n, c
            for r, s in zip(
                [totals[k], *groups[k]], [totals[j], *groups[j]], strict=True
            ):
                assert r | {"mode": other} == s, (k, j)
    dest.mkdir()
    keys = sorted(totals)
    write(dest, "changes", list(deltas(totals, groups)))
    write(dest, "totals", [{**identification(k), **totals[k]} for k in keys])
    # Retain full outlet classes. The generated scratch log also contains
    # both origins at every interior section, checked before reduction.
    classes = [
        f
        for f in groups[keys[0]][0]
        if f.startswith(
            (
                "new",
                "out1_",
                "out2_",
                "input",
                "deposit1_",
                "deposit2_",
                "mobile1_",
                "mobile2_",
            )
        )
    ]

    def compact(k, z):
        return {
            **identification(k),
            **{field: v for field, v in z.items() if field not in classes},
        }

    write(
        dest,
        "sections",
        [
            compact(k, z)
            for k in keys
            for z in groups[k]
            if not (k[1] == "point" and k[3] != 64)
        ],
    )
    write(
        dest,
        "outlet",
        [
            {
                **identification(k),
                **{f: groups[k][-1][f] for f in classes if f.startswith("out")},
            }
            for k in keys
        ],
    )
    (dest / "plot.json").write_text(json.dumps(charts, separators=(",", ":")))
    print(
        len(keys),
        "runs",
        len(data["ZONE"]),
        "sections",
        sum(t["steps"] * 20 for t in totals.values()),
        "interval crossings",
    )
    for field in ("class_error", "water_error"):
        print(field, max(t[field] for t in totals.values()))


if __name__ == "__main__":
    reduce_runs(*map(Path, sys.argv[1:]))
