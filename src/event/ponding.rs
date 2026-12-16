//! Timed rain. Forest src/grna.for, depsto.for and qinf.for, and openWEPP
//! ce22bcd ofe_routing/infiltration.rs (Green-Ampt onset and front depth).
//! Retain Forest's equivalent plane. Only the depression is a water stock.
//! All depths in metres, time in seconds.
use crate::infiltration::{integral, ponded_depth};

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub(crate) struct Ponding {
    pub front_m: f64,
    pub ponded: bool,
    pub retained_m: f64,
    // Prefix of the current excess event for the QINF estimate.
    wet_s: f64,
    excess_m: f64,
    runoff_m: f64,
}

#[derive(Clone, Copy)]
pub(crate) struct Plane {
    pub ks: f64,
    pub suction: f64,
    pub depression: f64,
    pub length: f32,
    pub alpha: f32,
}

#[derive(Debug, Default, PartialEq)]
pub(crate) struct Flux {
    pub entry: f64,
    pub excess: f64,
    pub runoff: f64,
}

impl Ponding {
    pub fn active(&self) -> bool {
        self.front_m > 0. || self.ponded || self.retained_m > 0.
    }

    /// Advance one constant-rate interval. The caller supplies *remaining*
    /// soil room, independent of the front depth already in the column.
    pub fn step(&mut self, p: Plane, dt: f64, rain: f64, dry: bool, room: f64) -> Flux {
        let supply = rain + self.retained_m;
        let rate = rain / dt;
        // Before Fp all rainfall enters. Standing water instead maintains
        // ponding from the start, even during a lull below conductivity.
        let fp = if rate > p.ks {
            p.ks * p.suction / (rate - p.ks)
        } else {
            f64::INFINITY
        };
        let before = if self.retained_m > 0. {
            0.
        } else {
            (fp - self.front_m).clamp(0., rain)
        };
        let onset = if before > 0. { before / rate } else { 0. };
        let capacity = if before == supply || p.ks == 0. {
            before
        } else {
            let start = self.front_m + before;
            let driving = integral(start, p.suction) + p.ks * (dt - onset);
            before + (ponded_depth(driving, start, p.suction) - start).max(0.)
        };
        let entry = capacity.min(room).min(supply);
        self.front_m += entry;
        let remaining = supply - entry;
        self.retained_m = remaining.min(p.depression);
        self.ponded = remaining > 0.;
        let excess = remaining - self.retained_m;
        let mut runoff = 0.;
        if excess > 0. {
            // REID counts intervals with overflow. A soil storage limit
            // can bind before the Green-Ampt onset.
            let pre = if entry < before { entry / rate } else { onset };
            let wet = if pre < dt {
                dt - pre
            } else {
                // Subtraction at a nearly coincident onset can round to zero.
                remaining / rate
            };
            self.wet_s += wet;
            self.excess_m += excess;
            let terminal = (entry - before).max(0.) / wet;
            // QINF estimates the cumulative discharge. A new estimate
            // cannot recall past outflow or spend prior soil entry. Book
            // the complement once as recession infiltration.
            let estimate = super::recession_runoff(
                self.excess_m as f32,
                self.wet_s as f32,
                terminal as f32,
                p.length,
                p.alpha,
            );
            runoff = (f64::from(estimate) - self.runoff_m).clamp(0., excess);
            self.runoff_m += runoff;
        }
        // A real gap with no standing water retires the wetting episode.
        // Intercepted gross rain is not a gap. The column retains all entry.
        if dry && self.retained_m == 0. {
            *self = Self::default();
        }
        Flux {
            entry,
            excess,
            runoff,
        }
    }
}
