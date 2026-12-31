"""Compact validated R4d daily parity evidence by arm and year."""

import csv
import sys
from collections import Counter
from pathlib import Path

from bench_network import ROOT, read


def main(w):
    with (ROOT / "r4c/results/annual.csv").open() as f:
        before = {(r["arm"], int(r["year"])): r for r in csv.DictReader(f)}
    expected = {(r["arm"], int(r["hill"])): r for r in read("activity.csv")}
    out = []
    for a in ["A", "D0", "D1"]:
        years = {y: Counter() for y in range(1980, 2004)}
        for h in range(1, 865):
            totals = Counter()
            with (w / "daycheck" / a / f"{h}.csv").open() as f:
                for year, raw in zip(years, csv.reader(f), strict=True):
                    hill, y, n, e, z, g, _temp, old, new, *_timers, compressed = map(
                        int, raw
                    )
                    assert (hill, y) == (h, year)
                    assert n == 365 + int(year % 4 == 0) and 0 <= g <= z <= e <= n
                    assert old == 72 * n + 7288 * e
                    assert new == 72 * n + 7280 * (e - z) + 1424 * z
                    years[y].update(
                        days=n,
                        events=e,
                        zero=z,
                        completed=g,
                        dense=old,
                        compact=new,
                        stored=compressed,
                    )
                    totals.update(events=e)
            # R4 published per-hill event counts for the two timing arms.
            if a == "D1":
                continue
            assert totals["events"] == int(expected[a, h]["events"]), (a, h)
        for y, r in years.items():
            if a != "D1":
                ref = before[a, y]
                for k in ["events", "days", "zero", "stored", "dense"]:
                    assert r[k] == int(ref[k])
                assert r["compact"] + 16 * r["events"] == int(ref["compact"])
                assert r["completed"] == int(ref["gross"])
            out.append({"arm": a, "year": y, **r})
        print(
            a,
            sum(r["days"] for r in years.values()),
            sum(r["events"] for r in years.values()),
            sum(r["zero"] for r in years.values()),
            *[
                round(max(r[k] for r in years.values()) / 2**20, 2)
                for k in ["dense", "compact"]
            ],
        )
    with (w / "results/annual.csv").open("w") as f:
        writer = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
