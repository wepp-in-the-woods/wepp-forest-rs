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
            let driving = integral(start, p.suction) + p.ks * (dt - onset);
            before + (solve(driving, start, p.suction) - start).max(0.)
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
