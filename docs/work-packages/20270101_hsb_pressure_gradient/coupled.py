#!/usr/bin/env python3
"""End-to-end coupled hillslope validation comparing production `d6` against
`hsb_semi_implicit` using the compiled `wepp-forest-rs` release executable.

Exercises:
  - 11 synthetic `i0` Melody rocky-soil hillslopes (varied length, slope,
    plan width convergence/divergence, soil-depth steps, free vs. restrictive
    lower boundary, and rock-outcrop breaks RBF / FBR).
  - 5 real multi-year forest diagnostic hillslopes with snow, frost, ET, and
    multi-OFE heterogeneous soils (`delicate-game`, `mofe_coefficient_ownership`,
    `up_pedantry_h5`, `roads-broad-charleston_cap`, `p325`).

Writes:
  - `coupled_summary.csv` : per-scenario water budgets, upper-horizon drying
                            metrics (`TSW` = top-100 mm soil water, `TSMF` =
                            top-soil moisture fraction from `H.soil.parquet`),
                            wall times, and exact five-ledger `audit::Ledger`
                            max residuals from stderr.
  - `coupled_daily.csv`   : daily OFE time series (`top_tsw_mm`, `toe_tsw_mm`,
                            `mean_tsw_mm`, `toe_tsmf`, `mean_tsmf`, `toe_sw_mm`,
                            `mean_sw_mm`, `runoff_mm`, `lateral_mm`, `deep_mm`,
                            `et_mm`) for days 1-14 of every synthetic Melody case.
"""

import csv
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parents[3]
BIN = REPO / "target" / "release" / "wepp-forest-rs"
I0_DIR = REPO / "docs" / "work-packages" / "20270101_synthetic_hillslopes" / "i0"


