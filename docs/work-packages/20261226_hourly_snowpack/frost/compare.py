"""Compare complete published N4 histories with the repaired rerun, by OFE and day."""

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
N4 = HERE.parent / "n4"
old, new = [Path(v).resolve() for v in sys.argv[1:]]
failures = pd.read_csv(N4 / "failures.csv").set_index(["id", "key"])


def table(path, days):
    df = pd.read_parquet(path).set_index(["year", "julian", "OFE"], drop=False)
    assert len(df) == days and df.OFE.eq(1).all() and df.index.is_unique
    return df


rows = []
for r in pd.read_csv(N4 / "runs.csv").itertuples():
    if (r.id, r.key) in failures.index:
        continue
    folder = Path(str(r.id)) / r.key
    wat = folder / "interchange/H.wat.parquet"

    a, b = table(old / wat, r.days), table(new / wat, r.days)
    pd.testing.assert_index_equal(a.index, b.index)
    same = a.equals(b)
    for name in ["Snow-Water", "RM", "frozwt", "Q", "Total-Soil Water"]:
        diff = b[name] - a[name]
        day = diff.abs().idxmax()
        rows.append(
            {
                "id": r.id,
                "key": r.key,
                "wat_equal": same,
                "field": name,
                "year": day[0],
                "julian": day[1],
                "ofe": day[2],
                "old": a.at[day, name],
                "new": b.at[day, name],
                "difference": diff.at[day],
                "old_sum": a[name].sum(),
                "new_sum": b[name].sum(),
            }
        )
pd.DataFrame(rows).to_csv(HERE / "changes.csv", index=False, float_format="%.12g")
