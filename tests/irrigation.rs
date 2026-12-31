// MR-03 and MR-04 on the complete P2 calendar.
use std::{fs, path::Path, process::Command};

fn stage(system: &str, schedule: &str, years: usize, extra: &str) -> tempfile::TempDir {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let src = Path::new("diagnostics/hillslopes/management/release_audit/furrow-fixed");
    for name in [
        "p2.sol",
        "p2.slp",
        "p2.man",
        "p2.cli",
        "pmetpara.txt",
        "gwcoeff.txt",
    ] {
        fs::copy(src.join(name), dir.join(name)).unwrap();
    }
    if years == 2 {
        let man = fs::read_to_string(src.join("p2.man"))
            .unwrap()
            .replace("1  # rotation repeats", "2  # rotation repeats")
            .replace("1 # (total) years", "2 # (total) years");
        fs::write(dir.join("p2.man"), man + "\n1\n1\n").unwrap();
        let input = fs::read_to_string(src.join("p2.cli")).unwrap();
        let mut cli = input
            .lines()
            .take(15)
            .collect::<Vec<_>>()
            .join("\n")
            .replace("1              30", "2020              2");
        for y in [2020, 2021] {
            for (i, days) in [
                31,
                if y == 2020 { 29 } else { 28 },
                31,
                30,
                31,
                30,
                31,
                31,
                30,
                31,
                30,
                31,
            ]
            .iter()
            .enumerate()
            {
                for d in 1..=*days {
                    cli.push_str(&format!("\n{d} {} {y} 0 0 0 0 18 8 180 2 170 4", i + 1));
                }
            }
        }
        fs::write(dir.join("p2.cli"), cli + "\n").unwrap();
    }
    let code = if system == "furrow" { 2 } else { 1 };
    fs::write(
        dir.join("fixed"),
        format!("95.7\n1 {code} 2\n{schedule}\n1 0 0\n"),
    )
    .unwrap();
    fs::write(
        dir.join("dep"),
        "95.7\n1 1 1\n0.01 0.02\n1 0.0000001 1 0.3 1 150 1 152 1\n1 0 0 0 0 0 0 0 0\n",
    )
    .unwrap();
    let deck = dir.join("p2.run.toml");
    fs::write(
        &deck,
        format!(
            r#"schema = "wepp-forest-hillslope-runfile-v1"
run_name = "P2"
unit_system = "metric"
hillslope_id = 2
water_balance = "hourly"
distributed_hydrology = false
years = {years}
[inputs]
management = "p2.man"
slope = "p2.slp"
climate = "p2.cli"
soil = "p2.sol"
pmetpara = "pmetpara.txt"
gwcoeff = "gwcoeff.txt"
[inputs.snow]
precipitation_phase = "legacy_rst"
[inputs.irrigation]
system = "{system}"
fixed = "fixed"
{extra}
"#
        ),
    )
    .unwrap();
    tmp
}

fn run(
    system: &str,
    schedule: &str,
    years: usize,
    extra: &str,
    trace: &[&str],
) -> std::process::Output {
    let dir = stage(system, schedule, years, extra);
    let deck = dir.path().join("p2.run.toml");
    Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .arg("run")
        .arg(deck)
        .args(trace)
        .output()
        .unwrap()
}

fn read(output: std::process::Output) -> (Vec<Vec<f64>>, String) {
    let trace = String::from_utf8(output.stderr).unwrap();
    assert!(output.status.success(), "{trace}");
    let rows = String::from_utf8(output.stdout)
        .unwrap()
        .lines()
        .skip(1)
        .map(|row| row.split(',').map(|v| v.parse().unwrap()).collect())
        .collect();
    (rows, trace)
}

