#!/usr/bin/env bash
# Historical observations from the requirements study. Run from the repo root.
set -euo pipefail
revision=0777dceef27a95bbde51b8fab57dd37bb71ff2c5
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git archive "$revision" | tar -x -C "$work"
cd "$work"

cat >> src/continuous/winter.rs <<'RS'

#[test]
fn rollover_probe_winter() {
    use openwepp_input_contract::parsers::snow::parse_snow_from_str;
    let geo = geometry(39.17, 0., 0.);
    let params = parse_snow_from_str("0\n100\n250\n", Default::default()).unwrap();
    let day = Day {
        day: 24, mon: 1, year: 1, prcp: 0.003, stmdur: 10800.,
        tmin: -0.25, tmax: 0.75, tdpt: -0.25, timep: 0., ip: 1., ninten: 0,
        avrint: 0., mxint: 0., stmget_peak_m_s: 0.,
        timem: vec![], intsty: vec![], rad: 0., vwind: 0., wind: 0.,
    };
    let release = Snow::default().step(&day, 24, sunmap(0., 24, geo),
        geo.radlat, 0., &params, &mut 0., true, |_, _, _, _, _| {});
    let wet: Vec<_> = release.hourly.iter().enumerate()
        .filter(|(_, x)| **x > 0.).map(|(i, x)| (i + 1, x * 1000.)).collect();
    println!("winter start index {}, wet (index, mm) {wet:?}, bare rain {}",
        winter_random_start_hour(24), release.bare_rain);
}
RS

cat >> src/continuous/hourly.rs <<'RS'

#[test]
fn rollover_probe_furrow() {
    for arrival in [82_799., 82_800., 82_801., 84_600.] {
        let p = Partition::furrow(79_200., 7200., 3600., arrival, 0.004, 0.006).unwrap();
        let today = p.direct.iter().sum::<f64>() * 1000.;
        let expected = f64::from(0.006_f32) * 1000. *
            f64::from((86_400. - arrival).min(3600.)) / 3600.;
        println!("tail arrival {arrival} s, day one {today:.6} mm, overlap {expected:.6} mm");
    }
}
RS

cat >> src/continuous/hbp.rs <<'RS'

#[test]
fn rollover_probe_pass() {
    for parts in [[0.0015_f32, 0.], [0.00075, 0.00075]] {
        let admitted = parts.into_iter().filter(|q| surface_event(*q)).sum::<f32>();
        println!("pass input {:?} mm, admitted {} mm", parts.map(|q| q * 1000.), admitted * 1000.);
    }
}
RS

cargo test --locked -p wepp-forest-rs --lib rollover_probe -- --nocapture --test-threads=1
