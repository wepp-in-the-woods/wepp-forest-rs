// Offline only. Input is continuous forcing followed by scoring weights.
// No station snow measurements enter the freshness recurrence.
#![allow(dead_code)]
#[path = "../../../../src/continuous/phase.rs"]
mod phase;
use std::io::{self, Read, Write};

fn main() -> io::Result<()> {
    let mut bytes = Vec::new();
    io::stdin().read_to_end(&mut bytes)?;
    let mut input = bytes
        .chunks_exact(8)
        .map(|v| f64::from_le_bytes(v.try_into().unwrap()));
    let mut out = io::BufWriter::new(io::stdout().lock());
    if std::env::args().nth(1).as_deref() == Some("hp") {
        while let Some(p) = input.next() {
            let air = input.next().unwrap();
            let dew = input.next().unwrap();
            let snow = if p > 0. {
                p * phase::snow_fraction(air, dew, 0.).unwrap()
            } else {
                0.
            };
            out.write_all(&snow.to_le_bytes())?;
        }
    } else {
        let n = input.next().unwrap() as usize;
        let rows: Vec<[f64; 4]> = (0..n)
            .map(|_| std::array::from_fn(|_| input.next().unwrap()))
            .collect();
        while let Some(tau) = input.next() {
            let scale = input.next().unwrap();
            let decay = (-1. / tau).exp();
            let mean = -tau * (-1. / tau).exp_m1();
            let mut f = 0.;
            let mut error = 0.;
            for &[start, snow, weight, observed] in &rows {
                if start != 0. {
                    f = 0.;
                }
                if snow > 0. {
                    f += (1. - f) * -(-snow / scale).exp_m1();
                }
                let alpha = 0.50 + 0.30 * f * mean;
                error += weight * (alpha - observed).powi(2);
                f *= decay;
            }
            out.write_all(&error.to_le_bytes())?;
        }
    }
    out.flush()
}
