"""Audit network sediment generation by stream order and event group."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

cal, work, package = map(Path, sys.argv[1:])
out = work / "report"
out.mkdir(exist_ok=True)
dates = pd.date_range("1980-01-01", "1992-12-31")
d = pd.read_csv(cal / "inputs.csv", index_col="date", parse_dates=["date"])
assert dates.equals(d.index)
meta = pd.read_csv(package / "armoring_coefficients.csv").set_index("wepp_id")
ids = np.arange(587, 893)
np.testing.assert_array_equal(meta.index, ids)
order = meta.strahler_order.to_numpy()
scored = d.loc["1982":"1992-09-29"]
cut = scored.obs_kg.quantile(0.95)
test = (dates >= "1986") & (dates <= "1992-09-29")
outside = test & (d.event.to_numpy() == 0)


def windows(high):
    padded = high.rolling(3, center=True, min_periods=1).max().astype(bool)
    return (padded & ~padded.shift(fill_value=False)).cumsum().where(padded, 0)


obs = windows(scored.obs_kg >= cut)
np.testing.assert_array_equal(obs, scored.event)
print("threshold kg", cut)


def read(case):
    trace = pd.read_csv(work / (case + ".csv"), header=None, float_precision="round_trip")
    assert trace.shape == (len(dates) * len(ids), 13) and np.isfinite(trace.values).all()
    a = trace.values.reshape(len(dates), len(ids), 13)
    for i, col in enumerate([dates.year, dates.dayofyear]):
        assert (a[:, :, i] == np.asarray(col)[:, None]).all()
    assert (a[:, :, 2] == ids).all()
    assert (a[:, :, 3:6] == a[0, :, 3:6]).all()
    assert (a[:, :, 6:] >= 0).all()
    inlet, det, dep, export, down = [a[:, :, i] for i in range(6, 11)]
    daily = pd.read_csv(work / case / "water_events.csv", float_precision="round_trip")
    np.testing.assert_array_equal(export[:, -1], daily.outlet_sediment_kg)
    # HBP input is already aggregated over all hillslopes. Avoid summing
    # reach inflow or export, which would count upstream sediment repeatedly.
    net = det - dep
    transfer = (down[:, :-1] - export[:, :-1]).sum(axis=1)
    error = d.hills_kg.to_numpy() + net.sum(axis=1) + transfer - export[:, -1]
    print(case, "max daily residual kg", abs(error).max(), "full residual", error.sum())
    np.testing.assert_allclose(
        inlet.sum(axis=1) - down[:, :-1].sum(axis=1), d.hills_kg, atol=1e-7, rtol=1e-8
    )
    return a, det, dep, export[:, -1], transfer, error


def simulation(case):
    load = pd.read_csv(work / case / "water_events.csv").outlet_sediment_kg
    load.index = dates
    ids_sim = windows(load.loc[scored.index] >= cut)
    # Only complete simulated windows that never touch a padded observed event.
    missed = [
        i
        for i, s in scored.groupby(ids_sim)
        if i and s.event.max() == 0 and s.index[0] >= pd.Timestamp("1986-01-01")
    ]
    return ids_sim.reindex(dates, fill_value=0).where(lambda x: x.isin(missed), 0)


ref = simulation("uniform")
records, summary, reaches = [], [], []
for case in ["uniform", "gradient"]:
    a, det, dep, export, transfer, error = read(case)
    length = a[0, :, 3]
    groups = {
        "unmatched": ref.to_numpy() > 0,
        "outside": outside,
        "outside_high": outside
        & (pd.read_csv(work / "uniform/water_events.csv").outlet_sediment_kg.to_numpy() >= cut),
        "outside_no_runoff": outside & (d.surface_m3.to_numpy() == 0),
        "outside_no_hill_sediment": outside & (d.hills_kg.to_numpy() == 0),
        "observed": test & (d.event.to_numpy() > 0),
        "two_floods": d.event.isin([22, 23]).to_numpy(),
        "may1": dates == "1987-05-01",
    }

    def stats(mask):
        row = {
            "case": case,
            "days": mask.sum(),
            "obs_kg": d.obs_kg[mask].sum(),
            "hills_kg": d.hills_kg[mask].sum(),
            "outlet_kg": export[mask].sum(),
            "detached_kg": det[mask].sum(),
            "deposited_kg": dep[mask].sum(),
            "handoff_kg": transfer[mask].sum(),
            "residual_kg": error[mask].sum(),
        }
        for i in range(1, 5):
            x = det[mask][:, order == i]
            y = dep[mask][:, order == i]
            row.update(
                {
                    f"det{i}_kg": x.sum(),
                    f"dep{i}_kg": y.sum(),
                    f"active{i}": (x.sum(axis=0) > 0).sum(),
                }
            )
        return row

    for name, mask in groups.items():
        row = stats(mask)
        summary.append(dict(group=name, **row))
        if name in ["unmatched", "outside", "outside_no_runoff", "observed"]:
            print(
                case,
                name,
                "days",
                row["days"],
                "hills/out/gross/dep t",
                np.round(
                    [
                        row[k] / 1000
                        for k in ("hills_kg", "outlet_kg", "detached_kg", "deposited_kg")
                    ],
                    3,
                ),
                "det %",
                np.round([100 * row[f"det{i}_kg"] / row["detached_kg"] for i in range(1, 5)], 2),
            )
        if name in ["unmatched", "outside", "outside_no_runoff"]:
            r = pd.DataFrame(
                {
                    "case": case,
                    "group": name,
                    "element": ids,
                    "topaz_id": meta.topaz_id,
                    "order": order,
                    "length_m": length,
                    "slope": a[0, :, 4],
                    "uparea_m2": meta.fixed_areaup_m2,
                    "active_days": (det[mask] > 0).sum(axis=0),
                    "detached_kg": det[mask].sum(axis=0),
                    "deposited_kg": dep[mask].sum(axis=0),
                }
            )
            reaches.append(r)
    for n, idx in ref[ref > 0].groupby(ref):
        mask = ref.to_numpy() == n
        row = stats(mask)
        records.append(
            dict(
                event=n,
                start=idx.index.min().date(),
                end=idx.index.max().date(),
                peak_day=dates[mask][export[mask].argmax()].date(),
                **row,
            )
        )
for f, x in [
    ("summary", pd.DataFrame(summary)),
    ("events", pd.DataFrame(records)),
    ("reaches", pd.concat(reaches)),
]:
    x.to_csv(out / (f + ".csv"), index=False, float_format="%.12g")

# Reconcile the event source split against the individual hillslope HBP records.
h = pd.read_csv(cal / "bw.csv")
h["date"] = pd.to_datetime(h.year.astype(str) + h.j.astype(str).str.zfill(3), format="%Y%j")
h["event"] = ref.loc[h.date].values
h = h[h.event > 0]
by_hill = h.groupby(["event", "hill"]).sediment.sum().rename("sediment_kg")
uniform = pd.DataFrame(records).query('case=="uniform"').set_index("event")
np.testing.assert_allclose(
    by_hill.groupby("event").sum().reindex(uniform.index, fill_value=0),
    uniform.hills_kg,
    rtol=1e-11,
)
by_hill[by_hill > 0].to_csv(out / "hills.csv", float_format="%.12g")
r = pd.concat(reaches)
rows = []
for (case, group, rank), v in r.groupby(["case", "group", "order"]):
    all_r = r[(r.case == case) & (r.group == group)]
    rows.append(
        {
            "case": case,
            "group": group,
            "order": rank,
            "reaches": len(v),
            "active": (v.detached_kg > 0).sum(),
            "length_km": v.length_m.sum() / 1000,
            "length_pct": 100 * v.length_m.sum() / all_r.length_m.sum(),
            "detached_t": v.detached_kg.sum() / 1000,
            "channel_pct": 100 * v.detached_kg.sum() / all_r.detached_kg.sum(),
            "t_per_km": v.detached_kg.sum() / v.length_m.sum(),
        }
    )
pd.DataFrame(rows).to_csv(out / "orders.csv", index=False, float_format="%.12g")
