//! MR-01, MR-02 and MR-19. Run complete calendars with controlled weather.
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
distributed_hydrology = false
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

fn distributed_run(dir: &Path, deck: &str, args: &[&str]) -> (String, String) {
    run(
        dir,
        &deck.replace(
            "distributed_hydrology = false",
            "distributed_hydrology = true",
        ),
        args,
    )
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
        // Physical outputs through peak_mm_h. The appended five-minute
        // estimate can be absent on an overnight recession.
        .take(19)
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
    let (trial, _) = distributed_run(dir, &events, &[]);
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
    assert_eq!(trial, distributed_run(dir, &observed, &[]).0);
    for history in [csv, daily, trial] {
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
    let mobile = value(&wet, "mobile_m=");
    assert!(mobile > 0. && value(&terminal, "mobile_m=") > 0.);
    assert_eq!(value(&dry, "mobile_m: "), mobile);
    assert_eq!(value(&dry, "mobile_m="), 0.);
    let admission = only_hour(&dry, "hourly_soil_m=[", 0);
    let release = only_hour(&dry, "hourly_outlet_m=[", 0);
    let opening = retained + mobile;
    assert!((admission + release - opening).abs() <= 2. * f64::from(f32::EPSILON) * opening);
    let soil = only_hour(&wet, "hourly_soil_m=[", 23);
    let input = row(&csv, "1,1,59,");
    let next = row(&csv, "1,1,60,");
    let estimate = |date: &str| {
        csv.lines()
            .find(|r| r.starts_with(date))
            .unwrap()
            .rsplit_once(',')
            .unwrap()
            .1
    };
    assert!(csv.lines().next().unwrap().ends_with(",peak_5min_mm_h"));
    assert!(estimate("1,1,59,").parse::<f64>().unwrap() > 0.);
    assert_eq!(estimate("1,1,60,"), "");
    // Net rain, direct runoff, retained depth and soil entry. Include
    // REAL unit conversions and the serialized daily depths.
    let accounted = 1000. * (value(&wet, "interception_m=") + soil + opening) + input[4];
    assert!((accounted - input[8]).abs() <= 8. * f64::from(f32::EPSILON) * input[8]);
    assert_eq!((next[3], next[8]), (0., 0.));
    assert!((next[4] - release * 1000.).abs() <= 4. * f64::from(f32::EPSILON) * next[4]);
    let change = next[7] - input[7] + next[6] + next[10] + next[11] + next[12];
    // 24 hourly updates of each of three layers plus output conversions.
    assert!(
        (change - 1000. * admission).abs() <= (24. * 3. + 8.) * f64::from(f32::EPSILON) * next[7]
    );
    let (_, daily) = run(dir, &events.replace("hourly", "daily"), &[]);
    assert!(daily.is_empty());
}

fn surface_report(trace: &str, ofe: usize) -> &str {
    trace
        .lines()
        .find(|l| l.starts_with(&format!("hill=1 ofe={ofe} ")))
        .unwrap()
}

fn transit(trace: &str) -> f64 {
    let report = surface_report(trace, 2);
    value(report, "transit_direct_m3=") + value(report, "transit_return_m3=")
}

fn leap_day_pulse(dir: &Path, duration: usize) -> String {
    let mut events = deck(dir, true, false);
    let depth = if duration == 3600 {
        // A permeable top horizon admits the full pulse. Supply enough
        // to generate soil return at hour close after interior drainage.
        let path = dir.join("p1.sol");
        let soil = fs::read_to_string(&path)
            .unwrap()
            .replace("1.29 29.3 0.35", "1.29 60.0 0.35");
        fs::write(path, soil).unwrap();
        120
    } else {
        // The shorter pulse generates a direct surface wave.
        80
    };
    writeln!(events,"\n[[inputs.rain_events]]\nstart_day = 59\nstart_s = {}\nduration_s = {duration}\ndepth_mm = {depth}",86400-duration).unwrap();
    events
}

#[test]
fn mr08_connected_dry_date() {
    for duration in [3600, 1800] {
        let tmp = tempfile::tempdir().unwrap();
        let events = leap_day_pulse(tmp.path(), duration);
        let (csv, wet) = run(tmp.path(), &events, &["--trace", "1", "59"]);
        let (replay, dry) = run(tmp.path(), &events, &["--trace", "1", "60"]);
        assert_eq!(csv, replay);
        assert_eq!(csv.lines().count(), 1463);
        let mut carried = 0.;
        let mut stocks = [0., 0.];
        for (date, trace) in [(59, &wet), (60, &dry)] {
            let donor = row(&csv, &format!("1,1,{date},"))[15] * 0.2;
            let receiver = row(&csv, &format!("2,1,{date},"))[13] * 0.1;
            let hour = if date == 59 { 24 } else { 1 };
            let erosion = trace
                .lines()
                .find(|line| line.starts_with(&format!("sediment ofe=2 hour={hour} ")))
                .expect("receiver must process its wet and dry flows");
            let entering = value(erosion, "accepted_m3=");
            assert!((entering - receiver).abs() <= 4. * f64::from(f32::EPSILON) * receiver);
            let pending = transit(trace);
            // REAL depth, area, mm conversion and serialization on each side.
            assert!(
                (carried + donor - receiver - pending).abs()
                    <= 8. * f64::from(f32::EPSILON) * (carried + donor)
            );
            eprintln!(
                "duration={duration} day={date} out_m3={donor} in_m3={receiver} pending_m3={pending}"
            );
            carried = pending;
            for ofe in [1, 2] {
                let r = row(&csv, &format!("{ofe},1,{date},"));
                let prior = row(&csv, &format!("{ofe},1,{},", date - 1));
                let report = surface_report(trace, ofe);
                let closing = 1000. * (value(report, "retained_m=") + value(report, "mobile_m="));
                // This warm deck has no snow, opening or closing canopy
                // carry, irrigation or tile drains. Include lateral exchange.
                let input = r[3] + r[13] + r[14] + stocks[ofe - 1] + prior[7];
                let spent = r[15] + r[6] + r[10] + r[11] + r[12] + closing + r[7];
                // 24 hourly REAL rounds per layer plus the printed terms.
                let layers = trace
                    .split_once("layers_ul_ice_st_m=")
                    .unwrap()
                    .1
                    .lines()
                    .next()
                    .unwrap()
                    .matches("[")
                    .count()
                    - 1;
                assert!(
                    (input - spent).abs()
                        <= (24 * layers + 12) as f64 * f64::from(f32::EPSILON) * input,
                    "{date} {ofe} {input} {spent}"
                );
                stocks[ofe - 1] = closing;
                if date == 60 {
                    assert_eq!(r[3], 0.);
                }
                if r[15] > 0. {
                    only_hour(
                        trace,
                        &format!("ofe={ofe} hourly_outlet_m=["),
                        if date == 59 { 23 } else { 0 },
                    );
                }
            }
        }
        assert_eq!(carried, 0.);
        assert_eq!(stocks, [0., 0.]);
        assert!(transit(&wet) > 0.);
        if duration == 3600 {
            // All donor overflow crosses midnight. The receiver absorbs
            // the hourly supply through entry and depression storage.
            assert_eq!(value(surface_report(&wet, 2), "transit_direct_m3="), 0.);
            assert_eq!(row(&csv, "2,1,59,")[13], 0.);
            assert_eq!(row(&csv, "1,1,60,")[15], 0.);
            assert_eq!(row(&csv, "2,1,60,")[15], 0.);
            let down = dry.split_once("ofe=2 accepted_m3=").unwrap().1;
            let captured = value(down, "capture_m=") + value(down, "reinfiltration_m=");
            assert!((captured * 100. - transit(&wet)).abs() < 1e-12);
        } else {
            assert_eq!(value(surface_report(&wet, 2), "transit_return_m3="), 0.);
            assert!(value(surface_report(&wet, 1), "mobile_m=") > 0.);
            assert!(value(&dry, "direct_m=[") > 0.);
        }
    }
}

#[test]
fn small_recession_arrives_in_the_first_dry_hour() {
    use openwepp_input_contract::parsers::hbp::{self, EventLayout, HbpLatestEventState as Event};
    use wepp_forest_rs::continuous::{Output, run_output};
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let mut events = deck(dir, false, false).replace(STORM, "");
    writeln!(events,"\n[[inputs.rain_events]]\nstart_day = 59\nstart_s = 84600\nduration_s = 1800\ndepth_mm = 25").unwrap();
    let (csv, _) = run(dir, &events, &[]);
    let mut pass = Vec::new();
    run_output(&dir.join("hill.run.toml"), None, Output::Pass(1), &mut pass).unwrap();
    let mut wet = Vec::new();
    hbp::visit_hbp_days_with_event_layout(
        &pass,
        &dir.join("H1.hbp"),
        hbp::HbpParseOptions {
            expected_hillslope_id: Some(1),
        },
        EventLayout::HourlySurfaces,
        |record| {
            let Event::EventPayload(e) = record else {
                return;
            };
            let day = e.julian_day;
            wet.push(day);
            let r = row(&csv, &format!("1,1,{day},"));
            assert!(r[15] > 0. && r[15] < 1. && r[17] > 0.);
            if day == 60 {
                assert_eq!(r[3], 0.);
            }
            let vol = r[15] * 372.4 * 248.9 / 1000.;
            let kg = r[17] * 372.4;
            for h in 0..24 {
                let v = e.hourly_runoff_volume_m3[h];
                let m = e.hourly_sediment_mass_kg[h];
                if (day, h) == (59, 23) || (day, h) == (60, 0) {
                    assert!((v - vol).abs() <= 8. * f64::from(f32::EPSILON) * vol);
                    assert!((m - kg).abs() <= 8. * f64::EPSILON * kg);
                } else {
                    assert_eq!((v, m), (0., 0.));
                }
            }
        },
    )
    .unwrap();
    assert_eq!(wet, [59, 60]);
}

// Compare the emitted pass to independent terminal OFE depths and loads,
// including any dry-day tail, the leap day slot and the final common year.
fn check_terminal_pass(dir: &Path, csv: &str, width: f64) {
    use wepp_forest_rs::continuous::{Output, run_output};
    let mut buf = Vec::new();
    run_output(&dir.join("hill.run.toml"), None, Output::Pass(1), &mut buf).unwrap();
    read_terminal_pass(dir, csv, width, &buf);
}

fn read_terminal_pass(dir: &Path, csv: &str, width: f64, buf: &[u8]) {
    use openwepp_input_contract::parsers::hbp::{self, EventLayout};
    use wepp_forest_rs::pass_day::HillDay;
    let mut rows = csv.lines().filter(|line| line.starts_with("2,"));
    let mut count = 0;
    hbp::visit_hbp_days_with_event_layout(
        buf,
        &dir.join("H1.hbp"),
        hbp::HbpParseOptions {
            expected_hillslope_id: Some(1),
        },
        EventLayout::HourlySurfaces,
        |record| {
            let (date, hill) = HillDay::decode(&record).unwrap();
            count += 1;
            if date == (2021, 366) {
                assert_eq!((hill.surface, hill.slow(), hill.classes), (0., 0., [0.; 5]));
                return;
            }
            let row = rows
                .next()
                .unwrap()
                .split(',')
                .map(|x| x.parse::<f64>().unwrap())
                .collect::<Vec<_>>();
            assert_eq!(date, (2019 + row[1] as i32, row[2] as u16));
            let vol = row[15] * width * 10. / 1000.;
            let kg = row[17] * width;
            let eps = 8. * f64::from(f32::EPSILON);
            assert!((f64::from(hill.surface) - vol).abs() <= eps * vol + 0.5e-9);
            assert!(
                (hill.classes.iter().sum::<f64>() - kg).abs()
                    <= eps * kg + if vol > 0. { 0.5e-9 * kg / vol } else { 0. }
            );
            if vol > 0. {
                let hours = hill.hourly.unwrap();
                assert!(
                    (f64::from(hours.iter().sum::<f32>()) - vol).abs()
                        <= 24. * f64::from(f32::EPSILON) * vol + 0.5e-9
                );
                if matches!(date, (2020, 366) | (2021, 365)) {
                    assert!(hours[23] > 0.);
                    let r = hill.intervals.as_ref().unwrap();
                    assert!(r[..141].iter().flatten().all(|&x| x == 0.));
                    assert!(r[141..].iter().any(|x| x[0] > 0.));
                }
                if date == (2021, 1) {
                    assert!(hours[0] > 0.);
                    assert!(
                        hill.intervals.as_ref().unwrap()[..6]
                            .iter()
                            .any(|x| x[0] > 0.)
                    );
                }
            }
        },
    )
    .unwrap();
    assert_eq!(count, 732);
    assert!(rows.next().is_none());
}

#[test]
fn mr08_year_end_acceptance_and_unfinished_last_transfer() {
    let tmp = tempfile::tempdir().unwrap();
    let mut events = deck(tmp.path(), true, false);
    for d in [366, 731] {
        writeln!(events,"\n[[inputs.rain_events]]\nstart_day = {d}\nstart_s = 84600\nduration_s = 1800\ndepth_mm = 80").unwrap();
    }
    let (csv, dec) = run(tmp.path(), &events, &["--trace", "1", "366"]);
    let (again, jan) = run(tmp.path(), &events, &["--trace", "2", "1"]);
    let (plain, terminal) = run(tmp.path(), &events, &[]);
    assert_eq!(csv, again);
    assert_eq!(csv, plain);
    let x = transit(&dec);
    assert!(x > 0. && transit(&terminal) > 0.);
    for trace in [&dec, &terminal] {
        let report = surface_report(trace, 2);
        assert_eq!(value(report, "pending_rain_m="), 0.);
        assert!(classes(report, "transit_kg").iter().all(|m| *m > 0.));
        assert!(classes(report, "mobile_kg").iter().all(|m| *m > 0.));
    }
    let pending = classes(surface_report(&dec, 2), "transit_kg");
    let departed = classes(sediment_hour(&jan, 1, 1).unwrap(), "exported_kg");
    let accepted = classes(sediment_hour(&jan, 2, 1).unwrap(), "accepted_kg");
    for k in 0..5 {
        assert!(
            (pending[k] + departed[k] - accepted[k]).abs()
                <= 24. * 32. * f64::EPSILON * accepted[k]
        );
    }
    let exported = row(&csv, "1,2,1,")[15] * 0.2;
    let received = row(&csv, "2,2,1,")[13] * 0.1;
    assert!(
        (x + exported - received - transit(&jan)).abs()
            <= 8. * f64::from(f32::EPSILON) * (x + exported)
    );
    check_terminal_pass(tmp.path(), &csv, 10.);
    assert_eq!(csv.lines().count(), 1463);
}

#[test]
fn mr08_unequal_widths_transfer_volume_and_report_profile_depth() {
    let tmp = tempfile::tempdir().unwrap();
    let mut events = deck(tmp.path(), true, false);
    fs::write(
        tmp.path().join("p1.slp"),
        "2023.3\n2\n180 10 1000\n2 20\n0, 0.1 1, 0.1\n180 4 998\n2 10\n0, 0.1 1, 0.1\n",
    )
    .unwrap();
    writeln!(events,"\n[[inputs.rain_events]]\nstart_day = 59\nstart_s = 84600\nduration_s = 1800\ndepth_mm = 80").unwrap();
    let (csv, trace) = run(tmp.path(), &events, &["--trace", "1", "59"]);
    check_terminal_pass(tmp.path(), &csv, 4.);
    let donor = row(&csv, "1,1,59,");
    let receiver = row(&csv, "2,1,59,");
    let carried = classes(surface_report(&trace, 2), "transit_kg")
        .iter()
        .sum::<f64>();
    let accepted = classes(sediment_hour(&trace, 2, 24).unwrap(), "accepted_kg")
        .iter()
        .sum::<f64>();
    let leave = classes(sediment_hour(&trace, 2, 24).unwrap(), "exported_kg")
        .iter()
        .sum::<f64>();
    assert!((donor[17] * 10. - accepted - carried).abs() <= 32. * f64::EPSILON * accepted);
    assert!((receiver[17] * 4. - leave).abs() <= 8. * f64::EPSILON * leave);
    let exported = donor[15] * 0.2;
    let received = receiver[13] * 0.04;
    assert!(received > 0.);
    // Check REAL output against m³ calculated with the local width,
    // then the same volume over both contributing areas.
    assert!(
        (exported - received - transit(&trace)).abs() < 8. * f64::from(f32::EPSILON) * exported
    );
    assert!(
        (receiver[15] * 40. - receiver[4] * 240.).abs()
            < 8. * f64::from(f32::EPSILON) * receiver[4] * 240.
    );
}

fn classes(line: &str, field: &str) -> [f64; 5] {
    line.split_once(&format!(" {field}=["))
        .unwrap()
        .1
        .split_once(']')
        .unwrap()
        .0
        .split(", ")
        .map(|x| x.parse().unwrap())
        .collect::<Vec<_>>()
        .try_into()
        .unwrap()
}

fn sediment_hour(trace: &str, ofe: usize, h: usize) -> Option<&str> {
    trace
        .lines()
        .find(|line| line.starts_with(&format!("sediment ofe={ofe} hour={h} ")))
}

#[test]
fn mr09_classes_across_leap_day_and_outputs() {
    use arrow_array::{Float64Array, Int16Array};
    use openwepp_input_contract::parsers::hbp::{self, EventLayout, HbpLatestEventState as Event};
    use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;
    for duration in [1800, 3600] {
        let tmp = tempfile::tempdir().unwrap();
        let dir = tmp.path();
        let mut events = leap_day_pulse(dir, duration);
        events.push_str("\n[outputs]\npass='H1.hbp'\n");
        let (csv, wet) = run(dir, &events, &["--trace", "1", "59"]);
        let (again, dry) = run(dir, &events, &["--trace", "1", "60"]);
        assert_eq!(csv, again);
        let result = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
            .current_dir(dir)
            .args(["hillslopes", "output", "hill.run.toml"])
            .output()
            .unwrap();
        assert!(
            result.status.success(),
            "{}",
            String::from_utf8_lossy(&result.stderr)
        );
        let read = |table: &str| {
            let path = dir.join(format!("output/interchange/H.{table}.parquet"));
            ParquetRecordBatchReaderBuilder::try_new(fs::File::open(path).unwrap())
                .unwrap()
                .build()
                .unwrap()
                .next()
                .unwrap()
                .unwrap()
        };
        let pass = read("pass");
        let ebe = read("ebe");
        let element = read("element");
        let number = |table: &arrow_array::RecordBatch, name: &str, i| {
            table
                .column_by_name(name)
                .unwrap()
                .as_any()
                .downcast_ref::<Float64Array>()
                .unwrap()
                .value(i)
        };
        let julian = |table: &arrow_array::RecordBatch, i| {
            table
                .column_by_name("julian")
                .unwrap()
                .as_any()
                .downcast_ref::<Int16Array>()
                .unwrap()
                .value(i)
        };
        let path = dir.join("output/H1.hbp");
        let mut records = vec![];
        hbp::visit_hbp_days_with_event_layout(
            &fs::read(&path).unwrap(),
            &path,
            hbp::HbpParseOptions {
                expected_hillslope_id: Some(1),
            },
            EventLayout::HourlySurfaces,
            |r| {
                if let Event::EventPayload(e) = r {
                    records.push(e)
                }
            },
        )
        .unwrap();
        let mut transit = [0.; 5];
        let mut mobile = [[0.; 5]; 2];
        let mut bed = [[0.; 5]; 2];
        // Allow the measured strip count, substeps, and the products and
        // sums of each serialized mass in different accumulation orders.
        let steps = wet
            .lines()
            .chain(dry.lines())
            .filter(|l| l.starts_with("sediment "))
            .map(|l| value(l, "steps="))
            .sum::<f64>();
        let close = |a: f64, b: f64, scale: f64| {
            assert!(
                (a - b).abs() <= 32. * (steps + 1.) * f64::EPSILON * scale,
                "{a} vs {b}"
            )
        };
        for (date, h, trace) in [(59, 24, &wet), (60, 1, &dry)] {
            let mut outgoing = [0.; 5];
            let mut det = 0.;
            let mut dep = 0.;
            let pending = classes(surface_report(trace, 2), "transit_kg");
            for ofe in [1, 2] {
                let i = ofe - 1;
                let report = surface_report(trace, ofe);
                let Some(line) = sediment_hour(trace, ofe, h) else {
                    assert_eq!((duration, date, ofe), (3600, 60, 1));
                    continue;
                };
                let opening = classes(line, "opening_kg");
                let accepted = classes(line, "accepted_kg");
                let inter = classes(line, "interrill_kg");
                let rill = classes(line, "rill_kg");
                let deposit = classes(line, "deposited_kg");
                let export = classes(line, "exported_kg");
                let closing = classes(line, "closing_kg");
                let end_bed = classes(report, "bed_kg");
                assert_eq!(mobile[i], opening);
                assert_eq!(classes(report, "mobile_kg"), closing);
                if date == 60 {
                    assert_eq!(inter, [0.; 5]);
                    assert_eq!(closing, [0.; 5]);
                    if duration == 3600 {
                        // The clean return arrives over the hour. It cannot
                        // generate the old instantaneous erosion spike.
                        assert!(value(line, "max_shear_pa=") < value(line, "critical_pa="));
                        assert_eq!((rill, deposit, export), ([0.; 5], [0.; 5], [0.; 5]));
                    } else {
                        assert!(value(line, "max_shear_pa=") > value(line, "critical_pa="));
                        assert!(rill.iter().sum::<f64>() > 0.);
                        assert!(deposit.iter().sum::<f64>() > 0.);
                    }
                    let previous = sediment_hour(&wet, ofe, 24).unwrap();
                    for key in ["rill_m=", "top_m="] {
                        assert_eq!(
                            value(line, &format!("initial_{key}")),
                            value(previous, &format!(" {key}"))
                        );
                    }
                }
                for k in 0..5 {
                    let supply = opening[k] + accepted[k] + inter[k] + rill[k];
                    close(supply, closing[k] + deposit[k] + export[k], supply);
                    close(bed[i][k] + deposit[k], end_bed[k], end_bed[k]);
                    if ofe == 2 {
                        let in_link = transit[k] + outgoing[k];
                        close(in_link, accepted[k] + pending[k], in_link);
                    }
                    det += inter[k] + rill[k];
                    dep += deposit[k];
                }
                mobile[i] = closing;
                bed[i] = end_bed;
                outgoing = export;
                let m = export.iter().sum::<f64>();
                close(row(&csv, &format!("{ofe},1,{date},"))[17] * 10., m, m);
                if duration == 3600 && date == 60 {
                    assert_eq!(m, 0.);
                    continue;
                }
                let pos = (0..element.num_rows())
                    .find(|&j| {
                        julian(&element, j) == date
                            && element
                                .column_by_name("OFE")
                                .unwrap()
                                .as_any()
                                .downcast_ref::<Int16Array>()
                                .unwrap()
                                .value(j) as usize
                                == ofe
                    })
                    .unwrap();
                close(number(&element, "SedLeave", pos) * 10., m, m);
            }
            transit = pending;
            if duration == 1800 && date == 59 {
                assert!(pending.iter().all(|x| *x > 0.));
            } else {
                assert_eq!(pending, [0.; 5]);
            }
            let m = outgoing.iter().sum::<f64>();
            if duration == 3600 && date == 60 {
                assert_eq!((det, dep, m), (0., 0., 0.));
                assert_eq!(number(&pass, "runvol", date as usize - 1), 0.);
                assert!(!records.iter().any(|e| e.julian_day == date as u16));
                continue;
            }
            let j = (0..ebe.num_rows())
                .find(|&j| julian(&ebe, j) == date)
                .unwrap();
            close(number(&ebe, "Sed.Del", j) * 10., m, m);
            for (prefix, expected, sign) in [("det", det, 1.), ("dep", dep, -1.)] {
                let length = if prefix == "det" {
                    "Det-Len"
                } else {
                    "Dep-Len"
                };
                let cell_mass =
                    number(&ebe, &format!("Av-{prefix}"), j) * number(&ebe, length, j) * 10. * sign;
                close(cell_mass, expected, expected);
                close(
                    number(&pass, &format!("t{prefix}"), date as usize - 1),
                    expected,
                    expected,
                );
            }
            let e = records
                .iter()
                .find(|e| e.julian_day == date as u16)
                .unwrap();
            close(e.hourly_sediment_mass_kg[h - 1], m, m);
            close(e.hourly_sediment_mass_kg.iter().sum(), m, m);
            assert!(
                (e.total_detachment_kg - e.total_deposition_kg - m).abs()
                    <= 1e-9 + 32. * f64::EPSILON * (m + dep)
            );
            for (k, &kg) in outgoing.iter().enumerate() {
                let day = date as usize - 1;
                let c = number(&pass, &format!("sedcon_{}", k + 1), day);
                close(c * number(&pass, "runvol", day), kg, m);
                let concentration = e.sediment_concentration_kg_m3[k];
                assert!(
                    (concentration * e.runoff_volume_m3 - kg).abs()
                        <= 0.5e-9 * concentration + 32. * f64::EPSILON * m
                );
            }
        }
    }
}

#[test]
fn mr09_grown_rill_and_top_width_survive_dry_recession() {
    // Lengthen both OFEs in the same ratio to sustain two dry hours
    // of recession and grow the rill beyond its initial 15 cm width.
    let tmp = tempfile::tempdir().unwrap();
    let mut events = deck(tmp.path(), true, false);
    fs::write(
        tmp.path().join("p1.slp"),
        "97.5\n2\n180 10.0\n2 400.0\n0, 0.1 1, 0.1\n2 200.0\n0, 0.1 1, 0.1\n",
    )
    .unwrap();
    events.push_str("\n[[inputs.rain_events]]\nstart_day = 59\nstart_s = 84600\nduration_s = 1800\ndepth_mm = 250\n");
    let (csv, wet) = run(tmp.path(), &events, &["--trace", "1", "59"]);
    let (again, dry) = run(tmp.path(), &events, &["--trace", "1", "60"]);
    assert_eq!(csv, again);
    let prior = sediment_hour(&wet, 2, 24).unwrap();
    let first = sediment_hour(&dry, 2, 1).unwrap();
    let second = sediment_hour(&dry, 2, 2).unwrap();
    for key in ["rill_m=", "top_m="] {
        let opening = format!("initial_{key}");
        let closing = format!(" {key}");
        assert!(value(prior, &closing) > value(prior, &opening));
        assert_eq!(value(prior, &closing), value(first, &opening));
        assert_eq!(value(first, &closing), value(second, &opening));
    }
    assert_eq!(classes(prior, "closing_kg"), classes(first, "opening_kg"));
    assert_eq!(classes(first, "closing_kg"), classes(second, "opening_kg"));
    assert_eq!(classes(second, "interrill_kg"), [0.; 5]);
    assert_eq!(classes(second, "closing_kg"), [0.; 5]);
    assert_eq!(classes(surface_report(&dry, 2), "transit_kg"), [0.; 5]);
}

#[test]
fn winter_generated_arrivals_drive_daily_water() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let input = deck(dir, false, false).replace(STORM, "");
    let path = dir.join("p1.cli");
    let cli = fs::read_to_string(&path)
        .unwrap()
        .replace(
            "\n24 1 1 0 0 0 0 11 1 180 2 170 -2",
            "\n24 1 1 3 3 0.5 1 -2 -2 0 0 0 -2",
        )
        .replace(
            "\n25 1 1 0 0 0 0 11 1 180 2 170 -2",
            "\n25 1 1 0 0 0 0 2 2 0 0 0 2",
        );
    fs::write(path, cli).unwrap();
    let (csv, trace) = run(dir, &input, &["--trace", "1", "24"]);
    assert_eq!(row(&csv, "1,1,24,")[3], 2.);
    assert_eq!(row(&csv, "1,1,25,")[3], 1.);
    assert_eq!(value(&trace, "pending_winter_m="), 0.001);
    assert_eq!(run(dir, &input, &[]).0, csv);
}

