//! P1 WAT with the corrected Forest MELT wind exponent prints snow and soil to 0.01 mm.
use std::process::Command;

#[test]
fn carries_snow_and_soil_across_years_from_run_control() {
    let deck = concat!(env!("CARGO_MANIFEST_DIR"), "/examples/delicate-game/p1.run");
    let output = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .args(["run", deck])
        .output()
        .unwrap();
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    let csv = String::from_utf8(output.stdout).unwrap();
    let mut rows = 0;
    for (i, line) in csv.lines().skip(1).enumerate() {
        let r: Vec<f64> = line.split(',').map(|v| v.parse().unwrap()).collect();
        assert!(r.iter().all(|v| v.is_finite()));
        assert_eq!(&r[..3], &[1., (i / 365 + 1) as f64, (i % 365 + 1) as f64]);
        assert_eq!(r[4], 0.);
        let stocks = match i {
            0 => Some((4.30, 71.02)),
            364 => Some((4.46, 17.16)),
            365 => Some((7.46, 16.82)),
            729 => Some((2.30, 17.26)),
            730 => Some((2.30, 16.63)),
            1094 => Some((0., 17.96)),
            _ => None,
        };
        if let Some((snow, soil)) = stocks {
            assert!(
                (r[5] - snow).abs() <= 0.00501 && (r[7] - soil).abs() <= 0.00501,
                "{line}"
            );
        }
        rows += 1;
    }
    assert_eq!(rows, 1095);
}

#[test]
fn scheduled_element_precipitation_matches_forest_rain_partition() {
    let deck = concat!(env!("CARGO_MANIFEST_DIR"), "/examples/delicate-game/p1.run");
    let output = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .args(["run", deck, "--output", "element"])
        .output()
        .unwrap();
    assert!(output.status.success());
    let csv = String::from_utf8(output.stdout).unwrap();
    // Forest's P1 ELEMENT prints no rain for the 4.3 mm snowfall on Jan 1
    // and all 0.3 mm of rain on June 1 of simulation year 1.
    for (julian, expected) in [(1, 0.), (152, 0.3)] {
        let prefix = format!("1,1,{julian},");
        let row = csv.lines().find(|row| row.starts_with(&prefix)).unwrap();
        let precip: f32 = row.split(',').nth(3).unwrap().parse().unwrap();
        assert_eq!(precip, expected);
    }
}
