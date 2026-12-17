#!/usr/bin/env bash
# Historical controls only. Run from the repository root.
set -euo pipefail
revision=9eac80c3409841bf3df7df490dc53419686615f8
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git archive "$revision" | tar -xf - -C "$work"
cd "$work"

cat >> src/continuous/hourly.rs <<'RS'

#[test]
fn mr08_impermeable_plane() {
    let p = Plane {
        ks: 0., suction: 0., depression: 0., length: 20., alpha: 1.,
    };
    let dt = 60_f32;
    let depth = 0.080_f32 / 60.; // one minute at 80 mm/h
    let (wet, _, _, _) = Timed::solve(
        Ponding::default(), p, 0., 0., 86400. - dt, &[(dt, depth / dt)], depth,
    );
    let (dry, _, _, _) = Timed::solve(wet.closing, p, 0., 0., 0., &[], 0.);
    // Uniform plane, q = alpha h^(3/2). The upstream boundary characteristic
    // has not reached the outlet even one minute after rain stops.
    let (h, t, length, alpha) = (f64::from(depth), f64::from(dt),
                                 f64::from(p.length), f64::from(p.alpha));
    assert!(alpha * h.sqrt() * (t + 1.5 * t) < length);
    let dry_minute = alpha * h.powf(1.5) * t / length;
    let wet_minute = dry_minute / 2.5;
    let booked = wet.partition.direct[23];
    println!("plane mm: rain {:.9}, wet outlet {:.9}, dry hour 1 outlet {:.9}",
             1000. * h, 1000. * booked, 1000. * dry.partition.direct[0]);
    println!("uniform wave mm: wet outlet {:.9}, mobile at midnight {:.9}, dry minute 1 outlet {:.9}",
             1000. * wet_minute, 1000. * (h - wet_minute), 1000. * dry_minute);
}
RS

cat >> tests/timed_rain.rs <<'RS'

#[test]
fn mr08_connected_dry_date() {
    for duration in [3600, 1800] {
        connected_pulse(duration);
    }
}

fn connected_pulse(duration: usize) {
    let tmp = tempfile::tempdir().unwrap();
    let mut events = deck(tmp.path(), true, false);
    println!("Connected case: 80 mm in {duration} s ending at midnight");
    writeln!(
        events,
        "\n[[inputs.rain_events]]\nstart_day = 59\nstart_s = {}\nduration_s = {duration}\ndepth_mm = 80",
        86400 - duration,
    ).unwrap();
    let (csv, wet) = run(tmp.path(), &events, &["--trace", "1", "59"]);
    let (again, dry) = run(tmp.path(), &events, &["--trace", "1", "60"]);
    assert_eq!(csv, again);
    assert_eq!(csv.lines().count(), 1 + 2 * 731);
    for date in [59, 60] {
        let a = row(&csv, &format!("1,1,{date},"));
        let b = row(&csv, &format!("2,1,{date},"));
        println!("day {date}: local rain {} / {} mm, OFE 1 out {} m3, OFE 2 in {} m3, OFE 2 out {} m3",
                 a[3], b[3], a[15] * 200. / 1000., b[13] * 100. / 1000., b[15] * 100. / 1000.);
    }
    for trace in [wet, dry] {
        for line in trace.lines().filter(|l| l.contains("hourly_outlet_m=")) {
            let (outlet, returned) = line.split_once(" hourly_return_m=").unwrap();
            let (ofe, outlet) = outlet.split_once(" hourly_outlet_m=").unwrap();
            let sum = |bins: &str| bins.trim_matches(['[', ']']).split(", ")
                .map(|v| v.parse::<f64>().unwrap()).sum::<f64>();
            println!("{ofe} outlet {:.6} mm, return {:.6} mm",
                     sum(outlet) * 1000., sum(returned) * 1000.);
        }
    }
}
RS

cargo test --locked --lib --test timed_rain mr08_ -- --nocapture --test-threads=1
