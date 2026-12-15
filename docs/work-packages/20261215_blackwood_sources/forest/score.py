"""Compare the five-hill forest assignment with the original Blackwood reference."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
cal, run = map(Path, sys.argv[1:])
out = run / "report"
out.mkdir(exist_ok=True)
obs = pd.read_csv(cal / "inputs.csv", index_col="date", parse_dates=["date"])
dates = obs.index
assert dates.equals(pd.date_range("1980-01-01", "1992-12-31"))
scored = obs.loc["1982":"1992-09-29"]
cut = scored.obs_kg.quantile(0.95)
five = pd.read_csv(run / "assignment.csv").wepp_id
prior = pd.read_csv(HERE.parent / "orders/events.csv").query("case == 'uniform'")
later = scored.loc["1986":].index


def windows(load):
    hit = load.loc[scored.index] >= cut
    padded = hit.rolling(3, center=True, min_periods=1).max().astype(bool)
    return (padded & ~padded.shift(fill_value=False)).cumsum().where(padded, 0)


np.testing.assert_array_equal(windows(obs.obs_kg), scored.event)


def daily(src, routed):
    route = pd.read_csv(routed / "water_events.csv", float_precision="round_trip")
    np.testing.assert_array_equal(route.year, dates.year)
    np.testing.assert_array_equal(route.day, dates.dayofyear)
    assert route.element.eq(892).all() and np.isfinite(route.values).all()
    h = pd.read_csv(src / "bw.csv")
    h.index = pd.to_datetime(
        h.year.astype(str) + h.j.astype(str).str.zfill(3), format="%Y%j"
    )
    assert h.index.isin(dates).all()
    d = obs[["obs_m3", "obs_kg", "event"]].copy()
    d["sim_m3"] = route.volume_m3.values
    d["sim_kg"] = route.outlet_sediment_kg.values
    for name, frame in [("five", h[h.hill.isin(five)]), ("hills", h)]:
        d[name + "_kg"] = (
            frame.groupby(level=0).sediment.sum().reindex(dates, fill_value=0)
        )
        d[name + "_m3"] = (
            frame.groupby(level=0).water.sum().reindex(dates, fill_value=0)
        )
    return d


def unmatched(d):
    return [
        s.index
        for key, s in d.loc[scored.index].groupby(windows(d.sim_kg))
        if key and not s.event.any() and s.index[0] >= later[0]
    ]


base = daily(cal, cal / "widths/k1_s19/routed")
new = daily(run, run / "routed")
np.testing.assert_allclose(base.hills_kg, obs.hills_kg)
for col in ["kg", "m3"]:
    np.testing.assert_allclose(
        base["hills_" + col] - base["five_" + col],
        new["hills_" + col] - new["five_" + col],
        atol=1e-7,
    )
old = unmatched(base)
assert [(str(s[0].date()), str(s[-1].date())) for s in old] == list(
    zip(prior.start, prior.end)
)
rank = pd.read_csv(
    HERE.parents[1] / "20261215_blackwood_calibration/armoring_coefficients.csv"
)
a = pd.read_csv(run / "trace.csv", header=None, float_precision="round_trip").values
a = a.reshape(len(dates), len(rank), 13)
assert np.isfinite(a).all() and (a[:, :, 6:] >= 0).all()
assert (a[:, :, 0] == dates.year.to_numpy()[:, None]).all()
assert (a[:, :, 1] == dates.dayofyear.to_numpy()[:, None]).all()
assert (a[:, :, 2] == rank.wepp_id.to_numpy()).all()
np.testing.assert_array_equal(a[:, -1, 9], new.sim_kg)
np.testing.assert_allclose(
    a[:, :, 6].sum(axis=1) - a[:, :-1, 10].sum(axis=1),
    new.hills_kg,
    atol=1e-7,
    rtol=1e-8,
)
for order in range(1, 5):
    new[f"det{order}_kg"] = a[:, rank.strahler_order == order, 7].sum(axis=1)
new["deposition_kg"] = a[:, :, 8].sum(axis=1)
handoff = (a[:, :-1, 10] - a[:, :-1, 9]).sum(axis=1)
err = new.hills_kg + (a[:, :, 7] - a[:, :, 8]).sum(axis=1) + handoff - new.sim_kg
print("residual kg", err.abs().max(), err.abs().idxmax(), err.sum())


def totals(d):
    return d.drop(columns="event").sum().to_dict()


def save(rows, name):
    pd.DataFrame(rows).to_csv(out / name, index=False, float_format="%.12g")


scores, events, misses, groups = [], [], [], []
for name, d in [("original", base), ("forest", new)]:
    own = unmatched(d)
    for group, segments in [("original_dates", old), ("redetected", own)]:
        for idx in segments:
            s = d.loc[idx]
            misses.append(
                dict(
                    case=name,
                    group=group,
                    start=idx[0].date(),
                    end=idx[-1].date(),
                    days=len(s),
                    peak=s.sim_kg.idxmax().date(),
                    **totals(s),
                )
            )
        idx = pd.DatetimeIndex(np.concatenate(segments))
        groups.append(
            dict(
                case=name,
                group=group,
                windows=len(segments),
                days=len(idx),
                **totals(d.loc[idx]),
            )
        )
    for period, idx in [("fit", scored.loc[:"1985"].index), ("later", later)]:
        s = d.loc[idx]
        ratios = []
        for i, t in s[s.event > 0].groupby("event"):
            ratio = t.sim_kg.sum() / t.obs_kg.sum()
            ratios.append(ratio)
            events.append(
                dict(
                    case=name,
                    period=period,
                    event=i,
                    start=t.index[0].date(),
                    end=t.index[-1].date(),
                    ratio=ratio,
                    **totals(t),
                )
            )
        r = np.asarray(ratios)
        q, m = s.obs_m3, s.sim_m3
        kge = 1 - np.linalg.norm(
            [q.corr(m) - 1, m.std() / q.std() - 1, m.sum() / q.sum() - 1]
        )
        nse = 1 - ((m - q) ** 2).sum() / ((q - q.mean()) ** 2).sum()
        scores.append(
            dict(
                case=name,
                period=period,
                kge=kge,
                nse=nse,
                bias=m.sum() / q.sum() - 1,
                low=(r < 0.5).sum(),
                hits=((0.5 <= r) & (r <= 1.5)).sum(),
                high=(r > 1.5).sum(),
                **totals(s),
            )
        )
    for group, s in [
        ("outside", d.loc[later].query("event == 0")),
        ("observed", d.loc[later].query("event > 0")),
        ("two_floods", d[d.event.isin([22, 23])]),
        ("history", d),
    ]:
        groups.append(dict(case=name, group=group, days=len(s), **totals(s)))
save(scores, "scores.csv")
save(groups, "groups.csv")
save(events, "events.csv")
save(misses, "unmatched.csv")

# Rank the residual sources without counting upstream channel exports repeatedly.
root = Path("/wc1/runs/th/throbbing-sylvan")
land = pd.read_parquet(root / "landuse/landuse.parquet").set_index("wepp_id")
soil = pd.read_parquet(root / "soils/soils.parquet").set_index("wepp_id")
land.loc[five, "key"] = land.loc[534, "key"]
h = pd.read_csv(run / "bw.csv")
h.index = pd.to_datetime(
    h.year.astype(str) + h.j.astype(str).str.zfill(3), format="%Y%j"
)
rows = []
for idx in unmatched(new):
    mass = h[h.index.isin(idx)].groupby("hill").sediment.sum()
    np.testing.assert_allclose(mass.sum(), new.loc[idx, "hills_kg"].sum())
    for hill, kg in mass[mass > 0].sort_values(ascending=False).items():
        rows.append(
            {
                "start": idx[0].date(),
                "hill": hill,
                "topaz_id": land.loc[hill, "topaz_id"],
                "key": land.loc[hill, "key"],
                "mukey": soil.loc[hill, "mukey"].split("-")[0],
                "sediment_kg": kg,
            }
        )
save(rows, "sources.csv")
