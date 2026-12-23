"""April–July discharge and paired hillslope accounting. Operates on completed records."""

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from extract import COLUMNS, DATES, S8, read

sys.path.insert(0, str(S8 / "calibration"))
from score import BASE, flow, observations, read_trials

DAY = 86400
WINDOW = (DATES.year >= 1982) & (DATES.month >= 4) & (DATES.month <= 7)
D = DATES[WINDOW]
SITES = (
    pd.read_csv(S8 / "calibration/areas.csv")
    .groupby("hill")
    .area_m2.agg(["size", "sum"])
)
AREA = SITES["sum"].sum()
FACT = AREA / 1000
PASS = ["surface", "lateral", "tile", "base"]
MODELS = ["F", "S", "D"]


def load(job):
    work, h = job
    native, distributed = np.load(work / f"cache/{h}.npy")
    standard, area = read(work / "full/standard", h, "s7")
    fresh, other = read(work / "full/distributed", h, "s7")
    np.testing.assert_array_equal(other, area)
    np.testing.assert_array_equal(fresh, distributed)
    assert len(area) == SITES["size"].at[h]
    return h, native, standard, distributed


def ledger(data):
    x = pd.DataFrame(data, columns=COLUMNS, index=DATES)
    x["supply"] = x[PASS].sum(axis=1)
    x["soil_gain"] = x.soil.diff()
    x["swe_gain"] = x.swe.diff()
    x["other"] = x.liquid - x.soil_gain - x.et - x.deep - x.wat_surface - x.wat_lateral
    x["pass_diff"] = x.surface + x.lateral - x.wat_surface - x.wat_lateral
    return x.loc[D]


def aggregate(work, out, weight, workers):
    sums = {k: np.zeros((len(DATES), len(COLUMNS))) for k in MODELS}
    refs = pd.read_csv(S8 / "paired-hills.csv").set_index("hill")
    rows = []
    with ProcessPoolExecutor(workers) as pool:
        for h, f, s, d in pool.map(load, ((work, h) for h in range(1, 602))):
            for k, t, label in [("F", f, "fortran"), ("D", d, "s7")]:
                np.testing.assert_allclose(
                    t[:, 0].sum(), refs.at[h, "runoff_m3_" + label], rtol=1e-10
                )
                sums[k] += t
            sums["S"] += s
            row = {
                "hill": h,
                "ofes": SITES["size"].at[h],
                "area_m2": SITES["sum"].at[h],
            }
            for name, x in [
                ("total", d - f),
                ("standard", s - f),
                ("distributed", d - s),
            ]:
                z = x[WINDOW]
                q = z[:, :4].sum(axis=1)
                rm = z[:, COLUMNS.index("liquid")]
                row[name + "_supply_m3"] = q.sum()
                row[name + "_supply_sse"] = np.sum(weight * q)
                row[name + "_liquid_sse"] = np.sum(weight * rm)
                row[name + "_liquid_abs_m3"] = abs(rm).sum()
            rows.append(row)
    pd.DataFrame(rows).to_csv(out / "hills.csv", index=False, float_format="%.12g")
    np.savez(work / "full/totals.npz", **sums)


def center(x):
    return np.average(np.arange(len(x)), weights=x)


def half(x):
    return int(np.searchsorted(np.cumsum(x), np.sum(x) / 2))


def moments(obs, sim):
    n = len(obs)
    bias = n * (sim.mean() - obs.mean()) ** 2
    spread = n * (sim.std(ddof=0) - obs.std(ddof=0)) ** 2
    shape = 2 * n * obs.std(ddof=0) * sim.std(ddof=0) * (1 - sim.corr(obs))
    np.testing.assert_allclose(bias + spread + shape, ((sim - obs) ** 2).sum())
    return np.array([bias, spread, shape])


def summarize(z):
    x = z.obs
    r = {
        "days": len(z),
        "observed_m3": x.sum() * DAY,
        "estimated": int(z.estimated.sum()),
        "flagged": int(z.flag.sum()),
    }
    for key in MODELS:
        y = z[key]
        metrics = flow(y, x)
        for k in ["nse", "kge", "r", "sd_ratio", "bias_pct", "rmse_m3_s"]:
            r[key + "_" + k] = metrics[k]
        r[key + "_m3"] = y.sum() * DAY
    r["gap"] = z.gap.sum()
    r["standard_gap"] = z.standard_gap.sum()
    r["distributed_gap"] = z.distributed_gap.sum()
    terms = moments(x, z.D) - moments(x, z.F)
    r.update(zip(["mean_gap", "spread_gap", "covariation_gap"], terms))
    for k in [c for c in z if c.endswith("_sse")]:
        r[k] = z[k].sum()
    return r


