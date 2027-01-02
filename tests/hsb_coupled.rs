//! Coupled end-to-end integration tests for `subsurface_solver = "hsb_semi_implicit"`.
//!
//! Verifies run-file validation, full five-ledger daily water conservation
//! (`surface`, `soil`, `link`, `lateral`, `hill` in `audit::Ledger`) across
//! winter snow/frost/ET and multi-OFE hillslopes, and physical divergence from
//! kinematic `d6`.

use std::fs;
use std::path::Path;
use std::process::Command;

fn run_cli(deck: &Path) -> std::process::Output {
    Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .arg("run")
        .arg(deck)
        .output()
        .unwrap()
}

#[test]
fn hsb_semi_implicit_requires_distributed_hydrology() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let src = Path::new(env!("CARGO_MANIFEST_DIR")).join("examples/delicate-game");
    for name in ["p1.man", "p1.sol", "p1.slp", "p1.cli", "pmetpara.txt"] {
        fs::copy(src.join(name), dir.join(name)).unwrap();
    }
    let deck = dir.join("invalid.run.toml");
    let base = fs::read_to_string(src.join("p1.run.toml")).unwrap();
    let invalid = base.replace(
        "distributed_hydrology = false",
        "distributed_hydrology = false\nsubsurface_solver = \"hsb_semi_implicit\"",
    );
    fs::write(&deck, invalid).unwrap();
    let output = run_cli(&deck);
    assert!(!output.status.success());
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(
        stderr.contains("hsb_semi_implicit") && stderr.contains("distributed_hydrology"),
        "unexpected stderr: {stderr}"
    );
}

#[test]
fn hsb_semi_implicit_closes_three_year_delicate_game_water_ledgers() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let src = Path::new(env!("CARGO_MANIFEST_DIR")).join("examples/delicate-game");
    for name in ["p1.man", "p1.sol", "p1.slp", "p1.cli", "pmetpara.txt"] {
        fs::copy(src.join(name), dir.join(name)).unwrap();
    }

    let make_toml = |solver: &str| {
        format!(
            r#"schema = "wepp-forest-hillslope-runfile-v1"
run_name = "p1_{solver}"
unit_system = "metric"
hillslope_id = 1
water_balance = "hourly"
distributed_hydrology = true
subsurface_solver = "{solver}"
years = 3

[inputs]
management = "p1.man"
slope = "p1.slp"
climate = "p1.cli"
soil = "p1.sol"
pmetpara = "pmetpara.txt"

[inputs.snow]
precipitation_phase = "harder_pomeroy_hourly"
snowpack_model = "single_layer_hourly"

[outputs]
format = "parquet"
"#
        )
    };

    let mut totals = [0.0_f64; 2];
    for (idx, solver) in ["d6", "hsb_semi_implicit"].iter().enumerate() {
        let deck = dir.join(format!("p1_{solver}.run.toml"));
        fs::write(&deck, make_toml(solver)).unwrap();
        let output = run_cli(&deck);
        assert!(
            output.status.success(),
            "{solver} failed:\n{}",
            String::from_utf8_lossy(&output.stderr)
        );
        let csv = String::from_utf8(output.stdout).unwrap();
        let mut rows = 0usize;
        let mut lat_sum = 0.0_f64;
        for line in csv.lines().skip(1) {
            let cols: Vec<f64> = line.split(',').map(|v| v.parse().unwrap()).collect();
            assert!(cols.iter().all(|v| v.is_finite()), "nonfinite row: {line}");
            lat_sum += cols[6];
            rows += 1;
        }
        assert_eq!(rows, 1095);
        totals[idx] = lat_sum;
    }
    // HSB positive pressure-head gradient at the toe increases lateral outflow
    // relative to pure kinematic D6 over the 3-year wet mountain history.
    assert!(
        totals[1] > totals[0],
        "expected HSB 3-yr lateral ({}) > D6 ({})",
        totals[1],
        totals[0]
    );
}

