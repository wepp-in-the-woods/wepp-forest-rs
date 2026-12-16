//! MR-01 / MR-19. Run the whole calendar with fixed, snow-free weather.
//! Compare a storm assigned to its start with independent dated observations.
use std::{fmt::Write, fs, path::Path, process::Command};

const MIDNIGHT: &str = include_str!("fixtures/climate/midnight.cli");
const STORM: &str = r#"
[[inputs.rain_events]]
start_day = 1
start_s = 84600
duration_s = 3600
depth_mm = 7.2

[[inputs.rain_events]]
start_day = 2
start_s = 2700
duration_s = 900
depth_mm = 2
"#;

fn deck(dir: &Path, connected: bool, observations: bool) -> String {
    let root = Path::new(env!("CARGO_MANIFEST_DIR"));
    let (src, year, years, length) = if connected {
        (
            root.join("diagnostics/hillslopes/cloud/si/single-input-acceptance-20260925/wepp/runs"),
            2020,
            2,
            731,
        )
    } else {
        (root.join("examples/delicate-game"), 1, 1, 365)
    };
    for ext in ["man", "sol", "slp"] {
        let name = format!("p1.{ext}");
        fs::copy(src.join(&name), dir.join(&name)).unwrap();
    }
    let mut run = format!(
        r#"schema = "wepp-forest-hillslope-runfile-v1"
run_name = "MR-01"
unit_system = "metric"
hillslope_id = 1
years = {years}
water_balance = "hourly"
[inputs]
management = "p1.man"
slope = "p1.slp"
soil = "p1.sol"
climate = "p1.cli"
"#
    );
    if connected {
        // 10 m width and unequal lengths make runon depth differ from export depth.
        fs::write(
            dir.join("p1.slp"),
            "97.5\n2\n180 10.0\n2 20.0\n0, 0.1 1, 0.1\n2 10.0\n0, 0.1 1, 0.1\n",
        )
        .unwrap();
    } else {
        fs::copy(src.join("pmetpara.txt"), dir.join("pmetpara.txt")).unwrap();
        run.push_str("pmetpara = \"pmetpara.txt\"\n");
    }

    let mut cli = MIDNIGHT.lines().take(15).collect::<Vec<_>>().join("\n") + "\n";
    cli = cli.replace("1000.0 30 1 1", &format!("1000.0 30 {year} {years}"));
    if observations {
        cli.push_str(&MIDNIGHT.lines().skip(15).collect::<Vec<_>>().join("\n"));
        cli.push('\n');
    } else {
        cli = cli.replacen("1 1 0", "1 0 0", 1);
        run.push_str(STORM);
    }
    let calendar = fs::read_to_string(src.join("p1.cli")).unwrap();
    for (i, line) in calendar.lines().skip(15).take(length).enumerate() {
        let date = line
            .split_whitespace()
            .take(3)
            .collect::<Vec<_>>()
            .join(" ");
        if observations {
            if i >= 2 {
                writeln!(cli, "{date} 0 11 1 180 2 170 -2").unwrap();
            }
        } else {
            writeln!(cli, "{date} 0 0 0 0 11 1 180 2 170 -2").unwrap();
        }
    }
    fs::write(dir.join("p1.cli"), cli).unwrap();
    run
}

fn run(dir: &Path, deck: &str, args: &[&str]) -> (String, String) {
    fs::write(dir.join("hill.run.toml"), deck).unwrap();
    let output = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .current_dir(dir)
        .args(["run", "hill.run.toml"])
        .args(args)
        .output()
        .unwrap();
    let trace = String::from_utf8(output.stderr).unwrap();
    assert!(output.status.success(), "{trace}");
    (String::from_utf8(output.stdout).unwrap(), trace)
}

fn row(csv: &str, key: &str) -> Vec<f64> {
    csv.lines()
        .find(|line| line.starts_with(key))
        .unwrap()
        .split(',')
        .map(|v| v.parse().unwrap())
        .collect()
}

