"""Reconcile the two tags, bound the native crossing and extract sample diagnostics."""

import csv
import math
import sys
from itertools import groupby
from pathlib import Path

from matrix import BASE, BLENDS, KEY, LAWS, lines, read

TOL = 1e-7
BASE_KEY = tuple(map(str, BASE))


def key(r):
    return tuple(r[f] for f in KEY)


def same(a, b):
    assert math.isclose(float(a), float(b), rel_tol=TOL), (a, b)


def sumfield(rows, f):
    return math.fsum(float(r[f]) for r in rows)


def quarter(rows, feed=False):
    # Given only the bin totals, bound composition in the bin containing
    # the crossing by assigning small aggregates last and first.
    mass = [float(r["tag_kg"]) + (float(r["feed_kg"]) if feed else 0) for r in rows]
    target = math.fsum(mass) / 4
    if not target:
        return [-1.0] * 3
    left = target
    prior = 0.0
    for r, m in zip(rows, mass, strict=True):
        small = float(r["out3" if feed else "tag3"])
        if left <= m:
            return [
                (prior + x) / target
                for x in (
                    max(0.0, left - (m - small)),
                    small * left / m,
                    min(small, left),
                )
            ]
        left -= m
        prior += small
    raise AssertionError("No crossing")


def sampled(rows):
    lo, mid, hi = quarter(rows)
    combined = quarter(rows, True)[1]
    fixed = rows[16:20]
    fixed_mass = sumfield(fixed, "tag_kg")
    fixed_share = sumfield(fixed, "tag3") / fixed_mass if fixed_mass else -1.0
    return lo, mid, hi, combined, fixed_share