#[test]
fn winter_breakpoints_use_the_same_hourly_overlap_as_start_dated_events() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    for distributed in [false, true] {
        let mut results = vec![];
        for observed in [false, true] {
            let input = deck(dir, false, observed);
            let path = dir.join("p1.cli");
            let cli = fs::read_to_string(&path)
                .unwrap()
                .replacen("11 1 180 2 170 -2", "-2 -2 0 0 0 -2", 1)
                .replacen("11 1 180 2 170 -2", "-0.5 -0.5 0 0 0 -0.5", 1);
            fs::write(path, cli).unwrap();
            let input = input
                + "\n[inputs.snow]\nprecipitation_phase='legacy_rst'\nrst=-1\nnewsnw=100\nssd=250\n";
            let input = input.replace(
                "distributed_hydrology = false",
                &format!("distributed_hydrology = {distributed}"),
            );
            let (csv, trace) = run(dir, &input, &["--trace", "1", "2"]);
            assert!((row(&csv, "1,1,1,")[5] - 3.6).abs() < 24. * f64::from(f32::EPSILON) * 3.6);
            assert_eq!(row(&csv, "1,1,2,")[3], 5.6);
            assert_eq!(only_hour(&trace, "hourly_liquid_m=[", 0), 0.0056);
            results.push(csv);
        }
        assert_eq!(results[0], results[1]);
    }
}

