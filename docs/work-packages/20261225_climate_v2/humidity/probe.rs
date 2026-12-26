// Scratch only. Compile beside unmodified Forest modules.
#![allow(dead_code)]
mod phase;
mod portable;
mod solar;

use std::io::{self, BufRead, Write};

fn main() {
    let mut out = io::BufWriter::new(io::stdout().lock());
    let mut previous = 0_f32;
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let x: Vec<f64> = line
            .split_whitespace()
            .map(|s| s.parse().unwrap())
            .collect();
        if let &[lat, j, low, high, first] = x.as_slice() {
            // Continuous winter sensitivity on flat ground. Radiation does not affect halfdy.
            let sky = solar::sunmap(0., j as i32, solar::geometry(lat as f32, 0., 0.));
            let (lo, hi) = (low as f32, high as f32);
            let mut smooth = false;
            for hour in 1..=24 {
                let mut t = solar::hrtmp(hour, sky.halfdy, hi, lo);
                // src/continuous/winter.rs, receiving-hour air only.
                if hi - lo <= 1. {
                    t = (lo + hi) / 2.;
                } else if first == 0. {
                    if hour == 1 {
                        smooth = (t - previous).abs() >= 4.;
                    }
                    if smooth && hour <= 4 && (t - previous).abs() >= 4. {
                        t = (t + previous) / 2.;
                    }
                }
                previous = t;
                write!(out, "{} ", f64::from(t)).unwrap();
            }
        } else {
            let &[
                air,
                lo,
                hi,
                dmin,
                dmax,
                rh_min,
                rh_max,
                h4,
                candidate,
                linear,
                measured,
            ] = x.as_slice()
            else {
                panic!("invalid phase inputs")
            };
            let pair = phase::Humidity::RelativePct {
                min: rh_min,
                max: rh_max,
            };
            let vpd = phase::Humidity::DeficitPa {
                min: dmin,
                max: dmax,
            };
            for (method, estimate) in [(pair, h4), (vpd, linear)] {
                let td = method.dew_point(air, lo, hi);
                assert!(match td {
                    Some(t) => (t - estimate).abs() < 1e-7,
                    None => estimate.is_nan(),
                });
            }
            for td in [h4, candidate, linear, measured] {
                let fraction = if td.is_nan() {
                    f64::NAN
                } else {
                    phase::snow_fraction(air, td, 0.).unwrap()
                };
                write!(out, "{fraction} ").unwrap();
            }
        }
        writeln!(out).unwrap();
    }
}
