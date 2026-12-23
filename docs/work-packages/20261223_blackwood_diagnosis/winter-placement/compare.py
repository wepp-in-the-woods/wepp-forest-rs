"""Verify the full routes, then score paired daily discharge using the frozen S8 observations."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from hydrology import MODES, SCORED, SPRING, center, digest, water

from audit import outlet  # isort: skip
from study import DAY, flow

CROSS = {"H": "standard", "X": "hills", "Y": "channels"}


def routes(control, trial, out):
    logs = []
    q = pd.read_csv(
        SPRING / "outlet.csv", index_col=0, parse_dates=["date"], engine="pyarrow"
    )[["obs", "F", "S", "D", "estimated", "flag"]]
    assert q.index.equals(SCORED)
    for key, case in CROSS.items():
        folder = trial / "full" / case
        engine = (control if key == "X" else trial) / "full/model"
        donor = (control if key == "Y" else trial) / "full/standard"
        assert (folder / "model.sha256").read_text().strip() == digest(engine)
        assert (folder / "output").samefile(donor / "output")
        for source in (donor / "runs").iterdir():
            assert digest(folder / "runs" / source.name) == digest(source)
        assert "Exit status: 0" in (folder / "route.log").read_text()
        stats = outlet(trial, out, case)
        stats.update(model_sha256=digest(engine), series=key)
        logs.append(stats)
        data = pd.read_csv(
            trial / "full" / (case + ".csv"),
            index_col=0,
            parse_dates=["date"],
            engine="pyarrow",
        )
        q[key] = data.loc[SCORED].volume_m3 / DAY
    pd.DataFrame(logs).to_csv(out / "runs.csv", index=False)
    assert np.isfinite(q).all().all()
    return q


def analyze(q, trial, out):
    t = water(trial)
    idx = q.index
    spring = (idx.month >= 4) & (idx.month <= 7)
    autumn = idx.month.isin([11, 12])
    valid = ~(q.estimated | q.flag)
    groups = {
        "full": q,
        "spring": q[spring],
        "Nov-Dec": q[autumn],
        "Apr-May": q[idx.month.isin([4, 5])],
        "Jun-Jul": q[idx.month.isin([6, 7])],
        "Oct-Mar": q[(idx.month >= 10) | (idx.month <= 3)],
        "spring_clean": q[spring & valid],
        "full_clean": q[valid],
        "full_no_Oct2021": q[~((idx.month == 10) & (idx.year == 2021))],
    }
    groups.update({f"month_{m:02d}": q[idx.month == m] for m in range(1, 13)})
    metrics = []
    for period, g in groups.items():
        for k in [*MODES, "X", "Y"]:
            metrics.append(
                {
                    "period": period,
                    "model": k,
                    "days": len(g),
                    **flow(g[k], g.obs),
                    "sum_squared_error": ((g[k] - g.obs) ** 2).sum(),
                    "volume_m3": g[k].sum() * DAY,
                }
            )
    pd.DataFrame(metrics).to_csv(out / "scores.csv", index=False, float_format="%.12g")
    rows = []
    for yr, g in q.groupby(idx.year):
        x = g[g.index.month.isin([4, 5, 6, 7])]
        for k in [*MODES, "X", "Y"]:
            row = {"year": yr, "model": k, "lag_d": center(x[k]) - center(x.obs)}
            for label, subset in [
                ("spring", x),
                ("full", g),
                ("nov_dec", g[g.index.month >= 11]),
            ]:
                row[label + "_sse"] = ((subset[k] - subset.obs) ** 2).sum()
                row[label + "_volume_m3"] = subset[k].sum() * DAY
                row[label + "_obs_m3"] = subset.obs.sum() * DAY
            rows.append(row)
    pd.DataFrame(rows).to_csv(out / "years.csv", index=False, float_format="%.12g")
    contrasts = []
    for a, b in [
        ("F", "S"),
        ("F", "H"),
        ("H", "S"),
        ("S", "D"),
        ("H", "X"),
        ("S", "Y"),
        ("S", "X"),
        ("Y", "H"),
    ]:
        for name, g in [("full", q), ("spring", q[spring]), ("Nov-Dec", q[autumn])]:
            diff = g[b] - g[a]
            day = diff.abs().idxmax()
            contrasts.append(
                {
                    "before": a,
                    "after": b,
                    "period": name,
                    "max_date": day.date(),
                    "before_m3_s": g.loc[day, a],
                    "after_m3_s": g.loc[day, b],
                    "obs_m3_s": g.loc[day, "obs"],
                    "max_abs_m3_s": abs(diff.at[day]),
                    "volume_change_m3": diff.sum() * DAY,
                    "sse_change": ((g[b] - g.obs) ** 2 - (g[a] - g.obs) ** 2).sum(),
                }
            )
    pd.DataFrame(contrasts).to_csv(
        out / "contrasts.csv", index=False, float_format="%.12g"
    )
    events = []
    for dt in [
        "1986-02-17",
        "1997-01-01",
        "2005-05-19",
        "2005-12-31",
        "2016-12-15",
        "2017-07-09",
        "2017-07-17",
        "2021-10-24",
        "2021-10-25",
        "2023-05-22",
    ]:
        for m in MODES:
            events.append(
                {
                    "date": dt,
                    "model": m,
                    "obs_m3_s": q.at[dt, "obs"],
                    "flow_m3_s": q.at[dt, m],
                    **{
                        k + "_mm": t[m].at[dt, k]
                        for k in [
                            "precip",
                            "liquid",
                            "soil",
                            "swe",
                            "supply",
                            "surface",
                            "lateral",
                        ]
                    },
                }
            )
    pd.DataFrame(events).to_csv(out / "events.csv", index=False, float_format="%.12g")
    q.to_csv(trial / "outlet.csv", index_label="date")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("control", type=Path)
    ap.add_argument("trial", type=Path)
    ap.add_argument("out", type=Path)
    a = ap.parse_args()
    analyze(routes(a.control, a.trial, a.out), a.trial, a.out)
