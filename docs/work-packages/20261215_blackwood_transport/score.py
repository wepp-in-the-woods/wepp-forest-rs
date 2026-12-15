"""Reconcile daily passes, local erosion and outlet loads across the histories."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from run import CAL, CASES, HERE

src, work = [Path(v).resolve() for v in sys.argv[1:]]
report = work / "report"
report.mkdir(exist_ok=True)
prior = HERE.parent / "20261215_blackwood_sources/forest"
dates = pd.date_range("1980-01-01", "1992-12-31")
meta = pd.read_csv(CAL / "armoring_coefficients.csv")
order = meta.strahler_order.values
gauge = pd.read_csv(
    HERE.parent / "20261214_blackwood_hydrology/observed.csv",
    index_col="date",
    parse_dates=["date"],
).reindex(dates)
obs = gauge.sed
scored = obs.loc["1982":"1992-09-29"]
cut = scored.quantile(0.95)


def windows(load):
    high = load.loc[scored.index] >= cut
    padded = high.rolling(3, center=True, min_periods=1).max().astype(bool)
    return (
        (padded & ~padded.shift(fill_value=False))
        .cumsum()
        .where(padded, 0)
        .reindex(dates, fill_value=0)
    )


event = windows(obs)
events = pd.read_csv(prior / "events.csv").query("case=='forest'")
assert event.max() == 36
for r in events.itertuples():
    assert dates[event == r.event].equals(pd.date_range(r.start, r.end))
    np.testing.assert_allclose(obs[event == r.event].sum(), r.obs_kg, rtol=1e-10)
h = pd.read_csv(src / "bw.csv")
h.index = pd.to_datetime(
    h.year.astype(str) + h.j.astype(str).str.zfill(3), format="%Y%j"
)
supply = h.groupby(level=0)[["water", "sediment"]].sum().reindex(dates, fill_value=0)
test = (dates >= "1986") & (dates <= "1992-09-29")
fit = (dates >= "1982") & (dates < "1986")
outside = test & (event.values == 0)
fixed = pd.read_csv(prior / "unmatched.csv").query(
    "case=='forest' and group=='redetected'"
)
original = [(dates >= r.start) & (dates <= r.end) for r in fixed.itertuples()]
assert len(original) == 8 and np.any(original, axis=0).sum() == 52


def detect(sim, period):
    return [
        s.index
        for key, s in event.groupby(windows(sim))
        if key and not s.any() and period[dates.get_loc(s.index[0])]
    ]


groups = {
    "history": np.ones(len(dates), bool),
    "later": test,
    "outside": outside,
    "no_hill_surface": outside & (supply.water.values == 0),
    "no_hill_load": outside & (supply.sediment.values == 0),
    "observed": test & (event.values > 0),
    "floods": event.isin([22, 23]).values,
    "unmatched": np.any(original, axis=0),
    "may1_1987": dates == "1987-05-01",
    **{r.start: i for r, i in zip(fixed.itertuples(), original, strict=True)},
}
base = pd.read_csv(
    src / "routed/water_events.csv", float_precision="round_trip"
).set_axis(dates)
scores, summary, ev, checks, daily = [], [], [], [], []
for case, T in CASES.items():
    # Date, reach, MC4 water, sediment budget, existing water loss and
    # residual, local sources, upstream surface diagnostic, bed split.
    a = np.memmap(
        work / (case + ".bin"), dtype="<f8", mode="r", shape=(len(dates), len(meta), 21)
    )
    assert np.isfinite(a).all()
    for j, x in enumerate([dates.year, dates.dayofyear]):
        assert (a[:, :, j] == x.to_numpy()[:, None]).all()
    assert (a[:, :, 2] == meta.wepp_id.values).all()
    assert (a[:, :, 3:10] >= 0).all() and (a[:, :, 12:] >= 0).all()
    (
        volume,
        peak,
        inlet,
        det,
        dep,
        export,
        down,
        loss,
        balance,
        surf,
        lateral,
        bf,
        local,
        up,
        cap,
        active,
        qmax,
        stranded,
    ) = np.moveaxis(a[:, :, 3:], 2, 0)
    if case == "renew400":
        before = dates < "1991"
        prior_bed = np.memmap(
            work / "depth400.bin", dtype="<f8", mode="r", shape=a.shape
        )
        np.testing.assert_array_equal(a[before], prior_bed[before])
    if case == "reference":
        ref = a
        groups["dry_input"] = outside & (up[:, -1] == 0)

        assert [tuple(x) for x in detect(base.outlet_sediment_kg, test)] == [
            tuple(dates[m]) for m in original
        ]
        np.testing.assert_allclose(surf.sum(axis=1), supply.water, rtol=1e-6)
    for col in (3, 4, 10, 11, 12, 13, 14, 15, 16):
        np.testing.assert_array_equal(a[:, :, col], ref[:, :, col])
    data = pd.read_csv(
        work / case / "routed/water_events.csv", float_precision="round_trip"
    ).set_axis(dates)
    assert data[["year", "day", "element", "volume_m3", "peak_m3_s"]].equals(
        base[["year", "day", "element", "volume_m3", "peak_m3_s"]]
    )
    sim = data.outlet_sediment_kg
    np.testing.assert_array_equal(sim, export[:, -1])
    assert (active <= volume).all() and (qmax <= peak).all()
    if T:
        np.testing.assert_allclose(
            qmax, np.maximum(peak - cap, 0).astype("f4"), rtol=0, atol=0
        )
        assert (
            active + np.maximum(cap * 86400, 0)
            >= volume - 2 * np.spacing(volume.astype("f4"))
        ).all()
    if T == 0 and not case.startswith("exclude_"):
        np.testing.assert_array_equal(active, volume)
        np.testing.assert_array_equal(qmax, peak)
    np.testing.assert_allclose(
        inlet.sum(axis=1) - down[:, :-1].sum(axis=1),
        supply.sediment,
        atol=1e-7,
        rtol=1e-8,
    )
    handoff = (down[:, :-1] - export[:, :-1]).sum(axis=1)
    residual = supply.sediment + (det - dep).sum(axis=1) + handoff - sim
    diff = sim - base.outlet_sediment_kg
    day = diff.abs().idxmax()
    checks.append(
        {
            "case": case,
            "T_m2_s": T,
            "max_date": day.date(),
            "baseline_kg": base.loc[day, "outlet_sediment_kg"],
            "case_kg": sim.loc[day],
            "full_kg": sim.sum(),
            "max_residual_kg": residual.abs().max(),
            "max_residual_date": residual.abs().idxmax().date(),
            "residual_kg": residual.sum(),
            "max_local_residual_kg": np.abs(inlet + det - dep - export).max(),
            "stranded_kg": stranded.sum(),
        }
    )
    d = pd.DataFrame(
        {
            "obs_kg": obs,
            "obs_m3": gauge.q * 86400,
            "sim_kg": sim,
            "hills_kg": supply.sediment,
            "det_kg": det.sum(axis=1),
            "dep_kg": dep.sum(axis=1),
            "no_surface_det_kg": np.where(up == 0, det, 0).sum(axis=1),
            "empty_inlet_det_kg": np.where(inlet == 0, det, 0).sum(axis=1),
            "stranded_kg": stranded.sum(axis=1),
            "surface_m3": surf.sum(axis=1),
            "lateral_m3": lateral.sum(axis=1),
            "base_m3": bf.sum(axis=1),
            "local_m3": local.sum(axis=1),
            "loss_m3": loss.sum(axis=1),
            "outlet_m3": volume[:, -1],
            "active_outlet_m3": active[:, -1],
            "handoff_kg": handoff,
            "residual_kg": residual,
        },
        index=dates,
    )
    for i in range(1, 5):
        d[f"order{i}_kg"] = det[:, order == i].sum(axis=1)
    if case == "reference":
        d["peak_m3_s"] = peak[:, -1]
        d["active_reaches"] = (det > 0).sum(axis=1)
        daily = d.loc[groups["unmatched"]].copy()
        d = d.drop(columns=["peak_m3_s", "active_reaches"])
    for label, m in groups.items():
        summary.append(
            dict(case=case, group=label, days=m.sum(), **d.loc[m].sum().to_dict())
        )
    for period, m in [("fit", fit), ("later", test)]:
        s = d.loc[m]
        ratios = []
        for i, t in s.groupby(event):
            if i == 0:
                continue
            ratio = t.sim_kg.sum() / t.obs_kg.sum()
            ratios.append(ratio)
            ev.append(
                dict(
                    case=case,
                    period=period,
                    event=i,
                    start=t.index[0].date(),
                    end=t.index[-1].date(),
                    ratio=ratio,
                    **t.sum().to_dict(),
                )
            )
        ratios = np.asarray(ratios)
        log_error = np.full_like(ratios, np.inf)
        np.log(ratios, where=ratios > 0, out=log_error)
        idx = detect(sim, m)
        fixed_event = m & (event.values > 0)
        scores.append(
            {
                "case": case,
                "period": period,
                "low": (ratios < 0.5).sum(),
                "hits": ((ratios >= 0.5) & (ratios <= 1.5)).sum(),
                "high": (ratios > 1.5).sum(),
                "median_abs_log": np.median(np.abs(log_error)),
                "unmatched": len(idx),
                "unmatched_days": sum(map(len, idx)),
                "unmatched_kg": sum(sim.loc[i].sum() for i in idx),
                "observed_windows_kg": sim[fixed_event].sum(),
                "outside_kg": sim[m & ~fixed_event].sum(),
                "all_kg": s.sim_kg.sum(),
            }
        )
    print(
        case,
        "max residual",
        checks[-1]["max_residual_kg"],
        "hits",
        scores[-1]["hits"],
        flush=True,
    )
for rows, name in [
    (summary, "groups"),
    (scores, "scores"),
    (checks, "checks"),
    (ev, "events"),
    (daily.rename_axis("date").reset_index(), "unmatched_days"),
]:
    pd.DataFrame(rows).to_csv(
        report / (name + ".csv"), index=False, float_format="%.12g"
    )
