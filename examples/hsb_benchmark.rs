//! Benchmark runner for the 1D semi-implicit HSB pressure-gradient prototype
//! (`wepp_forest_rs::continuous::hsb`).
//!
//! Governance & results: `docs/work-packages/20270101_hsb_pressure_gradient/package.md`.
//!
//! Run:
//!   cargo run --release --locked --example hsb_benchmark -- \
//!       docs/work-packages/20270101_hsb_pressure_gradient

use std::env;
use std::fs::{self, File};
use std::hint::black_box;
use std::io::{BufWriter, Write};
use std::path::Path;
use std::time::Instant;
use wepp_forest_rs::continuous::hsb::{
    Column, LayerProps, SolverConfig, Workspace, advance_hour, link_columns,
};

/// Exact Blackwood 548 / I0 Melody rocky soil parameters (`i0/inputs.json`).
fn melody_layers(dzs: &[f64], scale_por_by_cpm: bool) -> Vec<LayerProps> {
    let (sand, clay, om, cec, bd, rock) = (0.65_f64, 0.06, 0.0745, 20.9, 1600.0, 0.7076);
    let (raw_fc, raw_wp) = (0.196_f64, 0.128);
    let kv_m_h = 0.270; // 270 mm/h
    let kh_m_h = kv_m_h * 25.0; // 6750 mm/h (A = 25)
    let cpm = 1.0 - rock * bd / (rock * bd + 2650.0 * (1.0 - rock));
    dzs.iter()
        .map(|&dz| {
            let solcon = ((cec - om * (142.0 + 170.0 * dz)) / (100.0 * clay)).clamp(0.15, 0.65);
            let oca = 3.8 + 1.9 * clay * clay - 3.365 * sand
                + 12.6 * solcon * clay
                + 100.0 * om * (sand / 2.0).powi(2);
            let coca = 1.0 - oca / 100.0;
            let raw_por = (2650.0 - bd) / 2650.0 * coca;
            let por = if scale_por_by_cpm {
                raw_por * cpm
            } else {
                raw_por
            };
            let wp = (raw_wp * cpm).max(0.01);
            let theta_fc = (raw_fc * cpm).max(0.01);
            let ul = (por - wp) * dz;
            let fc = (theta_fc - wp) * dz;
            LayerProps::new(dz, fc, ul, kv_m_h, kh_m_h)
        })
        .collect()
}

fn build_hillslope(
    lengths: &[f64],
    edge_widths: &[f64],
    grades: &[f64],
    layer_profiles: &[Vec<LayerProps>],
    bed_k_m_h: Option<f64>,
    bed_thick_m: f64,
) -> Vec<Column> {
    let n = lengths.len();
    assert_eq!(edge_widths.len(), n + 1);
    assert_eq!(grades.len(), n);
    assert_eq!(layer_profiles.len(), n);
    let mut z_surf_top = 1000.0;
    let mut cols = Vec::with_capacity(n);
    for x in 0..n {
        let l = lengths[x];
        let w_mean = 0.5 * (edge_widths[x] + edge_widths[x + 1]);
        let w_down = edge_widths[x + 1];
        let g = grades[x];
        let sin_i = g.atan().sin();
        let drop = l * sin_i;
        let z_surf_mid = z_surf_top - 0.5 * drop;
        let depth: f64 = layer_profiles[x].iter().map(|lp| lp.dz).sum();
        let z_bed = z_surf_mid - depth;
        cols.push(Column::new(
            l,
            w_mean,
            w_down,
            g,
            z_bed,
            &layer_profiles[x],
            bed_k_m_h,
            bed_thick_m,
        ));
        z_surf_top -= drop;
    }
    link_columns(&mut cols);
    cols
}

fn hill_area(line: &[Column]) -> f64 {
    line.iter().map(|c| c.area).sum()
}

fn total_water_m3(line: &[Column]) -> f64 {
    line.iter().map(|c| c.total_stock_m3()).sum()
}

