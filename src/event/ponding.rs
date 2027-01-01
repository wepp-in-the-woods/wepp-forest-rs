//! Timed rain. Forest src/grna.for and depsto.for, and openWEPP
//! ce22bcd ofe_routing/infiltration.rs (Green-Ampt onset and front depth).
//! The front is a history variable. Water resides in depressions and moving flow.
//! All depths in metres, time in seconds.
use crate::infiltration::integral;

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub(crate) struct Ponding {
    pub front_m: f64,
    pub ponded: bool,
    pub retained_m: f64,
    pub mobile_m: f64,
}

#[derive(Clone, Copy)]
pub(crate) struct Plane {
    pub ks: f64,
    /// GRNA minimum percolation rate restoring pore space (m/s).
    pub percolation: f64,
    pub suction: f64,
    pub depression: f64,
    pub length: f32,
    pub alpha: f32,
}

#[derive(Debug, Default, PartialEq)]
pub(crate) struct Flux {
    pub entry: f64,
    pub excess: f64,
    /// Part of entry supplied by moving water, including accepted runon.
    pub reinfiltration: f64,
    /// Moving water captured in available depressions.
    pub capture: f64,
}

impl Ponding {
    pub fn active(&self) -> bool {
        self.front_m > 0. || self.ponded || self.retained_m > 0. || self.mobile_m > 0.
    }

    /// Advance one constant-rate interval. The caller supplies *remaining*
    /// soil room, independent of the front depth already in the column.
    pub fn step(
        &mut self,
        p: Plane,
        dt: f64,
        rain: f64,
        dry: bool,
        room: f64,
        solve: impl FnOnce(f64, f64, f64) -> f64,
    ) -> Flux {
        self.advance(p, dt, rain, dry, room, |start, g, _| {
            let driving = integral(start, p.suction) + g;
            (solve(driving, start, p.suction) - start).max(0.)
        })
    }

    /// Connected implicit strips only need the increment up to the lesser
    /// of remaining soil room and available water.
    pub fn step_bounded(&mut self, p: Plane, dt: f64, rain: f64, dry: bool, room: f64) -> Flux {
        self.advance(p, dt, rain, dry, room, |start, g, limit| {
            increment(start, p.suction, g.max(0.), limit)
        })
    }

    fn advance(
        &mut self,
        p: Plane,
        dt: f64,
        rain: f64,
        dry: bool,
        room: f64,
        intake: impl FnOnce(f64, f64, f64) -> f64,
    ) -> Flux {
        let local = rain + self.retained_m;
        let supply = local + self.mobile_m;
        let rate = rain / dt;
        // Before Fp all rainfall enters. Standing water instead maintains
        // ponding from the start, even during a lull below conductivity.
        let fp = if rate > p.ks {
            p.ks * p.suction / (rate - p.ks)
        } else {
            f64::INFINITY
        };
        let before = if self.retained_m > 0. || self.mobile_m > 0. {
            0.
        } else {
            (fp - self.front_m).clamp(0., rain)
        };
        let onset = if before > 0. { before / rate } else { 0. };
        let capacity = if room == 0. || before == supply || p.ks == 0. {
            before
        } else {
            let start = self.front_m + before;
            let limit = (room.min(supply) - before).max(0.);
            before + intake(start, p.ks * (dt - onset), limit)
        };
        let entry = capacity.min(room).min(supply);
        self.front_m += entry;
        // Spend the local supply first. Only remaining capacity can
        // remove mobile water. Do not charge routed arrivals as rain.
        let reinfiltration = if entry == supply {
            self.mobile_m
        } else {
            (entry - local).max(0.).min(self.mobile_m)
        };
        let remaining = (local - entry).max(0.);
        let excess = (remaining - p.depression).max(0.);
        let available = self.mobile_m - reinfiltration;
        let capture = available.min((p.depression - remaining).max(0.));
        self.retained_m = remaining.min(p.depression) + capture;
        self.mobile_m = available - capture + excess;
        self.ponded = self.retained_m > 0. || self.mobile_m > 0.;
        // A real gap with no standing water retires the wetting episode.
        // Intercepted gross rain is not a gap. The column retains all entry.
        if dry && !self.ponded {
            *self = Self::default();
        }
        Flux {
            entry,
            excess,
            reinfiltration,
            capture,
        }
    }
}

// Relative tolerance on additional entry, tested on the Blackwood histories.
// See stage4c/hourly/intake.md in the variable-width work package.
const ENTRY_REL_TOL: f64 = 1e-4;

/// Solve d - suction ln(1 + d/(front + suction)) = g, in metres.
/// g is the gravitational increment on the ponded part of the interval.
#[inline]
fn increment(front: f64, suction: f64, g: f64, limit: f64) -> f64 {
    if g >= limit || g == 0. || suction <= 0. {
        return g.min(limit);
    }
    let t = front + suction;
    // A midpoint estimate is a lower bound for the increment.
    let b = 2. * front + g;
    let d = g + 4. * g * suction / (b + (b * b + 8. * g * suction).sqrt());
    if d >= limit {
        return limit;
    }
    // Bound the omitted atanh terms using a geometric series.
    if suction * d * d <= ENTRY_REL_TOL * 6. * t * (2. * t + d) * (front + d) {
        return d;
    }
    // The first tangent from below lands on the high side. Correct
    // downward only when the direct estimate was insufficient.
    let mut v = d;
    // Limit failed corrections before reverting to the bracketed inversion.
    const MAX_CORRECTIONS: usize = 8;
    for _ in 0..MAX_CORRECTIONS {
        let change = ((v - g) - suction * (v / t).ln_1p()) * ((t + v) / (front + v));
        let next = v - change;
        if change.abs() <= ENTRY_REL_TOL * v {
            return next.max(d).min(limit);
        }
        v = next;
    }
    let target = integral(front, suction) + g;
    (crate::infiltration::ponded_depth(target, front, suction) - front)
        .max(d)
        .min(limit)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn bounded_entry_tracks_the_bracketed_front_and_respects_water_limits() {
        for front in [0., 1e-6, 0.01, 0.1, 2.] {
            for suction in [0., 0.01, 0.1] {
                for g in [1e-7, 1e-5, 0.002, 0.1] {
                    let target = integral(front, suction) + g;
                    let exact = crate::infiltration::ponded_depth(target, front, suction) - front;
                    for limit in [0., g / 2., exact, 1.] {
                        let d = increment(front, suction, g, limit);
                        assert!(d >= 0. && d <= limit);
                        let expected = exact.min(limit);
                        assert!(
                            (d - expected).abs()
                                <= ENTRY_REL_TOL * expected + 1e-12 * (front + expected)
                        );
                    }
                }
                assert_eq!(increment(front, suction, 0., 1.), 0.);
            }
        }
    }
}