def load_i0_cases():
    spec = importlib.util.spec_from_file_location("i0_cases", I0_DIR / "cases.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build_custom_geometry(grade_pct: float, widths: list[float], lengths: list[float]) -> str:
    g = grade_pct / 100.0
    lines = ["2023.3", str(len(widths))]
    x = 0.0
    for w, length in zip(widths, lengths, strict=True):
        elev = 1000.0 - x * g
        lines.append(f"180 {w} {elev:.12f}")
        lines.append(f"2 {length}")
        lines.append(f"0, {g:.15g} 1, {g:.15g}")
        x += length
    return "\n".join(lines) + "\n"


def make_run_toml(
    solver: str,
    years: int,
    hill_id: int,
    soil_file: str,
    man_file: str,
    slp_file: str,
    cli_file: str,
    pmet_file: str | None = "pmetpara.txt",
    snow: bool = True,
) -> str:
    pmet_line = f'pmetpara = "{pmet_file}"\n' if pmet_file else ""
    snow_block = (
        """
[inputs.snow]
precipitation_phase = "harder_pomeroy_hourly"
snowpack_model = "single_layer_hourly"
"""
        if snow
        else ""
    )
    return f"""schema = "wepp-forest-hillslope-runfile-v1"
run_name = "hsb_val_{solver}"
unit_system = "metric"
hillslope_id = {hill_id}
years = {years}
water_balance = "hourly"
distributed_hydrology = true
subsurface_solver = "{solver}"

[inputs]
management = "{man_file}"
slope = "{slp_file}"
climate = "{cli_file}"
soil = "{soil_file}"
{pmet_line}{snow_block}
[outputs]
format = "parquet"
"""


def parse_audit_ledgers(stderr: str) -> dict[str, float]:
    ledgers = {}
    pat = re.compile(r"balance=(\w+)\s+days=\d+\s+drift_m3=([+-]?[0-9.eE+-]+)\s+max_signed_m3=([+-]?[0-9.eE+-]+)")
    for m in pat.finditer(stderr):
        ledgers[m.group(1)] = abs(float(m.group(3)))
    return ledgers


def run_hillslope_parquet(deck_dir: Path, deck_name: str, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    proc = subprocess.run(
        [str(BIN), "hillslopes", str(out_dir), str(deck_dir / deck_name), "--threads", "1"],
        capture_output=True,
        text=True,
    )
    elapsed_s = time.perf_counter() - t0
    if proc.returncode != 0:
        raise RuntimeError(
            f"Run failed for {deck_name} (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    wat_path = out_dir / "interchange" / "H.wat.parquet"
    soil_path = out_dir / "interchange" / "H.soil.parquet"
    assert wat_path.exists(), f"Missing {wat_path}"
    assert soil_path.exists(), f"Missing {soil_path}"
    ledgers = parse_audit_ledgers(proc.stderr)
    return elapsed_s, ledgers, wat_path, soil_path


def read_parquet_rows(path: Path) -> list[dict]:
    tbl = pq.read_table(path)
    cols = tbl.column_names
    data = {c: tbl[c].to_pylist() for c in cols}
    n = len(data[cols[0]])
    return [{c: data[c][i] for c in cols} for i in range(n)]


def main() -> None:
    out_root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    if not BIN.exists():
        raise SystemExit(
            f"Release binary missing: {BIN}. Run cargo build --release --locked --bin wepp-forest-rs"
        )

    i0 = load_i0_cases()

    melody_specs = [
        dict(
            name="melody_300m_30pct_equal_free_C8",
            label="300 m, 30%, equal width, free base (C8: 400 mm wet-up + dry)",
            grade=30.0, widths=[100.0] * 6, lengths=[50.0] * 6, cover="FFFFFF",
            depths=[600] * 6, free=True, climate="C8", init_sat=0.99,
        ),
        dict(
            name="melody_300m_30pct_equal_rest_C8",
            label="300 m, 30%, equal width, restrictive base (C8: 400 mm wet-up + dry)",
            grade=30.0, widths=[100.0] * 6, lengths=[50.0] * 6, cover="FFFFFF",
            depths=[600] * 6, free=False, climate="C8", init_sat=0.99,
        ),
        dict(
            name="melody_300m_05pct_equal_rest_C5",
            label="300 m, 5%, equal width, restrictive base (C5: 200 mm wet-up + dry)",
            grade=5.0, widths=[100.0] * 6, lengths=[50.0] * 6, cover="FFFFFF",
            depths=[600] * 6, free=False, climate="C5", init_sat=0.99,
        ),
        dict(
            name="melody_60m_05pct_equal_rest_C8",
            label="60 m, 5% (Pe=5), equal width, restrictive (C8: 400 mm wet-up + dry)",
            grade=5.0, widths=[100.0] * 6, lengths=[10.0] * 6, cover="FFFFFF",
            depths=[600] * 6, free=False, climate="C8", init_sat=0.99,
        ),
        dict(
            name="melody_300m_05pct_inward_rest_C7",
            label="300 m, 5%, converging 150->50 m, restrictive (C7)",
            grade=5.0, widths=[150.0, 130.0, 110.0, 90.0, 70.0, 50.0], lengths=[50.0] * 6,
            cover="FFFFFF", depths=[600] * 6, free=False, climate="C7", init_sat=0.75,
        ),
        dict(
            name="melody_300m_30pct_inward_rest_C3",
            label="300 m, 30%, converging 150->50 m, restrictive (C3)",
            grade=30.0, widths=[150.0, 130.0, 110.0, 90.0, 70.0, 50.0], lengths=[50.0] * 6,
            cover="FFFFFF", depths=[600] * 6, free=False, climate="C3", init_sat=0.75,
        ),
        dict(
            name="melody_300m_30pct_outward_rest_C3",
            label="300 m, 30%, diverging 50->150 m, restrictive (C3)",
            grade=30.0, widths=[50.0, 70.0, 90.0, 110.0, 130.0, 150.0], lengths=[50.0] * 6,
            cover="FFFFFF", depths=[600] * 6, free=False, climate="C3", init_sat=0.75,
        ),
        dict(
            name="melody_300m_30pct_shallow_rest_C3",
            label="300 m, 30%, shallow downhill 900->300 mm, rest. (I2 C3)",
            grade=30.0, widths=[100.0] * 6, lengths=[50.0] * 6, cover="FFFFFF",
            depths=[900, 900, 600, 600, 300, 300], free=False, climate="C3", init_sat=0.75,
        ),
        dict(
            name="melody_300m_30pct_shallow_free_C3",
            label="300 m, 30%, shallow downhill 900->300 mm, free (I2 C3)",
            grade=30.0, widths=[100.0] * 6, lengths=[50.0] * 6, cover="FFFFFF",
            depths=[900, 900, 600, 600, 300, 300], free=True, climate="C3", init_sat=0.75,
        ),
        dict(
            name="melody_300m_30pct_RBF_C4",
            label="300 m, 30%, Rock-Burn-Forest outcrop (I3 C4)",
            grade=30.0, widths=[100.0] * 6, lengths=[50.0] * 6, cover="RRBBFF",
            depths=[600] * 6, free=False, climate="C4", init_sat=0.75,
        ),
        dict(
            name="melody_300m_30pct_FBR_C4",
            label="300 m, 30%, Forest-Burn-Rock outcrop cliff (I3 C4)",
            grade=30.0, widths=[100.0] * 6, lengths=[50.0] * 6, cover="FFBBRR",
            depths=[600] * 6, free=False, climate="C4", init_sat=0.75,
        ),
    ]

    forest_specs = [
        dict(
            name="forest_delicate_game_3yr",
            label="Delicate Game P1 (3 yr, 1 OFE, snow/frost/ET)",
            src=REPO / "examples" / "delicate-game",
            files=["p1.man", "p1.sol", "p1.slp", "p1.cli", "pmetpara.txt"],
            man="p1.man", sol="p1.sol", slp="p1.slp", cli="p1.cli", pmet="pmetpara.txt",
            years=3, hill_id=1,
        ),
        dict(
            name="forest_mofe_p11_3yr",
            label="MOFE P11 (3 yr, 3 OFEs, heterogeneous soils, snow/frost)",
            src=REPO / "diagnostics" / "hillslopes" / "forest" / "mofe_coefficient_ownership",
            files=["p11.man", "p11.sol", "p11.slp", "p11.cli", "pmetpara.txt"],
            man="p11.man", sol="p11.sol", slp="p11.slp", cli="p11.cli", pmet="pmetpara.txt",
            years=3, hill_id=11,
        ),
        dict(
            name="forest_up_pedantry_h5_3yr",
            label="Up Pedantry H5 (3 yr, multi-OFE forest, snow/frost)",
            src=REPO / "diagnostics" / "hillslopes" / "forest" / "up_pedantry_h5",
            files=["p5.man", "p5.sol", "p5.slp", "p5.cli", "pmetpara.txt"],
            man="p5.man", sol="p5.sol", slp="p5.slp", cli="p5.cli", pmet="pmetpara.txt",
            years=3, hill_id=5,
        ),
        dict(
            name="forest_roads_broad_p1_3yr",
            label="Roads Broad Charleston P1 (3 yr, multi-OFE forest, snow/frost)",
            src=REPO / "diagnostics" / "hillslopes" / "forest" / "roads-broad-charleston_cap",
            files=["p1.man", "p1.sol", "p1.slp", "p1.cli", "pmetpara.txt"],
            man="p1.man", sol="p1.sol", slp="p1.slp", cli="p1.cli", pmet="pmetpara.txt",
            years=3, hill_id=1,
        ),
        dict(
            name="forest_p325_3yr",
            label="Forest P325 (3 yr, multi-OFE steep, snow/frost)",
            src=REPO / "diagnostics" / "hillslopes" / "forest" / "srivas42_claustrophobic_shortcut_p325",
            files=["p325.man", "p325.sol", "p325.slp", "p325.cli"],
            man="p325.man", sol="p325.sol", slp="p325.slp", cli="p325.cli", pmet=None,
            years=3, hill_id=325,
        ),
    ]

    summary_rows = []
    daily_rows = []

    with tempfile.TemporaryDirectory(prefix="hsb_coupled_") as tmp:
        work = Path(tmp)

        # --- 1. Synthetic Melody coupled runs ---
        for spec in melody_specs:
            case_dir = work / spec["name"]
            case_dir.mkdir()
            man, pmet = i0.management(spec["cover"])
            slp = build_custom_geometry(spec["grade"], spec["widths"], spec["lengths"])
            cli = i0.weather(spec["climate"])
            ofes = []
            for c, d in zip(spec["cover"], spec["depths"], strict=True):
                rock = 1 if c == "R" else 0
                item = i0.profile(c, d, rock, spec["free"])
                if item["mineral"] is not None:
                    item["mineral"]["initial_saturation_fraction"] = spec["init_sat"]
                ofes.append(item)
            soil = dict(
                schema="wepp-forest-soil-v2",
                frost_and_conductivity_adjustment=True,
                ofes=ofes,
            )
            (case_dir / "p.man").write_text(man)
            (case_dir / "pmetpara.txt").write_text(pmet)
            (case_dir / "p.slp").write_text(slp)
            (case_dir / "p.cli").write_text(cli)
            (case_dir / "p.soil.yaml").write_text(json.dumps(soil, sort_keys=True) + "\n")

            areas = [w * l for w, l in zip(spec["widths"], spec["lengths"], strict=True)]
            total_area = sum(areas)
            n_ofe = len(areas)

            for solver in ("d6", "hsb_semi_implicit"):
                deck_name = f"run_{solver}.toml"
                (case_dir / deck_name).write_text(
                    make_run_toml(solver, 1, 1, "p.soil.yaml", "p.man", "p.slp", "p.cli", "pmetpara.txt", snow=True)
                )
                out_dir = case_dir / f"out_{solver}"
                elapsed_s, ledgers, wat_path, soil_path = run_hillslope_parquet(case_dir, deck_name, out_dir)
                wat_rows = read_parquet_rows(wat_path)
                soil_rows = read_parquet_rows(soil_path)

                wat_by_day: dict[int, list[dict]] = {}
                for r in wat_rows:
                    wat_by_day.setdefault(int(r["julian"]), []).append(r)
                soil_by_day_ofe = {(int(r["julian"]), int(r["OFE"])): r for r in soil_rows}

                def agg_window(j_start: int, j_end: int):
                    q_mm = lat_mm = dp_mm = et_mm = p_mm = 0.0
                    for jd in range(j_start, j_end + 1):
                        drows = sorted(wat_by_day.get(jd, []), key=lambda x: int(x["OFE"]))
                        if not drows:
                            continue
                        for r in drows:
                            a = float(r["Area"])
                            p_mm += float(r["P"]) * a / total_area
                            dp_mm += float(r["Dp"]) * a / total_area
                            et_mm += (float(r["Ep"]) + float(r["Es"]) + float(r["Er"])) * a / total_area
                        toe = drows[-1]
                        a_toe = float(toe["Area"])
                        q_mm += float(toe["Q"]) * a_toe / total_area
                        lat_mm += float(toe["latqcc"]) * a_toe / total_area
                    return p_mm, q_mm, lat_mm, dp_mm, et_mm

                p14, q14, lat14, dp14, et14 = agg_window(1, 14)
                _, q_yr, lat_yr, dp_yr, et_yr = agg_window(1, 366)

                toe_tsw_d1 = toe_tsw_d6 = toe_tsw_d8 = toe_tsw_d14 = 0.0
                mean_tsw_d8 = mean_tsw_d14 = 0.0
                for jd in range(1, 15):
                    drows = sorted(wat_by_day.get(jd, []), key=lambda x: int(x["OFE"]))
                    if not drows:
                        continue
                    mineral_rows = [r for r in drows if float(r["ProfileDepth"]) > 0.0]
                    m_area = sum(float(r["Area"]) for r in mineral_rows) or total_area
                    tsw_of = lambda r: float(soil_by_day_ofe[(jd, int(r["OFE"]))]["TSW"])
                    tsmf_of = lambda r: float(soil_by_day_ofe[(jd, int(r["OFE"]))]["TSMF"])
                    sat_of = lambda r: float(soil_by_day_ofe[(jd, int(r["OFE"]))]["Saturation"])

                    mean_tsw = sum(tsw_of(r) * float(r["Area"]) for r in mineral_rows) / m_area
                    mean_tsmf = sum(tsmf_of(r) * float(r["Area"]) for r in mineral_rows) / m_area
                    mean_sw = sum(float(r["SoilWaterTotal"]) * float(r["Area"]) for r in mineral_rows) / m_area
                    top_r = mineral_rows[0]
                    toe_r = mineral_rows[-1]
                    top_tsw = tsw_of(top_r)
                    toe_tsw = tsw_of(toe_r)
                    toe_tsmf = tsmf_of(toe_r)
                    toe_sat = sat_of(toe_r)
                    toe_sw = float(toe_r["SoilWaterTotal"])

                    a_toe_all = float(drows[-1]["Area"])
                    q_day = float(drows[-1]["Q"]) * a_toe_all / total_area
                    lat_day = float(drows[-1]["latqcc"]) * a_toe_all / total_area
                    dp_day = sum(float(r["Dp"]) * float(r["Area"]) for r in drows) / total_area
                    et_day = sum((float(r["Ep"]) + float(r["Es"]) + float(r["Er"])) * float(r["Area"]) for r in drows) / total_area

                    daily_rows.append(dict(
                        case=spec["name"],
                        solver=solver,
                        day=jd,
                        top_tsw_mm=f"{top_tsw:.4f}",
                        toe_tsw_mm=f"{toe_tsw:.4f}",
                        mean_tsw_mm=f"{mean_tsw:.4f}",
                        toe_tsmf=f"{toe_tsmf:.4f}",
                        mean_tsmf=f"{mean_tsmf:.4f}",
                        toe_sat=f"{toe_sat:.4f}",
                        toe_sw_mm=f"{toe_sw:.4f}",
                        mean_sw_mm=f"{mean_sw:.4f}",
                        runoff_mm=f"{q_day:.4f}",
                        lateral_mm=f"{lat_day:.4f}",
                        deep_mm=f"{dp_day:.4f}",
                        et_mm=f"{et_day:.4f}",
                    ))
                    if jd == 1:
                        toe_tsw_d1 = toe_tsw
                    elif jd == 6:
                        toe_tsw_d6 = toe_tsw
                    elif jd == 8:
                        toe_tsw_d8 = toe_tsw
                        mean_tsw_d8 = mean_tsw
                    elif jd == 14:
                        toe_tsw_d14 = toe_tsw
                        mean_tsw_d14 = mean_tsw

                max_soil_res = ledgers.get("soil", 0.0)
                max_hill_res = ledgers.get("hill", 0.0)
                summary_rows.append(dict(
                    group="melody_synthetic",
                    case=spec["name"],
                    label=spec["label"],
                    solver=solver,
                    years=1,
                    ofes=n_ofe,
                    wall_ms=f"{elapsed_s * 1000.0:.1f}",
                    precip_14d_mm=f"{p14:.2f}",
                    runoff_14d_mm=f"{q14:.3f}",
                    lateral_14d_mm=f"{lat14:.3f}",
                    deep_14d_mm=f"{dp14:.3f}",
                    et_14d_mm=f"{et14:.3f}",
                    toe_tsw_d1_mm=f"{toe_tsw_d1:.3f}",
                    toe_tsw_d6_mm=f"{toe_tsw_d6:.3f}",
                    toe_tsw_d8_mm=f"{toe_tsw_d8:.3f}",
                    toe_tsw_d14_mm=f"{toe_tsw_d14:.3f}",
                    mean_tsw_d8_mm=f"{mean_tsw_d8:.3f}",
                    mean_tsw_d14_mm=f"{mean_tsw_d14:.3f}",
                    annual_runoff_mm=f"{q_yr:.2f}",
                    annual_lateral_mm=f"{lat_yr:.2f}",
                    annual_deep_mm=f"{dp_yr:.2f}",
                    annual_et_mm=f"{et_yr:.2f}",
                    max_soil_res_m3=f"{max_soil_res:.3e}",
                    max_hill_res_m3=f"{max_hill_res:.3e}",
                    status="PASS",
                ))
                print(
                    f"[OK] {spec['name']:36s} {solver:17s} {elapsed_s*1000:5.1f}ms | "
                    f"14d Q={q14:6.2f} Lat={lat14:6.2f} Dp={dp14:6.2f} | "
                    f"toeTSW d1={toe_tsw_d1:5.2f} d6={toe_tsw_d6:5.2f} d8={toe_tsw_d8:5.2f} d14={toe_tsw_d14:5.2f} | "
                    f"soil_res={max_soil_res:.2e}"
                )

        # --- 2. Real multi-year forest diagnostic hillslopes ---
        for spec in forest_specs:
            case_dir = work / spec["name"]
            case_dir.mkdir()
            for fname in spec["files"]:
                shutil.copy(spec["src"] / fname, case_dir / fname)

            for solver in ("d6", "hsb_semi_implicit"):
                deck_name = f"run_{solver}.toml"
                (case_dir / deck_name).write_text(
                    make_run_toml(
                        solver,
                        spec["years"],
                        spec["hill_id"],
                        spec["sol"],
                        spec["man"],
                        spec["slp"],
                        spec["cli"],
                        spec["pmet"],
                        snow=True,
                    )
                )
                out_dir = case_dir / f"out_{solver}"
                elapsed_s, ledgers, wat_path, soil_path = run_hillslope_parquet(case_dir, deck_name, out_dir)
                wat_rows = read_parquet_rows(wat_path)
                soil_rows = read_parquet_rows(soil_path)
                soil_by_key = {(int(r["year"]), int(r["julian"]), int(r["OFE"])): r for r in soil_rows}

                by_day: dict[tuple[int, int], list[dict]] = {}
                for r in wat_rows:
                    by_day.setdefault((int(r["year"]), int(r["julian"])), []).append(r)

                first_rows = next(iter(by_day.values()))
                n_ofe = len(first_rows)
                total_area = sum(float(r["Area"]) for r in first_rows)
                q_tot = lat_tot = dp_tot = et_tot = p_tot = 0.0
                sep_tsw = []
                for (yr, jd), drows in sorted(by_day.items()):
                    drows.sort(key=lambda x: int(x["OFE"]))
                    for r in drows:
                        a = float(r["Area"])
                        p_tot += float(r["P"]) * a / total_area
                        dp_tot += float(r["Dp"]) * a / total_area
                        et_tot += (float(r["Ep"]) + float(r["Es"]) + float(r["Er"])) * a / total_area
                    toe = drows[-1]
                    a_toe = float(toe["Area"])
                    q_tot += float(toe["Q"]) * a_toe / total_area
                    lat_tot += float(toe["latqcc"]) * a_toe / total_area
                    if jd == 273:
                        sep_tsw.append(
                            sum(
                                float(soil_by_key[(yr, jd, int(r["OFE"]))]["TSW"]) * float(r["Area"])
                                for r in drows
                            )
                            / total_area
                        )

                yrs = spec["years"]
                mean_sep = sum(sep_tsw) / len(sep_tsw) if sep_tsw else 0.0
                max_soil_res = ledgers.get("soil", 0.0)
                max_hill_res = ledgers.get("hill", 0.0)
                summary_rows.append(dict(
                    group="forest_diagnostic",
                    case=spec["name"],
                    label=spec["label"],
                    solver=solver,
                    years=yrs,
                    ofes=n_ofe,
                    wall_ms=f"{elapsed_s * 1000.0:.1f}",
                    precip_14d_mm=f"{p_tot / yrs:.2f}",
                    runoff_14d_mm=f"{q_tot / yrs:.3f}",
                    lateral_14d_mm=f"{lat_tot / yrs:.3f}",
                    deep_14d_mm=f"{dp_tot / yrs:.3f}",
                    et_14d_mm=f"{et_tot / yrs:.3f}",
                    toe_tsw_d1_mm="",
                    toe_tsw_d6_mm="",
                    toe_tsw_d8_mm="",
                    toe_tsw_d14_mm=f"{mean_sep:.3f}",
                    mean_tsw_d8_mm="",
                    mean_tsw_d14_mm=f"{mean_sep:.3f}",
                    annual_runoff_mm=f"{q_tot / yrs:.2f}",
                    annual_lateral_mm=f"{lat_tot / yrs:.2f}",
                    annual_deep_mm=f"{dp_tot / yrs:.2f}",
                    annual_et_mm=f"{et_tot / yrs:.2f}",
                    max_soil_res_m3=f"{max_soil_res:.3e}",
                    max_hill_res_m3=f"{max_hill_res:.3e}",
                    status="PASS",
                ))
                print(
                    f"[OK] {spec['name']:36s} {solver:17s} {elapsed_s*1000:5.1f}ms ({yrs}yr,{n_ofe}OFE) | "
                    f"ann Q={q_tot/yrs:6.2f} Lat={lat_tot/yrs:6.2f} Dp={dp_tot/yrs:6.2f} ET={et_tot/yrs:6.2f} "
                    f"SepTSW={mean_sep:5.2f} | soil_res={max_soil_res:.2e}"
                )

    s_path = out_root / "coupled_summary.csv"
    with s_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        w.writeheader()
        w.writerows(summary_rows)

    d_path = out_root / "coupled_daily.csv"
    with d_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(daily_rows[0].keys()))
        w.writeheader()
        w.writerows(daily_rows)

    print(f"\nWrote {len(summary_rows)} summary rows to {s_path}")
    print(f"Wrote {len(daily_rows)} daily rows to {d_path}")


if __name__ == "__main__":
    main()
