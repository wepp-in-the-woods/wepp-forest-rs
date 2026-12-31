"""Compare complete Cedar histories at fixed surface settings."""

import json
import re
import sys

import numpy as np
import pandas as pd
from labels import export, here, prev, r12, work

sys.path.insert(0, str(here.parent / "r12"))
import control
from hills import sha
from score import MM, analyze, daily_scores, days, fit, flood_scores, observations


def check_soils():
    prior = pd.read_csv(
        here.parents[1] / "20261227_subsurface_hydrology/d7b/cedar/hills.csv"
    ).set_index("hill")
    changes = pd.read_csv(work / "changes.csv", converters={"new_bottom_mm_h": float})
    if control.source.exists():
        checks = control.check()
        (here / "results/hill24.json").write_text(json.dumps(checks, indent=2) + "\n")
    for i, g in changes.groupby("hill"):
        original = prev / "C" / str(i)
        new = work / "C" / str(i)
        if i == 24 and control.source.exists():
            new = control.source
        p = f"p{i}"
        for f in [
            "run.toml",
            "pmetpara.txt",
            "frost.txt",
            p + ".cli",
            p + ".man",
            p + ".slp",
        ]:
            assert sha(new / f) == sha(original / f)
        ref = (prev / "common" / (p + ".sol")).read_text()
        k = float(re.search(r"map_value=([^,]+),", ref)[1]) / 4
        assert np.isclose(prior.at[i, "old"], k, rtol=1e-10, atol=0)
        file = p + ".soil.yaml"
        assert g.hydraulic_soil_sha256.eq(sha(new / file)).all()
        assert g.new_bottom_mm_h.eq(k).all()
        a, b = [json.loads((d / file).read_bytes()) for d in (original, new)]
        for ofe in a["ofes"]:
            bound = ofe["mineral"]["bottom_boundary"]
            assert bound["conductivity_mm_h"] == 0.1
            bound["conductivity_mm_h"] = k
        assert a == b
    assert changes.hill.nunique() == 864 and len(changes) == 1904
    print(prior.groupby(prior.old.lt(0.1)).area.agg(["sum", "count"]))
    print("area weighted K", np.average(prior.old, weights=prior.area))
    return prior


