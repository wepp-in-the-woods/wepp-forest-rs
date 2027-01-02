"""Reduce, verify, and score Blackwood G2 2x2 factorial (D6/HSB x unscaled/rock-cpm).

Merges the preserved unscaled G2 baselines (`g2_d6`, `g2_hsb` in `base_csvs/`)
with freshly reduced `g2_d6_cpm` and `g2_hsb_cpm` runs to produce complete 4-arm
2x2 CSV evidence tables.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
N5 = REPO / "docs/work-packages/20261226_hourly_snowpack/n5"
R13 = REPO / "docs/work-packages/20261229_rock_outcrop/r13/assessment"
S8 = REPO / "docs/work-packages/20261222_s8_blackwood"

DATES = pd.date_range("1980-01-01", "2025-12-31", name="date")
N_HILLS = 601
N_REACHES = 315

BALANCE_RE = re.compile(
    r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)"
)
SEASONS = {
    "Annual": list(range(1, 13)),
    "Nov–Mar": [11, 12, 1, 2, 3],
    "Apr–Jul": [4, 5, 6, 7],
    "Aug–Oct": [8, 9, 10],
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_slp_2023(path: Path) -> dict:
    lines = [l.strip() for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    nofe = int(lines[1])
    widths, lengths, slopes = [], [], []
    idx = 2
    for _ in range(nofe):
        widths.append(float(lines[idx].split()[1]))
        lengths.append(float(lines[idx + 1].split()[1]))
        pairs = re.findall(r"([\d.eE+-]+)\s*,\s*([\d.eE+-]+)", lines[idx + 2])
        s_vals = [float(sv) for _, sv in pairs]
        slopes.append(float(np.mean(s_vals)) if s_vals else 0.0)
        idx += 3
    w, l = np.array(widths), np.array(lengths)
    return {
        "ofes": nofe,
        "length_m": float(l.sum()),
        "width_min": float(w.min()),
        "width_max": float(w.max()),
        "width_toe": float(w[-1]),
        "width_ratio": float(w[-1] / w.max()) if w.max() > 0 else 1.0,
        "width_constriction": float(w.min() / w.max()) if w.max() > 0 else 1.0,
        "mean_slope": float(np.average(slopes, weights=l)),
    }


def parse_soil_yaml(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    k_beds, rock_fracs, layer_rocks = [], [], []
    for ofe in data["ofes"]:
        rock_fracs.append(float(ofe.get("rock_area_fraction", 0.0)))
        mineral = ofe.get("mineral")
        if mineral:
            bb = mineral.get("bottom_boundary", {})
            k_beds.append(float(bb.get("conductivity_mm_h", 0.0)) if bb.get("enabled", 1) else 0.0)
            for lyr in mineral.get("layers", []):
                layer_rocks.append(float(lyr.get("rock_dry_mass_pct", 0.0)))
        else:
            k_beds.append(0.0)
    return {
        "k_bed_mean": float(np.mean(k_beds)) if k_beds else 0.0,
        "k_bed_toe": float(k_beds[-1]) if k_beds else 0.0,
        "rock_area_mean": float(np.mean(rock_fracs)) if rock_fracs else 0.0,
        "rock_mass_mean": float(np.mean(layer_rocks)) if layer_rocks else 0.0,
    }


def read_wat_table(path: Path, cols: list[str]) -> dict[str, np.ndarray]:
    t = pq.ParquetFile(path).read(columns=["year", "julian", *cols], use_threads=False)
    a = {
        name: c.to_numpy().reshape(len(DATES), -1)
        for name, c in zip(t.column_names, t.columns, strict=True)
    }
    assert (a.pop("year") == DATES.year.to_numpy()[:, None]).all(), path
    assert (a.pop("julian") == DATES.day_of_year.to_numpy()[:, None]).all(), path
    return a


def reduce_chunk(args: tuple[Path, str, bool, list[int], tuple[int, int, int]]) -> dict:
    home, solver, rock_por, hill_ids, jan97_sl = args
    sep_mask = DATES.month == 9
    idx_open97, idx_s97, idx_e97 = jan97_sl

    acc_cols = [
        "precip",
        "liquid",
        "swe",
        "soil",
        "ice",
        "carry",
        "et",
        "surface",
        "lateral",
        "bottom",
        "tile",
        "sed_kg",
        "tsw",
        "sat",
        "toe_tsw",
        "toe_sat",
        "cap",
        "fc",
        "wp",
    ]
    sums = {c: np.zeros(len(DATES), dtype=np.float64) for c in acc_cols}
    toe_area_total = 0.0
    audits = []

    for i in hill_ids:
        inter = home / f"hills/{i}/interchange"
        hbp = home / f"output/H{i}.hbp"
        assert hbp.exists() and hbp.samefile(home / f"hills/{i}/H{i}.hbp")

        w = read_wat_table(
            inter / "H.wat.parquet",
            [
                "P",
                "RM",
                "Snow-Water",
                "SoilWaterTotal",
                "frozwt",
                "InterceptionStorage",
                "Ep",
                "Es",
                "Er",
                "Area",
                "OFE",
                "ProfilePorosityCap",
                "ProfileFCStore",
                "ProfileWPStore",
            ],
        )
        area = w["Area"][0].astype(np.float64)
        n = len(area)
        hill_area = float(area.sum())

        r_tbl = pq.ParquetFile(inter / f"H{i}.recharge.parquet").read(
            columns=["surface_m3", "lateral_m3", "tile_m3", "bottom_drainage_m3", "sediment_kg"],
            use_threads=False,
        )
        surf_m3 = r_tbl["surface_m3"].to_numpy()
        lat_m3 = r_tbl["lateral_m3"].to_numpy()
        tile_m3 = r_tbl["tile_m3"].to_numpy()
        bot_m3 = r_tbl["bottom_drainage_m3"].to_numpy()
        sed_kg = r_tbl["sediment_kg"].to_numpy()

        s = read_wat_table(inter / "H.soil.parquet", ["TSW", "Saturation"])

        et_mm_m2 = ((w["Ep"] + w["Es"] + w["Er"]) * area).sum(axis=1)
        soil_mm_m2 = (w["SoilWaterTotal"] * area).sum(axis=1)
        tsw_mm_m2 = (s["TSW"] * area).sum(axis=1)
        sat_m2 = (s["Saturation"] * area).sum(axis=1)

        sums["precip"] += (w["P"] * area).sum(axis=1)
        sums["liquid"] += (w["RM"] * area).sum(axis=1)
        sums["swe"] += (w["Snow-Water"] * area).sum(axis=1)
        sums["soil"] += soil_mm_m2
        sums["ice"] += (w["frozwt"] * area).sum(axis=1)
        sums["carry"] += (w["InterceptionStorage"] * area).sum(axis=1)
        sums["et"] += et_mm_m2
        sums["surface"] += surf_m3 * 1000.0
        sums["lateral"] += lat_m3 * 1000.0
        sums["bottom"] += bot_m3 * 1000.0
        sums["tile"] += tile_m3 * 1000.0
        sums["sed_kg"] += sed_kg
        sums["tsw"] += tsw_mm_m2
        sums["sat"] += sat_m2
        sums["cap"] += (w["ProfilePorosityCap"] * area).sum(axis=1)
        sums["fc"] += (w["ProfileFCStore"] * area).sum(axis=1)
        sums["wp"] += (w["ProfileWPStore"] * area).sum(axis=1)

        toe_a = float(area[-1])
        toe_area_total += toe_a
        sums["toe_tsw"] += s["TSW"][:, -1] * toe_a
        sums["toe_sat"] += s["Saturation"][:, -1] * toe_a

        err = (home / f"{i}.err").read_text(encoding="utf-8")
        assert f"drainage={solver}" in err
        if rock_por:
            assert "rock_porosity=true" in err
        costs = err.splitlines()[-1].split()
        assert costs[0] == "cost"

        geom = parse_slp_2023(home / f"inputs/{i}/p{i}.slp")
        soil_meta = parse_soil_yaml(home / f"inputs/{i}/p{i}.soil.yaml")
        sl97 = slice(idx_s97, idx_e97 + 1)

        audit = {
            "hill": i,
            "area": hill_area,
            **geom,
            **soil_meta,
            "pass_sha256": sha256_file(hbp),
            "wall_s": float(costs[1]),
            "cpu_s": float(costs[2]) + float(costs[3]),
            "rss_kib": int(costs[4]),
            "surface_yr": float(surf_m3.sum() * 1000.0 / 46.0 / hill_area),
            "lateral_yr": float(lat_m3.sum() * 1000.0 / 46.0 / hill_area),
            "bottom_yr": float(bot_m3.sum() * 1000.0 / 46.0 / hill_area),
            "et_yr": float(et_mm_m2.sum() / 46.0 / hill_area),
            "sed_t_46yr": float(sed_kg.sum() / 1000.0),
            "sept_soil": float(soil_mm_m2[sep_mask].mean() / hill_area),
            "mean_soil": float(soil_mm_m2.mean() / hill_area),
            "mean_toe_tsw": float(s["TSW"][:, -1].mean()),
            "sept_toe_tsw": float(s["TSW"][sep_mask, -1].mean()),
            "cap_mm": float((w["ProfilePorosityCap"][0] * area).sum() / hill_area),
            "fc_mm": float((w["ProfileFCStore"][0] * area).sum() / hill_area),
            "surf_jan97": float(surf_m3[sl97].sum() * 1000.0 / hill_area),
            "lat_jan97": float(lat_m3[sl97].sum() * 1000.0 / hill_area),
            "bot_jan97": float(bot_m3[sl97].sum() * 1000.0 / hill_area),
            "open_soil_jan97": float(soil_mm_m2[idx_open97] / hill_area),
        }
        for key, days, drift, peak, bound in BALANCE_RE.findall(err):
            assert int(days) == len(DATES) and abs(float(peak)) <= float(bound)
            audit[f"{key}_peak"] = float(peak)
        audits.append(audit)

    return {"sums": sums, "toe_area": toe_area_total, "audits": audits}


def reduce_case(
    home: Path, label: str, solver: str, rock_por: bool, workers: int = 8
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    idx97 = int(DATES.get_loc(pd.Timestamp("1997-01-01")))
    jan97_sl = (idx97 - 4, idx97 - 3, idx97 + 3)

    groups = [g.tolist() for g in np.array_split(np.arange(1, N_HILLS + 1), workers * 2)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        parts = list(
            pool.map(
                reduce_chunk,
                [(home, solver, rock_por, g, jan97_sl) for g in groups],
            )
        )

    audit_df = (
        pd.DataFrame([r for p in parts for r in p["audits"]])
        .sort_values("hill")
        .reset_index(drop=True)
    )
    assert len(audit_df) == N_HILLS and audit_df.hill.is_unique
    area = float(audit_df["area"].sum())
    toe_area = sum(p["toe_area"] for p in parts)

    land = {}
    for col in parts[0]["sums"]:
        arr = sum(p["sums"][col] for p in parts)
        if col in ("toe_tsw", "toe_sat"):
            land[col] = arr / toe_area
        elif col == "sed_kg":
            land["hill_sed_kg"] = arr
        else:
            land[col] = arr / area
    df = pd.DataFrame(land, index=DATES)

    inter = home / "out/interchange"
    g_tbl = pq.read_table(inter / "gauge_groundwater.parquet").to_pandas()
    df["q"] = g_tbl["gauge_m3"].to_numpy() / 86400.0
    df["q_peak"] = g_tbl["gauge_peak_m3_s"].to_numpy()
    df["outlet_sed_kg"] = g_tbl["sediment_kg"].to_numpy()
    df["basin_residual_m3"] = g_tbl["basin_residual_m3"].to_numpy()
    df["deep_seepage_mm"] = g_tbl["deep_seepage_m3"].to_numpy() * 1000.0 / area

    r_tbl = pq.read_table(
        inter / "reach_groundwater.parquet",
        columns=[
            "spring_m3",
            "spill_admitted_m3",
            "closing_shallow_m3",
            "closing_spill_m3",
            "shallow_residual_m3",
        ],
    )
    t_len = len(DATES)
    for col_src, col_dst in [
        ("spring_m3", "spring"),
        ("spill_admitted_m3", "spill"),
        ("closing_shallow_m3", "gw_shallow"),
        ("closing_spill_m3", "gw_spill"),
    ]:
        arr = r_tbl[col_src].to_numpy().reshape(t_len, N_REACHES).sum(axis=1)
        df[col_dst] = arr * 1000.0 / area
    max_reach_res = float(np.abs(r_tbl["shallow_residual_m3"].to_numpy()).max())

    blocks_ref = pd.read_csv(R13 / "blocks.csv", parse_dates=["start"])
    storm_dates = sorted(blocks_ref["start"].dt.normalize().unique())
    iv = pq.read_table(
        inter / "gauge_interval.parquet", columns=["date", "start_s", "gauge_m3"]
    ).to_pandas()
    iv["date"] = pd.to_datetime(iv["date"])
    iv_sub = iv[iv["date"].isin(storm_dates)].copy()
    iv_sub["half_idx"] = iv_sub["start_s"] // 1800
    half_agg = iv_sub.groupby(["date", "half_idx"], as_index=False)["gauge_m3"].sum()
    half_agg["start"] = half_agg["date"] + pd.to_timedelta(half_agg["half_idx"] * 30, unit="m")
    half_agg["q_30m"] = half_agg["gauge_m3"] / 1800.0
    sub30 = half_agg[["start", "q_30m"]].copy()

    route_cost = (home / "route.err").read_text(encoding="utf-8").splitlines()[-1].split()
    assert route_cost[0] == "cost"

    meta = {
        "model": label,
        "hills": N_HILLS,
        "ofes": int(audit_df["ofes"].sum()),
        "days": len(df),
        "area_m2": area,
        "porosity_cap_mm": float(df["cap"].iloc[0]),
        "max_balance_m3": float(audit_df.filter(regex="_peak$").abs().max().max()),
        "max_soil_peak_m3": float(audit_df["soil_peak"].abs().max()),
        "max_hill_peak_m3": float(audit_df["hill_peak"].abs().max()),
        "max_reach_res_m3": max_reach_res,
        "max_basin_res_m3": float(np.abs(df["basin_residual_m3"]).max()),
        "sum_basin_res_m3": float(df["basin_residual_m3"].sum()),
        "hill_cpu_s": float(audit_df["cpu_s"].sum()),
        "hill_wall_sum_s": float(audit_df["wall_s"].sum()),
        "hill_peak_kib": int(audit_df["rss_kib"].max()),
        "route_wall_s": float(route_cost[1]),
        "route_cpu_s": float(route_cost[2]) + float(route_cost[3]),
        "route_peak_kib": int(route_cost[4]),
        "hill_sed_t_46yr": float(df["hill_sed_kg"].sum() / 1000.0),
        "outlet_sed_t_46yr": float(df["outlet_sed_kg"].sum() / 1000.0),
        "passes_sha256": hashlib.sha256("".join(audit_df.pass_sha256).encode()).hexdigest(),
        "outlet_sha256": sha256_file(inter / "gauge_groundwater.parquet"),
    }
    return df, audit_df, sub30, meta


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


def timing_days(series: pd.Series) -> tuple[float, float]:
    v = series.to_numpy(dtype=np.float64)
    if v.sum() <= 0:
        return 0.0, 0.0
    return float(np.average(np.arange(len(v)), weights=v)), float(
        np.searchsorted(v.cumsum(), v.sum() / 2.0)
    )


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
        "mae": float(z["week_mae"].mean()),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--scratch",
        type=Path,
        default=Path("/Users/roger/.gemini/antigravity/scratch/blackwood-g2-hsb"),
    )
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    base_csvs = args.scratch / "base_csvs"
    assert base_csvs.is_dir(), f"missing {base_csvs}"

    print("Reducing Blackwood G2 d6_cpm and hsb_cpm...", flush=True)
    dc_df, dc_audit, dc_sub30, dc_meta = reduce_case(
        args.scratch / "d6_cpm", "g2_d6_cpm", "d6", True, args.workers
    )
    hc_df, hc_audit, hc_sub30, hc_meta = reduce_case(
        args.scratch / "hsb_cpm", "g2_hsb_cpm", "hsb_semi_implicit", True, args.workers
    )

    # Load preserved unscaled baselines (g2_d6, g2_hsb)
    base_closure = pd.read_csv(base_csvs / "closure.csv")
    base_budget = pd.read_csv(base_csvs / "budget.csv")
    base_daily = pd.read_csv(base_csvs / "daily.csv", index_col="date", parse_dates=True)
    base_cycle = pd.read_csv(base_csvs / "cycle.csv")
    base_subdaily = pd.read_csv(base_csvs / "subdaily.csv", parse_dates=["start"])
    base_hills = pd.read_csv(base_csvs / "hills.csv")
    base_sed = pd.read_csv(base_csvs / "sediment.csv")

    cap_unscaled = float(base_budget.query("season=='Annual' and model=='g2_d6'")["cap"].iloc[0])
    base_closure["porosity_cap_mm"] = cap_unscaled

    # Reconstruct daily land DataFrames for g2_d6 and g2_hsb from base_daily
    def from_base_daily(pref: str, q_col: str) -> pd.DataFrame:
        df = pd.DataFrame(index=DATES)
        df["q"] = base_daily[q_col]
        df["liquid"] = base_daily["liquid"]
        df["swe"] = base_daily["swe"]
        for c in ("soil", "toe_tsw", "surface", "lateral", "bottom", "spring", "spill", "et"):
            df[c] = base_daily[f"{pref}_{c}"]
        df["cap"] = cap_unscaled
        return df

    d6_df = from_base_daily("d6", "g2_d6")
    hsb_df = from_base_daily("hsb", "g2_hsb")

    land_models = {
        "g2_d6": d6_df,
        "g2_hsb": hsb_df,
        "g2_d6_cpm": dc_df,
        "g2_hsb_cpm": hc_df,
    }
    area = dc_meta["area_m2"]
    mm_per_m3s = 86400.0 * 1000.0 / area

    r13_out = pd.read_csv(R13 / "outlet.csv", index_col="date", parse_dates=True)
    s8_daily = pd.read_csv(S8 / "daily.csv", index_col="date", parse_dates=True)

    q = pd.DataFrame(index=DATES)
    q["obs"] = r13_out["obs"]
    q["estimated"] = r13_out["estimated"].astype(bool)
    q["native_flag"] = r13_out["native_flag"].astype(bool)
    q["g2_d6"] = d6_df["q"]
    q["g2_hsb"] = hsb_df["q"]
    q["g2_d6_cpm"] = dc_df["q"]
    q["g2_hsb_cpm"] = hc_df["q"]
    q["r13_rect_c"] = r13_out["C"]
    q["r13_rect_a"] = r13_out["A"]
    q["native"] = r13_out["native"]

    models = ["g2_d6", "g2_hsb", "g2_d6_cpm", "g2_hsb_cpm", "r13_rect_c", "r13_rect_a", "native"]

    # 1. Closure
    closure_df = pd.concat([base_closure, pd.DataFrame([dc_meta, hc_meta])], ignore_index=True)
    closure_df.to_csv(HERE / "closure.csv", index=False, float_format="%.12g")

    # 2. Fit & Bootstrap uncertainty
    fit_rows, unc_rows = [], []
    periods = [
        ("1980–2025", "1980-01-01", "2025-12-31"),
        ("1982–2025", "1982-01-01", "2025-12-31"),
        ("1989–2005", "1989-01-01", "2005-12-31"),
    ]
    contrasts = [
        ("g2_hsb", "g2_d6"),
        ("g2_d6_cpm", "g2_d6"),
        ("g2_hsb_cpm", "g2_d6"),
        ("g2_hsb_cpm", "g2_d6_cpm"),
        ("g2_d6", "r13_rect_c"),
        ("g2_hsb_cpm", "r13_rect_c"),
    ]
    for pname, start, end in periods:
        sel = q.loc[start:end]
        for mask_name, z in (
            ("all", sel),
            ("measured", sel[~sel.estimated]),
            ("clean", sel[(~sel.estimated) & (~sel.native_flag)]),
        ):
            for step, v in (("daily", z), ("monthly", z.resample("MS").mean().dropna())):
                for m in models:
                    fit_rows.append(
                        {"period": pname, "model": m, "mask": mask_name, "step": step, "n": len(v), **skill(v[m], v["obs"])}
                    )
        for cand, ctrl in contrasts:
            unc_rows.append({"period": pname, "candidate": cand, "control": ctrl, **bootstrap_diff(sel[cand], sel[ctrl], sel["obs"])})

    fit_df = pd.DataFrame(fit_rows)
    fit_df.to_csv(HERE / "fit.csv", index=False, float_format="%.12g")
    pd.DataFrame(unc_rows).to_csv(HERE / "uncertainty.csv", index=False, float_format="%.12g")

    # 3. Seasonal budgets, monthly cycle, dry weeks
    years_46 = 46
    budget_rows, cycle_rows = [], []
    flux_cols = ["et", "surface", "lateral", "bottom", "spring", "spill"]
    stock_cols = ["soil", "toe_tsw", "swe", "cap"]

    for m in ["obs", "g2_d6", "g2_hsb", "g2_d6_cpm", "g2_hsb_cpm", "r13_rect_c", "r13_rect_a"]:
        t_lags = []
        for _, g in q.groupby(q.index.year):
            sp = g[g.index.month.isin([4, 5, 6, 7])]
            oc, oh = timing_days(sp["obs"])
            sc, sh = timing_days(sp[m])
            t_lags.append((abs(sc - oc), abs(sh - oh)))
        cen_mae = float(np.mean([x[0] for x in t_lags]))
        half_mae = float(np.mean([x[1] for x in t_lags]))

        for sname, months in SEASONS.items():
            ix = q.index[q.index.month.isin(months)]
            z = q.loc[ix, m]
            row = {
                "model": m,
                "season": sname,
                "outlet_mm": float(z.sum() * mm_per_m3s / years_46),
                "mean_q": float(z.mean()),
                "p10_q": float(z.quantile(0.10)),
            }
            if sname == "Apr–Jul":
                row["centroid_mae_d"] = cen_mae
                row["half_mae_d"] = half_mae
            if m in land_models:
                x = land_models[m].loc[ix]
                for c in flux_cols:
                    row[c] = float(x[c].sum() / years_46)
                for c in stock_cols:
                    row[c] = float(x[c].mean())
                if sname in ("Annual", "Aug–Oct"):
                    sep = land_models[m].loc[q.index[q.index.month == 9]]
                    row["sept_soil"] = float(sep["soil"].mean())
                    row["sept_toe_tsw"] = float(sep["toe_tsw"].mean())
            budget_rows.append(row)

        for month in range(1, 13):
            ix = q.index[q.index.month == month]
            row = {"model": m, "month": month, "q": float(q.loc[ix, m].mean())}
            if m in land_models:
                x = land_models[m].loc[ix]
                for c in flux_cols:
                    row[c] = float(x[c].sum() / years_46)
                for c in stock_cols:
                    row[c] = float(x[c].mean())
            cycle_rows.append(row)

    pd.DataFrame(budget_rows).to_csv(HERE / "budget.csv", index=False, float_format="%.12g")
    pd.DataFrame(cycle_rows).to_csv(HERE / "cycle.csv", index=False, float_format="%.12g")

    dry = (
        q.index.month.isin([8, 9])
        & (q.index.day > 7)
        & (q.estimated.rolling(8).sum() == 0)
        & (d6_df["liquid"].rolling(7).max() == 0)
    )
    dry_rows = []
    for m in ["obs", *models]:
        init_q = q[m].shift(7)
        good = dry & (init_q > 0)
        dry_rows.append(
            {
                "model": m,
                "windows": int(dry.sum()),
                "end_m3s": float(q.loc[dry, m].median()),
                "positive_starts": int(good.sum()),
                "retained_pct": float(100.0 * (q.loc[good, m] / init_q[good]).median()),
            }
        )
    pd.DataFrame(dry_rows).to_csv(HERE / "dry.csv", index=False, float_format="%.12g")

    # 4. 150 fixed Blackwood flood centers
    centers = pd.read_csv(N5 / "centers.csv", parse_dates=["date"])
    centers = centers[centers["basin"] == "blackwood"].copy().reset_index(drop=True)
    event_rows = []
    for p in centers.itertuples():
        t = p.date
        week_ix = pd.date_range(t - pd.Timedelta(days=3), t + pd.Timedelta(days=3))
        t_open = t - pd.Timedelta(days=4)
        obs_w = q.loc[week_ix, "obs"]
        for m in models:
            sim_w = q.loc[week_ix, m]
            v = sim_w.iloc[2:5]
            lag = min(range(-1, 2), key=lambda i: (-v.iloc[i + 1], abs(i)))
            row = {
                "model": m,
                "pool": p.pool,
                "rank": int(p.rank),
                "date": t.date().isoformat(),
                "month": int(t.month),
                "obs": float(p.obs),
                "same": float(v.iloc[1]),
                "best": float(v.max()),
                "lag": int(lag),
                "obs7": float(obs_w.sum() * 86400.0),
                "sim7": float(sim_w.sum() * 86400.0),
                "obs3": float(obs_w.iloc[4:].sum() * 86400.0),
                "sim3": float(sim_w.iloc[4:].sum() * 86400.0),
                "week_obs_mm": float(obs_w.sum() * mm_per_m3s),
                "week_sim_mm": float(sim_w.sum() * mm_per_m3s),
                "week_mae": float(np.abs(sim_w - obs_w).mean()),
            }
            if m in land_models:
                lm = land_models[m]
                wlm = lm.loc[week_ix]
                row.update(
                    {
                        "opening_soil": float(lm.at[t_open, "soil"]),
                        "opening_toe_tsw": float(lm.at[t_open, "toe_tsw"]),
                        "soil_change": float(wlm["soil"].iloc[-1] - lm.at[t_open, "soil"]),
                        "week_surface": float(wlm["surface"].sum()),
                        "week_lateral": float(wlm["lateral"].sum()),
                        "week_bottom": float(wlm["bottom"].sum()),
                        "week_spring": float(wlm["spring"].sum()),
                        "week_spill": float(wlm["spill"].sum()),
                    }
                )
            event_rows.append(row)

    events_df = pd.DataFrame(event_rows)
    events_df.to_csv(HERE / "events.csv", index=False, float_format="%.12g")

    flood_rows = []
    for m in models:
        sub = events_df[events_df["model"] == m]
        for pool in ("all", "Nov-Dec", "Apr-Jul"):
            for top_n in (20, 50):
                g = sub[(sub["pool"] == pool) & (sub["rank"] <= top_n)]
                flood_rows.append({"model": m, "pool": pool, "top_n": top_n, **peak_reduction(g)})
    floods_df = pd.DataFrame(flood_rows)
    floods_df.to_csv(HERE / "floods.csv", index=False, float_format="%.12g")

    # 5. Subdaily 30-min storms (merge g2_d6_cpm & g2_hsb_cpm onto base_subdaily)
    blk = (
        base_subdaily.merge(dc_sub30.rename(columns={"q_30m": "g2_d6_cpm"}), on="start")
        .merge(hc_sub30.rename(columns={"q_30m": "g2_hsb_cpm"}), on="start")
    )
    blk.to_csv(HERE / "subdaily.csv", index=False, float_format="%.10g")

    st30_rows = []
    for ev_name, g in blk.groupby("event"):
        for m in ("r13_rect_a", "r13_rect_c", "g2_d6", "g2_hsb", "g2_d6_cpm", "g2_hsb_cpm"):
            st30_rows.append(
                {
                    "event": ev_name,
                    "model": m,
                    "obs_peak": float(g["observed"].max()),
                    "sim_peak": float(g[m].max()),
                    "lag_h": float(0.5 * (np.argmax(g[m].to_numpy()) - np.argmax(g["observed"].to_numpy()))),
                    "obs_Mm3": float(g["observed"].sum() * 1800.0 / 1e6),
                    "sim_Mm3": float(g[m].sum() * 1800.0 / 1e6),
                    "rmse": float(np.sqrt(((g[m] - g["observed"]) ** 2).mean())),
                }
            )
    pd.DataFrame(st30_rows).to_csv(HERE / "storms_30m.csv", index=False, float_format="%.12g")

    # 15-day daily windows for top 15 floods + 2021-10-24
    top_dates = list(centers[centers["pool"] == "all"].sort_values("rank").head(15)["date"])
    if pd.Timestamp("2021-10-24") not in top_dates:
        top_dates.append(pd.Timestamp("2021-10-24"))
    win_rows = []
    for t in top_dates:
        ev_id = t.date().isoformat()
        for offset in range(-7, 8):
            d = t + pd.Timedelta(days=offset)
            if d not in q.index:
                continue
            rec = {
                "event": ev_id,
                "offset": offset,
                "date": d.date().isoformat(),
                "obs": float(q.at[d, "obs"]),
                "r13_rect_c": float(q.at[d, "r13_rect_c"]),
                "liquid": float(d6_df.at[d, "liquid"]),
                "swe": float(d6_df.at[d, "swe"]),
            }
            for k, lm in land_models.items():
                rec[k] = float(q.at[d, k])
                rec[f"{k}_soil"] = float(lm.at[d, "soil"])
                rec[f"{k}_toe_tsw"] = float(lm.at[d, "toe_tsw"])
                rec[f"{k}_surf"] = float(lm.at[d, "surface"])
                rec[f"{k}_bot"] = float(lm.at[d, "bottom"])
                rec[f"{k}_spill"] = float(lm.at[d, "spill"])
            win_rows.append(rec)
    pd.DataFrame(win_rows).to_csv(HERE / "storm_windows.csv", index=False, float_format="%.12g")

    # 6. Sediment comparison
    sed_obs_sl = slice("1982-01-01", "1992-09-29")
    sed_df = base_sed.copy()
    sed_df["g2_d6_cpm"] = [
        float(dc_df.loc[sed_obs_sl, "outlet_sed_kg"].sum() / 1000.0),
        float(dc_df["hill_sed_kg"].sum() / 1000.0),
        float(dc_df["outlet_sed_kg"].sum() / 1000.0),
        float(dc_df["outlet_sed_kg"].max() / 1000.0),
    ]
    sed_df["g2_hsb_cpm"] = [
        float(hc_df.loc[sed_obs_sl, "outlet_sed_kg"].sum() / 1000.0),
        float(hc_df["hill_sed_kg"].sum() / 1000.0),
        float(hc_df["outlet_sed_kg"].sum() / 1000.0),
        float(hc_df["outlet_sed_kg"].max() / 1000.0),
    ]
    sed_df.to_csv(HERE / "sediment.csv", index=False, float_format="%.12g")

    # 7. Per-hillslope spatial table (601 hills, all 4 arms)
    val_cols = [
        "cap_mm",
        "cpu_s",
        "surface_yr",
        "lateral_yr",
        "bottom_yr",
        "et_yr",
        "sed_t_46yr",
        "sept_soil",
        "mean_soil",
        "mean_toe_tsw",
        "surf_jan97",
        "lat_jan97",
        "bot_jan97",
    ]
    h_merge = base_hills.merge(
        dc_audit[["hill", *val_cols]].rename(columns={c: f"{c}_d6_cpm" for c in val_cols}),
        on="hill",
    ).merge(
        hc_audit[["hill", *val_cols]].rename(columns={c: f"{c}_hsb_cpm" for c in val_cols}),
        on="hill",
    )
    h_merge.to_csv(HERE / "hills.csv", index=False, float_format="%.12g")

    # 8. Compact daily series
    daily = base_daily.copy()
    daily["g2_d6_cpm"] = dc_df["q"]
    daily["g2_hsb_cpm"] = hc_df["q"]
    for pref, lm in (("d6_cpm", dc_df), ("hsb_cpm", hc_df)):
        for c in ("soil", "toe_tsw", "surface", "lateral", "bottom", "spring", "spill", "et"):
            daily[f"{pref}_{c}"] = lm[c]
    daily.reset_index().to_csv(HERE / "daily.csv", index=False, float_format="%.10g")

    print("\n=== BLACKWOOD G2 2x2 DAILY FIT (1980-2025, 16802 d) ===")
    pfit = fit_df.query("period == '1980–2025' and mask == 'all' and step == 'daily'")
    print(pfit[["model", "nse", "kge", "joint", "r", "alpha", "bias_pct", "rmse"]].to_string(index=False))
    print("\n=== BOOTSTRAP 95% CI (1980-2025) ===")
    print(pd.DataFrame(unc_rows).query("period == '1980–2025'")[["candidate","control","joint_delta","joint_lo","joint_hi","nse_delta","kge_delta","bias_pct_delta"]].to_string(index=False))
    print("\n=== ANNUAL BUDGET (1980-2025, mm/yr) ===")
    ab = pd.DataFrame(budget_rows).query("season == 'Annual' and model in ['obs','g2_d6','g2_hsb','g2_d6_cpm','g2_hsb_cpm']")
    print(ab[["model","outlet_mm","cap","et","surface","lateral","bottom","spring","spill","soil","toe_tsw"]].to_string(index=False))
    print("\n=== 30-MIN STORMS (g2_d6, g2_hsb, g2_d6_cpm, g2_hsb_cpm) ===")
    st_df = pd.DataFrame(st30_rows)
    print(st_df[st_df.model.isin(["g2_d6","g2_hsb","g2_d6_cpm","g2_hsb_cpm"])].to_string(index=False))
    print("\n=== DRY WEEKS ===")
    print(pd.DataFrame(dry_rows).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
