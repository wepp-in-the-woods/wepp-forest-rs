"""Audit daily field changes, weighted precipitation and selected routing independently."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

base, work = (Path(x).resolve() for x in sys.argv[1:3])
here = Path(__file__).resolve().parent
p = int((work / "selected").read_text())
wet = work / f"p{p}"
q = pd.read_csv(work / "flows.csv", index_col="date", parse_dates=["date"])
precip = work / "daily_precip.csv"


def read(h):
    name = f"p{h}.cli"
    before, after = (
        np.loadtxt(x / "runs" / name, skiprows=15, max_rows=4749) for x in (base, wet)
    )
    np.testing.assert_array_equal(before[:, :3], after[:, :3])
    np.testing.assert_array_equal(before[:, 4:], after[:, 4:])
    np.testing.assert_allclose(
        before[:, 3] * p / 100, after[:, 3], rtol=8 * np.finfo(float).eps, atol=0
    )
    np.testing.assert_array_equal(
        before[:, :3], np.column_stack([q.index.day, q.index.month, q.index.year])
    )
    if h == "w0":
        return 0, 0
    slope = (base / "runs" / f"p{h}.slp").read_text().splitlines()
    area = float(slope[2].split()[1]) * float(slope[3].split()[1])
    return area, area * before[:, 3]


if not precip.exists():
    area = 0.0
    total = np.zeros(len(q))
    with ThreadPoolExecutor(6) as pool:
        for size, depth in pool.map(read, ["w0", *range(1, 587)]):
            area += size
            total += depth
    pd.DataFrame(
        {"unscaled_mm": total / area, "scaled_mm": p / 100 * total / area},
        index=q.index,
    ).to_csv(precip)
rain = pd.read_csv(precip, index_col="date", parse_dates=["date"])
q = q.join(rain)
dates = [
    ("1982-10-25", "1982-10-25"),
    ("1982-01-01", "1985-12-31"),
    ("1986-01-01", "1992-09-29"),
    ("1986-02-13", "1986-02-22"),
    ("1986-03-06", "1986-03-11"),
    ("1991-03-03", "1991-03-06"),
    ("1991-05-27", "1991-06-17"),
]
for label, root in [("100", base), (str(p), wet)]:
    a = pd.read_csv(root / "routed/water_events.csv")
    q["peak_" + label] = a.peak_m3_s.values
    np.testing.assert_allclose(q[label], a.volume_m3.values / 86400, rtol=1e-12, atol=0)
peaks = pd.read_csv(
    here.parents[1] / "20261214_blackwood_hydrology/observed_peaks.csv",
    parse_dates=["date"],
)
annual = []
for row in peaks.itertuples():
    year = q.loc[f"{row.year - 1}-10-01" : f"{row.year}-09-30"]
    for pct in ["100", str(p)]:
        rate = year["peak_" + pct]
        annual.append(
            {
                "precip_pct": pct,
                "water_year": row.year,
                "gauge_date": row.date.date(),
                "gauge_peak_cms": row.obs_peak,
                "sim_date": rate.idxmax().date(),
                "sim_peak_cms": rate.max(),
                "sim_on_gauge_date_cms": rate[row.date],
            }
        )
pd.DataFrame(annual).to_csv(here / "peaks.csv", index=False, float_format="%.12g")
rows = []
for start, end in dates:
    z = q.loc[start:end]
    for label in ["obs", "100", str(p)]:
        row = {
            "start": start,
            "end": end,
            "case": label,
            "mean_cms": z[label].mean(),
            "volume_m3": z[label].sum() * 86400,
            "max_daily_cms": z[label].max(),
            "date_max": z[label].idxmax().date(),
        }
        if label != "obs":
            row["peak_cms"] = z["peak_" + label].max()
            row["precip_mm"] = z["unscaled_mm" if label == "100" else "scaled_mm"].sum()
        rows.append(row)
a = pd.DataFrame(rows)
a.to_csv(here / "windows.csv", index=False, float_format="%.12g")
print(a.round(3).to_string(index=False))
if (work / "best").exists():
    case = (work / "best").read_text()
    root = work / case / "out"
    x = pd.read_csv(root / "sediment_steps.csv", float_precision="round_trip")
    a = pd.read_csv(root / "water_events.csv", float_precision="round_trip")
    np.testing.assert_array_equal(x.year, a.year.repeat(144))
    np.testing.assert_array_equal(x.day, a.day.repeat(144))
    np.testing.assert_array_equal(x.end_s, np.tile(np.arange(600, 86401, 600), len(a)))
    masses = x.filter(regex="^class[1-5]_kg$").to_numpy()
    assert (masses >= 0).all() and (masses[x.mean_m3_s <= 0] == 0).all()
    np.testing.assert_allclose(
        masses.reshape(-1, 144, 5).sum(axis=1).sum(axis=1),
        a.outlet_sediment_kg,
        rtol=150 * np.finfo(float).eps,
        atol=0,
    )
    print(case, len(x), "outlet steps verified")
