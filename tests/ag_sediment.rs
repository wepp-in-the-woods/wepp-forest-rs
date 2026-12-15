//! End-to-end check against single-OFE Forest ASCII pass records.
//! Staging instructions in docs/work-packages/20261212_sediment_delivery.
use openwepp_input_contract::parsers::hbp::{self, HbpLatestEventState, HbpParseOptions};
use std::{collections::BTreeMap, fs, path::PathBuf, process::Command};

#[test]
#[ignore = "requires the paired agricultural replay in WEPP_AG_PAIRED"]
fn cropland_pass_class_delivery() {
    let root = PathBuf::from(std::env::var_os("WEPP_AG_PAIRED").unwrap());
    let mut counts = (0, 0, 0);
    for entry in fs::read_dir(root).unwrap() {
        let case = entry.unwrap().path();
        if case.ends_with("future") {
            continue; // Paired roughness control, outside the 25 schedules.
        }
        let pass = case.join("output/H2.hbp");
        let native = fs::read_to_string(&pass).unwrap();
        let mut lines = native.lines();
        let mut events = BTreeMap::new();
        while let Some(line) = lines.next() {
            let row: Vec<_> = line.split_whitespace().collect();
            if row.first() != Some(&"EVENT") {
                continue;
            }
            let key = (
                row[1].parse::<i32>().unwrap(),
                row[2].parse::<u16>().unwrap(),
            );
            // Five concentrations and five flow shares wrap after share three.
            let values: Vec<f64> = row[15..]
                .iter()
                .copied()
                .chain(lines.next().unwrap().split_whitespace().take(2))
                .map(|x| x.parse().unwrap())
                .collect();
            assert_eq!(values.len(), 10);
            assert!(events.insert(key, values).is_none());
        }
        let control = Command::new("python3")
            .args(["-c", "from convert_run import stage_control; import sys; print(stage_control(sys.argv[1]))"])
            .env("PYTHONPATH", concat!(env!("CARGO_MANIFEST_DIR"), "/tools"))
            .arg(case.join("runs/p2.run")).output().unwrap();
        assert!(
            control.status.success(),
            "{}",
            String::from_utf8_lossy(&control.stderr)
        );
        let output = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
            .arg("write-pass")
            .arg(String::from_utf8(control.stdout).unwrap().trim())
            .arg("2")
            .output()
            .unwrap();
        assert!(
            output.status.success(),
            "{}",
            String::from_utf8_lossy(&output.stderr)
        );
        counts.0 += 1;
        hbp::visit_hbp_days(
            &output.stdout,
            &pass,
            HbpParseOptions {
                expected_hillslope_id: Some(2),
            },
            |record| {
                let HbpLatestEventState::EventPayload(e) = record else {
                    return;
                };
                let date = (e.calendar_year, e.julian_day);
                let expected = events.remove(&date).unwrap();
                counts.1 += 1;
                let concentrations = &e.sediment_concentration_kg_m3;
                let fractions = &e.particle_flow_fraction;
                let total: f64 = concentrations.iter().sum();
                if total == 0. && expected[..5].iter().all(|&c| c == 0.) {
                    return;
                }
                counts.2 += 1;
                assert!(total > 0.);
                assert!((fractions.iter().sum::<f64>() - 1.).abs() < 1e-10);
                for i in 0..5 {
                    assert!((concentrations[i] / total - fractions[i]).abs() < 1e-10);
                    for (actual, reference) in [
                        (fractions[i], expected[5 + i]),
                        (concentrations[i], expected[i]),
                    ] {
                        // Forest writes five significant digits on this corpus.
                        let half_unit = 0.5 * 10f64.powf(reference.log10().floor() - 4.);
                        assert!(
                            (actual - reference).abs() <= half_unit + 1e-7,
                            "{case:?} {date:?} class {}: Rust {actual}, Forest {reference}",
                            i + 1
                        );
                    }
                }
            },
        )
        .unwrap();
        assert!(events.is_empty(), "{case:?}");
    }
    assert_eq!(counts, (25, 157, 2));
}
