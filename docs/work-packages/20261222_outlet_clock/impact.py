"""Measure the effect of the interval assignment fix at the production clock."""

import csv
import math
import subprocess
import sys
from pathlib import Path

from network import PAIR


def series(reader, path):
    text = subprocess.check_output([reader, path], text=True)
    return {
        (day, int(slot)): (float(water), float(mass))
        for day, slot, water, mass in (line.split() for line in text.splitlines())
    }


def compare(prior, root):
    reader = root / "1/target/release/examples/intervals"
    for n, deck in enumerate(PAIR, 1):
        name = f"H{n}.hbp"
        before = series(reader, prior / "side/1143/passes" / name)
        after = series(reader, root / "control" / str(deck) / name)
        keys = sorted(before.keys() | after.keys())
        for j, unit in enumerate(("m3", "kg")):
            a, b = [
                [s.get(key, (0.0, 0.0))[j] for key in keys] for s in (before, after)
            ]
            delta = [abs(x - y) for x, y in zip(a, b, strict=True)]
            i = delta.index(max(delta))
            yield (
                deck,
                unit,
                *keys[i],
                a[i],
                b[i],
                delta[i],
                math.fsum(delta),
                math.fsum(a),
                math.fsum(b),
            )

    def outlet(folder):
        with (folder / "sediment_budget.csv").open() as f:
            return {
                (int(r["year"]), int(r["day"])): float(r["outlet_kg"])
                for r in csv.DictReader(f)
            }

    old = outlet(prior / "side/1143/1")
    data = outlet(root / "net/1/1143/1")
    assert old.keys() == data.keys()
    delta = {k: abs(data[k] - v) for k, v in old.items()}
    key = max(delta, key=delta.get)
    yield (
        "outlet",
        "kg",
        f"{key[0]}/{key[1]:03}",
        "",
        old[key],
        data[key],
        delta[key],
        math.fsum(delta.values()),
        math.fsum(old.values()),
        math.fsum(data.values()),
    )


if __name__ == "__main__":
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(
        [
            "location",
            "unit",
            "date",
            "slot",
            "old",
            "new",
            "max_abs",
            "sum_abs",
            "old_total",
            "new_total",
        ]
    )
    w.writerows(compare(*(Path(x) for x in sys.argv[1:])))
