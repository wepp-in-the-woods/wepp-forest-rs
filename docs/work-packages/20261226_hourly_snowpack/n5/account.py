"""Independent receiving ledgers on elapsed days, basin depths over hillslope area."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from hills import calendar, table


def connected(case):
    basin = case.parent.name
    black = basin == "blackwood"
    dates = calendar(basin)
    x = pd.read_parquet(case / "land.parquet")
    assert x.index.equals(dates)
    audit = pd.read_csv(case / "audit.csv")
    area = audit.area.sum()
    m3 = area / 1000
    root = case / "retry" if audit.trial.any() else case
    out = root / "out"
    assert not x[["tile", "seep"]].to_numpy().any()
    x["delivery"] = x.surface + x.lateral + x.base
    rate = [
        float(l.split()[0])
        for l in (case / "runs/gwcoeff.txt").read_text().strip().splitlines()
    ]
    assert rate == [0.0, 0.04 if black else 0.12, 0.0, 1.0]
    x["gw"] = x.base * (1 / rate[1] - 1)
    cols = {
        "RM": "c_rm",
        "Total Soil Water": "c_water",
        "frozwt": "c_ice",
        "Snow Water": "c_swe",
        "P": "c_p",
        "Dp": "c_deep",
        "Surf": "reach",
        "Base": "admitted",
        "latqcc": "c_lat",
        "SubRIn": "c_sub",
        "UpStrmQ": "inlet",
        "Q": "plane",
        "Ep": "ep",
        "Es": "es",
    }
    t = table(
        out / "interchange/chnwb.parquet",
        ["wepp_id", "Area (m^2)", *[k + " (mm)" for k in cols]],
        dates,
    )
    a = t.pop("Area (m^2)")
    n = 315 if black else 371
    assert (
        a.shape[1] == n
        and (a == a[0]).all()
        and (t.pop("wepp_id") == np.arange(1, n + 1)).all()
    )
    for k, v in cols.items():
        x[v] = (t.pop(k + " (mm)") * a[0]).sum(axis=1) / area
    x["c_et"] = x.pop("ep") + x.pop("es")
    x["exchange"] = x.pop("plane") - x.pop("inlet")
    x["toe"] = x.pop("c_lat") - x.pop("c_sub")
    w = table(out / "interchange/chanwb.parquet", ["Elmt_ID", "Outflow (m^3)"], dates)
    assert (w["Elmt_ID"] == (916 if black else 1235)).all() and w["Elmt_ID"].shape[
        1
    ] == 1
    x["q"] = w["Outflow (m^3)"][:, 0] / 86400
    l = pd.read_csv(out / "sediment_budget.csv")
    assert (l.year == dates.year).all() and (l.day == dates.day_of_year).all()
    l.index = dates
    x = x.join(l.drop(columns=["year", "day"]))
    assert np.isfinite(x).all().all()
    x["snow_gap"] = x.precip - x.omitted - x.liquid - x.swe.diff().fillna(x.swe)
    x["hill_gap"] = (
        x.liquid - (x.carry + x.soil).diff() - x.et - x.deep - x.surface - x.lateral
    )
    x["gw_gap"] = x.deep - x.base - x.gw.diff().fillna(x.gw)
    x["pass_gap"] = x.surface + x.lateral - x.wat_surface - x.wat_lateral
    x["base_gap"] = x.admitted - x.base
    x["plane_snow_gap"] = x.c_p - x.c_rm - x.c_swe.diff().fillna(x.c_swe)
    x["plane_gap"] = (
        x.c_rm - x.c_et - x.c_deep - (x.c_water + x.c_ice).diff() - x.exchange - x.toe
    )
    x["route_gap_m3"] = (x.delivery + x.exchange - x.reach.diff()) * m3 - x.q * 86400
    x["sed_gap_kg"] = (
        x.hills_kg
        + x.detached_kg
        + x.released_kg
        + x.opening_suspended_kg
        - x.closing_suspended_kg
        - x.deposited_kg
        - x.outlet_kg
    )
    x.index.name = "date"
    x.to_parquet(case / "all.parquet")
    time = (root / "route.err").read_text().splitlines()[-1].split()
    assert time[0] == "cost"
    meta = {
        "area_m2": area,
        "channel_m2": a[0].sum(),
        "hills": len(audit),
        "ofes": audit.ofes.sum(),
        "days": len(x),
        "retry": int(audit.trial.sum()),
        "hill_cpu_s": audit.cpu_s.sum(),
        "hill_peak_kib": audit.rss_kib.max(),
        "route_cpu_s": float(time[2]) + float(time[3]),
        "route_wall_s": float(time[1]),
        "route_peak_kib": int(time[4]),
    }
    if "hill_peak" in audit:
        meta["audit_max_m3"] = audit.filter(regex="_peak$").abs().max().max()
        meta["audit_drift_m3"] = audit.hill_drift.sum()
    meta["local_snow_max_mm"] = audit.local_snow_gap.abs().max()
    for key in [
        "precip",
        "liquid",
        "snow",
        "omitted",
        "surface",
        "lateral",
        "deep",
        "base",
        "et",
        "delivery",
        "c_p",
        "c_rm",
        "c_et",
        "c_deep",
        "toe",
        "exchange",
        "outlet_kg",
        "hills_kg",
        "detached_kg",
        "deposited_kg",
        "dry_deposit_kg",
        "released_kg",
        "unmet_m3",
    ]:
        meta[key] = x[key].sum()
    meta["export_mm"] = x.q.sum() * 86400 / m3
    for key in [
        "pending",
        "swe",
        "soil",
        "ice",
        "carry",
        "gw",
        "reach",
        "c_swe",
        "c_water",
        "c_ice",
        "closing_suspended_kg",
    ]:
        meta["last_" + key] = x[key].iloc[-1]
    for key in [
        "snow_gap",
        "hill_gap",
        "gw_gap",
        "pass_gap",
        "base_gap",
        "plane_snow_gap",
        "plane_gap",
        "route_gap_m3",
        "water_residual_m3",
        "sed_gap_kg",
        "residual_kg",
        "max_class_error_kg",
    ]:
        meta["sum_" + key] = x[key].sum()
        meta["max_" + key] = x[key].abs().max()
    meta.update(
        snow_pct=100 * x.snow.sum() / x.precip.sum(),
        cover_days=x.cover.sum() / dates.year.nunique(),
        ice_mm=x.ice.mean(),
        peak_ice_mm=x.ice.max(),
        max_swe=x.swe.max(),
        mean_swe=x.swe.mean(),
    )
    (case / "summary.json").write_text(json.dumps(meta, default=float, indent=1))
    print(
        case,
        meta["max_sed_gap_kg"],
        meta["max_hill_gap"],
        meta["max_route_gap_m3"],
        flush=True,
    )


if __name__ == "__main__":
    for c in sys.argv[1:]:
        connected(Path(c))