fn only_hour(trace: &str, field: &str, hour: usize) -> f64 {
    let bins: Vec<f64> = trace
        .split_once(field)
        .unwrap()
        .1
        .split_once(']')
        .unwrap()
        .0
        .split(", ")
        .map(|v| v.parse().unwrap())
        .collect();
    assert_eq!(bins.len(), 24);
    for (i, x) in bins.iter().enumerate() {
        if i == hour {
            assert!(*x > 0.);
        } else {
            assert_eq!(*x, 0.);
        }
    }
    bins[hour]
}

#[test]
fn mr01_daily_and_hourly_match_dated_observations_without_counting_them_twice() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let events = deck(dir, false, false);
    let (csv, first) = run(dir, &events, &["--trace", "1", "1"]);
    let (plain, _) = run(dir, &events, &[]);
    assert_eq!(plain, csv);
    assert!(first.contains("event_clock_s=86400 next_input=1 pending_rain_m=0.0036"));
    only_hour(&first, "hourly_net_rain_m=[", 23);
    let (daily, _) = run(dir, &events.replace("hourly", "daily"), &[]);
    let observed = deck(dir, false, true);
    let (reference, second) = run(dir, &observed, &["--trace", "1", "2"]);
    only_hour(&second, "hourly_net_rain_m=[", 0);
    assert!(second.contains("(2700.0, 0.0)"));
    assert_eq!(csv, reference);
    assert_eq!(daily, run(dir, &observed.replace("hourly", "daily"), &[]).0);
    for history in [csv, daily] {
        assert_eq!(history.lines().count(), 366);
        assert_eq!(row(&history, "1,1,1,")[3], 3.6);
        assert_eq!(row(&history, "1,1,2,")[3], 5.6);
        assert_eq!(row(&history, "1,1,3,")[3], 0.);
    }
}

#[test]
fn two_receivers_across_leap_day_year_end_and_final_report() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let mut events = deck(dir, true, false);
    for (day, mm) in [(59, 80.), (366, 7.2), (731, 7.2)] {
        writeln!(
            events,
            "
[[inputs.rain_events]]
start_day = {day}
start_s = 84600
duration_s = 3600
depth_mm = {mm}"
        )
        .unwrap();
    }
    let (csv, trace) = run(dir, &events, &["--trace", "1", "60"]);
    assert_eq!(csv.lines().count(), 1463);
    let (plain, final_report) = run(dir, &events, &[]);
    assert_eq!(plain, csv);
    for ofe in [1, 2] {
        let total: f64 = csv
            .lines()
            .skip(1)
            .filter(|line| line.starts_with(&format!("{ofe},")))
            .map(|line| line.split(',').nth(3).unwrap().parse::<f64>().unwrap())
            .sum();
        // Seven nonzero printed daily depths, excluding 3.6 mm still pending.
        assert!((total - 100.).abs() <= 7. * f64::EPSILON * 100.);
        for (date, mm) in [
            ("1,1", 3.6),
            ("1,2", 5.6),
            ("1,59", 40.),
            ("1,60", 40.),
            ("1,366", 3.6),
            ("2,1", 3.6),
            ("2,365", 3.6),
        ] {
            let r = row(&csv, &format!("{ofe},{date},"));
            assert_eq!(r[3], mm);
            // REAL mm -> m -> printed mm, including storage and output rounding.
            assert!((r[8] - mm).abs() <= 4. * f64::from(f32::EPSILON) * mm);
        }
        assert!(final_report.contains(&format!(
            "ofe={ofe} event_clock_s=63158400 next_input=5 pending_rain_m=0.0036"
        )));
        only_hour(&trace, &format!("ofe={ofe} hourly_outlet_m=["), 0);
    }
    let donor = row(&csv, "1,1,60,")[15] * 200. / 1000.;
    let receiver = row(&csv, "2,1,60,")[13] * 100. / 1000.;
    assert!(donor > 0.);
    assert!((donor - receiver).abs() <= 4. * f64::from(f32::EPSILON) * donor);
}

