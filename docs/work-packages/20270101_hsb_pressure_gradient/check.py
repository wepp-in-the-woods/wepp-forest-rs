#!/usr/bin/env python3
"""Independent verification checks for 20270101_hsb_pressure_gradient.

Standard-library only (per AGENTS.md). Verifies all isolated benchmark CSVs
(`troch.csv`, `drying.csv`, `vertical.csv`, `convergence.csv`, `timing.csv`)
and coupled full-physics release-binary CSVs (`coupled_summary.csv`,
`coupled_daily.csv`).
"""

import csv
import math
import sys
from pathlib import Path


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def check_nonnegative_and_finite(rows: list[dict[str, str]], cols: list[str], label: str) -> None:
    for idx, r in enumerate(rows, start=2):
        for c in cols:
            if r[c] == "":
                continue
            v = float(r[c])
            assert math.isfinite(v), f"{label} row {idx} col {c}: non-finite {v}"
            assert v >= -1e-12, f"{label} row {idx} col {c}: negative {v}"


def main() -> None:
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent

    troch = read_csv(d / "troch.csv")
    drying = read_csv(d / "drying.csv")
    vertical = read_csv(d / "vertical.csv")
    conv = read_csv(d / "convergence.csv")
    timing = read_csv(d / "timing.csv")
    coupled_sum = read_csv(d / "coupled_summary.csv")
    coupled_day = read_csv(d / "coupled_daily.csv")

    # 1. Isolated benchmark volume closure & nonnegativity.
    max_res = 0.0
    for name, rows, tol in [
        ("troch.csv", troch, 1e-8),
        ("drying.csv", drying, 1e-9),
        ("vertical.csv", vertical, 1e-10),
        ("convergence.csv", conv, 1e-10),
        ("timing.csv", timing, 1e-9),
    ]:
        assert rows, f"{name} is empty"
        for idx, r in enumerate(rows, start=2):
            res = float(r["residual_m3"])
            assert math.isfinite(res) and res <= tol, f"{name} row {idx}: residual {res} > {tol}"
            max_res = max(max_res, res)

    check_nonnegative_and_finite(
        troch,
        ["rel_storage_top", "rel_storage_mid", "rel_storage_toe", "mean_rel_storage", "outflow_mm_d", "cum_return_mm"],
        "troch.csv",
    )
    check_nonnegative_and_finite(
        drying,
        ["top_l0", "mid_l0", "toe_l0", "mean_l0", "toe_l3", "mean_rel_storage", "cum_lateral_mm", "cum_deep_mm", "cum_return_mm"],
        "drying.csv",
    )
    check_nonnegative_and_finite(
        vertical,
        ["l0_frac", "l1_frac", "l2_frac", "pan_frac", "subsoil_frac", "deep_mm"],
        "vertical.csv",
    )
    check_nonnegative_and_finite(
        conv,
        ["cfl_diff", "cfl_adv", "mean_l0_24h", "toe_l0_24h", "cum_lateral_24h_mm"],
        "convergence.csv",
    )

    # 2. Troch (2003) 5% convergent drainage.
    t_idx = {(r["scenario"], r["shape"], r["slope_pct"], r["solver"], int(r["day"])): r for r in troch}
    kin_c5 = t_idx[("drainage_100pct", "convergent_b", "5", "kinematic", 15)]
    hsb_c5 = t_idx[("drainage_100pct", "convergent_b", "5", "hsb", 15)]
    assert float(hsb_c5["outflow_mm_d"]) > 2.0 * float(kin_c5["outflow_mm_d"])
    assert float(hsb_c5["cum_return_mm"]) < 0.25 * float(kin_c5["cum_return_mm"])

    # 3. Isolated Melody drying invariants.
    d_idx = {(r["case"], r["arm"], int(r["hour"])): r for r in drying}
    assert float(d_idx[("300m_30pct_equal_free", "d6_kinematic", 1)]["mean_l0"]) > 0.70
    assert float(d_idx[("300m_30pct_equal_free", "d6_basal_fix", 1)]["mean_l0"]) < 0.01
    assert float(d_idx[("60m_05pct_equal_restrictive", "d6_kinematic", 4)]["toe_l0"]) > 0.95
    assert float(d_idx[("60m_05pct_equal_restrictive", "hsb_coarse", 4)]["toe_l0"]) < 0.10
    s60_c = float(d_idx[("60m_05pct_equal_restrictive", "hsb_coarse", 24)]["cum_lateral_mm"])
    s60_f = float(d_idx[("60m_05pct_equal_restrictive", "hsb_fine", 24)]["cum_lateral_mm"])
    assert abs(s60_c - s60_f) / s60_f < 0.01
    assert float(d_idx[("300m_30pct_equal_restrictive", "hsb_rock_cpm", 4)]["mean_l0"]) < 0.40 * float(
        d_idx[("300m_30pct_equal_restrictive", "hsb_coarse", 4)]["mean_l0"]
    )

    # 4. Vertical hydrostatic overburden check.
    v_idx = {(r["mode"], int(r["hour"])): r for r in vertical}
    assert float(v_idx[("unit_gradient", 4)]["l0_frac"]) > 0.20
    assert float(v_idx[("hydrostatic_overburden", 4)]["l0_frac"]) < 0.01

    # 5. Convergence & high-CFL stability.
    c_idx = {(int(r["n_cells"]), int(r["steps_per_h"])): r for r in conv}
    ref_lat = float(c_idx[(240, 16)]["cum_lateral_24h_mm"])
    high_cfl = c_idx[(60, 1)]
    assert float(high_cfl["cfl_diff"]) > 10.0 and float(high_cfl["cfl_adv"]) > 1.0
    rel_err = abs(float(high_cfl["cum_lateral_24h_mm"]) - ref_lat) / ref_lat
    assert rel_err < 0.01

    # 6. Timing sanity.
    t_map = {(int(r["n_cells"]), r["solver"]): float(r["ms_per_year_8760h"]) for r in timing}
    assert t_map[(6, "hsb_semi_implicit")] < 1000.0

    # 7. Coupled release-binary validation (`coupled_summary.csv`, `coupled_daily.csv`).
    assert len(coupled_sum) == 32, f"Expected 32 coupled summary rows, got {len(coupled_sum)}"
    assert len(coupled_day) == 308, f"Expected 308 coupled daily rows, got {len(coupled_day)}"
    max_coupled_soil_res = 0.0
    for r in coupled_sum:
        assert r["status"] == "PASS", f"Failed coupled row: {r}"
        sres = float(r["max_soil_res_m3"])
        assert math.isfinite(sres) and sres < 1e-10, f"Coupled soil residual too large: {r}"
        max_coupled_soil_res = max(max_coupled_soil_res, sres)
    check_nonnegative_and_finite(
        coupled_day,
        ["top_tsw_mm", "toe_tsw_mm", "mean_tsw_mm", "toe_sw_mm", "mean_sw_mm", "runoff_mm", "lateral_mm", "deep_mm", "et_mm"],
        "coupled_daily.csv",
    )

    cs = {(r["case"], r["solver"]): r for r in coupled_sum}
    # 7a. Coupled 300m 5% equal: HSB dries toe top-100mm from saturated (37.85 mm) to FC (7.48 mm) by day 8.
    assert float(cs[("melody_300m_05pct_equal_rest_C5", "d6")]["toe_tsw_d8_mm"]) > 35.0
    assert float(cs[("melody_300m_05pct_equal_rest_C5", "hsb_semi_implicit")]["toe_tsw_d8_mm"]) < 10.0
    # 7b. Coupled 60m 5% equal: HSB eliminates 12.9 mm forced runoff and empties toe top-100mm by day 6.
    assert float(cs[("melody_60m_05pct_equal_rest_C8", "d6")]["runoff_14d_mm"]) > 10.0
    assert float(cs[("melody_60m_05pct_equal_rest_C8", "hsb_semi_implicit")]["runoff_14d_mm"]) < 0.01
    assert float(cs[("melody_60m_05pct_equal_rest_C8", "d6")]["toe_tsw_d6_mm"]) > 30.0
    assert float(cs[("melody_60m_05pct_equal_rest_C8", "hsb_semi_implicit")]["toe_tsw_d6_mm"]) < 10.0
    # 7c. Coupled free-draining base: HSB doubles vertical deep percolation vs legacy 1/24 throttle.
    assert float(cs[("melody_300m_30pct_equal_free_C8", "hsb_semi_implicit")]["deep_14d_mm"]) > 1.8 * float(
        cs[("melody_300m_30pct_equal_free_C8", "d6")]["deep_14d_mm"]
    )
    # 7d. Coupled restrictive forest deck preserves bedrock percolation (within 5% on delicate-game).
    dg_d6 = float(cs[("forest_delicate_game_3yr", "d6")]["annual_deep_mm"])
    dg_hsb = float(cs[("forest_delicate_game_3yr", "hsb_semi_implicit")]["annual_deep_mm"])
    assert abs(dg_hsb - dg_d6) <= 0.05, f"Delicate game Dp drift: {dg_d6} vs {dg_hsb}"

    print(
        f"ALL CHECKS PASSED (isolated max res = {max_res:.3e} m^3; "
        f"coupled 32/32 PASS max soil res = {max_coupled_soil_res:.3e} m^3; "
        f"6-OFE HSB = {t_map[(6, 'hsb_semi_implicit')]:.1f} ms/yr vs "
        f"D6 = {t_map[(6, 'd6_kinematic')]:.1f} ms/yr; "
        f"high-CFL rel err = {rel_err:.3%})"
    )


if __name__ == "__main__":
    main()