fn total_deep_m3(line: &[Column]) -> f64 {
    line.iter().map(|c| c.deep_m3).sum()
}

fn total_return_m3(line: &[Column]) -> f64 {
    line.iter().map(|c| c.return_m3).sum()
}

fn outlet_lateral_m3(line: &[Column]) -> f64 {
    line.last().map_or(0.0, |c| c.outlet_m3)
}

fn max_abs_residual(opening_m3: f64, input_m3: f64, line: &[Column]) -> f64 {
    let closing = total_water_m3(line);
    let out = outlet_lateral_m3(line) + total_deep_m3(line) + total_return_m3(line);
    (opening_m3 + input_m3 - closing - out).abs()
}

/// Troch et al. (2003) §3.2 benchmark: L = 100 m, D = 2 m, k = 1 m/h, f = 0.3,
/// slopes 5% & 30%, uniform, linearly convergent (hillslope b), linearly divergent (hillslope e).
fn run_troch_suite(dir: &Path) {
    let mut out = BufWriter::new(File::create(dir.join("troch.csv")).unwrap());
    writeln!(
        out,
        "scenario,shape,slope_pct,solver,day,rel_storage_top,rel_storage_mid,rel_storage_toe,mean_rel_storage,outflow_mm_d,cum_return_mm,residual_m3"
    )
    .unwrap();

    let n = 50;
    let l_hill = 100.0;
    let ds = l_hill / n as f64;
    let lengths = vec![ds; n];
    let lp_troch = vec![LayerProps::new(0.5, 0.025, 0.175, 1.0, 1.0); 4];
    let profiles = vec![lp_troch; n];

    let shapes: [(&str, f64, f64); 3] = [
        ("uniform", 50.0, 50.0),
        ("convergent_b", 38.2, 5.0),
        ("divergent_e", 5.0, 38.2),
    ];

    for &(shape, w_top, w_bot) in &shapes {
        let edge_widths: Vec<f64> = (0..=n)
            .map(|i| w_top + (w_bot - w_top) * (i as f64 / n as f64))
            .collect();
        for &slope in &[0.05_f64, 0.30] {
            let grades = vec![slope; n];
            for &(scenario, init_frac, rain_mm_d, days) in &[
                ("drainage_20pct", 0.20_f64, 0.0_f64, 15_usize),
                ("drainage_100pct", 1.00, 0.0, 15),
                ("recharge_10mm_d", 0.00, 10.0, 40),
            ] {
                for &(solver_name, cfg) in &[
                    ("kinematic", SolverConfig::d6_kinematic()),
                    ("hsb", SolverConfig::hsb_default()),
                ] {
                    let mut line = build_hillslope(
                        &lengths,
                        &edge_widths,
                        &grades,
                        &profiles,
                        Some(0.0),
                        10.0,
                    );
                    let rate_m_h = rain_mm_d / 1000.0 / 24.0;
                    for c in &mut line {
                        c.set_uniform_mobile_fraction(init_frac);
                        c.set_surface_recharge(rate_m_h);
                    }
                    let area = hill_area(&line);
                    let opening_m3 = total_water_m3(&line);
                    let mut input_m3 = 0.0;
                    let mut ws = Workspace::new(n);

                    let record_days: &[usize] = if days == 15 {
                        &[1, 2, 3, 5, 10, 15]
                    } else {
                        &[1, 2, 5, 15, 40]
                    };

                    for day in 1..=days {
                        let prev_out = outlet_lateral_m3(&line);
                        for _hr in 0..24 {
                            advance_hour(&mut line, 8, cfg, &mut ws);
                            input_m3 += rate_m_h * area;
                        }
                        let day_out_mm = (outlet_lateral_m3(&line) - prev_out) / area * 1000.0;
                        if record_days.contains(&day) {
                            let s_top = line[0].mobile_depth() / line[0].mobile_capacity();
                            let s_mid = line[n / 2].mobile_depth() / line[n / 2].mobile_capacity();
                            let s_toe = line[n - 1].mobile_depth() / line[n - 1].mobile_capacity();
                            let tot_mob: f64 = line.iter().map(|c| c.mobile_depth() * c.area).sum();
                            let tot_cap: f64 =
                                line.iter().map(|c| c.mobile_capacity() * c.area).sum();
                            let mean_s = tot_mob / tot_cap;
                            let ret_mm = total_return_m3(&line) / area * 1000.0;
                            let res = max_abs_residual(opening_m3, input_m3, &line);
                            writeln!(
                                out,
                                "{scenario},{shape},{:.0},{solver_name},{day},{s_top:.6},{s_mid:.6},{s_toe:.6},{mean_s:.6},{day_out_mm:.6},{ret_mm:.6},{res:.3e}",
                                slope * 100.0
                            )
                            .unwrap();
                        }
                    }
                }
            }
        }
    }
}