#[test]
fn reject_ambiguous_or_invalid_forcing_before_any_rows() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let events = deck(dir, false, false);
    let climate = fs::read_to_string(dir.join("p1.cli")).unwrap();
    for (run, cli, reason) in [
        (
            events.replace("900\n", "0\n"),
            climate.clone(),
            "invalid rain_events",
        ),
        (
            events.replace("2700", "86400"),
            climate.clone(),
            "invalid rain_events",
        ),
        (
            events.replace("start_day = 2", "start_day = 1"),
            climate.clone(),
            "reversed rain interval",
        ),
        (
            events.clone(),
            climate.replacen("2 1 1 0 0 0 0", "2 1 1 2 1 0.5 1", 1),
            "overlap untimed",
        ),
        (
            events,
            climate.replacen("2 1 1 0 0 0 0 11 1", "2 1 1 0 0 0 0 11 -1", 1),
            "snow-free",
        ),
    ] {
        fs::write(dir.join("p1.cli"), cli).unwrap();
        fs::write(dir.join("hill.run.toml"), run).unwrap();
        let out = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
            .current_dir(dir)
            .args(["run", "hill.run.toml"])
            .output()
            .unwrap();
        let error = String::from_utf8_lossy(&out.stderr);
        assert!(
            !out.status.success() && out.stdout.is_empty() && error.contains(reason),
            "{error}"
        );
    }
}

fn value(trace: &str, field: &str) -> f64 {
    trace
        .split_once(field)
        .unwrap()
        .1
        .split([',', ' ', '\n', ']'])
        .next()
        .unwrap()
        .parse()
        .unwrap()
}

#[test]
fn mr07_retained_water_reaches_dry_soil_once_and_survives_the_final_report() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let mut events = deck(dir, false, false);
    // Keep Grand Lake's soil and roughness, reduce the grade to retain water.
    fs::write(
        dir.join("p1.slp"),
        "97.5\n1\n180 10.0\n2 20.0\n0, 0.01 1, 0.01\n",
    )
    .unwrap();
    for day in [59, 365] {
        writeln!(events,"\n[[inputs.rain_events]]\nstart_day = {day}\nstart_s = 84600\nduration_s = 1800\ndepth_mm = 40").unwrap();
    }
    let (csv, wet) = run(dir, &events, &["--trace", "1", "59"]);
    let (replay, dry) = run(dir, &events, &["--trace", "1", "60"]);
    let (plain, terminal) = run(dir, &events, &[]);
    assert_eq!(csv, replay);
    assert_eq!(csv, plain);
    assert_eq!(terminal.lines().count(), 1);
    assert!(terminal.contains("pending_rain_m=0 "));
    let retained = value(&wet, "retained_m=");
    assert!(retained > 0.);
    assert_eq!(value(&terminal, "retained_m="), retained);
    assert_eq!(value(&dry, "retained_m: "), retained);
    assert_eq!(value(&dry, "retained_m="), 0.);
    assert!(
        (only_hour(&dry, "hourly_soil_m=[", 0) - retained).abs()
            <= f64::from(f32::EPSILON) * retained
    );
    let soil = only_hour(&wet, "hourly_soil_m=[", 23);
    let input = row(&csv, "1,1,59,");
    let next = row(&csv, "1,1,60,");
    // Net rain, direct runoff, retained depth and soil entry. Include
    // REAL unit conversions and the serialized daily depths.
    let accounted = 1000. * (value(&wet, "interception_m=") + soil + retained) + input[4];
    assert!((accounted - input[8]).abs() <= 8. * f64::from(f32::EPSILON) * input[8]);
    assert_eq!((next[3], next[4], next[8]), (0., 0., 0.));
    let change = next[7] - input[7] + next[6] + next[10] + next[11] + next[12];
    // 24 hourly updates of each of three layers plus output conversions.
    assert!(
        (change - 1000. * retained).abs() <= (24. * 3. + 8.) * f64::from(f32::EPSILON) * next[7]
    );
    let (_, daily) = run(dir, &events.replace("hourly", "daily"), &[]);
    assert!(daily.is_empty());
}