def verify(d, full=False):
    [plateau] = read(d / "plateau.csv")
    T = float(plateau["travel_s"])
    volume = T * float(plateau["q_m3_s"])
    seed = float(plateau["deposit_kg"])
    same(2 * volume * float(plateau["feed_kg_m3"]), seed)
    w = {(r["blend"], int(r["class"])): r for r in read(d / "weights.csv")}
    assert len(w) == 20
    for name in (*BLENDS, "parent", "absent"):
        for f in ("abundance", "deposit_share", "parent_share"):
            same(sum(float(w[name, k][f]) for k in range(1, 6)), 1.0)
    raw = read(d / "runs.csv")
    runs = {key(r): r for r in raw}
    assert [",".join(k) for k in runs] == lines() + lines(True) and len(runs) == len(
        raw
    )
    balances = {}
    for k, rr in groupby(read(d / "balance.csv"), key):
        counts = list(rr)
        assert len(counts) == 10
        r = runs[k]
        balances[k] = counts
        for j, row in enumerate(counts):
            src, cl = divmod(j, 5)
            assert int(row["source"]) == src + 1 and int(row["class"]) == cl + 1
            start, locked, left, release, out, mobile = [
                float(x) for x in list(row.values())[-6:]
            ]
            assert min(start, locked, left, release, out, mobile) >= 0
            same(start, locked + left + out + mobile)
            expected = seed * float(w["parent" if src else k[0], cl + 1]["abundance"])
            same(start, expected / 2 if src else expected)
            if src == 0:
                same(release, out + mobile)
                same(locked, start * (1 - float(k[4])))
                if k[2] == "bulk":
                    same(out, float(r["tag_kg"]) * start / seed)
            else:
                assert release == locked == left == 0
        for f in ("out_kg", "mobile_kg"):
            suffix = "" if f == "out_kg" else "_mobile"
            same(sumfield(counts[:5], f), r["tag" + suffix + "_kg"])
            same(sumfield(counts[5:], f), r["feed" + suffix + "_kg"])
        for f in ("released_kg", "left_kg"):
            same(sumfield(counts, f), r[f])
    assert set(balances) == set(runs)
    for k, r in runs.items():
        n, steps = map(int, k[5:])
        assert float(r["error"]) <= TOL
        assert max(float(r[x]) for x in ["peak_g_l", "bed_peak_g_l"]) < float(
            plateau["capacity_kg_m3"]
        )
        same(r["input_kg"], seed / 2)
        same(r["seed_kg"], seed)
        start = {"early": 0.0, "middle": 0.5, "late": 1.0}[k[1]]
        same(r["feed_first_s"], T * (start + (n + 1) / steps))
        if "0" in k[3:5]:
            assert (
                float(r["tag_kg"]) == float(r["released_kg"]) == 0
                and float(r["early_share"]) == -1
            )
            continue
        same(r["first_s"], T * (3 * n / 4 + 1) / steps)
        times = [
            float(r[x])
            for x in ("first_s", "p01_s", "quarter_end_s", "p50_s", "p99_s", "last_s")
        ]
        assert times == sorted(times)
        if k[2] == "bulk":
            same(r["early_share"], w[k[0], 3]["abundance"])
        if k[0] == "parent" and k[2] == "initial":
            for f in ["early_share", "tag_kg", "left_kg", "peak_g_l"]:
                same(r[f], runs[(*k[:2], "parent", *k[3:])][f])
    # Keep the full class ledgers and native summary at every spacing.
    # Save the detailed bin series only for the reference clock and mesh.
    metrics = {}
    with (d / "history.csv").open() as f:
        for k, group in groupby(csv.DictReader(f), key):
            rows = list(group)
            assert len(rows) == 64 and k not in metrics
            r = runs[k]
            same(sumfield(rows, "tag_kg"), r["tag_kg"])
            same(sumfield(rows, "feed_kg"), r["feed_kg"])
            prior = 0.0
            for j, b in enumerate(rows, 1):
                assert int(b["bin"]) == j
                same(b["end_s"], j * T / 16)
                same(b["water_m3"], volume / 16)
                assert min(map(float, list(b.values())[len(KEY) :])) >= 0
                tag, feed, rel, left = (
                    float(b[x]) for x in ("tag_kg", "feed_kg", "released_kg", "left_kg")
                )
                same(rel + left, seed * float(k[4]))
                assert rel >= prior
                prior = rel
                for prefix, v in (("tag", tag), ("out", tag + feed), ("left", left)):
                    same(sum(float(b[prefix + str(i)]) for i in range(1, 6)), v)
            for j, row in enumerate(balances[k][:5], 1):
                same(sumfield(rows, "tag" + str(j)), row["out_kg"])
                same(rows[-1]["left" + str(j)], row["left_kg"])
            same(prior, r["released_kg"])
            stats = sampled(rows)
            assert stats[0] - TOL <= float(r["early_share"]) <= stats[2] + TOL
            metrics[k] = stats
    signals = d / "samples.csv"
    if full:
        assert set(metrics) == set(runs)
        with (d / "fine.csv").open() as stream:
            next(stream)
            for k, row in zip(runs, csv.reader(stream), strict=True):
                assert tuple(row[: len(KEY)]) == k
                a = row[len(KEY) :]
                assert len(a) == 256
                dense = [
                    {"tag_kg": m, "tag3": x}
                    for m, x in zip(a[::2], a[1::2], strict=True)
                ]
                same(sumfield(dense, "tag_kg"), runs[k]["tag_kg"])
                same(sumfield(dense, "tag3"), balances[k][2]["out_kg"])
                metrics[k] += tuple(quarter(dense))
        with signals.open("w") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(
                [
                    *KEY,
                    "lower",
                    "pooled",
                    "upper",
                    "untagged",
                    "fixed",
                    "lower32",
                    "pooled32",
                    "upper32",
                ]
            )
            writer.writerows([*k, *row] for k, row in metrics.items())
    else:
        assert set(metrics) == {k for k in runs if k[5:] == BASE_KEY}
    checks = read(signals)
    assert [key(r) for r in checks] == list(runs)
    for r in checks:
        k = key(r)
        if k in metrics:
            assert (
                tuple(
                    map(float, list(r.values())[len(KEY) : len(KEY) + len(metrics[k])])
                )
                == metrics[k]
            )
        assert (
            float(r["lower32"]) - TOL
            <= float(runs[k]["early_share"])
            <= float(r["upper32"]) + TOL
        )
        assert (
            float(r["lower32"]) >= float(r["lower"]) - TOL
            and float(r["upper32"]) <= float(r["upper"]) + TOL
        )
        assert (
            float(r["lower"]) - TOL
            <= float(runs[k]["early_share"])
            <= float(r["upper"]) + TOL
        )
    print(
        len(runs),
        "runs,",
        len(runs) * 10,
        "balances,",
        len(metrics) * 64,
        "windows, maximum closure",
        max(float(r["error"]) for r in raw),
    )
    for name in BLENDS:
        for law in LAWS:
            cases = [
                float(r["early_share"]) * 100
                for k, r in runs.items()
                if k[0] == name and k[2] == law and "0" not in k[3:5]
            ]
            print(name, law, len(cases), min(cases), max(cases))


def reduce_history(d):
    source = d / "history.csv"
    reduced = d / "reference.csv"
    with source.open() as f, reduced.open("w") as out:
        out.write(next(f))
        for line in f:
            if tuple(line.split(",", 7)[5:7]) == BASE_KEY:
                out.write(line)
    reduced.replace(source)


if __name__ == "__main__":
    path = Path(sys.argv[1])
    if "--reduce" in sys.argv:
        verify(path, True)
        reduce_history(path)
    verify(path)
