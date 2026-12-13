#[path = "../src/continuous/wq/coupled.rs"]
mod coupled;
mod litter;
use std::io::{self, BufRead};

fn main() {
    let args: Vec<_> = std::env::args().collect();
    let mode = &args[1];
    let t = litter::Trial {
        split: mode.contains("split"),
        limit: mode.contains("limit"),
        net: mode.contains("net"),
        flexible: mode.contains("flex"),
        lignin: args[2].parse().unwrap(),
    };
    let mut pools = litter::Litter::default();
    for line in io::stdin().lock().lines() {
        let fields: Vec<f64> = line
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
        ] = fields.as_slice()
        else {
            panic!("expected layer inputs")
        };
        let day = coupled::LayerDay {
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
        };
        let f = pools.step(&day, &t);
        let x = f.transfer;
        println!(
            "{} {} {} {} {} {} {} {} {} {} {} {} {} {}",
            x.fraction,
            x.turnover,
            x.released,
            x.from_nh4,
            x.from_no3,
            x.gas,
            f.direct,
            f.excess,
            f.active,
            f.mineral,
            x.respired_c,
            pools.live_c,
            f.turnover_c,
            u8::from(f.limited)
        );
    }
}
