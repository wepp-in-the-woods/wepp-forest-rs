"""Replay frozen clocks and reconcile the coupled consumers against the span ledger."""

import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from couple import S4

# isort: split
from audit import gamma
from run import IDS, products, timing
from scores import REFERENCE, read

S0 = S4.parent / "20261222_s0_water"
WATER = (b"STORE ", b"WATER ", b"EXIT ", b"DAY ", b"MGMT ", b"HOURS ", b"balance=")
MINERAL = (b"MASS span ", b"BINS span ", b"SUPPLY span ", b"TAG ", b"STOCK ")
FIELDS = {
    "element": "SedLeave Enrich",
    "pass": "tdet tdep sedcon_1 sedcon_2 sedcon_3 sedcon_4 sedcon_5 clot slot saot laot sdot tcs oalpha",
    "loss": "In Flow Exiting",
    "ebe": "IR-det Av-det Mx-det Det-point Av-dep Max-dep Dep-point Sed.Del ER Det-Len Dep-Len",
    "wq.daily": "runoff_n sediment_n vertical_n runoff_p sediment_p vertical_p",
}


def save(path, rows):
    with path.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def trace(path, expected=None):
    water = hashlib.sha256()
    mineral = hashlib.sha256()
    shifted = False
    solves = 0
    counters = []
    with path.open("rb") as stream:
        for line in stream:
            if line.startswith(b"SHIFT "):
                shifted = True
            if line.startswith(b"DONE"):
                shifted = False
            if shifted:
                continue
            if line.startswith(WATER):
                water.update(line)
            if line.startswith(b"TRACE "):
                counters.extend(re.findall(rb"\d+", line))
            if not line.startswith(MINERAL):
                continue
            mineral.update(line)
            if line.startswith(b"BINS "):
                solves += int(line.split()[6])
            if expected is not None and line.startswith(b"MASS "):
                _, _, d, k, dt, t, rest = line.split(None, 6)
                row = np.fromstring(rest.translate(None, b"[],"), sep=" ")
                assert len(row) == 18
                gross, exits, bins = expected
                j = int(d) - 1
                gross[j] += row[:2]
                exits[j, int(k) - 1] += row[8:13].sum()
                if int(k) == exits.shape[1]:
                    assert int(dt) <= 10 or not row[8:13].any()
                    bins[j, int(t) // 10] += row[8:13]
    return water.hexdigest(), mineral.hexdigest(), list(map(int, counters)), solves


def table(folder, kind):
    return pq.read_table(folder / f"out/interchange/H.{kind}.parquet")


def columns(table, names):
    return np.column_stack([table[k].to_numpy() for k in names.split()])


def masses(p):
    return columns(p, "sedcon_1 sedcon_2 sedcon_3 sedcon_4 sedcon_5") * columns(
        p, "runvol"
    )


def check(i, root, prior, manifest, changed):
    clean = root / "clean/check" / str(i)
    probe = root / "probe/check" / str(i)
    prior = prior / str(i)
    ref = {
        r["path"]: r["sha256"]
        for r in read(REFERENCE / "products.csv")
        if int(r["id"]) == i
    }
    result = products(clean)
    assert (
        ref == products(prior)
        and result == products(probe)
        and result.keys() == ref.keys()
    ), i
    for path, sha in sorted(result.items()):
        diff = set()
        if sha != ref[path] and path.endswith(".parquet"):
            kind = Path(path).name[2:-8]
            a, b = table(prior, kind), table(clean, kind)
            assert a.schema == b.schema and len(a) == len(b)
            diff = {k for k in b.column_names if not a[k].equals(b[k])}
            allowed = (
                {"In Flow Exiting"} if kind == "loss" else set(FIELDS[kind].split())
            )
            assert diff <= allowed, (i, kind, diff)
        elif path.endswith("H.reporting.json"):
            meta = json.loads((clean / path).read_text())["generation"]
            assert (
                meta["hills"]
                == json.loads((prior / path).read_text())["generation"]["hills"]
            )
            for name, checksum in meta["sha256"].items():
                assert result["out/interchange/" + name] == checksum
        elif sha != ref[path]:
            assert path in ("out/H1.hbp", "budget.csv"), path
        manifest.append(
            {
                "id": i,
                "path": path,
                "sha256": sha,
                "same_as_transient": int(sha == ref[path]),
                "changed_columns": "|".join(sorted(diff)),
            }
        )
    (s0,) = [r for r in read(S0 / "verified.csv") if int(r["id"]) == i]
    (s4,) = [r for r in read(S4 / "checks.csv") if int(r["id"]) == i]
    days = int(s0["days"])
    n = int(timing.CASES[i]["ofes"])
    gross = np.zeros((days, 2))
    bins = np.zeros((days, 144, 5))
    exits = np.zeros((days, n))
    audit = trace(probe / "log", (gross, exits, bins))
    old = trace(prior / "log")
    water, mineral, counts, solves = audit
    assert audit == old, (i, audit, old)
    assert water == s0["daily_sha256"] and solves == int(s4["solves"]), (
        i,
        water,
        solves,
    )
    assert counts == [
        int(s0[k])
        for k in [
            "wave_digest",
            "full_erosion",
            "full_wq",
            "full_records",
            "pass_days",
            "steps",
            "visits",
            "packet_records",
        ]
    ]
    tol = gamma(int(s0["steps"]) + solves, 2**-53)

    def compare(actual, expected, quantum=0):
        np.testing.assert_allclose(
            actual,
            expected,
            rtol=tol,
            atol=quantum / 2,
            equal_nan=False,
            err_msg=str(i),
        )
        return np.max(abs(actual - expected), initial=0.0)

    p = table(clean, "pass")
    q = table(prior, "pass")
    calendar = {
        (r["year"], r["julian"]): j
        for j, r in enumerate(p.select(["year", "julian"]).to_pylist())
    }
    assert len(calendar) == days
    for key, j in calendar.items():
        if any(p[k][j] != q[k][j] for k in ("tcs", "oalpha")):
            changed.append(
                {
                    "id": i,
                    "year": key[0],
                    "julian": key[1],
                    "day": j + 1,
                    "runvol_m3": p["runvol"][j].as_py(),
                    "prior_tcs_h": q["tcs"][j].as_py(),
                    "tcs_h": p["tcs"][j].as_py(),
                    "prior_alpha": q["oalpha"][j].as_py(),
                    "alpha": p["oalpha"][j].as_py(),
                }
            )
    compare(columns(p, "tdet tdep"), gross)
    loads = bins.sum(axis=1)
    compare(masses(p), loads)
    total = loads.sum(axis=0)
    compare(
        table(clean, "loss")["In Flow Exiting"].to_numpy(),
        total / total.sum() if total.sum() else total,
    )
    (slope,) = (clean / "runs").glob("*.slp")
    width = float(
        [
            line
            for line in slope.read_text().splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ][2].split()[1]
    )
    for kind, col in [("ebe", "Sed.Del"), ("element", "SedLeave")]:
        t = table(clean, kind)
        values = np.array(
            [
                exits[calendar[r["year"], r["julian"]], r.get("ofe_id", n) - 1]
                for r in t.to_pylist()
            ]
        )
        compare(t[col].to_numpy() * width, values)
    raw = subprocess.check_output(
        [
            root / "probe/tree/target/release/examples/s5_pass",
            prior / "out/H1.hbp",
            clean / "out/H1.hbp",
        ]
    )
    actual = np.zeros_like(bins)
    hours = np.zeros((days, 24))
    events = np.zeros((days, 3))
    daily = np.zeros((days, 5, 3))
    for line in raw.splitlines():
        tag, *fields = line.split()
        if tag == b"D":
            j = calendar[tuple(map(int, fields[:2]))]
            events[j] = list(map(float, fields[2:]))
        elif tag == b"T":
            assert list(map(float, fields)) == [r["tcs"][j].as_py() for r in (q, p)]
        elif tag == b"C":
            daily[j, int(fields[0])] = list(map(float, fields[1:]))
        elif tag == b"M":
            actual[j, int(fields[0])] = list(map(float, fields[1:]))
        elif tag == b"H":
            hours[j, int(fields[0])] = float(fields[1])
        else:
            assert tag == b"END" and int(fields[0]) == int(s0["pass_days"])
    mask = events[:, 0] > 0
    compare(events[:, 0], p["runvol"].to_numpy(), 1e-9)
    compare(events[mask, 1], gross[mask, 1] + loads[mask].sum(axis=1), 1e-9)
    compare(events[mask, 2], gross[mask, 1], 1e-9)
    compare(daily[:, :, 0], loads)
    water = p["runvol"].to_numpy()
    stored = np.where(events[:, 0].astype(np.float32) == water, water, events[:, 0])
    compare(daily[:, :, 1] * stored[:, None], loads)
    compare(daily[mask, :, 2], columns(p, "clot slot saot laot sdot")[mask])
    compare(daily[:, :, 2] * loads.sum(axis=1)[:, None], loads)
    err = compare(actual, bins)
    hourly = compare(hours, bins.reshape(days, 24, 6, 5).sum(axis=(2, 3)))
    prev = masses(q).sum(axis=1)
    new = loads.sum(axis=1)
    (window,) = [
        r
        for r in read(S4 / "periods.csv")
        if int(r["id"]) == i and r["rule"] == "span" and r["window"] == "history"
    ]
    compare(
        np.array([prev.sum(), new.sum()]),
        np.array([float(window[k]) for k in ("ref_kg", "wave_kg")]),
    )
    diff = abs(prev - new)
    j = diff.argmax()
    return {
        "id": i,
        "days": days,
        "water_sha256": water,
        "span_sha256": mineral,
        "solves": solves,
        "files": len(result),
        "pass_days": s0["pass_days"],
        "events": mask.sum(),
        "max_bin_class_kg": err,
        "max_hour_kg": hourly,
        "prior_kg": prev.sum(),
        "wave_kg": new.sum(),
        "sum_abs_daily_kg": diff.sum(),
        "largest_day": "{:04d}/{:03d}".format(*list(calendar)[j]) if diff[j] else "",
        "prior_day_kg": prev[j],
        "wave_day_kg": new[j],
    }


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root, prior = map(Path, sys.argv[1:])
    rows, manifest, changed = [], [], []
    for i in IDS:
        print(i, flush=True)
        rows.append(check(i, root, prior, manifest, changed))
    save(root / "consumers.csv", rows)
    save(root / "products.csv", manifest)
    save(root / "timing_fields.csv", changed)