#[test]
fn winter_calendar_leap_year_and_terminal_remainder() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let mut input = deck(dir, true, false).replace(STORM, "");
    let path = dir.join("p1.cli");
    let cli = fs::read_to_string(&path)
        .unwrap()
        .replace("11 1 180 2 170 -2", "-5 -5 0 0 0 -5");
    fs::write(path, cli).unwrap();
    for day in [59, 60, 366, 731] {
        writeln!(
            input,
            "\n[[inputs.rain_events]]\nstart_day={day}\nstart_s=85500\nduration_s=3600\ndepth_mm=4"
        )
        .unwrap();
    }
    let (csv, report) = run(dir, &input, &[]);
    assert_eq!(report.matches("pending_rain_m=0.003").count(), 2);
    let (trial, log) = distributed_run(dir, &input, &[]);
    assert_eq!(log.matches("pending_rain_m=0.003").count(), 2);
    // All precipitation is snow. No liquid enters or leaves the soil.
    // Compare the two stores to their own physical budgets on every date.
    let mut snowfall = [0.; 2];
    let mut initial = [None; 2];
    assert_eq!(csv.lines().count(), trial.lines().count());
    for (a, b) in csv.lines().skip(1).zip(trial.lines().skip(1)) {
        let old: Vec<_> = a.split(',').collect();
        let new: Vec<_> = b.split(',').collect();
        assert_eq!(&old[..5], &new[..5]);
        assert_eq!(old[6], new[6]);
        assert_eq!(&old[8..], &new[8..]);
        let i = new[0].parse::<usize>().unwrap() - 1;
        snowfall[i] += new[3].parse::<f64>().unwrap();
        assert_eq!(new[5].parse::<f64>().unwrap(), snowfall[i]);
        assert_eq!(new[7], *initial[i].get_or_insert(new[7]));
    }
    assert_eq!(snowfall, [13.; 2]);
    let (_, outlet) = run(dir, &format!("{input}\n[outputs]\ncsv_view='outlet'"), &[]);
    for ofe in [1, 2] {
        let mm = row(&csv, &format!("{ofe},2,365,"))[5];
        let m = value(&outlet, &format!("hill=1 ofe={ofe} snow_water_m="));
        assert!((1000. * m - mm).abs() <= 2. * f64::from(f32::EPSILON) * mm);
    }
    for ofe in [1, 2] {
        for (y, j, arrival, stock) in [
            (1, 59, 1., 1.),
            (1, 60, 4., 5.),
            (1, 61, 3., 8.),
            (1, 366, 1., 9.),
            (2, 1, 3., 12.),
            (2, 365, 1., 13.),
        ] {
            let r = row(&csv, &format!("{ofe},{y},{j},"));
            assert_eq!((r[3], r[8]), (arrival, 0.));
            // The pack settles hourly until it reaches its settling density.
            assert!((r[5] - stock).abs() <= 4. * 24. * 731. * f64::from(f32::EPSILON) * stock);
        }
    }
    assert_eq!(run(dir, &input, &["--trace", "1", "366"]).0, csv);
}

