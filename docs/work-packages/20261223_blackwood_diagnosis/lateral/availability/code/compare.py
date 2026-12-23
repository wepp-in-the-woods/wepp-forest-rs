"""Score 260430 and Rust on identical dates with the selected S8 forcing."""

import numpy as np
import pandas as pd
from common import DATES, DAY, S8, SCORED, cal, center, digest, flow, save, work
from floods import observed_events
from score import observations, sediment

key = "p120_t15"
archive = S8 / "calibration"
baseline = pd.read_csv(archive / "scores.csv").query("case==@key").set_index("model")
files = {
    "F10": cal / "native" / (key + ".csv"),
    "R10": cal / "final" / (key + ".csv"),
    "F25": work / "F25" / (key + ".csv"),
    "R25": work / "verified/P25/full/distributed.csv",
}
gauge, loads, event, windows = observations()


def read(label):
    path = files[label]
    r = pd.read_csv(path, parse_dates=["date"], index_col="date", engine="pyarrow")
    assert r.index.equals(DATES)
    assert np.isfinite(r).all().all() and (r >= 0).all().all()
    if label[0] == "F":
        flags = pd.read_csv(path.with_name(key + "-flags.csv"), parse_dates=["date"])
        flagged = r.index.isin(flags.date)
    else:
        flagged = (r.peak_m3_s * 300 > r.volume_m3).to_numpy()
        assert not flagged.any()
    if label.endswith("10"):
        ref = baseline.loc["native" if label == "F10" else "rust"]
        assert ref.sha256 == digest(path)
    r["flag"] = flagged
    r["q"] = r.volume_m3 / DAY
    return r.loc[SCORED]


def main():
    data = {k: read(k) for k in files}
    assert SCORED.equals(gauge.index)
    q = pd.DataFrame({"obs": gauge.mean_m3_s, **{k: r.q for k, r in data.items()}})
    flags = pd.DataFrame({k: r.flag for k, r in data.items()})
    save(
        q.join(flags.add_suffix("_flag")).assign(estimated=gauge.estimated),
        "calibrated-daily",
        True,
    )
    save(q.join(flags.add_suffix("_flag"))[flags.any(axis=1)], "calibrated-flags", True)
    save(
        pd.DataFrame(
            [
                {
                    "model": k,
                    "sha256": digest(p),
                    "days": len(DATES),
                    "scored": len(q),
                    "flags": flags[k].sum(),
                    "volume_m3": data[k].volume_m3.sum(),
                }
                for k, p in files.items()
            ]
        ),
        "calibrated-runs",
    )
    spring = q[q.index.month.isin([4, 5, 6, 7])]
    winter = q[q.index.month.isin([11, 12])]
    stats = []
    differences = []
    extremes = []
    for label, z in [
        ("daily", q),
        ("monthly", q.resample("MS").mean()),
        ("Apr-Jul", spring),
        ("Nov-Dec", winter),
        ("without-Oct2021", q[~((q.index.month == 10) & (q.index.year == 2021))]),
        ("unflagged", q.loc[~flags.any(axis=1)]),
        ("no-estimates", q.loc[~gauge.estimated]),
        ("without-Dec31-2005", q.drop(pd.Timestamp("2005-12-31"))),
    ]:
        for k in data:
            stats.append(
                {
                    "period": label,
                    "model": k,
                    "n": len(z),
                    **flow(z[k], z.obs),
                    "sse": ((z[k] - z.obs) ** 2).sum(),
                }
            )
        for a, b in [("F10", "F25"), ("F10", "R25"), ("F25", "R25"), ("R10", "R25")]:
            gap = z[b] - z[a]
            dt = gap.abs().idxmax()
            delta = (z[b] - z.obs) ** 2 - (z[a] - z.obs) ** 2
            if label == "daily":
                for dt2 in delta.abs().nlargest(20).index:
                    extremes.append(
                        {
                            "reference": a,
                            "test": b,
                            "date": dt2,
                            "observed_m3_s": z.obs.at[dt2],
                            "reference_m3_s": z[a].at[dt2],
                            "test_m3_s": z[b].at[dt2],
                            "sse_change": delta.at[dt2],
                            "share_of_net_change_pct": 100
                            * delta.at[dt2]
                            / delta.sum(),
                        }
                    )
            differences.append(
                {
                    "period": label,
                    "reference": a,
                    "test": b,
                    "date": dt,
                    "reference_m3_s": z[a].at[dt],
                    "test_m3_s": z[b].at[dt],
                    "obs_m3_s": z.obs.at[dt],
                    "delta_m3_s": gap.at[dt],
                    "volume_difference_m3": gap.sum() * DAY
                    if label != "monthly"
                    else None,
                    "sse_change": delta.sum(),
                    "better_years": (delta.groupby(z.index.year).sum() < 0).sum(),
                }
            )
    stats = pd.DataFrame(stats)
    for k, name in [("F10", "native"), ("R10", "rust")]:
        ref = baseline.loc[name]
        for period, pre in [("daily", ""), ("monthly", "monthly_")]:
            v = stats[(stats.period == period) & (stats.model == k)].iloc[0]
            for f in ("nse", "kge"):
                np.testing.assert_allclose(v[f], ref[pre + f], rtol=1e-11)
    save(stats, "calibrated-scores")
    save(pd.DataFrame(extremes), "calibrated-influence")
    save(pd.DataFrame(differences), "calibrated-differences")
    years = []
    for year, z in q.groupby(q.index.year):
        s = spring.loc[str(year)]
        for k in data:
            years.append(
                {
                    "model": k,
                    "year": year,
                    **flow(z[k], z.obs),
                    "sse": ((z[k] - z.obs) ** 2).sum(),
                    "spring_lag_d": center(s[k]) - center(s.obs),
                }
            )
    save(pd.DataFrame(years), "calibrated-years")
    events = []
    summary = []
    for label, series in [("all", q.obs), ("Apr-Jul", spring.obs)]:
        dates = observed_events(series)
        for k in data:
            v = pd.DataFrame(
                {
                    "date": dates,
                    "pool": label,
                    "rank": np.arange(1, 51),
                    "model": k,
                    "obs_m3_s": q.obs.loc[dates],
                    "max_day_m3_s": q[k].rolling(3, center=True).max().loc[dates],
                    "obs_7d_m3": q.obs.rolling(7, center=True).sum().loc[dates] * DAY,
                    "sim_7d_m3": q[k].rolling(7, center=True).sum().loc[dates] * DAY,
                }
            )
            assert not v.isna().any().any()
            events.append(v)
            for n in [20, 50]:
                t = v.head(n)
                summary.append(
                    {
                        "model": k,
                        "pool": label,
                        "n": n,
                        "peak_daily_bias_pct": 100
                        * (t.max_day_m3_s.sum() / t.obs_m3_s.sum() - 1),
                        "seven_day_bias_pct": 100
                        * (t.sim_7d_m3.sum() / t.obs_7d_m3.sum() - 1),
                    }
                )
    save(pd.concat(events), "calibrated-events")
    save(pd.DataFrame(summary), "calibrated-floods")
    sed = []
    for k, r in data.items():
        v, _ = sediment(r.loc[loads.index, "export_kg"], loads, event, windows)
        sed.append({"model": k, **v})
    save(pd.DataFrame(sed), "calibrated-sediment")
    print(
        stats[["period", "model", "n", "nse", "kge", "bias_pct"]]
        .round(5)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