#[test]
fn furrow_leap_day_new_year_and_terminal_mass() {
    let (rows, report) = read(run(
        "furrow",
        "1 59 1\n1\n0.003 82800 86400\n1 366 1\n1\n0.003 82800 86400\n1 365 2\n1\n0.003 82800 86400",
        2,
        "",
        &[],
    ));
    assert_eq!(rows.len(), 731);
    for i in [59, 366] {
        let day = &rows[i];
        assert_eq!((day[22], day[23], day[24]), (0., 0., 0.));
        assert_eq!(day[4], day[25]);
        assert!(day[4] > 0. && day[17] > 0.);
        assert_eq!(rows[i + 1][4], 0.);
        assert_eq!(rows[i + 1][17], 0.);
    }
    assert!(report.contains("furrow_mobile_m=") && report.contains("source_day: 731"));
    assert!(report.contains("mobile_kg=[") && !report.contains("mobile_kg=[0.0,"));
}

#[test]
fn sprinkler_fixed_preempts_pending_and_resumes_once() {
    let (rows, report) = read(run(
        "sprinkler",
        "1 366 1\n1e-7 .02 1\n1 1 2\n1e-6 .003 1\n1 365 2\n1e-7 .02 1",
        2,
        "",
        &[],
    ));
    assert!(report.contains("pending_sprinkler_m=0.01135999"));
    let actual: Vec<_> = rows
        .iter()
        .filter_map(|r| (*r.last().unwrap() > 0.).then_some(*r.last().unwrap()))
        .collect();
    assert_eq!(actual.len(), 5);
    for (x, y) in actual.into_iter().zip([8.64, 3., 8.64, 2.72, 8.64]) {
        assert!((x - y).abs() < 4. * f64::from(f32::EPSILON) * 20.);
    }
    let (rows, trace) = read(run(
        "sprinkler",
        "1 151 1\n1e-6 .003 1",
        1,
        "depletion = \"dep\"",
        &["--trace", "1", "152"],
    ));
    assert!(trace.contains("source=(1, 150) fixed=false"));
    let total: f64 = rows.iter().map(|r| r.last().unwrap()).sum();
    assert!((total - 23.).abs() < 4. * f64::from(f32::EPSILON) * 23.);
}

#[test]
fn furrow_overlapping_advances_return_and_invalid_supply() {
    let (rows, trace) = read(run(
        "furrow",
        "1 150 1\n1\n0.003 82800 86400\n1 151 1\n1\n0.003 0 3600",
        1,
        "",
        &["--trace", "1", "151"],
    ));
    assert!(trace.contains("source_day: 150") && trace.contains("source_day: 151"));
    assert_eq!(rows[149][22], rows[150][22]);
    assert!(rows[150][25] > rows[149][25]);
    let (rows, _) = read(run("furrow", "1 150 1\n1\n0.003 43200 86400", 1, "", &[]));
    let r = &rows[149];
    assert!(r[26] > 0. && r[25] > 0.);
    assert!((r[4] - r[25] - r[26]).abs() < 4. * f64::from(f32::EPSILON) * r[4]);
    assert_eq!(r[23] + r[24], 0.);
    let bad = run("furrow", "1 150 1\n1\n0.003 82800 86401", 1, "", &[]);
    assert!(!bad.status.success() && bad.stdout.is_empty());
    assert!(String::from_utf8(bad.stderr).unwrap().contains("86400"));
}

