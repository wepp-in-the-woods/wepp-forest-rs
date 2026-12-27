// Extract terminal hourly volumes with the exact parser used by the scratch solver.
use openwepp_input_contract::parsers::hbp::{self, HbpLatestEventState};
use std::path::PathBuf;
fn main() {
    let path = PathBuf::from(std::env::args_os().nth(1).unwrap());
    let file = std::fs::read(&path).unwrap();
    println!("year,julian,hour,surface_m3");
    hbp::visit_hbp_days_with_event_layout(
        &file,
        &path,
        hbp::HbpParseOptions {
            expected_hillslope_id: None,
        },
        hbp::EventLayout::HourlySurfaces,
        |day| {
            if let HbpLatestEventState::EventPayload(e) = day {
                if !matches!(
                    (e.calendar_year, e.julian_day),
                    (1994, 299..=300) | (1999, 329) | (1997, 1)
                ) {
                    return;
                }
                assert_eq!(e.hourly_runoff_volume_m3.len(), 24);
                for (index, flow) in e.hourly_runoff_volume_m3.iter().enumerate() {
                    println!(
                        "{},{},{},{}",
                        e.calendar_year,
                        e.julian_day,
                        index + 1,
                        flow
                    );
                }
            }
        },
    )
    .unwrap();
}
