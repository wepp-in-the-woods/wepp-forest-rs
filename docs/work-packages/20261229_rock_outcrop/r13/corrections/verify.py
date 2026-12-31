"""Check every R13 replay file and the unmodified strict water assertions."""

import csv
import os
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from check import HISTORY, load
from histories import here, sha, x


def files(root):
    return {p.relative_to(root): sha(p) for p in root.rglob("*") if p.is_file()}


assert __debug__
runs = Path(os.environ["Z"]) / "recheck"
for path in sorted(runs.glob("*/*/ok")):
    d = path.parent
    case = d.parent.name
    i = int(d.name)
    src = x / case.removeprefix("new-") / d.name
    old = src / "output"
    new = d / "output"
    if (case, i) != ("C", 333):
        load(d, i, HISTORY, False)
    a, b = files(old), files(new)
    assert a.keys() == b.keys()
    changed = [f for f in a if a[f] != b[f]]
    print(case, i, len(a), [f.name for f in changed])
    if (case, i) != ("new-C", 333):
        assert not changed
        continue
    assert {p.name for p in changed} == {"H.wat.parquet", "H.soil.parquet"}
    fields = set()
    for f in changed:
        before, after = [pq.read_table(root / f) for root in (old, new)]
        assert before.schema.equals(after.schema)
        for k in before.column_names:
            if before[k].equals(after[k]):
                continue
            (row,) = np.flatnonzero(before[k].to_numpy() != after[k].to_numpy())
            print(k, row, before[k][row].as_py(), after[k][row].as_py())
            if k == "frozwt":
                assert before[k][row].as_py() < 0 and after[k][row].as_py() == 0
            fields.add(k)
            assert [
                after[key][row].as_py() for key in ("year", "julian", "ofe_id")
            ] == [1997, 100, 3]
    assert fields == {"TSMF", "SoilWaterTotal", "frozwt"}
assert len(list(runs.glob("*/*/ok"))) == 11

# Bind both sets of previously simulated hill histories to the new weather.
with (here / "assessment/sentinels.csv").open() as f:
    pairs = {}
    for row in csv.DictReader(f):
        if row["diagnostic"] != "True":
            continue
        site, source, mode = row["hill"], row["source"], row["mode"]
        case = row["case"]
        folder = x / f"{case}-{source}-{mode}" / site
        key = f"{site}-{source}-{mode}"
        assert sha(folder / "site.cli.parquet") == sha(
            runs.parent / "regenerated" / key / "site.cli.parquet"
        )
        assert sha(folder / "pass.hbp") == row["hbp"]
        pairs.setdefault(key, set()).add(case)
assert len(pairs) == 6 and all(arms == {"A", "C"} for arms in pairs.values())