/// Melody rocky porous soil drying from full saturation across 6 geometries and 5 arms.
fn run_melody_drying_suite(dir: &Path) {
    let mut out = BufWriter::new(File::create(dir.join("drying.csv")).unwrap());
    writeln!(
        out,
        "case,arm,hour,top_l0,mid_l0,toe_l0,mean_l0,toe_l3,mean_rel_storage,cum_lateral_mm,cum_deep_mm,cum_return_mm,residual_m3"
    )
    .unwrap();

    struct CaseSpec {
        name: &'static str,
        lengths: Vec<f64>,
        edge_widths: Vec<f64>,
        grades: Vec<f64>,
        depths_mm: Vec<usize>,
        bed_k_m_h: Option<f64>,
    }

    let cases = vec![
        CaseSpec {
            name: "300m_30pct_equal_restrictive",
            lengths: vec![50.0; 6],
            edge_widths: vec![100.0; 7],
            grades: vec![0.30; 6],
            depths_mm: vec![600; 6],
            bed_k_m_h: Some(0.0018e-3),
        },
        CaseSpec {
            name: "300m_30pct_equal_free",
            lengths: vec![50.0; 6],
            edge_widths: vec![100.0; 7],
            grades: vec![0.30; 6],
            depths_mm: vec![600; 6],
            bed_k_m_h: None,
        },
        CaseSpec {
            name: "300m_05pct_equal_restrictive",
            lengths: vec![50.0; 6],
            edge_widths: vec![100.0; 7],
            grades: vec![0.05; 6],
            depths_mm: vec![600; 6],
            bed_k_m_h: Some(0.0018e-3),
        },
        CaseSpec {
            name: "300m_05pct_converging_restrictive",
            lengths: vec![50.0; 6],
            edge_widths: vec![160.0, 140.0, 120.0, 100.0, 80.0, 60.0, 40.0],
            grades: vec![0.05; 6],
            depths_mm: vec![600; 6],
            bed_k_m_h: Some(0.0018e-3),
        },
        CaseSpec {
            name: "300m_30pct_shallow_downhill",
            lengths: vec![50.0; 6],
            edge_widths: vec![100.0; 7],
            grades: vec![0.30; 6],
            depths_mm: vec![900, 900, 600, 600, 300, 300],
            bed_k_m_h: Some(0.0018e-3),
        },
        CaseSpec {
            name: "60m_05pct_equal_restrictive",
            lengths: vec![10.0; 6],
            edge_widths: vec![100.0; 7],
            grades: vec![0.05; 6],
            depths_mm: vec![600; 6],
            bed_k_m_h: Some(0.0018e-3),
        },
    ];

    let dz_for_depth = |d_mm: usize| -> Vec<f64> {
        match d_mm {
            300 => vec![0.1, 0.1, 0.1],
            600 => vec![0.1, 0.1, 0.2, 0.2],
            900 => vec![0.1, 0.1, 0.2, 0.2, 0.2, 0.1],
            _ => unreachable!(),
        }
    };

    let arms: [(&str, usize, bool, SolverConfig); 5] = [
        ("d6_kinematic", 1, false, SolverConfig::d6_kinematic()),
        ("d6_basal_fix", 1, false, SolverConfig::d6_basal_fix()),
        ("hsb_coarse", 1, false, SolverConfig::hsb_default()),
        ("hsb_fine", 25, false, SolverConfig::hsb_default()),
        ("hsb_rock_cpm", 1, true, SolverConfig::hsb_default()),
    ];

    for case in &cases {
        for &(arm_name, sub, scale_cpm, cfg) in &arms {
            let n_orig = case.lengths.len();
            let n = n_orig * sub;
            let mut lengths = Vec::with_capacity(n);
            let mut edge_widths = Vec::with_capacity(n + 1);
            let mut grades = Vec::with_capacity(n);
            let mut profiles = Vec::with_capacity(n);
            edge_widths.push(case.edge_widths[0]);
            for x in 0..n_orig {
                let w0 = case.edge_widths[x];
                let w1 = case.edge_widths[x + 1];
                let dzs = dz_for_depth(case.depths_mm[x]);
                let lp = melody_layers(&dzs, scale_cpm);
                for k in 0..sub {
                    lengths.push(case.lengths[x] / sub as f64);
                    let f1 = (k + 1) as f64 / sub as f64;
                    edge_widths.push(w0 + (w1 - w0) * f1);
                    grades.push(case.grades[x]);
                    profiles.push(lp.clone());
                }
            }
            let mut line = build_hillslope(
                &lengths,
                &edge_widths,
                &grades,
                &profiles,
                case.bed_k_m_h,
                10.0,
            );
            for c in &mut line {
                c.set_uniform_mobile_fraction(1.0);
                c.set_surface_recharge(0.0);
            }
            let area = hill_area(&line);
            let opening_m3 = total_water_m3(&line);
            let mut ws = Workspace::new(n);

            for hr in 1..=72 {
                advance_hour(&mut line, 8, cfg, &mut ws);
                if matches!(hr, 1 | 2 | 4 | 8 | 12 | 24 | 48 | 72) {
                    let sec_l0 = |sec: usize| -> f64 {
                        let slice = &line[(sec * sub)..((sec + 1) * sub)];
                        let num: f64 = slice
                            .iter()
                            .map(|c| c.layer_mobile_fraction(0) * c.area)
                            .sum();
                        let den: f64 = slice.iter().map(|c| c.area).sum();
                        num / den
                    };
                    let top_l0 = sec_l0(0);
                    let mid_l0 = sec_l0(2);
                    let toe_l0 = sec_l0(5);
                    let mean_l0 = line
                        .iter()
                        .map(|c| c.layer_mobile_fraction(0) * c.area)
                        .sum::<f64>()
                        / area;
                    let toe_l3 = {
                        let slice = &line[(5 * sub)..(6 * sub)];
                        let num: f64 = slice
                            .iter()
                            .map(|c| c.layer_mobile_fraction(c.n - 1) * c.area)
                            .sum();
                        let den: f64 = slice.iter().map(|c| c.area).sum();
                        num / den
                    };
                    let tot_mob: f64 = line.iter().map(|c| c.mobile_depth() * c.area).sum();
                    let tot_cap: f64 = line.iter().map(|c| c.mobile_capacity() * c.area).sum();
                    let mean_rel = tot_mob / tot_cap;
                    let lat_mm = outlet_lateral_m3(&line) / area * 1000.0;
                    let deep_mm = total_deep_m3(&line) / area * 1000.0;
                    let ret_mm = total_return_m3(&line) / area * 1000.0;
                    let res = max_abs_residual(opening_m3, 0.0, &line);
                    writeln!(
                        out,
                        "{},{arm_name},{hr},{top_l0:.6},{mid_l0:.6},{toe_l0:.6},{mean_l0:.6},{toe_l3:.6},{mean_rel:.6},{lat_mm:.6},{deep_mm:.6},{ret_mm:.6},{res:.3e}",
                        case.name
                    )
                    .unwrap();
                }
            }
        }
    }
}