#[test]
fn mr14_internal_detachment_and_dry_deposition_survive_zero_outlet() {
    use arrow_array::Float64Array;
    use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let mut events = deck(dir, true, false);
    // A permeable second OFE absorbs the entire runon, including the dry tail.
    let soil = dir.join("p1.sol");
    let text = fs::read_to_string(&soil).unwrap();
    let (first, last) = text.rsplit_once("1.29 29.3 ").unwrap();
    fs::write(soil, format!("{first}1.29 293 {last}")).unwrap();
    events.push_str("\n[[inputs.rain_events]]\nstart_day = 59\nstart_s = 84600\nduration_s = 1800\ndepth_mm = 50\n");
    events.push_str("\n[outputs]\npass='H1.hbp'\n");
    let (_, wet) = run(dir, &events, &["--trace", "1", "59"]);
    let (_, dry) = run(dir, &events, &["--trace", "1", "60"]);
    let output = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .current_dir(dir)
        .args(["hillslopes", "output", "hill.run.toml"])
        .output()
        .unwrap();
    let log = String::from_utf8(output.stderr).unwrap();
    assert!(output.status.success(), "{log}");
    let pass = ParquetRecordBatchReaderBuilder::try_new(
        fs::File::open(dir.join("output/interchange/H.pass.parquet")).unwrap(),
    )
    .unwrap()
    .build()
    .unwrap()
    .next()
    .unwrap()
    .unwrap();
    let field = |name, i| {
        pass.column_by_name(name)
            .unwrap()
            .as_any()
            .downcast_ref::<Float64Array>()
            .unwrap()
            .value(i)
    };
    for (i, trace) in [(58, &wet), (59, &dry)] {
        assert_eq!(field("runvol", i), 0.);
        let mass = |name| {
            trace
                .lines()
                .filter(|l| l.starts_with("sediment "))
                .flat_map(|l| classes(l, name))
                .sum::<f64>()
        };
        for (key, expected) in [
            ("tdet", mass("interrill_kg") + mass("rill_kg")),
            ("tdep", mass("deposited_kg")),
        ] {
            assert!(
                (field(key, i) - expected).abs() <= 32. * f64::EPSILON * expected,
                "{key} day {} expected {expected}",
                i + 1
            );
        }
    }
    assert!(field("tdet", 58) > 0. && field("tdep", 59) > 0.);
    for ofe in 1..=2 {
        assert_eq!(
            classes(surface_report(&log, ofe), "bed_kg"),
            classes(surface_report(&dry, ofe), "bed_kg")
        );
    }
}

