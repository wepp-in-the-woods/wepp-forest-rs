"""Compare 600 s pass products at fixed clock boundaries after the solver runs."""

import csv
import subprocess
import sys
from math import fsum
from pathlib import Path


def summary(out, reader, folder, idx, divisor, previous):
    (file,) = folder.glob("reports/*.hbp")
    text = subprocess.check_output([reader, file], text=True)
    result = {}
    for line in text.splitlines():
        date, slot, water, load = line.split()
        key = date, int(slot)
        assert key not in result
        result[key] = float(water), float(load)
    for j, unit in enumerate(("m3", "kg")):
        x = {k: v[j] for k, v in result.items()}
        peak = max(x, key=x.get) if x and max(x.values()) else ("", 0)
        if previous is None:
            metrics = ("",) * 5
        else:
            keys = sorted(previous.keys() | x.keys())
            a = [previous.get(k, (0.0, 0.0))[j] for k in keys]
            b = [x.get(k, 0.0) for k in keys]
            delta = [abs(q - p) for p, q in zip(a, b)]
            if any(delta):
                t = delta.index(max(delta))
                metrics = fsum(delta), *keys[t], a[t], b[t]
            else:
                metrics = 0.0, "", 0, 0.0, 0.0
        out.writerow(
            [idx, divisor, unit, fsum(x.values()), *peak, x.get(peak, 0.0), *metrics]
        )
    return result


if __name__ == "__main__":
    root = Path(sys.argv[1])
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        [
            "id",
            "divisor",
            "unit",
            "total",
            "date",
            "slot",
            "max_amount",
            "L1_from_previous",
            "max_change_date",
            "max_change_slot",
            "previous_amount",
            "amount",
        ]
    )
    for idx in sys.argv[2:]:
        previous = None
        for d in (1, 2, 4):
            previous = summary(
                out,
                root / "1/target/release/examples/intervals",
                root / "runs" / idx / str(d),
                idx,
                d,
                previous,
            )