fn run_vertical_overburden_check(dir: &Path) {
    let mut out = BufWriter::new(File::create(dir.join("vertical.csv")).unwrap());
    writeln!(
        out,
        "mode,hour,l0_frac,l1_frac,l2_frac,pan_frac,subsoil_frac,deep_mm,residual_m3"
    )
    .unwrap();

    let mut layers = melody_layers(&[0.1, 0.1, 0.2, 0.1, 0.2], false);
    layers[3].kv_m_h = 0.002;
    for l in &mut layers {
        l.kh_m_h = 0.0;
    }

    for &(mode, v_grad) in &[("unit_gradient", false), ("hydrostatic_overburden", true)] {
        let mut cfg = SolverConfig::d6_basal_fix();
        cfg.vertical_pressure_gradient = v_grad;
        let mut line = build_hillslope(
            &[50.0],
            &[100.0, 100.0],
            &[0.0],
            &[layers.clone()],
            None,
            10.0,
        );
        for i in 0..4 {
            line[0].state[i] = line[0].layers[i].limit;
        }
        line[0].state[4] = line[0].layers[4].guard;
        let area = hill_area(&line);
        let opening_m3 = total_water_m3(&line);
        let mut ws = Workspace::new(1);

        for hr in 1..=24 {
            advance_hour(&mut line, 8, cfg, &mut ws);
            if matches!(hr, 1 | 2 | 4 | 8 | 12 | 24) {
                let c = &line[0];
                let res = max_abs_residual(opening_m3, 0.0, &line);
                writeln!(
                    out,
                    "{mode},{hr},{:.6},{:.6},{:.6},{:.6},{:.6},{:.6},{res:.3e}",
                    c.layer_mobile_fraction(0),
                    c.layer_mobile_fraction(1),
                    c.layer_mobile_fraction(2),
                    c.layer_mobile_fraction(3),
                    c.layer_mobile_fraction(4),
                    total_deep_m3(&line) / area * 1000.0,
                )
                .unwrap();
            }
        }
    }
}

