"""Compare the same storm days and interrogate pre-MIXPEAK source timing."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(sys.argv[1])
out = root / "peak-study"
out.mkdir(exist_ok=True)
days = pd.date_range("2000", "2099-12-31")
events = pd.read_pickle(root / "paired.pkl")
allobs = []
summaries = []


def save(df, name):
    df.to_csv(out / f"{name}.csv", float_format="%.12g", index=False)


for i, group in events.groupby("id"):
    g = group.copy()
    slp = (root / f"canonical/runs/p{i}.slp").read_text().splitlines()
    area = float(slp[2].split()[1]) * float(slp[3].split()[1])
    t = pd.read_parquet(root / f"open/{i}/output/H{i}.pass.parquet")
    assert (
        (t.wepp_id == i).all()
        and np.array_equal(t.julian, days.dayofyear)
        and np.array_equal(t.year, days.year - 1999)
    )
    assert np.isfinite(t[["runvol", "peakro"]]).all().all()
    t.index = days
    rate = t.peakro * 3600000 / area
    depth = t.runvol * 1000 / area
    assert (rate >= 0).all() and (depth >= 0).all()
    assert (rate <= depth + 1e-7).all() and (depth <= 24 * rate + 1e-7).all()
    g["open_peak"] = g.date.map(rate)
    g["open_mm"] = g.date.map(depth)
    raw = np.load(root / f"april/{i}/result.npz")
    old, rust = raw["old"], raw["rust"]
    j = abs(rate.to_numpy() - old[:, 1]).argmax()
    summaries.append(
        {
            "id": i,
            "area_m2": area,
            "old_mm": old[:, 0].sum(),
            "rust_mm": rust[:, 0].sum(),
            "open_mm": depth.sum(),
            "old_max": old[:, 1].max(),
            "rust_max": rust[:, 1].max(),
            "open_max": rate.max(),
            "date": days[j],
            "april": old[j, 1],
            "rust": rust[j, 1],
            "open_peak": rate.iloc[j],
        }
    )
    before = root / f"trace-old/results/{i}"
    assert (before / "element.dat").read_bytes() == (
        root / f"april/{i}/element.dat"
    ).read_bytes()
    lines = [
        line.split()[1:]
        for line in (before / "log").read_text().splitlines()
        if line.lstrip().startswith("PRB ")
    ]
    z = pd.DataFrame(
        lines,
        columns=[
            "year",
            "j",
            "q",
            "returned",
            "seconds",
            "ret_peak",
            "ret_sum",
            "melt_depth",
            "rain_depth",
            "forcing_peak",
            "excess_peak",
        ],
        dtype=float,
    )
    z["date"] = pd.to_datetime(
        z.year.astype(int).astype(str) + "-01-01"
    ) + pd.to_timedelta(z.j - 1, unit="D")
    z[["q", "returned", "ret_peak", "ret_sum", "melt_depth", "rain_depth"]] *= 1000
    z[["forcing_peak", "excess_peak"]] *= 3600000
    g = g.merge(z, on="date", how="left", validate="one_to_one")
    g["packed_rate"] = g.returned * 3600 / g.seconds.where(g.seconds > 0)
    allobs.append(g)
x = pd.concat(allobs, ignore_index=True)
save(pd.DataFrame(summaries), "histories")
rain = x[(x.peak_input > 0) & (x["melt"] == 0)].copy()
assert len(rain) == 46745
print(
    "missing legacy trace",
    rain.q.isna().sum(),
    "melt",
    rain.melt_depth.gt(0).sum(),
    "max rate diff",
    abs(rain.forcing_peak - rain.peak_input).max(),
)
print(
    "peak > rain q mismatches",
    rain[
        (rain.april > rain.peak_input) & ((rain.q - rain.old_runoff).abs() > 0.00051)
    ].shape,
)
print("max return discrepancy", abs(rain.ret_sum - rain.returned).max())
sel = rain[rain.april > rain.peak_input]
print(
    "total",
    len(sel),
    "active",
    sum(sel.seconds > 0),
    "return",
    sum(sel.returned > 0),
    "compression > rain",
    sum(sel.packed_rate > sel.peak_input),
    "peak hour above",
    sum(sel.ret_peak > sel.peak_input),
    "missing",
    sel.q.isna().sum(),
)
print(
    "medians",
    sel[
        [
            "seconds",
            "ret_peak",
            "peak_input",
            "packed_rate",
            "april",
            "rust",
            "open_peak",
        ]
    ].median(),
)
print(
    "cases matched old and rust",
    sum(abs(sel.old_runoff - sel.runoff) <= 0.01 * sel.old_runoff),
)
print(
    "cases matched old and open",
    sum(abs(sel.old_runoff - sel.open_mm) <= 0.01 * sel.old_runoff),
)
sizes = []
for label, group in [
    ("all", rain),
    *list(rain.groupby("group")),
    ("april_above", sel),
    ("both_no_melt", rain[(rain.melt_depth == 0) & (rain.rain_depth > 0)]),
]:
    for col in ["april", "forest", "rust", "open_peak"]:
        r = group[col] / group.peak_input
        sizes.append(
            {
                "group": label,
                "model": col,
                "n": len(r),
                "above": (r > 1).sum(),
                "above_twice": (r > 2).sum(),
                "above_five": (r > 5).sum(),
                "above_ten": (r > 10).sum(),
                "median": group[col].median(),
                "p99": group[col].quantile(0.99),
                "max_ratio": r.max(),
            }
        )
save(pd.DataFrame(sizes), "exceedance")
save(sel.nlargest(20, "april"), "largest")
three = rain[
    ((rain.id == 42) & (rain.date == "2065-04-12"))
    | ((rain.id == 93) & (rain.date == "2088-02-10"))
    | ((rain.id == 44) & (rain.date == "2079-07-16"))
]
assert len(three) == 3
save(three, "storms")
rain.to_pickle(root / "peak-days.pkl")