#[test]
fn distributed_cligen_hands_off_actual_arrivals() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let runfile = deck(dir, true, false)
        .split(STORM)
        .next()
        .unwrap()
        .to_owned();
    let path = dir.join("p1.cli");
    let text =
        fs::read_to_string(&path)
            .unwrap()
            .replacen("2020 0 0 0 0 11", "2020 12 0.5 0.5 1 11", 1);
    fs::write(path, text).unwrap();
    let soil = dir.join("p1.sol");
    let text = fs::read_to_string(&soil).unwrap();
    let (first, last) = text.rsplit_once("1.29 29.3 ").unwrap();
    fs::write(
        soil,
        format!("{first}1.29 293 {last}")
            .replacen("0.23 0.42", "0.23 1.0", 1)
            .replacen("1.29 29.3 ", "1.29 0.1 ", 1),
    )
    .unwrap();
    let (control, log) = run(dir, &runfile, &["--trace", "1", "1"]);
    assert!(!log.contains("first_arrival="));
    let (csv, trace) = distributed_run(dir, &runfile, &["--trace", "1", "1"]);
    assert!(trace.contains("distributed=upwind target_m=2 "));
    assert!(trace.contains("drainage=d6"));
    assert!(!log.contains("drainage=d6"));
    assert_ne!(row(&csv, "1,1,1,")[15], row(&control, "1,1,1,")[15]);
    let donor = row(&csv, "1,1,1,");
    let receiver = row(&csv, "2,1,1,");
    let start = value(&trace, "first_departure=Some(Arrival { at_s: ");
    // The first shared hydraulic interval starts at midnight.
    assert_eq!(start, 0.);
    assert_eq!(start, value(&trace, "first_arrival=Some(Arrival { at_s: "));
    assert!(donor[15] > 0. && receiver[13] > 0.);
    assert!((donor[15] * 2. - receiver[13]).abs() < 8. * f64::from(f32::EPSILON) * receiver[13]);
    assert_eq!(receiver[15], 0.);
    // The second OFE absorbs its runon. Neither local spill nor
    // incoming discharge can substitute for direct runoff in DETINR.
    let mut absorbed = 0.;
    for line in trace.lines().filter(|s| s.starts_with("sediment ofe=2 ")) {
        absorbed += value(line, "accepted_m3=");
        assert_eq!(classes(line, "interrill_kg"), [0.; 5]);
        assert_eq!(classes(line, "exported_kg"), [0.; 5]);
    }
    assert!(absorbed > 0.);
    let downstream = trace.split_once("ofe=2 net_m=").unwrap().1;
    assert!(value(downstream, "reinfiltration_m=") > 0.);
    let closing = downstream.split_once("closing=").unwrap().1;
    assert_eq!(value(closing, "mobile_m: "), 0.);
    assert_eq!(value(closing, "retained_m: "), 0.);
    let posted: f64 = downstream
        .split_once("hourly_soil_m=[")
        .unwrap()
        .1
        .split_once(']')
        .unwrap()
        .0
        .split(", ")
        .map(|x| x.parse::<f64>().unwrap())
        .sum();
    let supplied = value(&trace, "ofe=2 net_m=") + receiver[13] / 1000.;
    assert!((posted - supplied).abs() <= 8. * f64::from(f32::EPSILON) * supplied);
    assert!(trace.contains("balance=hill days=731"));
}