fn run_convergence_suite(dir: &Path) {
    let mut out = BufWriter::new(File::create(dir.join("convergence.csv")).unwrap());
    writeln!(
        out,
        "n_cells,steps_per_h,cfl_diff,cfl_adv,mean_l0_24h,toe_l0_24h,cum_lateral_24h_mm,residual_m3"
    )
    .unwrap();

    let l_hill = 60.0;
    let slope: f64 = 0.05;
    let sin_i = slope.atan().sin();
    let cos_i = slope.atan().cos();
    let lp = melody_layers(&[0.1, 0.1, 0.2, 0.2], false);
    let f_eff = lp[0].drainable_porosity();
    let kh = lp[0].kh_m_h;
    let d_tot = 0.6;
    let cfg = SolverConfig::hsb_default();

    for &(n, steps) in &[
        (6, 8),
        (12, 8),
        (30, 8),
        (60, 1),
        (60, 8),
        (60, 60),
        (120, 8),
        (240, 16),
    ] {
        let ds = l_hill / n as f64;
        let dt = 1.0 / steps as f64;
        let cfl_diff = kh * d_tot * cos_i * dt / (f_eff * ds * ds);
        let cfl_adv = kh * sin_i * dt / (f_eff * ds);

        let lengths = vec![ds; n];
        let edge_widths = vec![100.0; n + 1];
        let grades = vec![slope; n];
        let profiles = vec![lp.clone(); n];
        let mut line = build_hillslope(
            &lengths,
            &edge_widths,
            &grades,
            &profiles,
            Some(0.0018e-3),
            10.0,
        );
        for c in &mut line {
            c.set_uniform_mobile_fraction(1.0);
        }
        let area = hill_area(&line);
        let opening_m3 = total_water_m3(&line);
        let mut ws = Workspace::new(n);

        for _ in 0..24 {
            advance_hour(&mut line, steps, cfg, &mut ws);
        }
        let mean_l0 = line
            .iter()
            .map(|c| c.layer_mobile_fraction(0) * c.area)
            .sum::<f64>()
            / area;
        let toe_l0 = line[n - 1].layer_mobile_fraction(0);
        let lat_mm = outlet_lateral_m3(&line) / area * 1000.0;
        let res = max_abs_residual(opening_m3, 0.0, &line);
        writeln!(
            out,
            "{n},{steps},{cfl_diff:.3},{cfl_adv:.3},{mean_l0:.6},{toe_l0:.6},{lat_mm:.6},{res:.3e}"
        )
        .unwrap();
    }
}

