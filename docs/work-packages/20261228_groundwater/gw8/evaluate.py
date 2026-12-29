"""Physical checks, hydrographs, low weeks and storm distributions for completed histories."""

import json
import math
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

GW = Path(__file__).resolve().parent.parent
SED = GW.parent / "20261228_sediment"
D7 = GW.parent / "20261227_subsurface_hydrology"
sys.path[:0] = [str(GW / "gw7a"), str(GW / "valley"), str(SED)]
from verify import read, sha
from baseline import audit
import patterns


def save(rows, path):
    pd.DataFrame(rows).to_csv(path, index=False, float_format="%.12g")


def stores(out, n, fraction, early=False, calibration=False):
    r, g, x = [read(out, key) for key in ("ledger", "gauge", "interval")]
    t = len(g["date"])
    r = {k: v.reshape(t, n) for k, v in r.items()}
    np.testing.assert_array_equal(r["reach_id"], np.tile(np.arange(1, n + 1), (t, 1)))
    assert np.array_equal(r["date"], np.repeat(g["date"][:, None], n, axis=1))
    cap = r["capacity_m3"]
    assert (cap > 0).all() and (cap == cap[0]).all()
    for k in ("shallow", "spill"):
        a, b = [r[f"{s}_{k}_m3"] for s in ("opening", "closing")]
        assert (a[0] == 0).all() and np.array_equal(a[1:], b[:-1]) and (b >= 0).all()
    assert (r["closing_shallow_m3"] <= cap).all()
    area = (
        pd.read_csv(D7 / "d7b/blackwood/hills.csv").area.sum()
        if calibration
        else g["basin_area_m2"][0]
    )
    np.testing.assert_allclose(cap[0].sum(), area * 0.1, rtol=1e-12)
    loss = r["opening_shallow_m3"] * -np.expm1(-1 / 30)
    np.testing.assert_allclose(r["spring_m3"], fraction * loss, rtol=1e-13)
    np.testing.assert_allclose(r["deep_seepage_m3"], (1 - fraction) * loss, rtol=1e-13)
    issuing = r["spill_admitted_m3"] - r["opening_spill_m3"]
    assert (issuing >= 0).all() and (early or (issuing == 0).all())
    # Pair every debit with the recipient, including the separate spill queue.
    delta = (
        r["opening_shallow_m3"]
        + r["hill_recharge_m3"]
        + r["channel_recharge_m3"]
        - loss
        - r["closing_shallow_m3"]
        - r["closing_spill_m3"]
        - issuing
    )
    scale = cap + r["hill_recharge_m3"] + r["channel_recharge_m3"]
    assert (abs(delta) <= 16 * np.finfo(float).eps * scale).all()
    deep = r["deep_seepage_m3"].sum(axis=1)
    np.testing.assert_allclose(deep, g["deep_seepage_m3"], rtol=1e-13)
    end = g["closing_deep_aquifer_m3"]
    assert g["opening_deep_aquifer_m3"][0] == 0 and (np.diff(end) >= 0).all()
    np.testing.assert_array_equal(g["opening_deep_aquifer_m3"][1:], end[:-1])
    np.testing.assert_allclose(np.cumsum(deep), end, rtol=1e-12)
    for rows in (g, x):
        q, kg = rows["gauge_m3"], rows["sediment_kg"]
        assert (q >= 0).all() and np.array_equal(q, rows["routed_m3"])
        np.testing.assert_allclose(kg, rows["class_kg"].sum(axis=1), rtol=1e-13)
        c = rows["concentration_mg_l"]
        assert np.array_equal(np.isnan(c), q == 0)
        np.testing.assert_allclose(c[q > 0], 1000 * kg[q > 0] / q[q > 0], rtol=1e-13)
    np.testing.assert_array_equal(x["date"], g["date"].repeat(144))
    np.testing.assert_array_equal(x["start_s"], np.tile(np.arange(144) * 600, t))
    for k in ("gauge_m3", "sediment_kg"):
        np.testing.assert_allclose(x[k].reshape(t, 144).sum(axis=1), g[k], rtol=1e-13)
    assert np.array_equal(g["gauge_peak_m3_s"], g["routed_peak_m3_s"])
    state = json.loads((out / "groundwater.restart.json").read_text())
    assert int(state["restart"]["values"][5], 16) == end[-1].view(np.uint64)
    data = pd.DataFrame({k: v for k, v in g.items() if k != "class_kg"}).set_index(
        "date"
    )
    for k, v in r.items():
        if k.endswith("_m3"):
            data[k] = v.sum(axis=1)
    data["early_m3"] = issuing.sum(axis=1)
    totals = {k: v.sum(axis=0) for k, v in r.items() if k.endswith("_m3")}
    for k in ("capacity_m3", "closing_shallow_m3", "closing_spill_m3"):
        totals[k] = r[k][-1]
    return (
        data,
        pd.DataFrame(totals),
        dict(
            max_reach_delta_m3=abs(delta).max(),
            max_basin_m3=abs(g["basin_residual_m3"]).max(),
            sum_basin_m3=g["basin_residual_m3"].sum(),
            deep_m3=end[-1],
            peak_m3_s=g["gauge_peak_m3_s"].max(),
            without_water=x["mass_without_water"].sum(),
            gauge_m3=g["gauge_m3"].sum(),
            kg=g["sediment_kg"].sum(),
            early_m3=issuing.sum(),
            capacity_m3=cap[0].sum(),
        ),
    )


