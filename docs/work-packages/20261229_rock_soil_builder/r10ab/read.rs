//! Offline inventory check. Link the repository's actual release reader.
use std::{env, fs, path::Path};
fn main() {
    for path in env::args().skip(1) {
        let soil = wepp_forest_rs::soil_input::read(Path::new(&path))
            .unwrap_or_else(|e| panic!("{path}: {e}"));
        let areas = fs::read_to_string(format!("{path}.areas")).unwrap();
        let ofes = &soil.profile.ofes;
        assert_eq!(ofes.len(), areas.lines().count());
        for (ofe, value) in ofes.iter().zip(areas.lines()) {
            let fraction: f64 = value.parse().unwrap();
            assert!((0.0..=1.0).contains(&fraction));
            assert_eq!(ofe.layers.is_empty(), fraction == 1.0);
        }
    }
}
