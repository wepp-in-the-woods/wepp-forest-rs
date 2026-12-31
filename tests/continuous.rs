//! Check hourly P1 stocks at WAT precision (0.01 mm).
use std::process::Command;

#[test]
fn carries_snow_and_soil_across_years_from_run_control() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let source = std::path::Path::new("examples/delicate-game");
    for name in ["p1.man", "p1.sol", "p1.slp", "p1.cli", "pmetpara.txt"] {
        std::fs::copy(source.join(name), dir.join(name)).unwrap();
    }
    let deck = dir.join("p1.run.toml");
    let base = std::fs::read_to_string(source.join("p1.run.toml")).unwrap();
    for legacy in [true, false] {
        let text = if legacy {
            base.replace("[inputs]", "[inputs]\nhourly_temperature='legacy_hrtmp'")
        } else {
            base.clone()
        };
        std::fs::write(&deck, text).unwrap();
        let output = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
            .arg("run")
            .arg(&deck)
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
                0 => Some((4.30, 70.86)),
                // Stocks after placing winter precipitation in the receiving hours.
                364 if !legacy => Some((7.26, 16.14)),
                365 if !legacy => Some((10.26, 15.90)),
                729 if !legacy => Some((2.30, 17.03)),
                730 if !legacy => Some((2.30, 16.44)),
                1094 if !legacy => Some((0.07, 20.12)),
                364 => Some((6.87, 15.80)),
                365 => Some((9.87, 15.59)),
                729 => Some((2.30, 17.05)),
                730 => Some((2.30, 16.46)),
                1094 => Some((0., 20.27)),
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
}