def check(out, runs, case, name, fraction, end, early=False):
    n, outlet = (371, 1235) if case == "Map" else (315, 916)
    # Reuse the original R3 source, class and inventory checks without editing a run.
    with TemporaryDirectory() as temp:
        tmp = Path(temp)
        (tmp / "out").symlink_to(out.resolve())
        (tmp / "runs").symlink_to(runs.resolve())
        daily, summary = audit(
            tmp,
            case + "-" + name,
            n,
            outlet,
            end,
            sha(out / "interchange/chanwb.parquet"),
        )
    if fraction is None:
        daily["q"] = daily.volume_m3 / 86400
        daily["peak"] = (
            pq.read_table(out / "interchange/ebe_pw0.parquet", columns=["peak_runoff"])
            .column(0)
            .to_numpy()
        )
        return daily, summary, None
    ledger, reach, stats = stores(out, n, fraction, early, name == "explicit")
    assert (ledger.index == daily.index).all()
    np.testing.assert_allclose(
        ledger.sediment_kg, daily.outlet_kg, rtol=1e-12, atol=1e-10
    )
    daily["q"] = ledger.gauge_m3 / 86400
    daily["peak"] = ledger.gauge_peak_m3_s
    reach["element"] = reach.index + outlet - n + 1
    reach["run"] = case + "-" + name
    return daily.join(ledger), summary | stats, reach


def pilot(x, v, dest):
    dest.mkdir(exist_ok=True)
    results = []
    for name, out in [
        ("explicit", v / "D100T30/out"),
        ("default", x / "short/d100/out"),
        ("earlier", x / "spill2/out"),
    ]:
        if not out.exists():
            continue
        runs = v / "D100T30/runs" if name == "explicit" else x / "short/d100/runs"
        frame, summary, _ = check(
            out, runs, "Rule", name, 1, "1992-12-31", name == "earlier"
        )
        if name == "explicit":
            ref = frame
        for k in ("gauge_m3", "peak", "outlet_kg", "spring_m3", "spill_admitted_m3"):
            difference = frame[k] - ref[k]
            worst = difference.abs().idxmax()
            summary.update(
                {
                    k + "_delta": difference.sum(),
                    k + "_worst": difference[worst],
                    k + "_date": str(worst.date()),
                }
            )
        results.append(summary)
        if name == "default":
            ref = frame
    save(results, dest / "pilot.csv")


def observed(case):
    src = "d7b/factorial/results/daily.csv" if case == "Map" else "d7a/daily.csv"
    return pd.read_csv(D7 / src, index_col="date", parse_dates=["date"])[
        ["obs", "estimated"]
    ]