#[test]
fn distributed_year_end_and_panel_readback() {
    use openwepp_input_contract::parsers::hbp;
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let mut events = deck(dir, true, false);
    for d in [366, 731] {
        writeln!(events,"\n[[inputs.rain_events]]\nstart_day = {d}\nstart_s = 84600\nduration_s = 1800\ndepth_mm = 80").unwrap();
    }
    let invoke = |cmd: &str, deck: &str| {
        fs::write(
            dir.join("hill.run.toml"),
            deck.replace(
                "distributed_hydrology = false",
                "distributed_hydrology = true",
            ),
        )
        .unwrap();
        let result = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
            .current_dir(dir)
            .args([cmd, "hill.run.toml"])
            .output()
            .unwrap();
        assert!(
            result.status.success(),
            "{}",
            String::from_utf8_lossy(&result.stderr)
        );
        result
    };
    let run = invoke("run", &events);
    // Shared direct fluxes have already crossed the boundary. The
    // recession lives in the strips on both sides of the year end.
    let report = String::from_utf8(run.stderr).unwrap();
    assert_eq!(transit(&report), 0.);
    for ofe in [1, 2] {
        assert!(value(surface_report(&report, ofe), "mobile_m=") > 0.);
    }
    let csv = String::from_utf8(run.stdout).unwrap();
    fs::write(
        dir.join("panel.toml"),
        include_str!("../examples/run-files/pollutants.toml"),
    )
    .unwrap();
    let tagged = events.replace("[inputs]", "[inputs]\npollutants='panel.toml'");
    let bytes = invoke("write-pass", &tagged).stdout;
    let pass =
        hbp::parse_hbp_from_bytes(&bytes, &dir.join("H1.hbp"), hbp::HbpParseOptions::strict())
            .unwrap();
    assert_eq!(pass.schema_minor, 3);
    assert_eq!(pass.pollutants.len(), 2);
    read_terminal_pass(dir, &csv, 10., &bytes);
}