def analyze(work, out, workers, reuse=False):
    gauge, loads, *_ = observations()
    (f, _, flags, _), (d, *_) = read_trials(
        S8 / "calibration/streamflow.html", [BASE], gauge.mean_m3_s, loads
    ).values()

    def discharge(mode):
        y = pd.read_csv(
            work / f"full/{mode}.csv",
            engine="pyarrow",
            parse_dates=["date"],
            index_col="date",
        )
        assert y.index.equals(DATES)
        return y.loc[gauge.index].volume_m3 / DAY

    std_flow = discharge("standard")
    replay = discharge("distributed")
    np.testing.assert_allclose(d, replay, rtol=1e-15, atol=0)
    d = replay
    all_days = pd.DataFrame(
        {
            "obs": gauge.mean_m3_s,
            "F": f,
            "S": std_flow,
            "D": d,
            "estimated": gauge.estimated,
            "flag": flags,
        }
    )
    assert not all_days.isna().any().any()
    errors = all_days[MODELS].sub(all_days.obs, axis=0) ** 2
    all_days["gap"] = errors.D - errors.F
    all_days["standard_gap"] = errors.S - errors.F
    all_days["distributed_gap"] = errors.D - errors.S
    np.testing.assert_allclose(
        all_days.gap, all_days.standard_gap + all_days.distributed_gap, atol=1e-12
    )
    all_days.to_csv(out / "outlet.csv", index_label="date")
    z = all_days.loc[D].copy()
    weight = (z.D + z.F - 2 * z.obs) / DAY
    if not reuse:
        aggregate(work, out, weight.to_numpy(), workers)
    with np.load(work / "full/totals.npz") as totals:
        t = {k: ledger(totals[k]) for k in totals}
    delta = t["D"] - t["F"]
    standard = t["S"] - t["F"]
    distributed = t["D"] - t["S"]
    for k in MODELS:
        z = z.join(t[k].add_prefix(k + "_"))
    for field in [
        *PASS,
        "supply",
        "liquid",
        "soil_gain",
        "et",
        "deep",
        "other",
        "pass_diff",
    ]:
        z[field + "_sse"] = weight * delta[field]
    z["standard_sse"] = weight * standard.supply
    z["distributed_sse"] = weight * distributed.supply
    for a, b, name in [("F", "S", "standard"), ("S", "D", "distributed")]:
        pair_weight = (z[a] + z[b] - 2 * z.obs) / DAY
        supply = (t[b].supply - t[a].supply) * pair_weight
        z[name + "_pass_sse"] = supply
        z[name + "_routing_sse"] = z[name + "_gap"] - supply
    z["downstream_sse"] = z.gap - z.supply_sse
    np.testing.assert_allclose(
        z.gap,
        z.standard_sse + z.distributed_sse + z.downstream_sse,
        atol=1e-12,
    )
    np.testing.assert_allclose(
        z.supply_sse,
        z.liquid_sse
        - z.soil_gain_sse
        - z.et_sse
        - z.deep_sse
        - z.other_sse
        + z.pass_diff_sse
        + z.tile_sse
        + z.base_sse,
        atol=1e-12,
    )
    z.to_csv(out / "daily.csv", index_label="date", float_format="%.12g")
    rows = []
    for year, g in z.groupby(D.year):
        row = {"year": year, **summarize(g)}
        for k in [
            "obs",
            *MODELS,
            *[m + "_" + v for m in MODELS for v in ("supply", "liquid")],
        ]:
            row[k + "_center"] = center(g[k])
            row[k + "_half"] = half(g[k])
        for k in MODELS:
            row[k + "_opening_soil_mm"] = (
                g[k + "_soil"].iloc[0] - g[k + "_soil_gain"].iloc[0]
            ) / FACT
            row[k + "_opening_swe_mm"] = (
                g[k + "_swe"].iloc[0] - g[k + "_swe_gain"].iloc[0]
            ) / FACT
        rows.append(row)
    annual = pd.DataFrame(rows).set_index("year")
    annual["quartile"] = pd.qcut(annual.observed_m3, 4, labels=False) + 1
    annual.to_csv(out / "years.csv", float_format="%.12g")
    windows = {
        "all": z,
        "full years": all_days,
        "other months": all_days.drop(index=D),
        "nonestimated": z[~z.estimated],
        "unflagged": z[~z.flag],
        "both filters": z[~(z.estimated | z.flag)],
    }
    for m in range(4, 8):
        windows[f"month {m}"] = z[D.month == m]
    for q in range(1, 5):
        windows[f"quartile {q}"] = z[D.year.isin(annual.index[annual.quartile == q])]
    dry = (z.F_liquid == 0) & (z.S_liquid == 0) & (z.D_liquid == 0)
    windows["no liquid"] = z[dry]
    windows["any liquid"] = z[~dry]
    pd.DataFrame([{"subset": k, **summarize(g)} for k, g in windows.items()]).to_csv(
        out / "summary.csv", index=False, float_format="%.12g"
    )
    monthly = []
    for k, x in t.items():
        area = FACT
        for m, g in x.groupby(D.month):
            stock = ["swe", "ice", "soil"]
            flux = g.drop(columns=stock).sum() / 44 / area
            close = g.groupby(g.index.year).last()[stock].mean() / area
            monthly.append(dict(model=k, month=m, **flux, **close))
    pd.DataFrame(monthly).to_csv(
        out / "water-mm.csv", index=False, float_format="%.12g"
    )
    # One independent seven-day no-input comparison per continuous spell.
    rec = []
    groups = ((~dry) | (D.day_of_year == np.where(D.is_leap_year, 92, 91))).cumsum()
    for _, g in z[dry].groupby(groups[dry]):
        if len(g) < 7:
            continue
        start = g.index[0]
        prev = start - pd.Timedelta(days=1)
        row = {
            "start": start.date(),
            "days": len(g),
            "estimated": int(gauge.estimated.loc[prev : g.index[6]].sum()),
            "flagged": int(
                pd.Series(flags, index=f.index).loc[prev : g.index[6]].sum()
            ),
        }
        for k, x in [("obs", gauge.mean_m3_s), ("F", f), ("S", std_flow), ("D", d)]:
            row[k + "_before"] = x.at[prev]
            row[k + "_after"] = x.at[g.index[6]]
            row[k + "_week_m3"] = g[k].iloc[:7].sum() * DAY
        rec.append(row)
    pd.DataFrame(rec).to_csv(out / "recessions.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--reuse", action="store_true")
    args = ap.parse_args()
    analyze(args.work, args.out, args.workers, args.reuse)