def indicators(label, f):
    matched = f.dropna(subset=["obs"])
    measured, q = matched.obs, matched.q
    r = measured.corr(q)
    kge = 1 - np.linalg.norm(
        [r - 1, q.std() / measured.std() - 1, q.sum() / measured.sum() - 1]
    )
    weeks = []
    for yr, d in f[f.index.month.isin([7, 8, 9])].groupby(lambda day: day.year):
        w = d[["obs", "q"]].rolling(7).mean().dropna()
        if len(w):
            start = w.obs.idxmin()
            weeks.append((w.loc[start, "obs"], w.loc[start, "q"]))
    a, b = np.array(weeks).T
    # Recession ratios use the same observed monotone intervals for each model.
    w = f[(f.index.month >= 7) & (f.index.month <= 9)][["obs", "q"]]
    use = (w.obs.diff() < 0).rolling(7).sum().eq(7) & w.index.to_series().diff(7).eq(
        pd.Timedelta(days=7)
    )
    recession = (w / w.shift(7)).replace([np.inf, -np.inf], np.nan)[use].median()
    return dict(
        run=label,
        days=len(q),
        start=measured.index.min().date(),
        end=measured.index.max().date(),
        estimated=matched.estimated.sum(),
        nse=1 - ((measured - q) ** 2).sum() / ((measured - measured.mean()) ** 2).sum(),
        kge=kge,
        bias_pct=100 * (q.sum() / measured.sum() - 1),
        q_obs=measured.mean(),
        q_sim=q.mean(),
        low_mae=np.mean(np.abs(a - b)),
        low_obs=a.mean(),
        low_sim=b.mean(),
        rec_n=use.sum(),
        rec_obs=recession.obs,
        rec_sim=recession.q,
        peak_obs=measured.max(),
        peak_obs_date=measured.idxmax().date(),
        peak_sim=q.max(),
        peak_sim_date=q.idxmax().date(),
        peak_route=f.peak.max(),
        peak_route_date=f.peak.idxmax().date(),
    )


def stats(label, frame):
    totals = [
        "hills_kg",
        "detached_kg",
        "released_kg",
        "deposited_kg",
        "bed_change_kg",
        "outlet_kg",
        "unmet_m3",
        "water_residual_m3",
        "channel_intake_m3",
        "channel_soil_return_m3",
        "channel_recharge_m3",
        "hill_recharge_m3",
        "spring_m3",
        "deep_seepage_m3",
        "spill_admitted_m3",
        "basin_residual_m3",
    ]
    stocks = [
        "bed_kg",
        "closing_suspended_kg",
        "closing_shallow_m3",
        "closing_spill_m3",
        "closing_deep_aquifer_m3",
    ]
    return dict(
        run=label,
        days=len(frame),
        delivery_m3=frame.q.sum() * 86400,
        **{k: frame[k].sum() for k in totals if k in frame},
        **{k: frame[k].iloc[-1] for k in stocks if k in frame},
    )


def source_budget(log, d):
    """Full history only. Empty bed and suspension at initialization."""
    assert d.opening_bed_kg.iloc[0] == d.opening_suspended_kg.iloc[0] == 0
    entries = {}
    for row in log.read_text().splitlines():
        if not row.startswith("channel_element=") or " class=" not in row:
            continue
        data = dict(pair.split("=", 1) for pair in row.split())
        key = (data["channel_element"], data["class"])
        assert key not in entries
        entries[key] = data
    result = {}
    for store, field in [("bed", "bed_kg"), ("suspended", "closing_suspended_kg")]:
        for origin in ("hill", "channel"):
            key = f"{store}_{origin}_kg"
            result[key] = math.fsum(float(r[key]) for r in entries.values())
        np.testing.assert_allclose(
            result[store + "_hill_kg"] + result[store + "_channel_kg"],
            d[field].iloc[-1],
            rtol=1e-11,
            atol=1e-8,
        )
    for origin, field in [("hill", "hills_kg"), ("channel", "detached_kg")]:
        result["input_" + origin + "_kg"] = d[field].sum()
        delivered = (
            d[field].sum()
            - result["bed_" + origin + "_kg"]
            - result["suspended_" + origin + "_kg"]
        )
        result["export_" + origin + "_kg"] = delivered
        assert delivered >= 0
    result["source_residual_kg"] = (
        result["export_channel_kg"] + result["export_hill_kg"] - d.outlet_kg.sum()
    )
    return result