#[test]
fn scheduled_element_precipitation_matches_forest_rain_partition() {
    let dir = tempfile::tempdir().unwrap();
    let src = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("examples/delicate-game");
    for name in ["p1.man", "p1.sol", "p1.slp", "p1.cli", "pmetpara.txt"] {
        std::fs::copy(src.join(name), dir.path().join(name)).unwrap();
    }
    let deck = dir.path().join("element.toml");
    let base = std::fs::read_to_string(src.join("p1.run.toml")).unwrap();
    std::fs::write(&deck, format!("{base}\ncsv_view = 'element'")).unwrap();
    let output = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .arg("run")
        .arg(deck)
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

#[test]
fn established_perennial_consolidates_before_the_first_storm() {
    use std::{env, fs, path::Path, time::SystemTime};

    // Start the existing perennial deck with loose surface soil and a warm
    // storm. Forest with initialized live canopy prints the reference depths in H1.element.dat.
    let example = Path::new(env!("CARGO_MANIFEST_DIR")).join("examples/delicate-game");
    let nonce = SystemTime::now()
        .duration_since(SystemTime::UNIX_EPOCH)
        .unwrap()
        .as_nanos();
    let deck = env::temp_dir().join(format!("wepp-perennial-{}-{nonce}", std::process::id()));
    fs::create_dir(&deck).unwrap();
    for name in [
        "p1.run.toml",
        "p1.sol",
        "p1.slp",
        "pmetpara.txt",
        "snow.txt",
        "wepp_ui.txt",
    ] {
        fs::copy(example.join(name), deck.join(name)).unwrap();
    }
    let management = fs::read_to_string(example.join("p1.man"))
        .unwrap()
        .replace("1.50000 0.75000 330", "0.90000 0.75000 0")
        .replace("400.00000 0.04000", "0.00000 0.04000");
    fs::write(deck.join("p1.man"), management).unwrap();
    let climate = fs::read_to_string(example.join("p1.cli"))
        .unwrap()
        .replacen(
            " 4.3  6.13 0.00   1.01  -1.4 -14.6",
            "80.0  1.30 0.10   3.10  15.0   8.0",
            1,
        );
    fs::write(deck.join("p1.cli"), climate).unwrap();
    let output = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .arg("run")
        .arg(deck.join("p1.run.toml"))
        .output()
        .unwrap();
    // Explicit daily mode must restore the IRS peak despite the old sentinel.
    let file = deck.join("p1.run.toml");
    fs::write(
        &file,
        fs::read_to_string(&file)
            .unwrap()
            .replace("hourly", "daily"),
    )
    .unwrap();
    let daily = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .arg("run")
        .arg(deck.join("p1.run.toml"))
        .output()
        .unwrap();
    fs::remove_dir_all(deck).unwrap();
    assert!(daily.status.success());
    let control = String::from_utf8(daily.stdout).unwrap();
    let first: Vec<_> = control.lines().nth(1).unwrap().split(',').collect();
    let daily_peak: f32 = first[18].parse().unwrap();
    assert!((daily_peak - 81.420).abs() < 0.0005);
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    let csv = String::from_utf8(output.stdout).unwrap();
    let row: Vec<_> = csv.lines().nth(1).unwrap().split(',').collect();
    assert_eq!(&row[..4], &["1", "1", "1", "80"]);
    let runoff: f32 = row[4].parse().unwrap();
    let peak: f32 = row[18].parse().unwrap();
    assert!((runoff - 31.425).abs() < 0.0005, "runoff {runoff} mm");
    // The 1.30 hour storm spans two bins, with most excess in the first.
    assert!((runoff / 2. ..=runoff).contains(&peak));
    assert!(csv.lines().next().unwrap().ends_with(",peak_5min_mm_h"));
    assert!(!control.lines().next().unwrap().contains("peak_5min_mm_h"));
    let revised: f64 = row.last().unwrap().parse().unwrap();
    // A 300 s mean of direct water cannot exceed delivery of the entire event.
    assert!(revised > f64::from(peak) && revised <= f64::from(runoff) * 12.);
    assert!((peak - 31.406).abs() < 0.0005, "peak {peak} mm/h");
}

#[test]
fn forcing_validation_ends_with_the_requested_calendar_year() {
    use std::{env, fs, path::Path};
    let example = Path::new(env!("CARGO_MANIFEST_DIR")).join("examples/delicate-game");
    let deck = env::temp_dir().join(format!("wepp-forcing-{}", std::process::id()));
    fs::create_dir(&deck).unwrap();
    for name in [
        "p1.sol",
        "p1.man",
        "p1.slp",
        "pmetpara.txt",
        "snow.txt",
        "wepp_ui.txt",
    ] {
        fs::copy(example.join(name), deck.join(name)).unwrap();
    }
    let climate = fs::read_to_string(example.join("p1.cli")).unwrap();
    fs::write(
        deck.join("p1.cli"),
        climate.replace("189. -11.3", "189. NaN"),
    )
    .unwrap();
    let control = fs::read_to_string(example.join("p1.run.toml")).unwrap();
    let run = |years| {
        let path = deck.join("p1.run.toml");
        fs::write(
            &path,
            control.replace("years = 3", &format!("years = {years}")),
        )
        .unwrap();
        Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
            .arg("run")
            .arg(path)
            .output()
            .unwrap()
    };
    let short = run(2);
    let full = run(3);
    fs::remove_dir_all(deck).unwrap();
    assert!(
        short.status.success(),
        "{}",
        String::from_utf8_lossy(&short.stderr)
    );
    assert_eq!(short.stdout.iter().filter(|&&b| b == b'\n').count(), 731);
    assert!(!full.status.success());
    assert!(String::from_utf8_lossy(&full.stderr).contains("tdpt=NaN"));
}

#[test]
fn smoothed_reports_reversed_daily_bounds_before_simulation() {
    let tmp = tempfile::tempdir().unwrap();
    let path = tmp.path().join("mccall.run.toml");
    let deck = include_str!("fixtures/run-files/mccall.run.toml")
        .replace("hourly_temperature = \"legacy_hrtmp\"", "")
        .replace("../../../", concat!(env!("CARGO_MANIFEST_DIR"), "/"));
    std::fs::write(&path, deck).unwrap();
    let output = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .arg("run")
        .arg(path)
        .output()
        .unwrap();
    assert!(!output.status.success());
    let message = String::from_utf8(output.stderr).unwrap();
    assert!(
        message.contains("1-12-03: Tmin -1.3 C exceeds Tmax -1.4 C"),
        "{message}"
    );
}

#[test]
fn mccall_bare_ground_snow_releases_the_storm_only_once() {
    let deck = concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/tests/fixtures/run-files/mccall.run.toml"
    );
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
    let mut opening = 0.;
    let mut days = 0;
    let mut delivered = 0.;
    for line in csv.lines().skip(1) {
        let (water, peak) = line.rsplit_once(',').unwrap();
        let r: Vec<f64> = water.split(',').map(|v| v.parse().unwrap()).collect();
        if r[1] == 2. && r[2] == 130. {
            // Snowmelt has no reconstructed rainfall crest.
            assert_eq!(r[3], 0.);
            assert!(r[8] > 0. && opening > r[5]);
            assert!(r[18] > 0.);
            assert_eq!(peak, "");
        }
        if r[1] == 4. && (r[2] == 143. || r[2] == 144.) {
            let (p, closing, liquid) = (r[3], r[5], r[8]);
            // Eight of nine wet slots precede midnight. Retain the
            // single-release check at WAT precision (0.01 mm).
            let (expected_p, expected_liquid, expected_swe) = if days == 0 {
                assert_eq!(opening, 0.);
                (28.70 * 8. / 9., 3.27, 22.24)
            } else {
                (28.70 / 9., 25.43, 0.)
            };
            assert!((p - expected_p).abs() <= 3. * f64::from(f32::EPSILON) * p);
            delivered += liquid;
            assert!((liquid - expected_liquid).abs() <= 0.005, "{line}");
            assert!((closing - expected_swe).abs() <= 0.005, "{line}");
            let roundoff = 24. * f64::from(f32::EPSILON) * (p + opening);
            assert!((p + opening - liquid - closing).abs() <= roundoff, "{line}");
            days += 1;
        }
        opening = r[5];
    }
    assert_eq!(days, 2);
    assert!((delivered - 28.70).abs() <= 0.005);
}
