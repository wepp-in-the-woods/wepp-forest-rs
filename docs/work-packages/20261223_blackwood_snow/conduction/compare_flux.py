"""Fixed dry spells, wet dates, seasonal timing and paired uncertainty."""

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from score_flux import DATES, EVAL, HERE, HISTORY, MAIN, SITES, storage

# isort: split
from measure_heat import windows
from summarize import Intervals


def compare(z, sample, output):
    ci = Intervals(z)
    for site, d in [("all", z), *z.groupby("site")]:
        for arm in HISTORY:
            err = d[arm] - d.obs
            if not err.notna().all():
                raise ValueError((sample, site, arm))
            row = {
                "sample": sample,
                "site": site,
                "arm": arm,
                "n": len(d),
                "years": d.year.nunique(),
                "observed": d.obs.mean(),
                "mean": d[arm].mean(),
                "bias": err.mean(),
                "mae": err.abs().mean(),
            }
            for ref in ["bulk", "gate"]:
                delta = err.abs() - (d[ref] - d.obs).abs()
                low, high = (
                    ci.estimate(delta, d.year)
                    if d.year.nunique() > 1
                    else (np.nan, np.nan)
                )
                row.update(
                    {
                        ref + "_delta": delta.mean(),
                        ref + "_low": low,
                        ref + "_high": high,
                    }
                )
            output.append(row)


def collect(work, stations):
    groups = defaultdict(list)
    rows = defaultdict(list)
    dry = pd.read_csv(HERE.parent / "melt/days.csv", parse_dates=["day"])
    events = pd.read_csv(HERE.parent / "melt/events.csv", parse_dates=["first", "end"])
    for site in SITES.index:
        df = pd.read_parquet(work / f"{site}-{MAIN}.parquet")
        w = windows(stations, site)
        e = events[events.site == site].copy()
        e["obs"] = e.obs_loss
        prior = e["first"] - pd.Timedelta(days=1)
        dates = pd.DatetimeIndex(dry[dry.site == site].day)
        assert not df.clock.loc[dates, "p"].any()
        clim = pd.read_parquet(stations / str(site) / "daily.cli.parquet").set_index(
            DATES
        )
        cold = (clim.tmax_c + clim.tmin_c) < 0
        clear = df.clock.cloud == 0.0
        sel = dates[cold.loc[dates] & clear.loc[dates]]
        sets = {
            "daily": EVAL,
            "wet": w[w.kind == 4].index.intersection(EVAL),
            "dry_days": dates,
            "clear_cold": sel,
            "dry_may": dates[dates.month == 5],
            "dry_jan": dates[dates.month == 1],
            "dry_apr": dates[dates.month == 4],
        }
        for sample, idx in sets.items():
            z = pd.DataFrame(
                {
                    "site": site,
                    "year": idx.year + (idx.month >= 10),
                    "day": idx,
                    "cloud": df.clock.cloud.loc[idx],
                },
                index=idx,
            )
            for arm in ["obs", *HISTORY]:
                x = df[arm].s
                z[arm] = (x if sample == "daily" else -x.diff()).loc[idx]
            groups[sample].append(z)
        for arm in HISTORY:
            x = df[arm]
            e[arm + "_open"] = x.s.loc[prior].to_numpy()
            e[arm] = e[arm + "_open"] - x.s.loc[e.end].to_numpy()
            for first, last in storage.EVENTS:
                b = x.loc[first:last]
                base = pd.Timestamp(first) - pd.Timedelta(days=1)
                rows["storms"].append(
                    {
                        "site": site,
                        "start": first,
                        "end": last,
                        "arm": arm,
                        "obs_open": df.obs.s[base],
                        "obs_close": df.obs.s[last],
                        "opening": x.s[base],
                        "closing": x.s[last],
                        "precip": df.clock.p[first:last].sum(),
                        "snow": df.clock.snow[first:last].sum(),
                        "melt": b.m.sum(),
                        "freeze": b.f.sum(),
                        "delivery": b.r.sum(),
                    }
                )
        groups["spells"].append(
            e[
                [
                    "site",
                    "year",
                    "first",
                    "end",
                    "hours",
                    "obs_open",
                    "obs",
                    *HISTORY,
                    *[a + "_open" for a in HISTORY],
                ]
            ]
        )
        early = df.clock.bypass & (
            df[["drain", "contact"]].xs("s", level=1, axis=1).shift().max(axis=1) > 0
        )
        for day in df.index[early]:
            j = day - pd.Timedelta(days=1)
            rows["tails"].append(
                {
                    "site": site,
                    "day": day,
                    "p": df.clock.p[day],
                    "drain_open": df.drain.s[j],
                    "contact_open": df.contact.s[j],
                    "drain_end": df.drain.s[day],
                    "contact_end": df.contact.s[day],
                }
            )
        for m in range(13):
            idx = EVAL if not m else EVAL[EVAL.month == m]
            c = df.clock.loc[idx]
            rec = {
                "site": site,
                "month": m,
                "n": len(idx),
                "obs_swe": df.obs.s[idx].mean(),
                "p": c.p.sum() / 43,
                "snow": c.snow.sum() / 43,
            }
            for name in ["same_drain", "same_contact", "same_frozen"]:
                rec[name] = c[name].sum() / 43
            for k in [*HISTORY, "gate_original"]:
                v = df[k].loc[idx]
                rec[k + "_swe"] = v.s.mean()
                rec[k + "_delivery"] = v.r.sum() / 43
                if k in HISTORY:
                    for field in ["f", "m", "return"]:
                        rec[k + "_" + field] = v[field].sum() / 43
            rows["budget"].append(rec)
    for sample, items in groups.items():
        z = pd.concat(items, ignore_index=True)
        compare(z, sample, rows["contrasts"])
        if sample in ("clear_cold", "spells"):
            rows[sample] = z
        if sample == "daily":
            compare(z[z.year != 2022], "daily_without_2022", rows["contrasts"])
            wet = pd.DataFrame(rows["tails"]).query("p>0").copy()
            wet["year"] = wet.day.dt.year + (wet.day.dt.month >= 10)
            flag = z.merge(
                wet[["site", "year"]].drop_duplicates(),
                on=["site", "year"],
                how="left",
                indicator=True,
            )
            compare(
                flag[flag._merge == "left_only"],
                "daily_no_bypass_rain",
                rows["contrasts"],
            )
    a = pd.read_csv(HERE / "annual.csv").query("mode=='D' & case==@MAIN")
    for name, field in [
        ("disappearance", "zero_lag"),
        ("peak_date", "peak_lag"),
        ("peak_mass", "peak_bias"),
    ]:
        tab = a.pivot(index=["site", "year"], columns="arm", values=field).reset_index()
        tab["obs"] = 0.0
        compare(tab, name, rows["contrasts"])
    for name, values in rows.items():
        pd.DataFrame(values).to_csv(
            HERE / (name + ".csv"), index=False, float_format="%.10g"
        )


if __name__ == "__main__":
    collect(*map(Path, sys.argv[1:]))
