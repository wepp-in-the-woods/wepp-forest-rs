// Conditional transfer test. Read daily loss of coarse C and residue N,
// then run the production reaction in mass-equivalent units per kg soil.
#[path = "../../../src/continuous/wq/coupled.rs"]
mod coupled;

use coupled::{LayerDay, Parameters, RESIDUE_C};
use std::io::{self, BufRead};

fn main() {
    let mut live = 0.;
    let mut mineral = 0.;
    let mut respiration = 0.;
    let mut turnover_c = 0.;
    let mut organic = 0.;
    let mut start = 0.;
    let mut input_c = 0.;
    let mut input_n = 0.;
    for line in io::stdin().lock().lines() {
        let v: Vec<f64> = line
            .unwrap()
            .split_whitespace()
            .map(|s| s.parse().unwrap())
            .collect();
        let &[day, opening, c, n, efficiency, turnover, background] = v.as_slice() else {
            panic!()
        };
        if day == 1. {
            live = 0.;
            mineral = opening;
            start = opening;
            respiration = 0.;
            turnover_c = 0.;
            organic = 0.;
            input_c = 0.;
            input_n = 0.;
        }
        // The observed losses already include weather effects. Process
        // one day's disappearing material at unit activity and fraction.
        let params = Parameters {
            efficiency,
            turnover_rate: turnover,
            gas_rate: 0.,
            ..Default::default()
        };
        mineral += background;
        input_c += c;
        input_n += n + background;
        let t = LayerDay {
            temp: 20.,
            water: 6.,
            saturation: 10.,
            carbon_pct: 0.,
            soil_mass: 1.,
            decay: 1.,
            residue: c / RESIDUE_C,
            fresh: n,
            live,
            ammonium: 0.,
            nitrate: mineral,
        }
        .configured(params);
        let [no3, nh4] = params.supply(t.released, t.turnover);
        let uptake = t.from_no3 + t.from_nh4;
        assert!((t.processed_c - c).abs() < 1e-10 && (t.released - n).abs() < 1e-10);
        assert!(t.from_no3 <= mineral + no3 && t.from_nh4 <= nh4 && t.turnover <= live);
        live += uptake - t.turnover;
        mineral = (mineral + no3 - t.from_no3) + (nh4 - t.from_nh4);
        organic += params.fresh_retained * n + (1. - params.turnover_return) * t.turnover;
        respiration += t.respired_c;
        turnover_c += params.microbial_cn * t.turnover;
        assert!(mineral >= 0. && live >= 0. && organic >= 0.);
        assert!((mineral + organic + live - start - input_n).abs() < 1e-9);
        assert!((live * params.microbial_cn + turnover_c + respiration - input_c).abs() < 1e-9);
        if day % 21. == 0. {
            println!("{} {}", respiration, mineral - start);
        }
    }
}
