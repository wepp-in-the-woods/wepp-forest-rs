"""Reduce, verify, and score Cedar Creek HSB vs matched D6 control.

Produces compact CSV evidence tables in this work-package directory for
overall daily skill, seasonal water budgets, 100 fixed gauge peaks,
23 October-November autumn flood windows, and 864-hillslope spatial diagnostics.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
N5 = REPO / "docs/work-packages/20261226_hourly_snowpack/n5"
D7B_FACT = REPO / "docs/work-packages/20261227_subsurface_hydrology/d7b/factorial"

DATES = pd.date_range("1980-01-01", "2003-12-31", name="date")
AREA_REF = 19_258_143.32
MM_PER_M3S = 86400.0 * 1000.0 / AREA_REF
BFCOEFF = 0.12
N_HILLS = 864
N_REACHES = 371
OUTLET_ID = 1235

BALANCE_RE = re.compile(
    r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)"
)
BEDROCK_RE = re.compile(r"^1 10000\.0 ([\d.e-]+)$", re.MULTILINE)

SEASONS = {
    "Annual": list(range(1, 13)),
    "Nov–Mar": [11, 12, 1, 2, 3],
    "Apr–Jul": [4, 5, 6, 7],
    "Aug–Oct": [8, 9, 10],
}
FLUX_COLS = [
    "precip",
    "liquid",
    "et",
    "surface",
    "lateral",
    "deep",
    "base",
    "delivery",
    "exchange",
]
STOCK_COLS = ["soil", "tsw", "toe_tsw", "sat", "toe_sat", "swe", "gw"]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_table(path: Path, cols: list[str]) -> dict[str, np.ndarray]:
    t = pq.ParquetFile(path).read(columns=["year", "julian", *cols], use_threads=False)
    a = {
        name: c.to_numpy().reshape(len(DATES), -1)
        for name, c in zip(t.column_names, t.columns, strict=True)
    }
    assert (a.pop("year") == DATES.year.to_numpy()[:, None]).all(), path
    assert (a.pop("julian") == DATES.day_of_year.to_numpy()[:, None]).all(), path
    return a


def driver_area(home: Path, hill_id: int) -> tuple[np.ndarray, float]:
    lines = (home / f"runs/p{hill_id}.slp").read_text(encoding="utf-8").strip().splitlines()
    assert lines[0] == "97.5"
    nofe = int(lines[1])
    assert len(lines) == 3 + 2 * nofe
    width = np.float32(lines[2].split()[1])
    lengths = []
    slopes = []
    for j in range(nofe):
        parts = lines[3 + 2 * j].split()
        lengths.append(float(parts[1]))
        pairs = re.findall(r"([\d.eE+-]+)\s*,\s*([\d.eE+-]+)", lines[4 + 2 * j])
        s_vals = [float(sv) for _, sv in pairs]
        slopes.append(float(np.mean(s_vals)) if s_vals else 0.0)
    areas = (np.asarray(lengths, dtype="f4") * width).astype(float)
    mean_slope = float(np.average(slopes, weights=lengths))
    return areas, mean_slope


def release_recurrence(recharge: np.ndarray, b: float) -> np.ndarray:
    out = np.empty_like(recharge)
    stored = 0.0
    for j in range(len(recharge)):
        avail = stored + recharge[j]
        out[j] = b * avail
        stored = avail - out[j]
    return out


def reduce_chunk(args: tuple[Path, str, list[int], list[tuple[int, int]]]) -> dict:
    home, solver, hill_ids, storm_slices = args
    take_21 = (DATES.year >= 1982) & (DATES.year <= 2002)
    sep_21 = take_21 & (DATES.month == 9)

    acc_cols = [
        "precip",
        "liquid",
        "swe",
        "soil",
        "ice",
        "deep",
        "carry",
        "et",
        "surface",
        "lateral",
        "base",
        "wat_surface",
        "wat_lateral",
        "tsw",
        "sat",
        "toe_tsw",
        "toe_sat",
        "upper_tsw",
    ]
    sums = {c: np.zeros(len(DATES), dtype=np.float64) for c in acc_cols}
    toe_area_total = 0.0
    upper_area_total = 0.0
    audits = []
    hill_storms = []

    for i in hill_ids:
        folder = home / f"hills/{i}"
        inter = folder / "interchange"
        hbp = home / f"output/H{i}.hbp"
        assert hbp.exists() and hbp.samefile(folder / f"H{i}.hbp")

        w = read_table(
            inter / "H.wat.parquet",
            [
                "P",
                "RM",
                "Snow-Water",
                "SoilWaterTotal",
                "frozwt",
                "Dp",
                "InterceptionStorage",
                "Ep",
                "Es",
                "Er",
                "Q",
                "latqcc",
                "Area",
                "OFE",
                "Irr",
                "Tile",
            ],
        )
        area = w["Area"][0].astype(np.float64)
        n = len(area)
        hill_area = float(area.sum())
        assert (w["Area"] == w["Area"][0]).all()
        assert (w["OFE"] == np.arange(1, n + 1)).all()
        assert not w["Tile"].any() and not w["Irr"].any()

        p = read_table(
            inter / "H.pass.parquet",
            ["runvol", "sbrunv", "drrunv", "gwbfv", "gwdsv"],
        )
        assert not p["drrunv"].any() and not p["gwdsv"].any()

        s = read_table(inter / "H.soil.parquet", ["TSW", "Saturation"])

        d_area, mean_slope = driver_area(home, i)
        deep_mm_m2 = (w["Dp"] * d_area).sum(axis=1)  # mm * m^2 = 1e-3 m^3
        base_mm_m2 = p["gwbfv"][:, 0] * 1000.0
        surf_mm_m2 = p["runvol"][:, 0] * 1000.0
        lat_mm_m2 = p["sbrunv"][:, 0] * 1000.0
        et_mm_m2 = ((w["Ep"] + w["Es"] + w["Er"]) * area).sum(axis=1)
        soil_mm_m2 = (w["SoilWaterTotal"] * area).sum(axis=1)
        tsw_mm_m2 = (s["TSW"] * area).sum(axis=1)
        sat_m2 = (s["Saturation"] * area).sum(axis=1)

        # Groundwater recurrence verification
        pred_base = release_recurrence(deep_mm_m2 / 1000.0, BFCOEFF)
        gw_err_m3 = float(np.abs(pred_base - p["gwbfv"][:, 0]).max())
        assert gw_err_m3 < 1e-3, f"hill {i} gw_err_m3={gw_err_m3}"

        sums["precip"] += (w["P"] * area).sum(axis=1)
        sums["liquid"] += (w["RM"] * area).sum(axis=1)
        sums["swe"] += (w["Snow-Water"] * area).sum(axis=1)
        sums["soil"] += soil_mm_m2
        sums["ice"] += (w["frozwt"] * area).sum(axis=1)
        sums["deep"] += deep_mm_m2
        sums["carry"] += (w["InterceptionStorage"] * area).sum(axis=1)
        sums["et"] += et_mm_m2
        sums["surface"] += surf_mm_m2
        sums["lateral"] += lat_mm_m2
        sums["base"] += base_mm_m2
        sums["wat_surface"] += w["Q"][:, -1] * hill_area
        sums["wat_lateral"] += w["latqcc"][:, -1] * area[-1]
        sums["tsw"] += tsw_mm_m2
        sums["sat"] += sat_m2

        # Toe OFE (last OFE) vs upper OFEs (0..n-1)
        toe_a = float(area[-1])
        toe_area_total += toe_a
        sums["toe_tsw"] += s["TSW"][:, -1] * toe_a
        sums["toe_sat"] += s["Saturation"][:, -1] * toe_a
        if n > 1:
            up_a = area[:-1]
            upper_area_total += float(up_a.sum())
            sums["upper_tsw"] += (s["TSW"][:, :-1] * up_a).sum(axis=1)

        # Err file audit
        err = (home / f"{i}.err").read_text(encoding="utf-8")
        assert f"drainage={solver}" in err, f"hill {i}: missing drainage={solver}"
        costs = err.splitlines()[-1].split()
        assert costs[0] == "cost"
        sol_txt = (home / f"runs/p{i}.sol").read_text(encoding="utf-8")
        k_vals = [float(v) for v in BEDROCK_RE.findall(sol_txt)]
        assert len(k_vals) == n
        audit = {
            "hill": i,
            "ofes": n,
            "area": hill_area,
            "k_bed_mm_h": k_vals[0],
            "mean_slope": mean_slope,
            "pass_sha256": sha256_file(hbp),
            "wall_s": float(costs[1]),
            "cpu_s": float(costs[2]) + float(costs[3]),
            "rss_kib": int(costs[4]),
            "gw_err_m3": gw_err_m3,
            "surface_yr": float(surf_mm_m2[take_21].sum() / 21.0 / hill_area),
            "lateral_yr": float(lat_mm_m2[take_21].sum() / 21.0 / hill_area),
            "deep_yr": float(deep_mm_m2[take_21].sum() / 21.0 / hill_area),
            "base_yr": float(base_mm_m2[take_21].sum() / 21.0 / hill_area),
            "et_yr": float(et_mm_m2[take_21].sum() / 21.0 / hill_area),
            "sept_soil": float(soil_mm_m2[sep_21].mean() / hill_area),
            "sept_tsw": float(tsw_mm_m2[sep_21].mean() / hill_area),
            "sept_toe_tsw": float(s["TSW"][sep_21, -1].mean()),
        }
        for key, days, drift, peak, bound in BALANCE_RE.findall(err):
            assert int(days) == len(DATES) and abs(float(peak)) <= float(bound)
            audit[f"{key}_peak"] = float(peak)
            audit[f"{key}_bound"] = float(bound)
        assert all(
            f"{k}_peak" in audit for k in ("surface", "soil", "link", "lateral", "hill")
        )
        audits.append(audit)

        # Storm-week hillslope diagnostics (Oct 1994 & Nov 1999)
        h_rec = {"hill": i}
        for tag, (idx_open, idx_start, idx_end) in zip(["1994", "1999"], storm_slices):
            sl = slice(idx_start, idx_end + 1)
            h_rec[f"open_soil_{tag}"] = float(soil_mm_m2[idx_open] / hill_area)
            h_rec[f"open_tsw_{tag}"] = float(tsw_mm_m2[idx_open] / hill_area)
            h_rec[f"open_toe_tsw_{tag}"] = float(s["TSW"][idx_open, -1])
            h_rec[f"surf_{tag}"] = float(surf_mm_m2[sl].sum() / hill_area)
            h_rec[f"lat_{tag}"] = float(lat_mm_m2[sl].sum() / hill_area)
            h_rec[f"deep_{tag}"] = float(deep_mm_m2[sl].sum() / hill_area)
            h_rec[f"base_{tag}"] = float(base_mm_m2[sl].sum() / hill_area)
            h_rec[f"soil_chg_{tag}"] = float(
                (soil_mm_m2[idx_end] - soil_mm_m2[idx_open]) / hill_area
            )
        hill_storms.append(h_rec)

    return {
        "sums": sums,
        "toe_area": toe_area_total,
        "upper_area": upper_area_total,
        "audits": audits,
        "hill_storms": hill_storms,
    }


def reduce_case(home: Path, solver: str, workers: int = 8) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    # Storm week indices for 1994-10-27 and 1999-11-25 (t-4 open, t-3..t+3 week)
    storm_slices = []
    for d_str in ("1994-10-27", "1999-11-25"):
        t = pd.Timestamp(d_str)
        idx = int(DATES.get_loc(t))
        storm_slices.append((idx - 4, idx - 3, idx + 3))

    groups = [g.tolist() for g in np.array_split(np.arange(1, N_HILLS + 1), workers * 2)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        parts = list(
            pool.map(reduce_chunk, [(home, solver, g, storm_slices) for g in groups])
        )

    audit_df = (
        pd.DataFrame([r for p in parts for r in p["audits"]])
        .sort_values("hill")
        .reset_index(drop=True)
    )
    storm_df = (
        pd.DataFrame([r for p in parts for r in p["hill_storms"]])
        .sort_values("hill")
        .reset_index(drop=True)
    )
    assert len(audit_df) == N_HILLS and audit_df.hill.is_unique
    area = float(audit_df.area.sum())
    assert abs(area - AREA_REF) < 0.01, f"area mismatch: {area} vs {AREA_REF}"
    toe_area = sum(p["toe_area"] for p in parts)
    upper_area = sum(p["upper_area"] for p in parts)

    land = {}
    for col in parts[0]["sums"]:
        arr = sum(p["sums"][col] for p in parts)
        if col in ("toe_tsw", "toe_sat"):
            land[col] = arr / toe_area
        elif col == "upper_tsw":
            land[col] = arr / upper_area
        else:
            land[col] = arr / area
    df = pd.DataFrame(land, index=DATES)
    df["delivery"] = df["surface"] + df["lateral"] + df["base"]
    df["gw"] = df["base"] * (1.0 / BFCOEFF - 1.0)

    # Channel routing outputs
    out = home / "out"
    ch = read_table(out / "interchange/chanwb.parquet", ["Elmt_ID", "Outflow (m^3)"])
    assert ch["Elmt_ID"].shape == (len(DATES), 1) and (ch["Elmt_ID"] == OUTLET_ID).all()
    df["q"] = ch["Outflow (m^3)"][:, 0] / 86400.0

    chn_terms = {"Base": "admitted", "Surf": "reach", "UpStrmQ": "up", "Q": "plane"}
    z = read_table(
        out / "interchange/chnwb.parquet",
        ["wepp_id", "Area (m^2)", *[f"{k} (mm)" for k in chn_terms]],
    )
    assert (z["wepp_id"] == np.arange(1, N_REACHES + 1)).all()
    ar = z["Area (m^2)"][0].astype(np.float64)
    assert (z["Area (m^2)"] == z["Area (m^2)"][0]).all()
    for k, c in chn_terms.items():
        df[c] = (z[f"{k} (mm)"] * ar).sum(axis=1) / area
    df["exchange"] = df["plane"] - df["up"]

    sb = pd.read_csv(out / "sediment_budget.csv")
    assert (sb.year.to_numpy() == DATES.year.to_numpy()).all()
    assert (sb.day.to_numpy() == DATES.day_of_year.to_numpy()).all()
    assert np.isfinite(df.to_numpy()).all() and df["q"].min() >= 0

    route_cost = (home / "route.err").read_text(encoding="utf-8").splitlines()[-1].split()
    assert route_cost[0] == "cost"

    gw_res = df.deep - df.base - df.gw.diff().fillna(df.gw)
    snow_res = df.precip - df.liquid - df.swe.diff().fillna(df.swe)
    rem_res = df.liquid - (df.carry + df.soil).diff() - df.et - df.deep - df.surface - df.lateral
    route_res_m3 = (df.delivery + df.exchange - df.reach.diff()) * area / 1000.0 - df.q * 86400.0

    meta = {
        "model": solver,
        "hills": N_HILLS,
        "ofes": int(audit_df.ofes.sum()),
        "days": len(df),
        "area_m2": area,
        "max_balance_m3": float(audit_df.filter(regex="_peak$").abs().max().max()),
        "max_soil_peak_m3": float(audit_df["soil_peak"].abs().max()),
        "max_hill_peak_m3": float(audit_df["hill_peak"].abs().max()),
        "max_hill_gw_m3": float(audit_df["gw_err_m3"].max()),
        "hill_cpu_s": float(audit_df["cpu_s"].sum()),
        "hill_wall_sum_s": float(audit_df["wall_s"].sum()),
        "hill_peak_kib": int(audit_df["rss_kib"].max()),
        "route_wall_s": float(route_cost[1]),
        "route_cpu_s": float(route_cost[2]) + float(route_cost[3]),
        "route_peak_kib": int(route_cost[4]),
        "sum_solver_m3": float(sb["water_residual_m3"].sum()),
        "max_solver_m3": float(sb["water_residual_m3"].abs().max()),
        "unmet_m3": float(sb["unmet_m3"].sum()),
        "max_gw_mm": float(gw_res.abs().max()),
        "max_snow_mm": float(snow_res.abs().max()),
        "sum_remainder_mm": float(rem_res.sum()),
        "max_route_m3": float(route_res_m3.abs().max()),
        "passes_sha256": hashlib.sha256("".join(audit_df.pass_sha256).encode()).hexdigest(),
        "outlet_sha256": sha256_file(out / "interchange/chanwb.parquet"),
    }
    return df, audit_df, storm_df, meta


def skill(sim: pd.Series, obs: pd.Series) -> dict:
    a = sim.to_numpy(dtype=np.float64)
    b = obs.to_numpy(dtype=np.float64)
    r = float(np.corrcoef(a, b)[0, 1])
    alpha = float(np.std(a) / np.std(b))
    beta = float(np.mean(a) / np.mean(b))
    nse = float(1.0 - np.mean((a - b) ** 2) / np.var(b))
    kge = float(1.0 - np.linalg.norm([r - 1.0, alpha - 1.0, beta - 1.0]))
    return {
        "joint": (nse + kge) / 2.0,
        "nse": nse,
        "kge": kge,
        "r": r,
        "alpha": alpha,
        "beta": beta,
        "bias_pct": 100.0 * (beta - 1.0),
        "rmse": float(np.sqrt(np.mean((a - b) ** 2))),
    }


def bootstrap_diff(sim_cand: pd.Series, sim_ctrl: pd.Series, obs: pd.Series) -> dict:
    years = obs.index.year.nunique()
    w = np.random.default_rng(20261226).multinomial(
        years, np.full(years, 1.0 / years), size=10000
    )

    def boot(s: pd.Series) -> dict[str, np.ndarray]:
        mat = (
            pd.DataFrame(
                {
                    "n": 1.0,
                    "a": s.to_numpy(),
                    "b": obs.to_numpy(),
                    "aa": s.to_numpy() ** 2,
                    "bb": obs.to_numpy() ** 2,
                    "ab": s.to_numpy() * obs.to_numpy(),
                },
                index=obs.index,
            )
            .groupby(obs.index.year)
            .sum()
            .to_numpy()
        )
        n, sa, ob, ss, oo, so = (w @ mat).T
        v = ss - sa * sa / n
        u = oo - ob * ob / n
        r = (so - ob * sa / n) / np.sqrt(v * u)
        nse = 1.0 - (ss + oo - 2.0 * so) / u
        kge = 1.0 - np.sqrt(
            (r - 1.0) ** 2 + (np.sqrt(v / u) - 1.0) ** 2 + (sa / ob - 1.0) ** 2
        )
        return {
            "nse": nse,
            "kge": kge,
            "joint": (nse + kge) / 2.0,
            "bias_pct": 100.0 * (sa / ob - 1.0),
        }

    bc, b0 = boot(sim_cand), boot(sim_ctrl)
    diff = sim_cand - sim_ctrl
    peak_day = diff.abs().idxmax()
    out = {
        "largest_date": peak_day.date().isoformat(),
        "largest_delta_m3s": float(diff.at[peak_day]),
        "total_delta_Mm3": float(diff.sum() * 0.0864),
    }
    for k in ("joint", "nse", "kge", "bias_pct"):
        d = bc[k] - b0[k]
        out[f"{k}_delta"] = float(skill(sim_cand, obs)[k] - skill(sim_ctrl, obs)[k])
        out[f"{k}_lo"] = float(np.quantile(d, 0.025))
        out[f"{k}_hi"] = float(np.quantile(d, 0.975))
    return out


def peak_reduction(z: pd.DataFrame) -> dict:
    def bias(x: pd.Series, y: pd.Series) -> float:
        return float(100.0 * (x.sum() / y.sum() - 1.0))

    return {
        "n": int(len(z)),
        "same_pct": bias(z["same"], z["obs"]),
        "best_pct": bias(z["best"], z["obs"]),
        "week_pct": bias(z["sim7"], z["obs7"]),
        "tail_pct": bias(z["sim3"], z["obs3"]),
        "lag": float(z["lag"].mean()),
        "abs_lag": float(z["lag"].abs().mean()),
        "missed": int((z["best"] < z["obs"] / 2.0).sum()),
        "obs_mean_peak": float(z["obs"].mean()),
        "sim_mean_best": float(z["best"].mean()),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--scratch",
        type=Path,
        default=Path("/Users/roger/.gemini/antigravity/scratch/cedar-hsb"),
    )
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    print("Reducing matched D6 control and HSB runs...", flush=True)
    d6_df, d6_audit, d6_hstorm, d6_meta = reduce_case(args.scratch / "d6", "d6", args.workers)
    hsb_df, hsb_audit, hsb_hstorm, hsb_meta = reduce_case(
        args.scratch / "hsb", "hsb_semi_implicit", args.workers
    )
    d6_meta["model"] = "d6"
    hsb_meta["model"] = "hsb"

    # Load USGS 14139700 gauge and D7b reference series
    gauge = pd.read_csv(N5 / "cedar.csv", index_col="date", parse_dates=True)[["obs", "estimated"]]
    d7b_daily = pd.read_csv(D7B_FACT / "results/daily.csv", index_col="date", parse_dates=True)
    centers = pd.read_csv(N5 / "centers.csv", parse_dates=["date"])
    centers = centers[centers["basin"] == "cedar"].copy().reset_index(drop=True)
    assert len(centers) == 100
    assert gauge.index.equals(DATES) and d7b_daily.index.equals(DATES)

    q = gauge.copy()
    q["d6"] = d6_df["q"]
    q["hsb"] = hsb_df["q"]
    q["d7b_map"] = d7b_daily["map"]
    q["d7b_half"] = d7b_daily["half"]
    q["d7b_both"] = d7b_daily["both"]

    models = ["d6", "hsb", "d7b_map", "d7b_half", "d7b_both"]
    land_models = {"d6": d6_df, "hsb": hsb_df}

    # 1. Closure table
    closure_rows = [d6_meta, hsb_meta]
    pd.DataFrame(closure_rows).to_csv(HERE / "closure.csv", index=False, float_format="%.12g")

    # 2. Fit & Bootstrap uncertainty tables
    fit_rows = []
    unc_rows = []
    periods = [
        ("1982–2003", "1982-01-01", "2003-09-29"),
        ("1982–1994", "1982-01-01", "1994-12-31"),
        ("1995–2003", "1995-01-01", "2003-09-29"),
    ]
    for pname, start, end in periods:
        sel = q.loc[start:end]
        if pname == "1982–2003":
            assert len(sel) == 7942 and int(sel.estimated.sum()) == 304
        for mask_name, z in (("all", sel), ("measured", sel[sel.estimated == 0])):
            for step, v in (("daily", z), ("monthly", z.resample("MS").mean().dropna())):
                for m in models:
                    fit_rows.append(
                        {
                            "period": pname,
                            "model": m,
                            "mask": mask_name,
                            "step": step,
                            "n": len(v),
                            "estimated": int(z.estimated.sum()),
                            **skill(v[m], v["obs"]),
                        }
                    )
        # Paired-year bootstrap for hsb vs d6 (and d6 vs d7b_map parity check)
        unc_rows.append({"period": pname, "candidate": "hsb", "control": "d6", **bootstrap_diff(sel["hsb"], sel["d6"], sel["obs"])})
        unc_rows.append({"period": pname, "candidate": "d6", "control": "d7b_map", **bootstrap_diff(sel["d6"], sel["d7b_map"], sel["obs"])})

    fit_df = pd.DataFrame(fit_rows)
    fit_df.to_csv(HERE / "fit.csv", index=False, float_format="%.12g")
    pd.DataFrame(unc_rows).to_csv(HERE / "uncertainty.csv", index=False, float_format="%.12g")

    # 3. Seasonal budgets, monthly cycle, and dry-week recession (complete years 1982-2002)
    full_q = q.loc["1982-01-01":"2002-12-31"]
    years_21 = 21
    budget_rows = []
    cycle_rows = []
    for m in ["obs", "d6", "hsb", "d7b_map", "d7b_half", "d7b_both"]:
        for sname, months in SEASONS.items():
            ix = full_q.index[full_q.index.month.isin(months)]
            z = full_q.loc[ix, m]
            row = {
                "model": m,
                "season": sname,
                "outlet_mm": float(z.sum() * MM_PER_M3S / years_21),
                "mean_q": float(z.mean()),
                "p10_q": float(z.quantile(0.10)),
            }
            if m in land_models:
                x = land_models[m].loc[ix]
                for c in FLUX_COLS:
                    row[c] = float(x[c].sum() / years_21)
                for c in STOCK_COLS:
                    row[c] = float(x[c].mean())
                row["base_pct"] = 100.0 * row["base"] / row["delivery"]
                if sname in ("Annual", "Aug–Oct"):
                    sep = land_models[m].loc[full_q.index[full_q.index.month == 9]]
                    row["sept_soil"] = float(sep["soil"].mean())
                    row["sept_tsw"] = float(sep["tsw"].mean())
                    row["sept_toe_tsw"] = float(sep["toe_tsw"].mean())
            budget_rows.append(row)
        for month in range(1, 13):
            ix = full_q.index[full_q.index.month == month]
            row = {"model": m, "month": month, "q": float(full_q.loc[ix, m].mean())}
            if m in land_models:
                x = land_models[m].loc[ix]
                for c in FLUX_COLS:
                    row[c] = float(x[c].sum() / years_21)
                for c in STOCK_COLS:
                    row[c] = float(x[c].mean())
            cycle_rows.append(row)

    pd.DataFrame(budget_rows).to_csv(HERE / "budget.csv", index=False, float_format="%.12g")
    pd.DataFrame(cycle_rows).to_csv(HERE / "cycle.csv", index=False, float_format="%.12g")

    # Dry-week diagnostic (284 Aug-Sep dry weeks in 1982-2003-09-29)
    sel_all = q.loc["1982-01-01":"2003-09-29"]
    dry = (
        sel_all.index.month.isin([8, 9])
        & (sel_all.index.day > 7)
        & (sel_all.estimated.rolling(8).sum() == 0)
        & (d6_df.loc[sel_all.index, "liquid"].rolling(7).max() == 0)
    )
    dry_rows = []
    for m in ["obs", *models]:
        init_q = sel_all[m].shift(7)
        good = dry & (init_q > 0)
        dry_rows.append(
            {
                "model": m,
                "windows": int(dry.sum()),
                "end_m3s": float(sel_all.loc[dry, m].median()),
                "positive_starts": int(good.sum()),
                "retained_pct": float(100.0 * (sel_all.loc[good, m] / init_q[good]).median()),
            }
        )
    pd.DataFrame(dry_rows).to_csv(HERE / "dry.csv", index=False, float_format="%.12g")

    # 4. 100 fixed gauge peaks + detailed autumn flood windows
    event_rows = []
    for p in centers.itertuples():
        t = p.date
        week_ix = pd.date_range(t - pd.Timedelta(days=3), t + pd.Timedelta(days=3))
        t_open = t - pd.Timedelta(days=4)
        obs_w = q.loc[week_ix, "obs"]
        assert abs(obs_w.iloc[3] - p.obs) < 1e-6
        month = int(t.month)
        season_grp = (
            "Oct–Nov"
            if month in (10, 11)
            else ("Dec–Mar" if month in (12, 1, 2, 3) else "Apr–Jul")
        )
        for m in models:
            sim_w = q.loc[week_ix, m]
            v = sim_w.iloc[2:5]
            lag = min(range(-1, 2), key=lambda i: (-v.iloc[i + 1], abs(i)))
            row = {
                "model": m,
                "pool": p.pool,
                "rank": int(p.rank),
                "date": t.date().isoformat(),
                "month": month,
                "season_group": season_grp,
                "is_autumn": int(month in (10, 11)),
                "obs": float(p.obs),
                "same": float(v.iloc[1]),
                "best": float(v.max()),
                "lag": int(lag),
                "obs7": float(obs_w.sum() * 86400.0),
                "sim7": float(sim_w.sum() * 86400.0),
                "obs3": float(obs_w.iloc[4:].sum() * 86400.0),
                "sim3": float(sim_w.iloc[4:].sum() * 86400.0),
                "week_obs_mm": float(obs_w.sum() * MM_PER_M3S),
                "week_sim_mm": float(sim_w.sum() * MM_PER_M3S),
            }
            if m in land_models:
                lm = land_models[m]
                wlm = lm.loc[week_ix]
                row.update(
                    {
                        "opening_soil": float(lm.at[t_open, "soil"]),
                        "opening_tsw": float(lm.at[t_open, "tsw"]),
                        "opening_toe_tsw": float(lm.at[t_open, "toe_tsw"]),
                        "opening_sat": float(lm.at[t_open, "sat"]),
                        "opening_swe": float(lm.at[t_open, "swe"]),
                        "soil_change": float(wlm["soil"].iloc[-1] - lm.at[t_open, "soil"]),
                        "tsw_change": float(wlm["tsw"].iloc[-1] - lm.at[t_open, "tsw"]),
                        "week_precip": float(wlm["precip"].sum()),
                        "week_liquid": float(wlm["liquid"].sum()),
                        "week_surface": float(wlm["surface"].sum()),
                        "week_lateral": float(wlm["lateral"].sum()),
                        "week_deep": float(wlm["deep"].sum()),
                        "week_base": float(wlm["base"].sum()),
                        "week_et": float(wlm["et"].sum()),
                        "week_delivery": float(wlm["delivery"].sum()),
                    }
                )
            event_rows.append(row)

    events_df = pd.DataFrame(event_rows)
    events_df.to_csv(HERE / "events.csv", index=False, float_format="%.12g")

    # Aggregate flood summaries by season group
    flood_rows = []
    for m in models:
        sub = events_df[events_df["model"] == m]
        for label, g in [
            ("All 100 floods", sub),
            ("Oct–Nov (autumn)", sub[sub["month"].isin([10, 11])]),
            ("October only", sub[sub["month"] == 10]),
            ("November only", sub[sub["month"] == 11]),
            ("Dec–Mar (winter)", sub[sub["month"].isin([12, 1, 2, 3])]),
            ("Apr–Jul (spring)", sub[sub["month"].isin([4, 5, 6, 7])]),
        ]:
            flood_rows.append({"model": m, "group": label, **peak_reduction(g)})
    floods_df = pd.DataFrame(flood_rows)
    floods_df.to_csv(HERE / "floods.csv", index=False, float_format="%.12g")

    # Detailed 15-day daily windows for all 23 Oct-Nov autumn floods
    autumn_centers = centers[centers["date"].dt.month.isin([10, 11])].sort_values("date")
    assert len(autumn_centers) == 23
    win_rows = []
    for p in autumn_centers.itertuples():
        t = p.date
        ev_id = t.date().isoformat()
        for offset in range(-7, 8):
            d = t + pd.Timedelta(days=offset)
            win_rows.append(
                {
                    "event": ev_id,
                    "offset": offset,
                    "date": d.date().isoformat(),
                    "obs_peak": float(p.obs),
                    "obs": float(q.at[d, "obs"]),
                    "d6_q": float(q.at[d, "d6"]),
                    "hsb_q": float(q.at[d, "hsb"]),
                    "d7b_half_q": float(q.at[d, "d7b_half"]),
                    "d7b_both_q": float(q.at[d, "d7b_both"]),
                    "precip": float(d6_df.at[d, "precip"]),
                    "liquid": float(d6_df.at[d, "liquid"]),
                    "swe": float(d6_df.at[d, "swe"]),
                    "d6_soil": float(d6_df.at[d, "soil"]),
                    "hsb_soil": float(hsb_df.at[d, "soil"]),
                    "d6_tsw": float(d6_df.at[d, "tsw"]),
                    "hsb_tsw": float(hsb_df.at[d, "tsw"]),
                    "d6_toe_tsw": float(d6_df.at[d, "toe_tsw"]),
                    "hsb_toe_tsw": float(hsb_df.at[d, "toe_tsw"]),
                    "d6_sat": float(d6_df.at[d, "sat"]),
                    "hsb_sat": float(hsb_df.at[d, "sat"]),
                    "d6_toe_sat": float(d6_df.at[d, "toe_sat"]),
                    "hsb_toe_sat": float(hsb_df.at[d, "toe_sat"]),
                    "d6_surf": float(d6_df.at[d, "surface"]),
                    "hsb_surf": float(hsb_df.at[d, "surface"]),
                    "d6_lat": float(d6_df.at[d, "lateral"]),
                    "hsb_lat": float(hsb_df.at[d, "lateral"]),
                    "d6_deep": float(d6_df.at[d, "deep"]),
                    "hsb_deep": float(hsb_df.at[d, "deep"]),
                    "d6_base": float(d6_df.at[d, "base"]),
                    "hsb_base": float(hsb_df.at[d, "base"]),
                    "d6_et": float(d6_df.at[d, "et"]),
                    "hsb_et": float(hsb_df.at[d, "et"]),
                }
            )
    pd.DataFrame(win_rows).to_csv(HERE / "storm_windows.csv", index=False, float_format="%.12g")

    # 5. Per-hillslope spatial table (864 hills, D6 vs HSB annual + Oct 1994 & Nov 1999)
    h_merge = d6_audit[
        [
            "hill",
            "ofes",
            "area",
            "k_bed_mm_h",
            "mean_slope",
            "cpu_s",
            "surface_yr",
            "lateral_yr",
            "deep_yr",
            "base_yr",
            "et_yr",
            "sept_soil",
            "sept_tsw",
            "sept_toe_tsw",
        ]
    ].merge(
        hsb_audit[
            [
                "hill",
                "cpu_s",
                "surface_yr",
                "lateral_yr",
                "deep_yr",
                "base_yr",
                "et_yr",
                "sept_soil",
                "sept_tsw",
                "sept_toe_tsw",
            ]
        ],
        on="hill",
        suffixes=("_d6", "_hsb"),
    )
    h_merge = h_merge.merge(d6_hstorm, on="hill").merge(
        hsb_hstorm, on="hill", suffixes=("_d6", "_hsb")
    )
    h_merge.to_csv(HERE / "hills.csv", index=False, float_format="%.12g")

    # 6. Compact daily series
    daily = pd.DataFrame(index=DATES)
    daily["obs"] = q["obs"]
    daily["estimated"] = q["estimated"].astype("Int64")
    daily["d6"] = q["d6"]
    daily["hsb"] = q["hsb"]
    daily["d7b_map"] = q["d7b_map"]
    daily["d7b_half"] = q["d7b_half"]
    daily["d7b_both"] = q["d7b_both"]
    daily["precip"] = d6_df["precip"]
    daily["liquid"] = d6_df["liquid"]
    daily["swe"] = d6_df["swe"]
    for prefix, lm in (("d6", d6_df), ("hsb", hsb_df)):
        for c in ("soil", "tsw", "toe_tsw", "sat", "surface", "lateral", "deep", "base", "et"):
            daily[f"{prefix}_{c}"] = lm[c]
    daily.reset_index().to_csv(HERE / "daily.csv", index=False, float_format="%.10g")

    # Print headline summary to stdout
    print("\n=== PRIMARY DAILY FIT (1982-2003, 7942 days, all) ===")
    pfit = fit_df.query("period == '1982–2003' and mask == 'all' and step == 'daily'")
    print(
        pfit[["model", "nse", "kge", "joint", "r", "alpha", "bias_pct", "rmse"]].to_string(
            index=False
        )
    )
    print("\n=== FLOOD GROUPS (D6 vs HSB) ===")
    print(
        floods_df[floods_df["model"].isin(["d6", "hsb", "d7b_half", "d7b_both"])][
            ["group", "model", "n", "same_pct", "best_pct", "week_pct", "tail_pct", "missed", "abs_lag"]
        ].to_string(index=False)
    )
    print("\n=== KEY AUTUMN EVENTS (1994-10-27 & 1999-11-25) ===")
    ke = events_df[events_df["date"].isin(["1994-10-27", "1999-11-25"])]
    print(
        ke[
            [
                "date",
                "model",
                "obs",
                "same",
                "best",
                "lag",
                "week_obs_mm",
                "week_sim_mm",
                "opening_soil",
                "opening_tsw",
                "opening_toe_tsw",
                "week_surface",
                "week_lateral",
                "week_deep",
            ]
        ].to_string(index=False)
    )
    print("\n=== ANNUAL BUDGET (1982-2002, mm/yr) ===")
    ab = pd.DataFrame(budget_rows).query("season == 'Annual' and model in ['obs', 'd6', 'hsb']")
    print(
        ab[
            [
                "model",
                "outlet_mm",
                "et",
                "surface",
                "lateral",
                "deep",
                "base",
                "base_pct",
                "sept_soil",
                "sept_tsw",
                "sept_toe_tsw",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
