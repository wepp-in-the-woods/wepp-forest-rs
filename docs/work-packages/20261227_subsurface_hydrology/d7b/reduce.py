"""Read accepted histories, never modify archived runs. All extensive transfers use m³."""

import hashlib
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "d7a1"))
import groundwater as gw
from cases import case_path, digest
from hills import calendar, read, table
from stage import sha

N = {"blackwood": 601, "cedar": 864}
RATE = {"blackwood": 0.04, "cedar": 0.12}
SOURCES = pd.read_csv(HERE.parent / "d7a1/soils.csv").set_index("key")


def part(job):
    home, basin, label, ids, map_multiplier = job
    black = basin == "blackwood"
    dates = calendar(basin)
    take = (dates.year >= (1989 if black else 1982)) & (
        dates.year <= (2005 if black else 2002)
    )
    count = dates[take].year.nunique()
    total, checks, swe = 0, [], []
    for i in ids:
        x, audit, s, _ = read(home, i, dates, black)
        assert all(
            f"{key}_peak" in audit
            for key in ["surface", "soil", "link", "lateral", "hill"]
        )
        assert "drainage=d6" in (home / f"{i}.err").read_text()
        assert not x.tile.any() and not x.seep.any()
        assert (
            (x[["soil", "swe", "deep", "surface", "lateral", "base"]] >= 0).all().all()
        )
        sol = (home / f"runs/p{i}.sol").read_text()
        keys = list(map(int, re.findall(r"/soils/(\d+)-", sol)))
        values = list(
            map(float, re.findall(r"^1 10000\.0 ([\d.e-]+)$", sol, re.MULTILINE))
        )
        assert len(values) == len(keys) == audit["ofes"] and len(set(values)) == 1
        if black:
            g = SOURCES.loc[keys]
            old = g.footer_mm_h.iloc[0]
            assert (g.footer_mm_h == old).all()
            new = g.source_mm_h.fillna(0.1).iloc[0]
        else:
            old = float(re.search(r"map_value=([^,]+),", sol)[1]) * map_multiplier
            new = 0.1
        assert values[0] == (new if label in ("blackwood", "fallback") else old)
        # Recompute the release recurrence from the WAT drainage field with
        # the driver's f32 length times width, prior to output area rounding.
        dp = table(home / f"hills/{i}/interchange/H.wat.parquet", ["Dp"], dates)["Dp"]
        x["deep"] = (dp * gw.driver_area(home, i)).sum(axis=1)
        b = RATE[basin]
        gap = x.base - (1 - b) * x.base.shift(fill_value=0) - b * x.deep
        audit.update(old=old, new=new, k=values[0], gw_err_m3=gap.abs().max() / 1000)
        for c in ["surface", "lateral", "deep", "base", "et", "liquid", "precip"]:
            audit[c] = x.loc[take, c].sum() / count / audit["area"]
        audit["sept"] = x.loc[take & (dates.month == 9), "soil"].mean() / audit["area"]
        total += x
        checks.append(audit)
        swe.append(s)
    return total, checks, np.hstack(swe)


def land(home, basin, label, dst, map_multiplier=0.25):
    dates = calendar(basin)
    n = N[basin]
    assert len(list((home / "output").glob("H*.hbp"))) == n
    assert [
        float(x.split()[0])
        for x in (home / "runs/gwcoeff.txt").read_text().splitlines()
        if x.strip()
    ] == [0, RATE[basin], 0, 1]
    jobs = [
        (home, basin, label, g, map_multiplier)
        for g in np.array_split(np.arange(1, n + 1), 10)
    ]
    with ProcessPoolExecutor(4) as pool:
        data, checks, swe = zip(*pool.map(part, jobs), strict=True)
    a = pd.DataFrame([row for group in checks for row in group])
    assert len(a) == n and a.hill.is_unique
    if label == "D25":
        control = (
            pd.read_csv(HERE.parent / "d7a/passes.csv")
            .query("model=='D25'")
            .sort_values("hill")
        )
        np.testing.assert_array_equal(a.pass_sha256, control.pass_sha256)
    area = a.area.sum()
    np.testing.assert_allclose(
        area, 26579114.487 if basin == "blackwood" else 19258143.32, rtol=0, atol=0.01
    )
    x = sum(data) / area
    assert np.isfinite(x).all().all() and x.index.equals(dates)
    x["delivery"] = x.surface + x.lateral + x.base
    x["gw"] = x.base * (1 / RATE[basin] - 1)
    x = x.drop(columns=["snow", "depth", "pending", "omitted"])  # optional trace absent
    x.to_parquet(dst / "land.parquet")
    a.to_csv(dst / "audit.csv", index=False)
    if basin == "blackwood":
        np.save(dst / "swe.npy", np.hstack(swe))
    print(
        label,
        area,
        a.gw_err_m3.max(),
        a.filter(regex="_peak$").abs().max().max(),
        flush=True,
    )


