#[path = "rust/src/continuous/wq/coupled.rs"]
mod coupled;
use std::io::{self, BufRead};
fn main() {
    let mut count = 0;
    let mut maxima = [0.0_f64; 6];
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let mut words = line.split_whitespace();
        if words.next() != Some("LAYER") {
            continue;
        }
        let v: Vec<f64> = words.skip(1).map(|x| x.parse().unwrap()).collect();
        assert_eq!(v.len(), 17);
        let t = coupled::LayerDay {
            temp: v[0],
            water: v[1],
            saturation: v[2],
            carbon_pct: v[3],
            soil_mass: v[4],
            decay: v[5],
            residue: v[6],
            fresh: v[7],
            live: v[8],
            ammonium: v[9],
            nitrate: v[10],
        }
        .configured(Default::default());
        count += 1;
        for (i, (x, y)) in [
            t.fraction, t.turnover, t.released, t.from_nh4, t.from_no3, t.gas,
        ]
        .iter()
        .zip(&v[11..])
        .enumerate()
        {
            let delta = (x - y).abs();
            assert!(delta < 1e-12);
            maxima[i] = maxima[i].max(delta);
        }
    }
    assert_eq!(count, 4436);
    println!("{count} layer calls, maximum absolute differences {maxima:?}");
}
