"""Check integrated delivery against the independent hourly-sediment trial ledger."""

import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

work, exe, data, study = (Path(x).resolve() for x in sys.argv[1:5])


def run(i):
    out = work / "single" / f"{i}.csv"
    with out.open("wb") as f:
        subprocess.run(
            [exe, "run", f"p{i}.run"], cwd=data / "canonical/runs", stdout=f, check=True
        )
    a = pd.read_csv(out, float_precision="round_trip")
    b = pd.read_parquet(study / "byhour16" / f"{i}.parquet")
    assert len(a) == len(b) == 36525
    assert np.array_equal(b.year, 1999 + a.simulation_year) and np.array_equal(
        b.j, a.julian_day
    )
    assert (a.ofe == 1).all()
    assert np.array_equal(a.sed_leave_kg_m, b.byhour)
    assert np.array_equal(a.rill_width_m, b.width)
    result = {"id": i}
    for k, v in [
        ("sed_leave_kg_m", "byhour"),
        ("rill_width_m", "width"),
        ("peak_mm_h", "peak"),
        ("runoff_mm", "generated_mm"),
    ]:
        d = (a[k] - b[v]).abs()
        j = d.idxmax()
        result.update(
            {
                k + "_delta": d[j],
                k + "_year": b.year[j],
                k + "_j": b.j[j],
                k + "_trial": b[v][j],
                k + "_value": a[k][j],
            }
        )
    result["kg_m"] = a.sed_leave_kg_m.sum()
    result["mm"] = a.runoff_mm.sum()
    return result


(work / "single").mkdir(exist_ok=True)
with ProcessPoolExecutor(10) as pool:
    rows = list(pool.map(run, pd.read_csv(data / "cases.csv").representative.unique()))
x = pd.DataFrame(rows)
x.to_csv(work / "disturbed.csv", index=False, float_format="%.12g")
print(x.filter(like="_delta").max(), x[["kg_m", "mm"]].sum())