def full(x, gw0, dest, cases):
    dest.mkdir(exist_ok=True)
    loads = pd.read_csv(
        SED / "fit/results/loads.csv", index_col="date", parse_dates=["date"]
    )
    series = loads[["observed", "F"]].copy() / 1000
    checks, flows, annual, seasonal, windows, reaches, sections = (
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    )
    for case in cases:
        folder = x / "full" / case
        end = "2003-12-31" if case == "Map" else "2025-12-31"
        old = gw0 / f"full-{case}-local"
        source = observed(case)
        last = source.obs.dropna().index.max()
        for name, fraction in [
            ("legacy", None),
            ("footer", None),
            ("f0", 0),
            ("f50", 0.5),
            ("f100", 1),
        ]:
            label = f"{case}-{name}"
            out = old / "out" if name == "legacy" else folder / name / "output"
            runs = old / "runs" if name == "legacy" else folder / "runs"
            d, summary, reach = check(out, runs, case, name, fraction, end)
            if reach is not None:
                supply = pd.read_csv(folder / "verified.csv")
                np.testing.assert_allclose(
                    reach.hill_recharge_m3.sum(), supply.recharge_m3.sum(), rtol=1e-12
                )
                reaches.append(reach)
            checks.append(summary | source_budget(out.parent / "stderr", d))
            if name == "legacy":
                hills = d.hills_kg
            else:
                np.testing.assert_array_equal(hills, d.hills_kg)
            d = d.join(source)
            scored = d.loc["1982-01-01":last]
            flows.append(indicators(label, scored))
            for year, g in d.groupby(d.index.year):
                annual.append(dict(year=year, **stats(label, g)))
            for month, g in scored.groupby(scored.index.month):
                seasonal.append(
                    dict(
                        month=month,
                        obs=g.obs.mean(),
                        sim=g.q[g.obs.notna()].mean(),
                        **stats(label, g),
                    )
                )
            d.to_csv(
                dest / f"{label}.csv.gz",
                float_format="%.12g",
                index_label="date",
                compression={"method": "gzip", "mtime": 0},
            )
            if case == "Map":
                continue
            series[label] = d.outlet_kg.loc[loads.index] / 1000
            bed = pd.read_parquet(
                out / "interchange/sediment.channel.daily.parquet",
                filters=[("year", "<=", 1992), ("wepp_id", "in", [739, 759, 821])],
            )
            bed["date"] = pd.to_datetime(
                bed.year.astype("int64") * 1000 + bed.julian, format="%Y%j"
            )
            for event, period in loads.groupby("event"):
                g = d.loc[period.index]
                peak = g.q.idxmax()
                obs_peak = g.obs.idxmax()
                windows.append(
                    dict(
                        run=label,
                        event=int(event),
                        observed_t=period.observed.sum() / 1000,
                        model_t=g.outlet_kg.sum() / 1000,
                        peak_load_day=g.outlet_kg.idxmax().date(),
                        gauge_peak=g.peak.max(),
                        mean_peak=g.q.max(),
                        obs_peak=g.obs.max(),
                        lag_days=(peak - obs_peak).days,
                        **{k: v for k, v in stats(label, g).items() if k != "run"},
                    )
                )
                if event not in (22, 23, 26):
                    continue
                for element, r in bed[bed.date.isin(g.index)].groupby("wepp_id"):
                    sections.append(
                        dict(
                            run=label,
                            event=int(event),
                            reach=element,
                            export_kg=r.sediment_export_kg.sum(),
                            deposit_kg=r.bed_deposition_kg.sum(),
                            pickup_kg=r.bed_remobilization_kg.sum(),
                            closing_kg=r.bed_storage_end_kg.iloc[-1],
                        )
                    )
    for name, rows in (
        ("closure", checks),
        ("flow", flows),
        ("budgets", annual),
        ("months", seasonal),
        ("windows", windows),
        ("sections", sections),
    ):
        save(rows, dest / (name + ".csv"))
    save(pd.concat(reaches), dest / "reaches.csv")
    if windows:
        save(series.reset_index(), dest / "loads.csv")
        patterns.analyze(series, dest)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    x, base, dest = map(Path, sys.argv[2:5])
    if sys.argv[1] == "pilot":
        pilot(x, base, dest)
    else:
        full(x, base, dest, sys.argv[5:])
