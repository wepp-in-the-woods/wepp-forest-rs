"""Compare two Rule run lengths without conflating them with repeats at fixed duration."""

import csv
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq


def compare(pilot, full, output):
    rows = []
    for table, items in [
        ("reach_groundwater", ("hill_recharge_m3",)),
        ("gauge_groundwater", ("gauge_m3", "sediment_kg", "gauge_peak_m3_s")),
    ]:
        old, new = [
            pq.read_table(
                root / f"interchange/{table}.parquet", columns=["date", *items]
            )
            for root in (pilot, full)
        ]
        new = new.slice(0, len(old))
        assert old["date"].equals(new["date"])
        for field in items:
            a, b = old[field].to_numpy(), new[field].to_numpy()
            delta = b - a
            idx = np.flatnonzero(delta)
            worst = int(abs(delta).argmax())
            first = int(idx[0]) if len(idx) else 0
            rows.append(
                dict(
                    field=field,
                    rows=len(a),
                    changed=len(idx),
                    first_date=old["date"][first].as_py() if len(idx) else None,
                    first_reach=first % 315 + 1
                    if table.startswith("reach") and len(idx)
                    else None,
                    pilot=a[first],
                    full=b[first],
                    worst_date=old["date"][worst].as_py(),
                    worst_delta=delta[worst],
                    sum_delta=delta.sum() if field != "gauge_peak_m3_s" else None,
                )
            )
    with output.open("w") as stream:
        w = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
