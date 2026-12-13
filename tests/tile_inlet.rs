//! Replay Forest's own entering stocks through the translated hydraulic step.
use std::{fs, path::Path};

#[test]
#[ignore = "requires Forest 20261213_hourly_tile/replay.py traces"]
fn drain_on_forest_inlet_states() {
    use std::io::{BufRead, BufReader};
    use wepp_forest_rs::continuous::tile::{Layer, Pipe, drain};

    let root = std::env::var_os("WEPP_TILE_TRACES").unwrap();
    for (mode, steps) in [("daily", 1), ("hourly", 24)] {
        let runs = Path::new(&root).join("fixed").join(mode).join("runs");
        let rows = |name: &str| {
            BufReader::new(fs::File::open(runs.join(name)).unwrap())
                .lines()
                .map(|line| {
                    line.unwrap()
                        .split_whitespace()
                        .map(|s| s.parse::<f32>().unwrap())
                        .collect::<Vec<_>>()
                })
        };
        let mut inputs = rows("fort.88");
        let mut outputs = rows("fort.89");
        for step in 1..=1826 * steps {
            let x = inputs.next().unwrap();
            let y = outputs.next().unwrap();
            assert_eq!(x.len(), 61);
            assert_eq!(y.len(), 9);
            let pipe = Pipe {
                depth: x[1],
                capacity_per_day: x[2],
                diameter: x[3],
                spacing: x[4],
            };
            let mut layers: Vec<_> = x[5..]
                .chunks_exact(7)
                .map(|v| Layer {
                    bottom: v[0],
                    thickness: v[1],
                    storage: v[2],
                    ice: v[3],
                    field_capacity: v[4],
                    coca: v[5],
                    conductivity: v[6],
                })
                .collect();
            let actual = drain(&mut layers, &pipe, x[0]);
            assert_eq!(actual.depth, y[0], "{mode} step {step}");
            for (i, l) in layers.iter().enumerate() {
                assert_eq!(l.storage, y[i + 1], "{mode} step {step} layer {}", i + 1);
            }
        }
        assert!(inputs.next().is_none() && outputs.next().is_none());
    }
}
