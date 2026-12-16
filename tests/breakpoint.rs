//! Validate the complete climate before exposing any day to a consumer.
use openwepp_input_contract::parsers::climate::{
    ClimateParseError, CompatibilityOptions, ParserMode, parse_climate_from_str,
};
use std::{fs, process::Command};

const CLIMATE: &str = include_str!("fixtures/climate/midnight.cli");

fn with_last_point(point: &str) -> String {
    format!(
        "{}{point}\n",
        CLIMATE.trim_end().strip_suffix("1 5.6").unwrap()
    )
}

#[test]
fn time_must_advance_even_during_a_dry_gap() {
    let legacy = CompatibilityOptions {
        allow_legacy_zero_drain_non_positive_dtime: true,
        ..Default::default()
    };
    for mode in [
        ParserMode::Strict,
        ParserMode::Compatibility(Default::default()),
        ParserMode::Compatibility(legacy),
    ] {
        for time in [0.75, 0.25] {
            for depth in [3.6, 5.6] {
                let input = with_last_point(&format!("{time} {depth}"));
                assert!(
                    matches!(
                        parse_climate_from_str(&input, mode),
                        Err(ClimateParseError::BreakpointTimeMonotonicity {
                            line: 23, previous: 0.75, current
                        }) if current == time
                    ),
                    "{mode:?} at {time} h and {depth} mm"
                );
            }
        }
    }
}

#[test]
fn cli_rejects_late_bad_points_before_writing_any_rows() {
    let dir = tempfile::tempdir().unwrap();
    fs::write(
        dir.path().join("p1.run.toml"),
        include_str!("../examples/run-files/p1.run.toml"),
    )
    .unwrap();
    for point in ["0.75 3.6", "0.25 3.6", "0.75 5.6", "0.25 5.6"] {
        fs::write(dir.path().join("p1.cli"), with_last_point(point)).unwrap();
        for args in [["forcing", "p1.cli"], ["run", "p1.run.toml"]] {
            let output = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
                .current_dir(dir.path())
                .args(args)
                .output()
                .unwrap();
            let error = String::from_utf8_lossy(&output.stderr);
            assert!(!output.status.success() && output.stdout.is_empty());
            assert!(
                error.contains("line 23")
                    && error.contains("strictly increasing")
                    && error.contains("previous=0.75")
                    && error.contains(&format!("current={}", point.split_once(' ').unwrap().0)),
                "{error}"
            );
        }
    }
}

#[test]
fn midnight_resets_the_clock_and_a_dry_gap_counts_toward_duration() {
    let output = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .args(["forcing", "tests/fixtures/climate/midnight.cli"])
        .output()
        .unwrap();
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    let csv = String::from_utf8(output.stdout).unwrap();
    let days: Vec<_> = csv
        .lines()
        .skip(1)
        .map(|line| {
            let fields: Vec<_> = line.split(',').collect();
            (fields[2], fields[3].parse::<f64>().unwrap(), fields[4])
        })
        .collect();
    assert_eq!(
        days,
        [("1", 3.6 * 0.001, "1800"), ("2", 5.6 * 0.001, "3600")]
    );
}

#[test]
fn compare_input_hours_and_cumulative_mm_without_rounding() {
    let parse = |time: f64, depth: f64| {
        parse_climate_from_str(
            &with_last_point(&format!("{time} {depth}")),
            ParserMode::Strict,
        )
    };
    assert!(matches!(
        parse(0.75_f64.next_down(), 3.6),
        Err(ClimateParseError::BreakpointTimeMonotonicity { .. })
    ));
    assert!(parse(0.75_f64.next_up(), 3.6).is_ok());
    assert!(matches!(
        parse(1., 3.6_f64.next_down()),
        Err(ClimateParseError::BreakpointMonotonicity { .. })
    ));
    assert!(parse(1., 3.6_f64.next_up()).is_ok());
    for invalid in [f64::NAN, f64::INFINITY, f64::NEG_INFINITY] {
        assert!(parse(1., invalid).is_err());
        assert!(parse(invalid, 3.6).is_err());
    }
}

#[test]
fn initial_depth_has_no_interval_for_delivery() {
    let input = CLIMATE.replace("23.5 0", "23.5 1");
    assert!(matches!(
        parse_climate_from_str(&input, ParserMode::Strict),
        Err(ClimateParseError::InvariantViolation { line: 17, .. })
    ));
}
