"""Full archive checks and worst paired daily differences, all OFEs."""

import calendar
import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(sys.argv[1])
after = root / sys.argv[2]
before = root / "parent"
pkg = Path(__file__).resolve().parent
inventory = list(
    csv.DictReader((pkg.parents[2] / "diagnostics/hillslopes/inventory.csv").open())
)


def status(folder):
    return pd.read_csv(folder / "status.csv").set_index("id").sort_index()


a, b = status(before), status(after)
pd.testing.assert_frame_equal(a, b)
assert set(a[a.status != "ok"].index) == {1498, 1501}


def row(i):
    r = inventory[i - 1]
    start = int(r["first_year"])
    n = int(r["ofes"])
    years = int(r["years"])
    dates = sum(365 + calendar.isleap(y) for y in range(start, start + years))
    p = before / str(i) / "daily.csv"
    q = after / str(i) / "daily.csv"
    if r["balance"] == "daily":
        assert p.read_bytes() == q.read_bytes(), i
        if r["wq_config"]:
            assert (
                p.with_name("ledger.csv").read_bytes()
                == q.with_name("ledger.csv").read_bytes()
            ), i
    columns = [
        "ofe",
        "simulation_year",
        "julian_day",
        "runoff_mm",
        "sed_leave_kg_m",
        "peak_mm_h",
        "surface_runon_mm",
        "qofe_mm",
    ]
    x, y = (pd.read_csv(path, usecols=columns) for path in (p, q))
    assert len(y) == n * dates and np.array_equal(x.iloc[:, :3], y.iloc[:, :3]), i
    assert np.array_equal(
        y.simulation_year,
        np.repeat(
            np.arange(1, years + 1),
            [n * (365 + calendar.isleap(start + t)) for t in range(years)],
        ),
    )
    assert np.array_equal(
        y.julian_day,
        np.repeat(
            np.concatenate(
                [np.arange(1, 366 + calendar.isleap(start + t)) for t in range(years)]
            ),
            n,
        ),
    )
    assert np.isfinite(y.to_numpy()).all() and (y.to_numpy() >= 0).all(), i
    if r["balance"] == "hourly":
        assert (y.peak_mm_h <= y.runoff_mm * (1 + 28 * np.finfo("f").eps)).all(), i
        assert (y.peak_mm_h * 24 >= y.runoff_mm * (1 - 28 * np.finfo("f").eps)).all(), i
    assert (y.sed_leave_kg_m[y.runoff_mm == 0] == 0).all(), i
    assert np.array_equal(y.ofe, np.tile(np.arange(1, n + 1), dates)), i
    receiver = (y.ofe > 1) & (y.sed_leave_kg_m.shift() > 0.0)
    out = {
        "id": i,
        "ofes": n,
        "balance": r["balance"],
        "rows": len(y),
        "incoming": int(receiver.sum()),
        "absorbed": int((receiver & (y.runoff_mm == 0)).sum()),
    }
    for col in ["runoff_mm", "sed_leave_kg_m", "peak_mm_h"]:
        k = (y[col] - x[col]).abs().idxmax()
        out.update(
            {
                col + "_ofe": int(y.ofe[k]),
                col + "_year": start + int(y.simulation_year[k]) - 1,
                col + "_j": int(y.julian_day[k]),
                col + "_prior": x[col][k],
                col + "_hourly": y[col][k],
            }
        )
        if col != "peak_mm_h":
            out.update(
                {
                    col + "_prior_total": x[col][n - 1 :: n].sum(),
                    col + "_hourly_total": y[col][n - 1 :: n].sum(),
                }
            )
    return out


with ProcessPoolExecutor(12) as pool:
    x = pd.DataFrame(pool.map(row, a[a.status == "ok"].index))
x.to_csv(after / "verified.csv", index=False, float_format="%.12g")
print(x.groupby(["balance", x.ofes > 1])[["rows", "incoming", "absorbed"]].sum())
