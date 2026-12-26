"""Reconstruct available water directly from the recorded fine-cell inputs."""

import csv
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent


def ledger(job, root, details):
    site, key = job["id"], job["key"]
    log = (root / (site + key + ".txt")).read_text()
    day = date.fromisoformat(job["date"])
    mark = f"DAY,{day.year},{day.timetuple().tm_yday}\n"
    _, found, text = log.partition(mark)
    assert found and "DAY," not in text
    error, bound = map(
        float, re.search(r"residual (\S+) m3 exceeds (\S+) m3", text).groups()
    )
    area = float(job["area_m2"])
    assert abs(error - float(job["residual_m3"])) <= bound
    eps = bound / area
    layers = []
    totals = []
    for row in csv.reader(text.splitlines()):
        tag = row[0]
        if tag == "IN":
            assert row[-1] == "true"
            _, st, ice, dry, prior, reserve, depth, dz, incoming, fc, ul = map(
                float, row[1:-1]
            )
            cells = []
            theta = []
        elif tag == "CELL":
            cells.append(tuple(map(float, row[1:])))
        elif tag == "OUT":
            outgoing, post = map(float, row[2:])
        elif tag == "THETA":
            theta.append(float(row[1]))
            if len(theta) < len(cells):
                continue
            layers.append(
                ((len(cells), dz, dry, fc, ul, prior, st, ice, depth, reserve), cells)
            )
            open_m = [max(0, dz / len(cells) - v[0]) for v in cells]

            def available(values, dry=dry, open_m=open_m):
                return sum((v - dry) * a for v, a in zip(values, open_m, strict=True))

            before = available([v[2] for v in cells]) + reserve
            after = available(theta) + post
            assert (
                abs(before - prior) <= eps
                and abs(after - st - (outgoing - incoming)) <= eps
            )
            assert abs(sum(v[1] for v in cells) - dry * depth - ice) <= eps
            details.append(
                {
                    "id": site,
                    "key": key,
                    "layer": len(layers),
                    "prior_m": prior,
                    "target_m": st,
                    "actual_m": after,
                    "ice_above_dry_m": ice,
                    "reserve_in_m": reserve,
                    "reserve_out_m": post,
                    "deficit_in_m": incoming,
                    "deficit_out_m": outgoing,
                }
            )
        elif tag == "SUM":
            if not totals:
                held = float(row[5]) + float(row[6])
            totals.append(float(row[-1]))
    assert abs(outgoing * area + error) <= bound
    assert max(totals) - min(totals) <= eps
    opening = held + sum(h[6] + h[7] + h[1] * h[2] for h, _ in layers)
    assert abs(totals[0] - opening - outgoing) <= eps, (
        site,
        key,
        opening,
        totals[0],
        outgoing,
    )
    if site == "663" and key == "daily-D-both":
        with (HERE / "niwot.in").open("w") as f:
            print(len(layers), file=f)
            for header, profile in layers:
                print(*header, file=f)
                for cell in profile:
                    print(*cell, file=f)
    return {
        "id": site,
        "key": key,
        "date": day,
        "first_layer": next(
            v["layer"]
            for v in details
            if v["id"] == site and v["key"] == key and v["deficit_out_m"] > eps
        ),
        "unmet_m": outgoing,
        "gain_m3": outgoing * area,
        "residual_m3": error,
        "unexplained_m3": error + outgoing * area,
        "bound_m3": bound,
        "mesh_range_m": max(totals) - min(totals),
    }


details = []
with (HERE.parent / "n4/failures.csv").open() as f:
    checks = [ledger(job, Path(sys.argv[1]), details) for job in csv.DictReader(f)]
for name, rows in [("layers", details), ("closure", checks)]:
    with (HERE / (name + ".csv")).open("w") as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
