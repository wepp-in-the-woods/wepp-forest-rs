"""Verify that the alternate controlling path changes only the timing report."""

import sys
from pathlib import Path

import pyarrow.parquet as pq
from station import S5

# isort: split
from consumers import read, save, timing

if not __debug__:
    raise SystemExit("Enable assertions")
root = Path(sys.argv[1])
site = root / "network"
a, b = [site / k for k in ("restored", "candidate")]


def checks(folder):
    return {
        str(p.relative_to(folder)): timing.digest(p)
        for p in folder.rglob("*")
        if p.is_file()
    }


old, new = checks(a), checks(b)
name = "interchange/tc_out.parquet"
assert len(old) == 20 and old.keys() == new.keys()
assert [x for x in old if old[x] != new[x]] == [name]
rows = []
changes = read(S5 / "timing_fields.csv")
paths = read(root / "paths.csv")
x, y = [pq.read_table(folder / name) for folder in (a, b)]
assert x.schema == y.schema
for l, r in zip(x.to_pylist(), y.to_pylist(), strict=True):
    if l == r:
        continue
    t = "Time of Conc (hr)"
    u, v = l.pop(t), r.pop(t)
    assert l == r
    (f,) = [row for row in changes if int(row["day"]) == l["sim_day_index"]]

    def winner(mode, day=f["day"]):
        branches = [p for p in paths if p["mode"] == mode and p["day"] == day]
        p, q, o = sorted(branches, key=lambda b: b["reach"])
        active = max((p, q), key=lambda b: float(b["hours"]))
        assert o["hill_hours"] == active["hill_hours"]
        return active["reach"]

    rows.append(
        {
            "year": l["year"],
            "julian": l["julian"],
            "old_branch": winner("restored"),
            "new_branch": winner("candidate"),
            "old_hill_h": f["prior_tcs_h"],
            "new_hill_h": f["tcs_h"],
            "old_outlet_h": u,
            "new_outlet_h": v,
            "delta_min": (v - u) * 60,
        }
    )
assert len(rows) == len(changes)
save(root / "outlet.csv", rows)