def route(home, basin, dst):
    x = pd.read_parquet(dst / "land.parquet")
    dates = x.index
    a = pd.read_csv(dst / "audit.csv")
    area = a.area.sum()
    out = home / "out"
    n, outlet = (315, 916) if basin == "blackwood" else (371, 1235)
    t = table(out / "interchange/chanwb.parquet", ["Elmt_ID", "Outflow (m^3)"], dates)
    assert t["Elmt_ID"].shape == (len(dates), 1) and (t["Elmt_ID"] == outlet).all()
    x["q"] = t["Outflow (m^3)"][:, 0] / 86400
    terms = {"Base": "admitted", "Surf": "reach", "UpStrmQ": "up", "Q": "plane"}
    z = table(
        out / "interchange/chnwb.parquet",
        ["wepp_id", "Area (m^2)", *[k + " (mm)" for k in terms]],
        dates,
    )
    assert (z["wepp_id"] == np.arange(1, n + 1)).all()
    ar = z["Area (m^2)"]
    assert (ar == ar[0]).all()
    for k, c in terms.items():
        x[c] = (z[k + " (mm)"] * ar[0]).sum(axis=1) / area
    x["exchange"] = x.plane - x.up
    l = pd.read_csv(out / "sediment_budget.csv")
    assert (l.year == dates.year).all() and (l.day == dates.day_of_year).all()
    assert np.isfinite(x).all().all() and x.q.min() >= 0
    cost = (home / "route.err").read_text().splitlines()[-1].split()
    assert cost[0] == "cost"
    terms = {
        "gw_mm": x.deep - x.base - x.gw.diff().fillna(x.gw),
        "snow_mm": x.precip - x.liquid - x.swe.diff().fillna(x.swe),
        "remainder_mm": x.liquid
        - (x.carry + x.soil).diff()
        - x.et
        - x.deep
        - x.surface
        - x.lateral,
        "pass_mm": x.surface + x.lateral - x.wat_surface - x.wat_lateral,
        "admission_mm": x.base - x.admitted,
        "route_m3": (x.delivery + x.exchange - x.reach.diff()) * area / 1000
        - x.q * 86400,
        "solver_m3": l.water_residual_m3,
    }
    meta = {
        "area": area,
        "hills": len(a),
        "ofes": int(a.ofes.sum()),
        "days": len(x),
        "max_balance_m3": a.filter(regex="_peak$").abs().max().max(),
        "max_hill_gw_m3": a.gw_err_m3.max(),
        "hill_cpu_s": a.cpu_s.sum(),
        "hill_peak_kib": int(a.rss_kib.max()),
        "route_cpu_s": float(cost[2]) + float(cost[3]),
        "route_peak_kib": int(cost[4]),
        "unmet_m3": l.unmet_m3.sum(),
        "inputs": digest(home / "runs"),
        "passes": hashlib.sha256("".join(a.pass_sha256).encode()).hexdigest(),
        "outlet": sha(out / "interchange/chanwb.parquet"),
    }
    for name, v in terms.items():
        meta["sum_" + name] = v.sum()
        meta["max_" + name] = v.abs().max()
    (dst / "summary.json").write_text(json.dumps(meta, indent=2, allow_nan=False))
    x.to_parquet(dst / "all.parquet")
    print(dst, meta["sum_solver_m3"], meta["max_gw_mm"], flush=True)


if __name__ == "__main__":
    work, scratch = [Path(p).resolve() for p in sys.argv[1:3]]
    for label in sys.argv[3:]:
        home = case_path(work, "D25") if label == "D25" else scratch / label
        basin = "blackwood" if label in ("D25", "blackwood") else "cedar"
        dst = scratch / "checks" / label
        dst.mkdir(parents=True, exist_ok=True)
        if not (dst / "land.parquet").exists():
            land(home, basin, label, dst)
        if (home / "out/sediment_budget.csv").exists() and "cost " in (
            home / "route.err"
        ).read_text().splitlines()[-1]:
            route(home, basin, dst)
