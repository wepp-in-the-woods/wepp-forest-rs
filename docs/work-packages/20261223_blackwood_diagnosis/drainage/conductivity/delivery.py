"""Aggregate exported water once per hill. Compare paired histories before routing."""

import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from replay import HERE, MODES

sys.path.insert(0, str(HERE.parent))
from study import DATES, EVENT, ND, calendar, write

sys.path.insert(0, str(HERE.parents[1] / "spring"))
from extract import COLUMNS, read


def load(job):
    mode, hill = job
    root = base if mode == "reference" else work / mode
    if mode != "reference":
        log = (root / f"{hill}.log").read_text()
        rows = re.findall(
            r"balance=(\w+) days=(\d+) .*?max_signed_m3=(\S+) bound_m3=(\S+)", log
        )
        assert {r[0] for r in rows} >= {"surface", "soil", "lateral", "hill"}
        for name, days, err, bound in rows:
            assert int(days) == len(DATES) and abs(float(err)) <= float(bound)
    a, areas = read(root, hill, "s7")
    assert np.isfinite(a).all()
    assert abs(areas.sum() - sites.at[hill, "area_m2"]) <= 0.1 * len(areas)
    df = pd.DataFrame(a, columns=COLUMNS, index=DATES)
    df["delivery"] = df.surface + df.lateral + df.base + df.tile
    df["stock_change"] = df.soil.diff()
    return df


def describe(df, hill, mode, label, dates):
    t = df.loc[dates]
    keys = [
        "liquid",
        "surface",
        "lateral",
        "base",
        "delivery",
        "et",
        "deep",
        "stock_change",
    ]
    return dict(hill=hill, mode=mode, period=label, days=len(t), **t[keys].sum())


archive, work, dest = [Path(s).resolve() for s in sys.argv[1:]]
base = archive / "P25/full/distributed"
sites = (
    pd.read_csv(HERE.parent / "hills.csv")
    .query("model == 'D' and period == 'outside'")
    .set_index("hill")
)
cohort = (
    pd.read_csv(dest / "inputs.csv")
    .query("bed_mm_h == 0 and input_mm == 400 and lower > upper")
    .hill.unique()
)
assert len(cohort) == 180
changed = sorted([*cohort, 572])
modes = ["reference", *MODES]
jobs = [(mode, h) for h in changed for mode in modes]
manifest = pd.read_csv(work / "passes.csv")
assert sorted(zip(manifest["mode"], manifest.hill)) == sorted(
    j for j in jobs if j[0] != "reference"
)
cal, _ = calendar(archive)
dates = DATES[DATES.year >= 1982]
windows = {
    "all": dates,
    "Apr-Jul": dates[dates.month.isin([4, 5, 6, 7])],
    "Nov-Dec": ND,
    "outside": ND[~cal.obs20],
    "peak": ND[cal.obs20],
    "event": EVENT,
    "following21": pd.date_range(EVENT[-1] + pd.Timedelta(days=1), periods=21),
    "Nov8": EVENT[2:3],
    "May19": pd.DatetimeIndex(["2005-05-19"]),
}
samples, summaries = [], []
totals = {}
with ThreadPoolExecutor(4) as pool:
    # Bound memory by reading a few complete hills at a time.
    for i in range(0, len(jobs), 12):
        group = jobs[i : i + 12]
        for (mode, hill), df in zip(group, pool.map(load, group), strict=True):
            if hill != 572:
                totals[mode] = totals.get(mode, 0) + df
            if mode == "reference":
                original = df
                np.testing.assert_allclose(
                    df.loc[windows["outside"], "lateral"].sum(),
                    sites.at[hill, "lateral_m3"],
                    atol=1e-5,
                )
            else:
                np.testing.assert_array_equal(df.precip, original.precip)
            if hill in (417, 572):
                for label, window in windows.items():
                    summaries.append(describe(df, hill, mode, label, window))
            r = describe(df, hill, mode, "outside", windows["outside"])
            delta = (df.delivery - original.delivery).loc[dates]
            day = delta.abs().idxmax()
            samples.append(
                dict(
                    **r,
                    max_date=day.date(),
                    max_change_m3=delta.at[day],
                    full_change_m3=delta.sum(),
                )
            )
for mode, df in totals.items():
    df.loc[dates, ["surface", "lateral", "delivery"]].to_csv(
        work / (mode + "-flows.csv"), index_label="date"
    )
    for label, window in windows.items():
        summaries.append(describe(df, "shallow", mode, label, window))
write(pd.DataFrame(summaries), dest, "delivery")
write(pd.DataFrame(samples), dest, "pairs")
