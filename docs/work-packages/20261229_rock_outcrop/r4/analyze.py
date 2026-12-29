"""Reconcile signed network, hillslope and source ledgers before producing any R4 comparisons."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from columns_r4 import ARMS, FIELDS
from observations import AREA, HERE, MM, daily_scores, fit, flood_scores, observations

sys.path.insert(0, str(HERE.parents[1] / "20261228_groundwater/gw8"))
from evaluate import check, source_budget


def save(frame, path):
    zipped = str(path).endswith(".gz")
    frame.to_csv(
        path,
        index=False,
        float_format="%.12g",
        lineterminator="\n",
        compression={"method": "gzip", "mtime": 0, "compresslevel": 6}
        if zipped
        else None,
    )


def audit(x, a):
    base = x / "network" / a
    out = base / "main/output"
    d, stats, _ = check(out, base / "runs", "Map", a, 1.0, "2003-12-31")
    stats.update(source_budget(base / "main/stderr", d))
    assert d.index.equals(pd.date_range("1980-01-01", "2003-12-31"))
    np.testing.assert_allclose(d.basin_area_m2, AREA, rtol=1e-8)
    h = pd.DataFrame(np.load(base / "daily.npy"), index=d.index, columns=FIELDS)
    assert np.isfinite(h).all().all() and h.min().min() >= 0
    r = pd.read_parquet(
        out / "interchange/reach_groundwater.parquet", columns=["hill_recharge_m3"]
    )
    delta = r.hill_recharge_m3.to_numpy().reshape(len(d), 371) - np.load(
        base / "recharge.npy"
    )
    stats["max_recharge_error_m3"] = abs(delta).max()
    stats["max_sed_input_error_kg"] = abs(d.hills_kg - h.wire_kg).max()
    np.testing.assert_allclose(delta, 0, atol=1e-9)
    np.testing.assert_allclose(d.hills_kg, h.wire_kg, atol=1e-9, rtol=1e-12)
    np.testing.assert_allclose(h.recharge, d.hill_recharge_m3, rtol=1e-12, atol=1e-9)
    assert (
        (
            d[
                [
                    "q",
                    "peak",
                    "outlet_kg",
                    "bed_kg",
                    "closing_suspended_kg",
                    "hills_kg",
                    "released_kg",
                    "detached_kg",
                    "deposited_kg",
                ]
            ]
            >= 0
        )
        .all()
        .all()
    )
    assert d.deep_seepage_m3.eq(0).all() and not d.mass_without_water.any()
    save(pd.DataFrame([stats]), base / "audit.csv")
    d.join(h).to_pickle(base / "checked.pkl")


WATER = [
    "liquid",
    "net",
    "rock",
    "intake",
    "reinfil",
    "excess",
    "runon",
    "incoming",
    "cut",
    "pore",
    "et",
    "surface",
    "lateral",
    "recharge",
]
CHANNEL = ["spring", "spill_admitted", "channel_recharge", "gauge"]
SED = ["hills", "detached", "deposited", "released", "outlet"]


# Flux totals and soil and groundwater endpoint differences, all per catchment.
def balance(d):
    f = {k: MM * d[k].sum() for k in WATER}
    f.update({k: MM * d[k + "_m3"].sum() for k in CHANNEL})
    f.update({k + "_t": d[k + "_kg"].sum() / 1000 for k in SED})
    f.update(
        detachment_t=d.detachment.sum() / 1000, deposition_t=d.deposition.sum() / 1000
    )
    f.update(
        open_mm=d.start.iloc[0] * MM,
        close_mm=d.end.iloc[-1] * MM,
        soil_change=(d.end.iloc[-1] - d.start.iloc[0]) * MM,
        gw_change=MM
        * sum(
            d["closing_" + k + "_m3"].iloc[-1] - d["opening_" + k + "_m3"].iloc[0]
            for k in ("shallow", "spill")
        ),
        bed_change_t=d.bed_change_kg.sum() / 1000,
        mean_swe=d.snow.mean() * MM,
        max_swe=d.snow.max() * MM,
        mean_ice=d.ice.mean() * MM,
        mean_soil=d.end.mean() * MM,
        mean_gw=d.closing_shallow_m3.mean() * MM,
        mean_spill=d.closing_spill_m3.mean() * MM,
    )
    f["toe"] = f["surface"] + f["lateral"] + f["recharge"]
    return f


def sediment(a, y, cut):
    mask = y > cut
    jumps = np.diff(np.r_[0, mask.astype(int), 0])
    events = []
    for first, last in zip(np.flatnonzero(jumps == 1), np.flatnonzero(jumps == -1)):
        segment = y.iloc[first:last]
        events.append(
            {
                "model": a,
                "first": segment.index.min(),
                "last": segment.index.max(),
                "peak": segment.idxmax(),
                "n": len(segment),
                "peak_t": segment.max(),
                "mass_t": segment.sum(),
            }
        )
    events = pd.DataFrame(events).sort_values("mass_t", ascending=False, kind="stable")
    events["rank"] = np.arange(len(events)) + 1
    score = {
        "model": a,
        "cut_t": cut,
        "total_t": y.sum(),
        "episodes": len(events),
        "days": mask.sum(),
        "mean_days": events.n.mean(),
        "longest": events.n.max(),
        "largest_t": y.max(),
        "largest_date": y.idxmax(),
        "largest_episode_t": events.mass_t.max(),
        "median_episode_t": events.mass_t.median(),
        "top10_pct": 100 * y.nlargest(10).sum() / y.sum(),
        "exceed_t": y[mask].sum(),
    }
    return score, events


def differences(a, b, d, c):
    for k in [
        *WATER,
        "end",
        "snow",
        "ice",
        "gauge_m3",
        "spring_m3",
        "spill_admitted_m3",
        "closing_shallow_m3",
        "hills_kg",
        "outlet_kg",
        "bed_kg",
        "q",
        "peak",
    ]:
        delta = d[k] - c[k]
        day = delta.abs().idxmax()
        mode = (
            "mean"
            if k in ("end", "snow", "ice", "closing_shallow_m3", "bed_kg", "q", "peak")
            else "sum"
        )
        yield {
            "model": a,
            "reference": b,
            "field": k,
            "method": mode,
            "candidate": d[k].agg(mode),
            "control": c[k].agg(mode),
            "change": delta.agg(mode),
            "day": day,
            "candidate_day": d.at[day, k],
            "reference_day": c.at[day, k],
            "delta_day": delta.loc[day],
        }


def describe(d, windows):
    rows = []
    for day, event in windows.iterrows():
        s = d.loc[event["first"] : event["last"]]
        rows.append(dict(date=day, **balance(s)))
    return pd.DataFrame(rows).set_index("date")


def compare(x):
    obs, windows = observations()
    res = x / "results"
    full = {a: pd.read_pickle(x / "network" / a / "checked.pkl") for a in ARMS}
    checks = pd.concat(
        [pd.read_csv(x / "network" / a / "audit.csv").assign(model=a) for a in ARMS]
    )
    save(checks, res / "audit.csv")
    np.testing.assert_allclose(full["A"].q, obs.GW8, rtol=1e-10)
    cut = full["A"].loc["1982":].outlet_kg.quantile(0.99) / 1000
    metrics = []
    years = []
    months = []
    floods = []
    flows = []
    weeks = []
    episodes = []
    loads = []
    differences_all = []
    totals = []
    for a, q in [
        ("wepp_260430", obs.wepp_260430),
        *((k, d.q) for k, d in full.items()),
    ]:
        scores, w = daily_scores(a, q, obs)
        flows.extend(scores)
        weeks.append(w)
        f = fit(obs, windows, a, q)
        metrics.extend(flood_scores(a, f))
        if a in full:
            d = full[a]
            f = f.join(describe(d, windows))
            totals.append(dict(model=a, **balance(d)))
            y = d.loc["1982":]
            for yr, u in y.groupby(y.index.year):
                years.append(
                    dict(
                        model=a,
                        year=yr,
                        **balance(u),
                        september=u.at[pd.Timestamp(yr, 9, 30), "end"] * MM,
                        november=u.at[pd.Timestamp(yr, 11, 30), "end"] * MM,
                    )
                )
                for mo, g in u.groupby(u.index.month):
                    months.append(dict(model=a, year=yr, month=mo, **balance(g)))
            s, r = sediment(a, y.outlet_kg / 1000, cut)
            loads.append(s)
            episodes.append(r)
            if a != "A":
                for b in dict.fromkeys(
                    ["A", {"B": "A", "M": "B", "D0": "M", "D1": "D0"}[a]]
                ):
                    differences_all.extend(differences(a, b, d, full[b]))
        floods.append(f.reset_index())
    for name, t in {
        "total": totals,
        "annual": years,
        "monthly": months,
        "flow": flows,
        "low_weeks": pd.concat(weeks),
        "floods": pd.concat(floods),
        "flood_scores": metrics,
        "sediment": loads,
        "episodes": pd.concat(episodes),
        "differences": differences_all,
    }.items():
        save(pd.DataFrame(t), res / (name + ".csv"))
    compact = pd.concat(
        [
            d[
                [
                    "q",
                    "peak",
                    "outlet_kg",
                    "gauge_m3",
                    "hills_kg",
                    "spring_m3",
                    "spill_admitted_m3",
                    "closing_shallow_m3",
                    "end",
                    "snow",
                    "surface",
                    "lateral",
                    "recharge",
                    "et",
                    "rock",
                    "cut",
                ]
            ].assign(model=a)
            for a, d in full.items()
        ]
    )
    save(compact.rename_axis("date").reset_index(), res / "daily.csv.gz")


if __name__ == "__main__":
    x = Path(sys.argv[1]).resolve()
    if sys.argv[2] == "compare":
        compare(x)
    else:
        for a in sys.argv[2:]:
            audit(x, a)