#[test]
fn furrow_pass_and_new_shower_use_the_receiving_hour() {
    use openwepp_input_contract::parsers::hbp::{self, EventLayout, HbpLatestEventState as Event};
    let schedule = "1 150 1\n1\n0.003 82800 86400";
    let dir = stage("furrow", schedule, 1, "");
    let result = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .current_dir(dir.path())
        .args(["write-pass", "p2.run.toml"])
        .output()
        .unwrap();
    assert!(
        result.status.success(),
        "{}",
        String::from_utf8_lossy(&result.stderr)
    );
    let mut events = vec![];
    hbp::visit_hbp_days_with_event_layout(
        &result.stdout,
        Path::new("H2.hbp"),
        hbp::HbpParseOptions {
            expected_hillslope_id: Some(2),
        },
        EventLayout::HourlySurfaces,
        |r| {
            if let Event::EventPayload(e) = r {
                events.push(e)
            }
        },
    )
    .unwrap();
    let (rows, trace) = read(run("furrow", schedule, 1, "", &["--trace", "1", "151"]));
    // The complete winter history changes opening soil water. Integrate
    // the resulting production outlet interval on both sides of midnight.
    assert!(trace.contains("end: 611.1796875,"));
    let tail = 0.0061817546_f32 as f64;
    let today = tail * (86400. - 84836.2421875) / (87011.1796875 - 84836.2421875);
    for (date, h, depth) in [(150, 23, today), (151, 0, tail - today)] {
        let row = &rows[date - 1];
        let e = events.iter().find(|e| e.julian_day == date as u16).unwrap();
        let tolerance = 8. * f64::from(f32::EPSILON);
        assert!((row[4] - 1000. * depth).abs() <= tolerance * row[4]);
        assert!((row[18] - row[4]).abs() <= tolerance * row[4]);
        for k in 0..24 {
            let v = e.hourly_runoff_volume_m3[k];
            let m = e.hourly_sediment_mass_kg[k];
            if k == h {
                assert!(m > 0. && (v - depth * 135.9 * 894.).abs() <= tolerance * v);
                assert!((m - row[17] * 894.).abs() <= 32. * f64::EPSILON * m);
                assert!(
                    (e.total_detachment_kg - e.total_deposition_kg - m).abs()
                        <= 1e-9 + 32. * f64::EPSILON * m
                );
            } else {
                assert_eq!((v, m), (0., 0.));
            }
        }
    }
    let (wet, trace) = read(run(
        "furrow",
        schedule,
        1,
        "[[inputs.rain_events]]\nstart_day=151\nstart_s=0\nduration_s=600\ndepth_mm=5",
        &["--trace", "1", "151"],
    ));
    assert_eq!(wet[150][3], 5.);
    assert_eq!(wet[150][22], 0.);
    assert_eq!(wet[150][25], rows[150][25]);
    assert!(trace.contains("source_day: 150"));
}

#[test]
fn fixed_application_conflicting_with_a_timed_tail_fails_before_reporting() {
    let output = run(
        "furrow",
        "1 151 1\n1\n0.003 82800 86400",
        1,
        "[[inputs.rain_events]]\nstart_day=150\nstart_s=85500\nduration_s=1800\ndepth_mm=5",
        &[],
    );
    assert!(!output.status.success() && output.stdout.is_empty());
    assert!(
        String::from_utf8_lossy(&output.stderr).contains("fixed irrigation on simulation day 151")
    );
}

#[test]
fn spatial_furrow_is_explicit_and_preserves_the_water_history() {
    let schedule = "1 150 1\n1\n0.003 82800 86400";
    let simulate = |extra| run("furrow", schedule, 1, extra, &[]);
    let default = simulate("");
    let mixed = simulate("furrow_transport = \"mixed\"");
    assert!(mixed.status.success());
    assert_eq!(default.stdout, mixed.stdout);
    let (baseline, _) = read(default);
    let (spatial, warning) = read(simulate("furrow_transport = \"spatial\""));
    assert!(warning.contains("Experimental spatial"));
    assert_eq!(spatial.len(), 365);
    for (a, b) in baseline.iter().zip(&spatial) {
        assert_eq!(a[4], b[4]);
        assert_eq!(&a[22..], &b[22..]);
    }
    assert_ne!(baseline[149][17], spatial[149][17]);
    assert!(spatial[150][17] > 0.);
    assert_eq!(spatial[151][17], 0.);
    assert!(!simulate("furrow_transport = \"bad\"").status.success());
    let invalid = run(
        "sprinkler",
        "1 150 1\n1e-7 .02 1",
        1,
        "furrow_transport = \"spatial\"",
        &[],
    );
    assert!(String::from_utf8_lossy(&invalid.stderr).contains("requires furrow irrigation"));
}
