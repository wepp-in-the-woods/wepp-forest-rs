"""Compare the two output locations in the 1990-2010 watershed replay."""
import csv
import math
from pathlib import Path
import sys

import pyarrow.parquet as pq


def read(path, table, identifier):
    values = {}
    for row in pq.read_table(Path(path) / "interchange" / (table + ".parquet")).to_pylist():
        key = (row[identifier], row["year"], row["julian"])
        assert key not in values
        values[key] = row
    return values


def check(path):
    outputs = read(path, "ebe_pw0", "element_id")
    balances = read(path, "chanwb", "Elmt_ID")
    assert outputs.keys() == balances.keys()
    assert len(outputs) == 15340
    for k, row in outputs.items():
        assert row["runoff_volume"] == balances[k]["Outflow (m^3)"]
        for field in ("runoff_volume", "peak_runoff", "sediment_yield"):
            assert math.isfinite(row[field]) and row[field] >= 0
    return outputs


def main(old, new):
    a, b = check(old), check(new)
    assert a.keys() == b.keys()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("element", "field", "operation", "parent", "candidate", "year", "julian",
                     "old_daily", "new_daily", "largest_daily_change"))
    for elem in (1450, 1909):
        keys = sorted(k for k in a if k[0] == elem)
        assert len(keys) == 7670
        for name in ("runoff_volume", "peak_runoff", "sediment_yield"):
            op = max if name == "peak_runoff" else math.fsum
            totals = [op(d[k][name] for k in keys) for d in (a, b)]
            k = max(keys, key=lambda k: abs(b[k][name] - a[k][name]))
            writer.writerow((elem, name, op.__name__, *totals, *k[1:], a[k][name], b[k][name],
                             b[k][name] - a[k][name]))


if __name__ == "__main__":
    main(*sys.argv[1:])
