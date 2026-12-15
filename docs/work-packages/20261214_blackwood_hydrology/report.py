"""Compare fixed settings. All 13-year candidates must reproduce training exactly."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from score_flow import data, grid, here, inputs, metrics, rank, test, train

work, out = map(Path, sys.argv[1:])
out.mkdir(exist_ok=True)
obs = inputs()
trials = rank(work / "train", ["first.txt", "second.txt"])
best = trials.iloc[0]["name"]
assert best == "rock25"
assert trials.loc[trials.eligible].sort_values("nse").iloc[-1]["name"] == "k65M1"
peaks = pd.read_csv(here / "observed_peaks.csv", parse_dates=["date"])
windows = pd.read_csv(
    here.parent / "20261214_blackwood_negative_sediment/windows.csv",
    parse_dates=["start", "end"],
)
windows = windows[windows.site == 10336660]
storm = slice("1986-03-06", "1986-03-11")
daily = obs.rename(columns={"q": "obs_q", "sed": "obs_sed"})
scores, annual, events, components, monthly = [], [], [], [], []


def save(table, name):
    pd.DataFrame(table).to_csv(out / (name + ".csv"), index=False, float_format="%.12g")


def recession(q, p):
    mask = (p == 0) & (p.shift(1) == 0) & (q < q.shift(1)) & (q > 0)
    return np.log(q.shift(1)[mask] / q[mask]).median()


def processes(name, period, dates, nh):
    x = nh.loc[dates]
    # Rates are summed. Snow storage is differenced from the prior day.
    keys = [
        "precipitation_mm",
        "liquid_input_mm",
        "runoff_mm",
        "lateral_flow_mm",
        "transpiration_mm",
        "evaporation_mm",
        "deep_percolation_mm",
    ]
    components.append(
        dict(
            name=name,
            period=period,
            days=len(x),
            **x[keys].sum().to_dict(),
            start_swe_mm=nh.snow_water_mm.shift(1)[x.index[0]],
            end_swe_mm=x.snow_water_mm.iloc[-1],
        )
    )


for name in pd.concat([grid("full.txt"), grid("selected.txt")]).name:
    root = work / "full" / name
    a = data(root, 13)
    assert a.loc[:"1985"].equals(data(work / "train" / name, 6))
    daily = daily.join(a.add_prefix(name + "_"))
    if name in ["control", "k65", "rock25", "k65M1"]:
        nh = pd.read_csv(root / "hills.csv", index_col=0, parse_dates=[0])
        assert nh.index.equals(a.index) and np.isfinite(nh.values).all()
        for period, dates in [("train", train), ("test", test), ("storm", storm)]:
            processes(name, period, dates, nh)
    for p in peaks.itertuples():
        wy = a.peak.loc[f"{p.year - 1}-10-01" : f"{p.year}-09-30"]
        annual.append(
            {
                "name": name,
                "water_year": p.year,
                "observed": p.obs_peak,
                "observed_date": p.date.date(),
                "modeled": wy.max(),
                "modeled_date": wy.idxmax().date(),
                "on_observed_date": wy[p.date],
            }
        )
    for w in windows.itertuples():
        ev = a.loc[w.start : w.end]
        assert np.isclose(obs.sed.loc[w.start : w.end].sum(), w.observed_kg)
        ratio = ev.sed.sum() / w.observed_kg
        events.append(
            {
                "name": name,
                "period": w.period,
                "start": w.start.date(),
                "end": w.end.date(),
                "obs_q": obs.q.loc[w.start : w.end].mean(),
                "q": ev.q.mean(),
                "obs_kg": w.observed_kg,
                "modeled_kg": ev.sed.sum(),
                "hit": 0.5 <= ratio <= 1.5,
            }
        )
    for label, dates in [("fit", train), ("test", test)]:
        x, y = a.q.loc[dates], obs.q.loc[dates]
        p = obs.p_mm.loc[dates]
        valid = obs.estimated.loc[dates].eq(0)
        # Restrict monthly metrics to complete calendar months.
        z = pd.concat([x, y], axis=1, keys=["q", "obs"])
        m = z.groupby(z.index.to_period("M"))
        means = m.mean()
        complete = means[m.size() == means.index.days_in_month]
        for d, r in complete.iterrows():
            monthly.append(
                {
                    "name": name,
                    "period": label,
                    "month": str(d),
                    "q": r.q,
                    "observed": r.obs,
                }
            )
        high = y >= y.quantile(0.95)
        qs = metrics(x, y)
        ev = pd.DataFrame(
            [r for r in events if r["name"] == name and r["period"] == label]
        )
        scores.append(
            dict(
                name=name,
                period=label,
                **qs,
                estimated_days=(~valid).sum(),
                kge_no_estimates=metrics(x[valid], y[valid])["kge"],
                monthly_kge=metrics(complete.q, complete.obs)["kge"],
                monthly_nse=metrics(complete.q, complete.obs)["nse"],
                q95_observed=y.quantile(0.95),
                q05_observed=y.quantile(0.05),
                upper5_bias_pct=100 * (x[high].sum() / y[high].sum() - 1),
                dry_recession=recession(x, p),
                obs_dry_recession=recession(y, p),
                obs_max=y.max(),
                obs_max_date=y.idxmax().date(),
                on_obs_max=x[y.idxmax()],
                q_mm=x.sum() * 86.4 / 26.695721953,
                obs_mm=y.sum() * 86.4 / 29.01,
                p_mm=p.sum(),
                sed_events=len(ev),
                sed_hits=ev.hit.sum(),
                sed_bias_pct=100 * (ev.modeled_kg.sum() / ev.obs_kg.sum() - 1),
            )
        )
save(trials, "training")
save(scores, "scores")
save(annual, "peaks")
save(events, "events")
save(components, "components")
save(daily.reset_index(), "daily")
save(monthly, "monthly")
print(
    pd.DataFrame(scores)[
        [
            "name",
            "period",
            "kge",
            "nse",
            "bias_pct",
            "monthly_kge",
            "upper5_bias_pct",
            "sed_hits",
            "sed_bias_pct",
        ]
    ]
    .round(3)
    .to_string(index=False)
)

# Test sensitivity to the four training years without disturbing antecedent state.
jack = []
for name in trials.loc[trials.eligible, "name"]:
    q = data(work / "train" / name, 6).q.loc[train]
    for year in range(1982, 1986):
        keep = q.index.year != year
        for sample, mask in [("retained", keep), ("omitted", ~keep)]:
            row = metrics(q[mask], obs.q.loc[q[mask].index])
            jack.append(
                {
                    "name": name,
                    "year": year,
                    "sample": sample,
                    "kge": row["kge"],
                    "nse": row["nse"],
                }
            )
save(jack, "folds")

# Separate the large 1986 flood year from the rest of the validation period.
chunks = []
for name in pd.concat([grid("full.txt"), grid("selected.txt")]).name:
    for start, stop in [("1986-01-01", "1986-12-31"), ("1987-01-01", "1992-09-29")]:
        group = daily.loc[start:stop]
        chunks.append(
            dict(
                name=name,
                start=start,
                end=stop,
                **metrics(group[name + "_q"], group.obs_q),
            )
        )
save(chunks, "subperiods")
