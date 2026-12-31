// Offline interface test. Run against the actual Forest reader and phase source.
use wepp_forest_rs::continuous::climate_input::{read, Humidity};
#[path = "../../../../src/continuous/phase.rs"]
mod phase;

fn main() {
    for path in std::env::args().skip(1) {
        let input = read(path.as_ref()).unwrap();
        let days = input.days.unwrap();
        assert_eq!(days.len(), 731);
        assert_eq!(days.iter().filter(|d| !d.source_observed).count(), 1);
        assert!(!days[424].source_observed);
        assert!(days
            .iter()
            .all(|d| matches!(d.humidity, Humidity::RelativePct { .. })));
        if path.contains("/v3/") {
            assert_eq!(input.hourly_air.unwrap().len(), 731);
        } else {
            assert!(input.hourly_air.is_none());
        }
    }
    // Two receiving hours, each 1 mm liquid equivalent. Same scalar Td (-3 C).
    for (min, max) in [(40., 80.), (80., 100.)] {
        let dew = phase::Humidity::RelativePct { min, max }
            .dew_point(1., -1., 3.)
            .unwrap();
        println!(
            "{} {}",
            1000. * phase::water_kpa(dew),
            phase::snow_fraction(1., dew, 0.).unwrap()
        );
    }
}
