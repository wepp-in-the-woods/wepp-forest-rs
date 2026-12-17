//! Integrate piecewise constant fluxes. Zero discharge between samples.
use super::contract::Flux;
pub const DAY: f64 = 86400.;
pub const WINDOW: f64 = 300.;

/// Sweep disjoint query intervals without subtracting nearly equal
/// cumulative totals on the recession limb.
pub fn integrate(fluxes: &[Flux], ends: &[f64]) -> Vec<f64> {
    let mut begin = 0.;
    let mut i = 0;
    ends.iter()
        .map(|&end| {
            let mut depth = 0.;
            while let Some(f) = fluxes.get(i) {
                if f.start_s >= end {
                    break;
                }
                depth +=
                    f.depth_m * ((f.end_s.min(end) - f.start_s.max(begin)) / (f.end_s - f.start_s));
                if f.end_s > end {
                    break;
                }
                i += 1;
            }
            begin = end;
            depth
        })
        .collect()
}

#[derive(Default, Debug)]
pub struct Peak {
    pub depth_m: f64,
    pub start_s: f64,
}

/// A box integral is linear until one edge reaches a flux boundary.
/// Sweep both sets of knots in order. Each cursor visits each flux once.
pub fn rolling(fluxes: &[Flux]) -> Peak {
    let mut peak = Peak::default();
    // Two prefix sums with at most n additions and two fractional
    // endpoints. Compare against the running maximum, retaining the first
    // start within its floating-point uncertainty on a flat peak.
    let roundoff = 2.
        * (fluxes.len() + 3) as f64
        * f64::EPSILON
        * fluxes.iter().map(|f| f.depth_m).sum::<f64>();
    for offset in [0., WINDOW] {
        let cumulative = || {
            let mut pending = fluxes.iter().peekable();
            let mut sum = 0.;
            move |t: f64| {
                while let Some(f) = pending.peek() {
                    if f.end_s > t {
                        let dt = (t - f.start_s).max(0.);
                        return sum + f.depth_m * (dt / (f.end_s - f.start_s));
                    }
                    sum += f.depth_m;
                    pending.next();
                }
                sum
            }
        };
        let (mut left, mut right) = (cumulative(), cumulative());
        for knot in fluxes.iter().flat_map(|f| [f.start_s, f.end_s]) {
            let start_s = (knot - offset).clamp(0., DAY - WINDOW);
            let depth_m = right(start_s + WINDOW) - left(start_s);
            if depth_m > peak.depth_m + roundoff
                || (depth_m >= peak.depth_m - roundoff && start_s < peak.start_s)
            {
                peak.start_s = start_s;
            }
            if depth_m > peak.depth_m {
                peak.depth_m = depth_m;
            }
        }
    }
    peak
}

#[cfg(test)]
mod tests {
    use super::*;
    fn pulse(start_s: f64, end_s: f64, depth_m: f64) -> Flux {
        Flux {
            start_s,
            end_s,
            depth_m,
        }
    }
    #[test]
    fn split_and_tied_pulses() {
        let f = [pulse(240., 360., 2.), pulse(86000., 86400., 2.)];
        assert_eq!(integrate(&f, &[300., 600., DAY]), [1., 1., 2.]);
        let p = rolling(&f);
        assert_eq!((p.depth_m, p.start_s), (2., 60.));
        let p = rolling(&[pulse(86390., DAY, 1.)]);
        assert_eq!((p.depth_m, p.start_s), (1., DAY - WINDOW));
        assert_eq!(rolling(&[]).depth_m, 0.);
        assert_eq!(rolling(&[pulse(0., 3600., 1. / 128.)]).start_s, 0.);
    }
    #[test]
    fn matches_independent_half_second_enumeration() {
        let f = [
            pulse(1., 99.5, 0.5),
            pulse(143.5, 160., 1.),
            pulse(300., 363.5, 2.),
            pulse(481., 643., 0.5),
        ];
        let mut best = Peak::default();
        for i in 0..=1286 {
            let t = i as f64 / 2.;
            let depth = f
                .iter()
                .map(|v| {
                    let dt = (v.end_s.min(t + WINDOW) - v.start_s.max(t)).max(0.);
                    v.depth_m * dt / (v.end_s - v.start_s)
                })
                .sum();
            if depth > best.depth_m {
                best = Peak {
                    depth_m: depth,
                    start_s: t,
                };
            }
        }
        let p = rolling(&f);
        assert_eq!(p.start_s, best.start_s);
        assert!((p.depth_m - best.depth_m).abs() <= best.depth_m * f64::EPSILON);
    }
}