fn run_timing_suite(dir: &Path) {
    let mut out = BufWriter::new(File::create(dir.join("timing.csv")).unwrap());
    writeln!(
        out,
        "n_cells,solver,hours_timed,ns_per_hour,ms_per_year_8760h,residual_m3"
    )
    .unwrap();

    let lp = melody_layers(&[0.1, 0.1, 0.2, 0.2], false);
    for &n in &[6_usize, 60, 150] {
        let ds = 300.0 / n as f64;
        let lengths = vec![ds; n];
        let edge_widths: Vec<f64> = (0..=n)
            .map(|i| 160.0 - 120.0 * (i as f64 / n as f64))
            .collect();
        let grades = vec![0.05; n];
        let profiles = vec![lp.clone(); n];
        let reps = if n == 6 {
            2000
        } else if n == 60 {
            400
        } else {
            150
        };

        for &(name, cfg) in &[
            ("d6_kinematic", SolverConfig::d6_kinematic()),
            ("hsb_semi_implicit", SolverConfig::hsb_default()),
        ] {
            let mut template = build_hillslope(
                &lengths,
                &edge_widths,
                &grades,
                &profiles,
                Some(0.0018e-3),
                10.0,
            );
            for c in &mut template {
                c.set_uniform_mobile_fraction(0.85);
                c.set_surface_recharge(0.005);
            }
            let area = hill_area(&template);
            let opening_m3 = total_water_m3(&template);
            let mut ws = Workspace::new(n);

            let mut check_line = template.clone();
            for _ in 0..24 {
                advance_hour(&mut check_line, 8, cfg, &mut ws);
            }
            let res = max_abs_residual(opening_m3, 0.005 * 24.0 * area, &check_line);

            let mut line = template.clone();
            let start = Instant::now();
            for h in 0..reps {
                if h % 48 == 0 {
                    for (c, t) in line.iter_mut().zip(&template) {
                        c.state = t.state;
                    }
                }
                advance_hour(black_box(&mut line), 8, cfg, &mut ws);
            }
            let elapsed_ns = start.elapsed().as_nanos() as f64;
            let ns_per_hour = elapsed_ns / reps as f64;
            let ms_per_year = ns_per_hour * 8760.0 / 1e6;
            writeln!(
                out,
                "{n},{name},{reps},{ns_per_hour:.1},{ms_per_year:.3},{res:.3e}"
            )
            .unwrap();
        }
    }
}

fn main() {
    let out_dir = env::args().nth(1).unwrap_or_else(|| "out".to_string());
    let dir = Path::new(&out_dir);
    fs::create_dir_all(dir).unwrap();

    run_troch_suite(dir);
    run_melody_drying_suite(dir);
    run_vertical_overburden_check(dir);
    run_convergence_suite(dir);
    run_timing_suite(dir);
    println!("Wrote HSB benchmark tables to {}", dir.display());
}
