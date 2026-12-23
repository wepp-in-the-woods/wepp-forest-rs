"""Calibrated three-way comparison at USGS 10336660, with no fit or exclusions."""

import sys

import numpy as np
import pandas as pd
from verify import cal, dest, native, rust, work

sys.path.insert(0, str(cal))
from floods import observed_events
from score import DATES, flow, observations, sediment

DAY = 86400
files = {
    "F": native.with_suffix(".csv"),
    "S": rust / "standard.csv",
    "D": rust / "distributed.csv",
}
gauge, loads, event, windows = observations()
q = pd.DataFrame({"obs": gauge.mean_m3_s})
assert len(q) == 16071
flags = pd.DataFrame(index=q.index)
mass = []
for key, path in files.items():
    raw = pd.read_csv(path, parse_dates=["date"], index_col=0, engine="pyarrow")
    assert raw.index.equals(DATES)
    assert np.isfinite(raw).all().all() and (raw >= 0).all().all()
    q[key] = raw.volume_m3 / DAY
    if key == "F":
        flagged = pd.read_csv(
            native.with_name(native.name + "-flags.csv"), parse_dates=["date"]
        )
        flags[key] = q.index.isin(flagged.date)
    else:
        flags[key] = raw.peak_m3_s * 300 > raw.volume_m3
        assert not flags[key].any()
    v, _ = sediment(raw.loc[loads.index, "export_kg"], loads, event, windows)
    mass.append(dict(model=key, **v))


def save(name, t):
    pd.DataFrame(t).to_csv(dest / (name + ".csv"), index=False, float_format="%.12g")


daily = q.join(flags.add_suffix("_flag")).assign(estimated=gauge.estimated)
daily.to_csv(dest / "daily.csv", index_label="date", float_format="%.12g")
save("sediment", mass)
seasons = {
    "Apr-Jul": q[q.index.month.isin([4, 5, 6, 7])],
    "Nov-Dec": q[q.index.month.isin([11, 12])],
}
periods = {
    "daily": q,
    "monthly": q.resample("MS").mean(),
    **seasons,
    "November": q[q.index.month == 11],
    "December": q[q.index.month == 12],
    "without-Oct2021": q[~((q.index.year == 2021) & (q.index.month == 10))],
    "unflagged": q.loc[~flags.any(axis=1)],
    "no-estimates": q.loc[~gauge.estimated],
    "without-Dec31-2005": q.drop(pd.Timestamp("2005-12-31")),
}
scores = []
pairs = []
influence = []
for label, t in periods.items():
    for k in files:
        scores.append(
            dict(
                period=label,
                model=k,
                n=len(t),
                **flow(t[k], t.obs),
                sse=((t[k] - t.obs) ** 2).sum(),
                volume_m3=t[k].sum() * DAY if label != "monthly" else None,
            )
        )
    if label == "monthly":
        continue
    for a, b in [("F", "S"), ("S", "D"), ("F", "D")]:
        gap = t[b] - t[a]
        change = (t[b] - t.obs) ** 2 - (t[a] - t.obs) ** 2
        day = gap.abs().idxmax()
        pairs.append(
            {
                "period": label,
                "reference": a,
                "test": b,
                "largest_date": day.date(),
                "reference_m3_s": t[a].at[day],
                "test_m3_s": t[b].at[day],
                "obs_m3_s": t.obs.at[day],
                "change_m3_s": gap.at[day],
                "volume_change_m3": gap.sum() * DAY,
                "sse_change": change.sum(),
                "improved_years": (change.groupby(t.index.year).sum() < 0).sum(),
            }
        )
        if label in ["daily", *seasons]:
            for day in change.abs().nlargest(10).index:
                influence.append(
                    dict(
                        period=label,
                        reference=a,
                        test=b,
                        date=day.date(),
                        sse_change=change.at[day],
                        **q.loc[day].to_dict(),
                    )
                )
