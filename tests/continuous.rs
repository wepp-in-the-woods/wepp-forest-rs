//! Pinned P1 WAT rounds snow, lateral flow and full-profile water to 0.01 mm.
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
            0 => Some((4.30, 70.99)),
            364 => Some((5.77, 16.05)),
            365 => Some((8.77, 15.82)),
            729 => Some((2.30, 17.32)),
            730 => Some((2.30, 16.68)),
            1094 => Some((0., 18.73)),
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
