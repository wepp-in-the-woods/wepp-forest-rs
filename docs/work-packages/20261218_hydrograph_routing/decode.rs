// Standalone reader for manual replays. Emit water (m³) and five masses (kg).
use openwepp_input_contract::parsers::hbp::{self, EventLayout, HbpLatestEventState as Event};
use std::{env, fs, path::PathBuf};
fn main() {
    println!("hill,year,day,end_s,m3,k1,k2,k3,k4,k5");
    for arg in env::args_os().skip(1) {
        let path = PathBuf::from(arg);
        let hill: u32 = path.file_stem().unwrap().to_str().unwrap()[1..]
            .parse()
            .unwrap();
        hbp::visit_hbp_days_with_event_layout(
            &fs::read(&path).unwrap(),
            &path,
            hbp::HbpParseOptions {
                expected_hillslope_id: Some(hill),
            },
            EventLayout::HourlySurfaces,
            |record| {
                let Event::EventPayload(e) = record else {
                    return;
                };
                let rows = e.intervals.as_ref().unwrap();
                let dt = 86400 / rows.len();
                let peak = e.hourly_runoff_volume_m3.iter().copied().fold(0., f64::max) / 3600.;
                let volume = e.hourly_runoff_volume_m3.iter().sum::<f64>();
                assert!(
                    (volume - e.runoff_volume_m3).abs() <= 0.5e-9 + 24. * f64::EPSILON * volume
                );
                assert!((peak - e.peak_runoff_m3_s).abs() <= 24. * f64::EPSILON * peak);
                assert!((peak * e.duration_seconds - volume).abs() <= 32. * f64::EPSILON * volume);
                for (i, row) in rows.iter().enumerate() {
                    assert!(row.iter().all(|v| v.is_finite() && *v >= 0.));
                    if row[0] > 0. {
                        let [w, a, b, c, d, f] = *row;
                        println!(
                            "{hill},{},{},{},{w},{a},{b},{c},{d},{f}",
                            e.calendar_year,
                            e.julian_day,
                            (i + 1) * dt
                        );
                    }
                }
            },
        )
        .unwrap();
    }
}
