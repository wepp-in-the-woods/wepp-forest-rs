"""Replay the original S8 fixed-depth solves, then count admissible roots directly."""

import csv
import math
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

from analysis import EPS, LIMIT, NU, inventory

work, archive = map(Path, sys.argv[1:])
old = Path(__file__).resolve().parents[2] / "20261222_s8_blackwood/calibration"
area = {
    (r["hill"], r["ofe"]): float(r["area_m2"])
    for r in csv.DictReader((old / "areas.csv").open())
}
assert len(area) == 2335
centers = {("1997", "1"): "jan97", ("2005", "365"): "dec05", ("2018", "97"): "apr18"}
states = []
for hill in range(1, 602):
    for line in (archive / f"work/H{hill}/trace.log").read_text().splitlines():
        if not line.startswith("SET 1 "):
            continue
        _, _, year, j, ofe, *state = line.split()
        if key := centers.get((year, j)):
            states.append(" ".join([key, str(hill), ofe, *state]))
assert len(states) == len(centers) * len(area)
with (work / "fixed.csv").open("w") as out:
    subprocess.run(
        [work / "original", "states"],
        input="\n".join(states) + "\n",
        stdout=out,
        text=True,
        check=True,
    )
assert (work / "fixed.csv").read_bytes() == (archive / "depths.csv").read_bytes()
groups = defaultdict(dict)
cache = {}
for r in csv.DictReader((work / "fixed.csv").open()):
    h, s, c, l, z = map(
        float, (r["h_m"], r["slope"], r["cover"], r["lai"], r["height"])
    )
    if (h, s, c, l, z) not in cache:
        cache[h, s, c, l, z] = inventory(h, s, c, l, z)
    roots = cache[h, s, c, l, z]
    q, other = float(r["q_m2_s"]), float(r["seed_q_m2_s"])
    for v in (q, other):
        branch = "high" if v / NU > LIMIT else "low"
        # Both source acceptance criteria apply, including thin films.
        # See analysis.py for the inverse residual slope bound.
        assert abs(v - roots[branch][0]) <= 2 * max(1e-12 * v, 1e-18)
    changed = (q / NU > LIMIT) != (other / NU > LIMIT)
    assert not changed or len(roots) == 2
    group = groups[r["event"], c, h * 1000]
    oid = (r["hill"], r["ofe"])
    assert oid not in group
    group[oid] = (changed, len(roots) == 2)
with (work / "area.csv").open("w") as out:
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(
        [
            "event",
            "cover",
            "depth_mm",
            "ofes",
            "two_roots",
            "seeds_differ",
            "missed",
            "two_roots_area_pct",
            "seeds_differ_area_pct",
        ]
    )
    archived = list(csv.DictReader((old / "enhanced/depths.csv").open()))
    assert len(archived) == len(groups) == 36
    # Comparing a ratio of two positive sums to the S8 pandas reductions.
    # Allow a full linear summation error in both numerator and denominator.
    pct_error = 100 * (2 * len(area) + 2) * EPS
    for r in archived:
        key = r["event"], float(r["cover"]), float(r["depth_mm"])
        group = groups[key]
        assert group.keys() == area.keys()
        diff, both = ({oid for oid, pair in group.items() if pair[k]} for k in (0, 1))

        def pct(ids):
            return (
                100
                * math.fsum(a for oid, a in area.items() if oid in ids)
                / math.fsum(area.values())
            )

        assert abs(pct(diff) - float(r["alternate_branch_area_pct"])) <= pct_error
        writer.writerow(
            [
                *key,
                len(group),
                len(both),
                len(diff),
                len(both - diff),
                pct(both),
                pct(diff),
            ]
        )