def study():
    prior = check_soils()
    obs, events = observations()
    q = obs[["obs", "estimated", "use", "wepp_260430"]].copy()
    score = []
    floods = []
    metrics = []
    years = []
    weeks = []
    mass = []
    cut = pd.read_csv(r12 / "sediment.csv").cut_t.iloc[0]
    raw = {}
    for a in ["A", "D0", "F", "E", "C", "H"]:
        base = work / "network/C" if a == "H" else prev / "network" / a
        d = pd.read_pickle(base / "flow.pkl")
        assert d.index.equals(days)
        q[a] = d.q
        if a != "H":
            q[a + "_t"] = d.outlet_kg / 1000
        scores, w = daily_scores(a, d.q, obs)
        score.extend(scores)
        weeks.append(w)
        f = fit(obs, events, a, d.q)
        floods.append(f.reset_index())
        metrics.extend(flood_scores(a, f))
        y = d.loc["1982":]
        if a != "H":
            mass.append(analyze.sediment(a, y.outlet_kg / 1000, cut)[0])
        if a in ("C", "H"):
            raw[a] = d
            for name in [
                "toe_surface_m3",
                "toe_lateral_m3",
                "hill_recharge_m3",
                "spring_m3",
                "spill_admitted_m3",
                "closing_shallow_m3",
                "gauge_m3",
                "peak",
                "storage",
                "pore",
                "swe",
                "et",
                "weather",
            ]:
                q[f"{a}_{name}"] = d[name]
        if a != "H":
            years.append(pd.read_csv(r12 / "annual.csv").query("model == @a"))
            continue
        rows = []
        for year, g in y.groupby(y.index.year):
            rec = {
                "model": a,
                "year": year,
                "surface": g.toe_surface_m3.sum() * MM,
                "lateral": g.toe_lateral_m3.sum() * MM,
                "recharge": g.hill_recharge_m3.sum() * MM,
                "mean_gw": g.closing_shallow_m3.mean() * MM,
                "gw_change": sum(
                    g[f"closing_{k}_m3"].iloc[-1] - g[f"opening_{k}_m3"].iloc[0]
                    for k in ["shallow", "spill"]
                )
                * MM,
                "et": g.et.sum(),
                "september": g.at[pd.Timestamp(year, 9, 30), "storage"],
                "november": g.at[pd.Timestamp(year, 11, 30), "storage"],
                "mean_swe": g.swe.mean(),
                "capacity": g.pore.mean(),
            }
            for k in ["spring", "gauge", "channel_recharge", "spill_admitted"]:
                rec[k] = g[k + "_m3"].sum() * MM
            rows.append(rec)
        years.append(pd.DataFrame(rows))
    assert q.F.equals(q.E)
    arrivals = pd.read_csv(here / "results/arrivals.csv", parse_dates=["date"])
    shift = (
        ((arrivals.H - arrivals.C) * arrivals.area * MM / 1000)
        .groupby(arrivals.date)
        .sum()
    )
    np.testing.assert_allclose(
        raw["H"].weather - raw["C"].weather,
        shift.reindex(days, fill_value=0),
        atol=1e-10,
    )
    matched = q.loc[q.use].copy()
    assert len(matched) == 7942
    monthly = matched.groupby(matched.index.month)
    fields = [
        "obs",
        "wepp_260430",
        "D0",
        "C",
        "H",
        "C_storage",
        "H_storage",
        "C_hill_recharge_m3",
        "H_hill_recharge_m3",
    ]
    season = monthly[fields].mean().rename_axis("month")
    season["n"] = monthly.size()
    for code in ("C", "H"):
        season[code + "_recharge_mm_d"] = season.pop(code + "_hill_recharge_m3") * MM
    export(season.reset_index(), "season.csv")
    export(q.rename_axis("date").reset_index(), "daily.csv.gz")
    export(pd.DataFrame(score), "discharge.csv")
    export(pd.concat(weeks), "low.csv")
    export(pd.concat(floods), "floods.csv")
    export(pd.DataFrame(metrics), "windows.csv")
    export(pd.DataFrame(mass), "loads.csv")
    years = pd.concat(years)
    groups = (
        pd.read_csv(here / "results/groups.csv")
        .query("group=='all'")
        .set_index("quantity")
    )
    for a in ["C", "H"]:
        for field, group in [
            ("surface", "surface"),
            ("lateral", "lateral"),
            ("recharge", "recharge"),
            ("september", "month9"),
            ("november", "month11"),
        ]:
            np.testing.assert_allclose(
                years.loc[years.model == a, field].mean(),
                groups.at[group, a],
                rtol=1e-10,
            )
    export(years, "annual.csv")
    records = []
    for k in [
        "toe_surface_m3",
        "toe_lateral_m3",
        "hill_recharge_m3",
        "gauge_m3",
        "storage",
        "pore",
        "swe",
        "weather",
    ]:
        a, b = raw["C"][k], raw["H"][k]
        diff = b - a
        peak = diff.abs().idxmax()
        records.append(
            {
                "quantity": k,
                "date": peak,
                "C": a.at[peak],
                "H": b.at[peak],
                "delta": diff.at[peak],
                "C_total": a.sum(),
                "H_total": b.sum(),
            }
            if k not in ["storage", "pore", "swe"]
            else {
                "quantity": k,
                "date": peak,
                "C": a.at[peak],
                "H": b.at[peak],
                "delta": diff.at[peak],
            }
        )
    export(pd.DataFrame(records), "changes.csv")
    h = (
        pd.read_csv(work / "C.hills.csv")
        .set_index("hill")
        .drop(columns=["model", "sediment_kg"])
        .add_prefix("H_")
    )
    c = (
        pd.read_csv(prev / "C.hills.csv")
        .set_index("hill")
        .drop(columns=["model", "sediment_kg"])
        .add_prefix("C_")
    )
    h = (
        prior[["area", "old"]]
        .rename(columns={"area": "area_m2", "old": "map_mm_h"})
        .join(c)
        .join(h)
    )
    assert not h.isna().any().any()
    export(h.reset_index(), "hills.csv")
    for k in ["C", "H"]:
        for f in ["surface", "lateral", "bottom_drainage"]:
            data = h[f"{k}_{f}_m3"].sum()
            np.testing.assert_allclose(data, raw[k][f"toe_{f}_m3"].sum(), rtol=1e-10)
    for source, target in [("C.audit.csv", "audit.csv"), ("C.csv", "balances.csv.gz")]:
        t = pd.read_csv(work / source)
        t["model"] = "H"
        if "run" in t:
            t["run"] = "R12a-H"
        if "source" in t:
            t["source"] = "H"
        export(t, target)
    run = json.loads((work / "network/C/main/verified.json").read_text())
    run.update(
        model="H",
        binary=sha(work / "retry"),
        revision=(work / "retry.revision").read_text().strip(),
    )
    (here / "results/run.json").write_text(json.dumps(run, indent=2) + "\n")


if __name__ == "__main__":
    assert __debug__
    if sys.argv[1:] == ["inputs"]:
        check_soils()
    else:
        study()
