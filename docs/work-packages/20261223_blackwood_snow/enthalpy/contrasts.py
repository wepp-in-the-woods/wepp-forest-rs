"""Matched SWE changes, seasonal budgets and block uncertainty across four plots."""

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from measure_heat import HERE, MAIN, SITES, windows

# isort: split
from measure_load import EVAL
from summarize import Intervals

TREATMENTS = ["creep_zero", "thermal_zero", "creep_pore", "thermal_pore"]
WET = ["p", "snow", "rain", "melt_mm", "frozen", "r", "runoff", "lat", "deep"]


def compare(tab, subject, rows):
    ci = Intervals(tab)
    for site, z in [("all", tab), *tab.groupby("site")]:
        for test in TREATMENTS + (["reset"] if subject == "dry" else []):
            obs = z.obs
            pred = z[test]
            err = pred - obs
            ref = ((z.release if test == "reset" else z.creep_zero) - obs).abs()
            delta = err.abs() - ref
            lo, hi = (
                ci.estimate(delta, z.year) if z.year.nunique() > 1 else (np.nan, np.nan)
            )
            rows["contrasts"].append(
                {
                    "sample": subject,
                    "site": site,
                    "test": test,
                    "n": len(z),
                    "years": z.year.nunique(),
                    "obs": obs.mean(),
                    "value": pred.mean(),
                    "bias": err.mean(),
                    "mae": err.abs().mean(),
                    "delta_mae": delta.mean(),
                    "low": lo,
                    "high": hi,
                    "better": (delta < 0).sum(),
                    "worse": (delta > 0).sum(),
                }
            )


def study(work, stations):
    rows = defaultdict(list)
    frames = defaultdict(list)
    spells = pd.read_csv(HERE.parent / "melt/events.csv", parse_dates=["first", "end"])
    for site in SITES.index:
        d = pd.read_parquet(work / f"{site}-{MAIN}.parquet")
        win = windows(stations, site)
        wet = win[win.kind == 4].index.intersection(EVAL)
        events = spells.loc[spells.site == site].copy()
        events["obs"] = events.obs_loss
        events["reset"] = events.feedback
        days = pd.DatetimeIndex(
            np.concatenate(
                [pd.date_range(e.first, e.end).values for e in events.itertuples()]
            )
        )
        assert days.is_unique
        for field in ["obs", *TREATMENTS]:
            x = d[field]
            if field != "obs":
                assert not x.loc[days, "p"].any()
                prev = events["first"] - pd.Timedelta(days=1)
                events[field + "_opening"] = x.loc[prev, "s"].values
                events[field] = (
                    events[field + "_opening"] - x.loc[events.end, "s"].values
                )
                events[field + "_temp"] = x.loc[prev, "temp"].values
                events[field + "_freeze"] = [
                    x.frozen.loc[e.first : e.end].sum() for e in events.itertuples()
                ]
            for sample, dates in [("wet", wet), ("dry_day", days), ("daily", EVAL)]:
                if field == "obs":
                    block = pd.DataFrame(
                        {
                            "site": site,
                            "year": dates.year + (dates.month >= 10),
                            "date": dates,
                            "month": dates.month,
                        },
                        index=dates,
                    )
                    frames[sample].append(block)
                val = x.s if sample == "daily" else x.s.shift() - x.s
                frames[sample][-1][field] = val.loc[dates]
        np.testing.assert_allclose(events.creep_zero, events.release, atol=0.00026)
        frames["dry"].append(
            events[
                [
                    "site",
                    "year",
                    "event",
                    "first",
                    "end",
                    "hours",
                    "obs_open",
                    "obs",
                    "release",
                    "reset",
                    *[k for k in events if k.startswith(tuple(TREATMENTS))],
                ]
            ]
        )
        a, b = d.creep_zero.loc[EVAL], d.thermal_zero.loc[EVAL]
        for year, prev in a.groupby(EVAL.year + (EVAL.month >= 10)):
            new = b.loc[prev.index]
            delta = abs(new.snow - prev.snow)
            k = delta.idxmax()
            rows["dispatch"].append(
                {
                    "site": site,
                    "year": year,
                    "changed": (prev.dispatch != new.dispatch).sum(),
                    "max_p_mm": abs(new.p - prev.p).max(),
                    "peak_snow_delta_date": k.date(),
                    "max_snow_mm": delta[k],
                    "archive_snow_mm": prev.snow[k],
                    "trial_snow_mm": new.snow[k],
                    "net_snow_mm": (new.snow - prev.snow).sum(),
                }
            )
        for test in TREATMENTS:
            x = d[test]
            u = x.loc[EVAL]
            o = d.obs.loc[EVAL]
            for month in range(13):
                idx = EVAL[EVAL.month == month] if month else EVAL
                v = x.loc[idx]
                a = d.obs.loc[idx]
                obs_loss = -d.obs.s.diff().loc[idx]
                loss = -x.s.diff().loc[idx]
                rows["budget"].append(
                    dict(
                        site=site,
                        test=test,
                        month=month,
                        days=len(idx),
                        obs_swe=a.s.mean(),
                        swe=v.s.mean(),
                        obs_change=-obs_loss.sum() / 43,
                        change=-loss.sum() / 43,
                        mae=(v.s - a.s).abs().mean(),
                        **{k: v[k].sum() / 43 for k in WET},
                    )
                )
            for y in range(1983, 2026):
                sl = slice(f"{y - 1}-10-01", f"{y}-09-30")
                b = u.loc[sl]
                obs = o.loc[sl]
                rows["seasons"].append(
                    dict(
                        site=site,
                        test=test,
                        year=y,
                        mae=abs(b.s - obs.s).mean(),
                        bias=(b.s - obs.s).mean(),
                        obs_peak=obs.s.max(),
                        peak=b.s.max(),
                        obs_apr=obs.s.loc[f"{y}-04-01"],
                        apr=b.s.loc[f"{y}-04-01"],
                        **{k: b[k].sum() for k in WET},
                    )
                )
    for sample, items in frames.items():
        tab = pd.concat(items, ignore_index=True)
        assert not tab[["obs", *TREATMENTS]].isna().any().any()
        compare(tab, sample, rows)
        if sample == "dry_day":
            for m, sub in tab.groupby("month"):
                compare(sub, "dry_" + str(m), rows)
        if sample == "dry":
            rows["spells"] = tab
            compare(tab[tab.year != 2022], "dry_without_2022", rows)
        if sample == "daily":
            compare(tab[tab.year != 1983], "daily_without_1983", rows)
            keep = pd.DataFrame(rows["dispatch"]).query("changed==0")[["site", "year"]]
            compare(
                tab.merge(keep, on=["site", "year"], validate="m:1"),
                "daily_same_dispatch",
                rows,
            )
            compare(tab[tab.year != 2022], "daily_without_2022", rows)
            compare(tab[tab.year == 2022], "daily_2022", rows)
    for name, records in rows.items():
        pd.DataFrame(records).to_csv(
            HERE / (name + ".csv"), index=False, float_format="%.10g"
        )


if __name__ == "__main__":
    study(*map(Path, sys.argv[1:]))