save("scores", scores)
save("differences", pairs)
save("influence", influence)
events = []
floods = []
for pool, t in {"all": q, **seasons}.items():
    # Require complete observed weeks before ranking, including near 2025-12-31.
    centers = observed_events(t.obs.loc[q.index[3] : q.index[-4]])
    for key in files:
        data = pd.DataFrame(
            {
                "model": key,
                "pool": pool,
                "rank": np.arange(1, 51),
                "obs_m3_s": q.obs.loc[centers],
                "same_day_m3_s": q[key].loc[centers],
                "max_day_m3_s": q[key].rolling(3, center=True).max().loc[centers],
                "obs_7d_m3": q.obs.rolling(7, center=True).sum().loc[centers] * DAY,
                "sim_7d_m3": q[key].rolling(7, center=True).sum().loc[centers] * DAY,
            }
        )
        assert not data.isna().any().any()
        events.append(data.rename_axis("date").reset_index())
        for n in [20, 50]:
            z = data.head(n)
            floods.append(
                {
                    "pool": pool,
                    "n": n,
                    "model": key,
                    "peak_daily_bias_pct": 100
                    * (z.max_day_m3_s.sum() / z.obs_m3_s.sum() - 1),
                    "seven_day_bias_pct": 100
                    * (z.sim_7d_m3.sum() / z.obs_7d_m3.sum() - 1),
                }
            )
save("events", pd.concat(events))
save("floods", floods)
# Trace the same seven calendar days through contributing hillslopes and outlet.
water = {
    key: pd.read_csv(work / (key + ".csv"), parse_dates=["date"], index_col="date")
    for key in files
}
rows = []
for day in [
    "1995-12-12",
    "1997-01-01",
    "2005-05-19",
    "2005-12-31",
    "2016-12-10",
    "2017-01-08",
    "2018-04-07",
    "2021-10-24",
    "2022-12-31",
]:
    center = pd.Timestamp(day)
    days = pd.date_range(center - pd.Timedelta(days=3), periods=7)
    for key in files:
        t = water[key].loc[days]
        source = water[key].loc[days[0] - pd.Timedelta(days=1)]
        rows.append(
            dict(
                date=day,
                model=key,
                obs_m3_s=q.obs.at[center],
                sim_m3_s=q[key].at[center],
                obs_7d_m3=q.obs.loc[days].sum() * DAY,
                sim_7d_m3=q[key].loc[days].sum() * DAY,
                opening_soil=source.soil,
                opening_swe=source.swe,
                **t[
                    [
                        "precip",
                        "liquid",
                        "surface",
                        "lateral",
                        "tile",
                        "base",
                        "delivery",
                        "deep",
                        "et",
                    ]
                ].sum(),
                closing_soil=t.soil.iloc[-1],
                closing_swe=t.swe.iloc[-1],
            )
        )
save("weeks", rows)

# Attribute the exact November–December volume. Limit event windows to
# seasonal days for this split, keeping the full seven days in floods.csv.
winter = seasons["Nov-Dec"]
dates = observed_events(winter.obs.loc[q.index[3] : q.index[-4]])
rows = []
for n in (20, 50):
    windows = pd.DatetimeIndex(
        [day + pd.Timedelta(days=k) for day in dates[:n] for k in range(-3, 4)]
    )
    assert windows.is_unique
    inside = winter.index.isin(windows)
    for key in files:
        excess = winter[key] - winter.obs
        for label, mask in [("inside", inside), ("outside", ~inside)]:
            days = winter.index[mask]
            contributions = water[key].loc[days].sum() / 44
            rows.append(
                {
                    "model": key,
                    "n": n,
                    "group": label,
                    "days": len(days),
                    "obs_m3": winter.obs.loc[days].sum() * DAY,
                    "sim_m3": winter[key].loc[days].sum() * DAY,
                    "excess_m3": excess.loc[days].sum() * DAY,
                    "net_excess_share_pct": 100 * excess.loc[days].sum() / excess.sum(),
                    "over_days": int((excess.loc[days] > 0).sum()),
                    "surface_mm": contributions.surface,
                    "lateral_mm": contributions.lateral,
                    "base_mm": contributions.base,
                    "delivery_mm": contributions.delivery,
                }
            )
save("season", rows)
print(
    pd.DataFrame(scores)[["period", "model", "n", "nse", "kge", "bias_pct"]]
    .head(18)
    .round(5)
    .to_string(index=False)
)
