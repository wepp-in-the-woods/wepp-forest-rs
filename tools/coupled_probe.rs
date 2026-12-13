// Compiled beside a scratch copy of the production layer reaction.
mod coupled;
use std::io::{self, BufRead};
fn main() {
    for line in io::stdin().lock().lines() {
        let v: Vec<f64> = line
            .unwrap()
            .split_whitespace()
            .map(|s| s.parse().unwrap())
            .collect();
        let &[
            temp,
            water,
            saturation,
            carbon_pct,
            soil_mass,
            decay,
            residue,
            fresh,
            live,
            ammonium,
            nitrate,
        ] = v.as_slice()
        else {
            panic!("expected eleven inputs")
        };
        let t = coupled::LayerDay {
            temp,
            water,
            saturation,
            carbon_pct,
            soil_mass,
            decay,
            residue,
            fresh,
            live,
            ammonium,
            nitrate,
        }
        .configured(Default::default());
        println!(
            "{} {} {} {} {} {}",
            t.fraction, t.turnover, t.released, t.from_nh4, t.from_no3, t.gas
        );
    }
}
