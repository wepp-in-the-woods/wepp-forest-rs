// Standalone counterpart to Forest's 20261213_hourly_tile/probe.for.
// Supply its 61-column inlet rows on stdin. Print SI units in the same order.
use std::io::{self, BufRead};
use wepp_forest_rs::continuous::tile::{Layer, Pipe, drain};

fn main() {
    for line in io::stdin().lock().lines() {
        let x: Vec<f32> = line
            .unwrap()
            .split_whitespace()
            .map(|s| s.parse().unwrap())
            .collect();
        assert_eq!(x.len(), 61);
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
        let out = drain(&mut layers, &pipe, x[0]);
        print!("{} {}", out.depth, out.saturated_thickness);
        for l in layers {
            print!(" {}", l.storage);
        }
        println!();
    }
}