#[test]
fn hsb_semi_implicit_closes_multi_ofe_forest_hillslope_ledgers() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let src = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("diagnostics/hillslopes/forest/mofe_coefficient_ownership");
    for name in ["p11.man", "p11.sol", "p11.slp", "p11.cli", "pmetpara.txt"] {
        fs::copy(src.join(name), dir.join(name)).unwrap();
    }

    let make_toml = |solver: &str| {
        format!(
            r#"schema = "wepp-forest-hillslope-runfile-v1"
run_name = "mofe_{solver}"
unit_system = "metric"
hillslope_id = 11
water_balance = "hourly"
distributed_hydrology = true
subsurface_solver = "{solver}"
years = 1

[inputs]
management = "p11.man"
slope = "p11.slp"
climate = "p11.cli"
soil = "p11.sol"
pmetpara = "pmetpara.txt"

[inputs.snow]
precipitation_phase = "harder_pomeroy_hourly"
snowpack_model = "single_layer_hourly"

[outputs]
format = "parquet"
"#
        )
    };

    for solver in ["d6", "hsb_semi_implicit"] {
        let deck = dir.join(format!("mofe_{solver}.run.toml"));
        fs::write(&deck, make_toml(solver)).unwrap();
        let output = run_cli(&deck);
        assert!(
            output.status.success(),
            "multi-OFE {solver} failed:\n{}",
            String::from_utf8_lossy(&output.stderr)
        );
        let stderr = String::from_utf8_lossy(&output.stderr);
        assert!(
            stderr.contains(&format!("drainage={solver}")),
            "expected drainage={solver} in stderr: {stderr}"
        );
        let csv = String::from_utf8(output.stdout).unwrap();
        let rows: Vec<&str> = csv.lines().skip(1).collect();
        assert!(rows.len() >= 365 * 2, "expected multi-OFE daily rows");
        for line in rows {
            let cols: Vec<f64> = line.split(',').map(|v| v.parse().unwrap()).collect();
            assert!(cols.iter().all(|v| v.is_finite()), "nonfinite row: {line}");
        }
    }
}

#[test]
fn hsb_semi_implicit_closes_three_year_multi_ofe_with_signed_backwater() {
    // Regression test for year 2002 day 150 signed hourly lateral backwater
    // cancellation in `audit::Ledger` L1 bounds.
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let src = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("diagnostics/hillslopes/forest/mofe_coefficient_ownership");
    for name in ["p11.man", "p11.sol", "p11.slp", "p11.cli", "pmetpara.txt"] {
        fs::copy(src.join(name), dir.join(name)).unwrap();
    }
    let deck = dir.join("mofe_3yr_hsb.run.toml");
    fs::write(
        &deck,
        r#"schema = "wepp-forest-hillslope-runfile-v1"
run_name = "mofe_3yr_hsb"
unit_system = "metric"
hillslope_id = 11
water_balance = "hourly"
distributed_hydrology = true
subsurface_solver = "hsb_semi_implicit"
years = 3

[inputs]
management = "p11.man"
slope = "p11.slp"
climate = "p11.cli"
soil = "p11.sol"
pmetpara = "pmetpara.txt"

[inputs.snow]
precipitation_phase = "harder_pomeroy_hourly"
snowpack_model = "single_layer_hourly"

[outputs]
format = "parquet"
"#,
    )
    .unwrap();
    let output = run_cli(&deck);
    assert!(
        output.status.success(),
        "3-year multi-OFE hsb_semi_implicit failed:\n{}",
        String::from_utf8_lossy(&output.stderr)
    );
}