#[test]
fn distributed_melt_runoff_does_not_generate_rain_splash() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let input = deck(dir, true, false).replace(STORM, "")
        + "\n[inputs.snow]\nprecipitation_phase='legacy_rst'\nrst=-1\nnewsnw=350\nssd=250\n";
    let path = dir.join("p1.cli");
    let cli = fs::read_to_string(&path)
        .unwrap()
        .replace(
            "\n1 1 2020 0 0 0 0 11 1 180 2 170 -2",
            "\n1 1 2020 100 6 0.5 1 -5 -5 0 0 0 -5",
        )
        .replace(
            "\n2 1 2020 0 0 0 0 11 1 180 2 170 -2",
            "\n2 1 2020 0 0 0 0 15 10 300 10 170 8",
        );
    fs::write(path, cli).unwrap();
    // Restrict infiltration so the snow-only storm produces flowing meltwater.
    let soil = dir.join("p1.sol");
    let text = fs::read_to_string(&soil)
        .unwrap()
        .replace("0.23 0.42", "0.23 1.0")
        .replace("1.29 29.3 ", "1.29 0.1 ");
    fs::write(soil, text).unwrap();
    let (_, trace) = distributed_run(dir, &input, &["--trace", "1", "2"]);
    assert!(trace.contains("melt_hour="));
    let mut runoff = 0.;
    for line in trace.lines().filter(|s| s.starts_with("sediment ofe=")) {
        runoff += value(line, "outlet_m3=");
        assert_eq!(classes(line, "interrill_kg"), [0.; 5]);
    }
    assert!(runoff > 0.);
}