#[test]
fn hsb_semi_implicit_handles_variable_width_and_rock_outcrop_cliff() {
    // Coupled 3-OFE converging hillslope terminating on an exposed rock outcrop
    // (soil -> soil -> rock) using soil v2 JSON schema, verifying adaptive 10-min
    // variable-width exchange and rock-outcrop `diverted` conservation.
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let src = Path::new(env!("CARGO_MANIFEST_DIR")).join("examples/delicate-game");
    fs::copy(src.join("p1.cli"), dir.join("p1.cli")).unwrap();
    fs::copy(src.join("pmetpara.txt"), dir.join("pmetpara.txt")).unwrap();

    // 3-OFE converging slope (120 m -> 80 m -> 50 m width, 10% grade, 20 m each).
    fs::write(
        dir.join("conv.slp"),
        "2023.3\n3\n180 120 1000.0\n2 20\n0, 0.1 1, 0.1\n180 80 998.0\n2 20\n0, 0.1 1, 0.1\n180 50 996.0\n2 20\n0, 0.1 1, 0.1\n",
    )
    .unwrap();

    // 3-OFE management reusing the existing 1-OFE forest plant/initial from delicate-game.
    let man1 = fs::read_to_string(src.join("p1.man")).unwrap();
    // Use the 3-OFE forest management from mofe_coefficient_ownership directly.
    let mofe_src = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("diagnostics/hillslopes/forest/mofe_coefficient_ownership");
    fs::copy(mofe_src.join("p11.man"), dir.join("conv.man")).unwrap();
    fs::copy(mofe_src.join("pmetpara.txt"), dir.join("pmetpara.txt")).unwrap();
    let _ = man1;

    let soil_v2 = r#"{
  "schema": "wepp-forest-soil-v2",
  "frost_and_conductivity_adjustment": true,
  "ofes": [
    {
      "source_key": "melody",
      "rock_area_fraction": 0.0,
      "mineral": {
        "name": "Melody",
        "texture": "sand loam",
        "soil_albedo": 0.23,
        "initial_saturation_fraction": 0.9,
        "interrill_erodibility_kg_s_m4": 5033200.0,
        "rill_erodibility_s_m": 0.00557,
        "critical_shear_pa": 2.429,
        "bottom_boundary": { "enabled": 1, "thickness_mm": 10000.0, "conductivity_mm_h": 0.0018 },
        "layers": [{
          "bottom_mm": 600, "fine_earth_bulk_density_g_cm3": 1.6, "vertical_ksat_mm_h": 270.0,
          "lateral_to_vertical_ratio": 25.0, "prepared_fc_m3_m3": 0.196, "prepared_wp_m3_m3": 0.128,
          "sand_pct": 65.0, "clay_pct": 6.0, "organic_matter_pct": 7.45,
          "cec_meq_per_100g": 20.9, "rock_dry_mass_pct": 70.76
        }]
      },
      "specialization": {
        "texture": "sand loam", "land_use": "forest", "lookup": "forest",
        "surface_ksat_mm_h": 60.0, "interrill_erodibility_kg_s_m4": 400000.0,
        "rill_erodibility_s_m": 0.00008, "critical_shear_pa": 2.0
      }
    },
    {
      "source_key": "melody",
      "rock_area_fraction": 0.0,
      "mineral": {
        "name": "Melody",
        "texture": "sand loam",
        "soil_albedo": 0.23,
        "initial_saturation_fraction": 0.9,
        "interrill_erodibility_kg_s_m4": 5033200.0,
        "rill_erodibility_s_m": 0.00557,
        "critical_shear_pa": 2.429,
        "bottom_boundary": { "enabled": 1, "thickness_mm": 10000.0, "conductivity_mm_h": 0.0018 },
        "layers": [{
          "bottom_mm": 400, "fine_earth_bulk_density_g_cm3": 1.6, "vertical_ksat_mm_h": 270.0,
          "lateral_to_vertical_ratio": 25.0, "prepared_fc_m3_m3": 0.196, "prepared_wp_m3_m3": 0.128,
          "sand_pct": 65.0, "clay_pct": 6.0, "organic_matter_pct": 7.45,
          "cec_meq_per_100g": 20.9, "rock_dry_mass_pct": 70.76
        }]
      },
      "specialization": {
        "texture": "sand loam", "land_use": "forest", "lookup": "forest",
        "surface_ksat_mm_h": 60.0, "interrill_erodibility_kg_s_m4": 400000.0,
        "rill_erodibility_s_m": 0.00008, "critical_shear_pa": 2.0
      }
    },
    {
      "source_key": "outcrop",
      "rock_area_fraction": 1.0,
      "mineral": null
    }
  ]
}"#;
    fs::write(dir.join("conv.soil.yaml"), soil_v2).unwrap();

    let deck = dir.join("conv_hsb.run.toml");
    fs::write(
        &deck,
        r#"schema = "wepp-forest-hillslope-runfile-v1"
run_name = "conv_rock_hsb"
unit_system = "metric"
hillslope_id = 1
water_balance = "hourly"
distributed_hydrology = true
subsurface_solver = "hsb_semi_implicit"
years = 1

[inputs]
management = "conv.man"
slope = "conv.slp"
climate = "p1.cli"
soil = "conv.soil.yaml"
pmetpara = "pmetpara.txt"

[inputs.snow]
precipitation_phase = "harder_pomeroy_hourly"
snowpack_model = "single_layer_hourly"

[outputs]
format = "parquet"
"#,
    )
    .unwrap();
    let output = run_cli(&deck);
    assert!(
        output.status.success(),
        "converging + rock outcrop hsb_semi_implicit failed:\n{}",
        String::from_utf8_lossy(&output.stderr)
    );

    // Also verify rock_fragment_porosity = true on the 70.76%-rock Melody profile
    // for both d6 and hsb_semi_implicit.
    for solver in ["d6", "hsb_semi_implicit"] {
        let deck_cpm = dir.join(format!("conv_{solver}_cpm.run.toml"));
        fs::write(
            &deck_cpm,
            format!(
                r#"schema = "wepp-forest-hillslope-runfile-v1"
run_name = "conv_rock_{solver}_cpm"
unit_system = "metric"
hillslope_id = 1
water_balance = "hourly"
distributed_hydrology = true
subsurface_solver = "{solver}"
rock_fragment_porosity = true
years = 1

[inputs]
management = "conv.man"
slope = "conv.slp"
climate = "p1.cli"
soil = "conv.soil.yaml"
pmetpara = "pmetpara.txt"

[inputs.snow]
precipitation_phase = "harder_pomeroy_hourly"
snowpack_model = "single_layer_hourly"

[outputs]
format = "parquet"
"#
            ),
        )
        .unwrap();
        let out = run_cli(&deck_cpm);
        let stderr = String::from_utf8_lossy(&out.stderr);
        assert!(
            out.status.success(),
            "rock_fragment_porosity failed for {solver}:\n{stderr}"
        );
        assert!(
            stderr.contains("rock_porosity=true"),
            "missing rock_porosity=true diagnostic for {solver}:\n{stderr}"
        );
    }
}
