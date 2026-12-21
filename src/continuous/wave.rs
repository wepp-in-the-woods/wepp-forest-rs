//! Conservative kinematic wave for timed storms. Forest RDAT's local alpha
//! and QINF's q = alpha h^(3/2). See openWEPP ce22bcd ofe_routing/
//! kinematic_wave.rs for the celerity constraint. Here each cell, including
//! the runon boundary, can reinfiltrate under the same Green-Ampt law.
use crate::event::ponding::{Plane, Ponding};

/// Equal strips along the flow path. Resolution checked by halving dx in
/// the uniform-wave controls. No dry-depth or elapsed-time cutoff.
pub(super) const CELLS: usize = 32;

#[derive(Debug, Clone, PartialEq)]
pub(super) struct Wave {
    cells: Vec<Ponding>,
    pub track_runon: bool,
}

impl Default for Wave {
    fn default() -> Self {
        Self::new(CELLS)
    }
}

/// Water crossing a shared face at the end of a calculation step. Volumes
/// use the producer's area. The receiver accepts them before its next step.
#[derive(Default, Clone, Copy, Debug, PartialEq)]
pub(super) struct Arrival {
    pub at_s: f64,
    pub direct_m3: f64,
    pub return_m3: f64,
}

impl Arrival {
    pub fn volume(self) -> f64 {
        self.direct_m3 + self.return_m3
    }
}

/// Strip depths after soil entry, before accepting the neighboring
/// strip's discharge. Timed erosion consumes this same finite volume step.
#[derive(Clone, Copy, Debug, Default)]
pub(super) struct Strip {
    pub spill: f64,
    pub mobile: f64,
    pub out: f64,
}

/// Fractions withdrawn from each successive donor by Ponding::step.
/// Only connected chemistry receivers need this history.
#[derive(Default, Clone, Copy)]
pub(super) struct Mixing {
    pub local_entry: f64,
    pub spill: f64,
    pub reinfiltration: f64,
    pub capture: f64,
}

pub(super) struct Step {
    pub mixing: Option<Box<[Mixing; CELLS]>>,
    pub start: f64,
    pub end: f64,
    pub dt: f64,
    pub rain_rate: f64,
    pub strips: [Strip; CELLS],
}

#[derive(Debug, Default, PartialEq)]
pub(super) struct Balance {
    pub entry: f64,
    pub excess: f64,
    pub reinfiltration: f64,
    pub capture: f64,
    pub runoff: f64,
}

// Integrate h^(3/2) for a linear source update from a to b. Cancel
// sqrt(b)-sqrt(a) in the divided difference of the fifth powers.
fn mean_power(a: f64, b: f64) -> f64 {
    let (x, y) = (a.sqrt(), b.sqrt());
    if x + y == 0. {
        return 0.;
    }
    (a * a + a * b + b * b + x * y * (a + b)) / (2.5 * (x + y))
}

impl Wave {
    pub fn new(n: usize) -> Self {
        Self {
            cells: vec![Ponding::default(); n],
            track_runon: false,
        }
    }

    pub fn active(&self) -> bool {
        self.cells.iter().any(Ponding::active)
    }

    pub fn mean(&self) -> Ponding {
        let mut state = Ponding::default();
        for c in &self.cells {
            state.front_m += c.front_m;
            state.ponded |= c.ponded;
            state.retained_m += c.retained_m;
            state.mobile_m += c.mobile_m;
        }
        let n = self.cells.len() as f64;
        state.front_m /= n;
        state.retained_m /= n;
        state.mobile_m /= n;
        state
    }

    pub fn accept(&mut self, volume_m3: f64, area_m2: f64) {
        let strip = area_m2 / self.cells.len() as f64;
        self.cells[0].mobile_m += volume_m3 / strip;
    }

    /// Rain and room are depths per unit area. Emit each face crossing at
    /// its own endpoint, before combining the outlets into hourly reports.
    #[cfg(test)]
    pub fn advance(
        &mut self,
        plane: Plane,
        dt: f64,
        rain: f64,
        dry: bool,
        room: &mut [f64],
        mut emit: impl FnMut(f64, f64),
    ) -> Balance {
        self.advance_observed(plane, dt, rain, dry, room, |_, end, _, _, _, out| {
            if out > 0. {
                emit(end, out);
            }
        })
    }

    pub fn advance_observed(
        &mut self,
        plane: Plane,
        dt: f64,
        rain: f64,
        dry: bool,
        room: &mut [f64],
        mut emit: impl FnMut(f64, f64, f64, &[Strip], Option<Box<[Mixing; CELLS]>>, f64),
    ) -> Balance {
        let n = self.cells.len() as f64;
        assert_eq!(room.len(), self.cells.len());
        let dx = f64::from(plane.length) / n;
        let alpha = f64::from(plane.alpha);
        let mut sum = Balance::default();
        let mut elapsed = 0.;
        let mut strips = vec![Strip::default(); self.cells.len()];
        while elapsed < dt {
            // Bound the largest characteristic speed dq/dh over the
            // proposed step, even on a dry start or a capacity reduction.
            let peak = self
                .cells
                .iter()
                .map(|c| c.mobile_m + (c.retained_m - plane.depression).max(0.))
                .fold(0., f64::max);
            let left = dt - elapsed;
            let speed = 1.5 * alpha * (peak + rain * (left / dt)).sqrt();
            let step = if speed > 0. {
                left.min(dx / speed)
            } else {
                left
            };
            assert!(elapsed + step > elapsed, "non-advancing wave step");
            let mut incoming = 0.;
            let mut mixing = self
                .track_runon
                .then(|| Box::new([Mixing::default(); CELLS]));
            for (i, ((cell, space), strip)) in self
                .cells
                .iter_mut()
                .zip(room.iter_mut())
                .zip(&mut strips)
                .enumerate()
            {
                let start = cell.mobile_m;
                let local = cell.retained_m + rain * (step / dt);
                *space += plane.percolation * step;
                // Water arriving across a strip boundary sustains a
                // wetting episode even when local rain has stopped.
                let f = cell.step(
                    plane,
                    step,
                    rain * (step / dt),
                    dry && incoming == 0.,
                    *space,
                );
                if let Some(row) = &mut mixing {
                    let share = |taken: f64, supply: f64| {
                        if supply > 0. {
                            (taken / supply).min(1.)
                        } else {
                            0.
                        }
                    };
                    row[i] = Mixing {
                        local_entry: share(f.entry, local),
                        spill: share(f.excess, local - f.entry),
                        reinfiltration: share(f.reinfiltration, start),
                        capture: share(f.capture, start - f.reinfiltration),
                    };
                }
                *space -= f.entry;
                sum.entry += f.entry;
                sum.excess += f.excess;
                sum.reinfiltration += f.reinfiltration;
                sum.capture += f.capture;
                // Positive upwind finite volumes. The same transfer leaves
                // one strip and enters its neighbor. A drying cell cannot
                // release water already admitted by the soil.
                let out = (alpha * mean_power(start, cell.mobile_m) * step / dx).min(cell.mobile_m);
                *strip = Strip {
                    spill: f.excess,
                    mobile: cell.mobile_m,
                    out,
                };
                cell.mobile_m = (cell.mobile_m - out) + incoming;
                cell.ponded = cell.mobile_m > 0. || cell.retained_m > 0.;
                incoming = out;
            }
            let start = elapsed;
            elapsed = if step == left { dt } else { elapsed + step };
            if incoming > 0. {
                sum.runoff += incoming;
            }
            emit(start, elapsed, step, &strips, mixing, incoming / n);
        }
        sum.entry /= n;
        sum.excess /= n;
        sum.reinfiltration /= n;
        sum.capture /= n;
        sum.runoff /= n;
        sum
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn plane(length: f32, ks: f64) -> Plane {
        Plane {
            length,
            percolation: 0.,
            ks,
            suction: 0.,
            depression: 0.,
            alpha: 1.,
        }
    }

    #[test]
    fn mr08_last_wet_and_first_dry_minute() {
        let h = f64::from(0.080_f32 / 60.);
        let p = plane(20., 0.);
        let q = h.powf(1.5) * 60. / 20.;
        assert!(h.sqrt() * (60. + 1.5 * 60.) < 20.);
        for n in [CELLS / 2, CELLS, 2 * CELLS] {
            let mut wave = Wave::new(n);
            let mut room = vec![0.; n];
            let wet = wave.advance(p, 60., h, false, &mut room, |_, _| {});
            let midnight = wave.mean().mobile_m;
            let dry = wave.advance(p, 60., 0., true, &mut room, |_, _| {});
            // Outlet still in uniform region. Sum at most n local flux
            // updates with the factored power integral and n strip depths.
            let tol = (n * 24) as f64 * f64::EPSILON * h;
            assert!((wet.runoff - q / 2.5).abs() < tol);
            assert!((midnight - h + q / 2.5).abs() < tol);
            assert!((dry.runoff - q).abs() < tol);
            assert!((wave.mean().mobile_m - midnight + q).abs() < tol);
            eprintln!(
                "n={n} wet={} mobile={midnight} dry={}",
                wet.runoff, dry.runoff
            );
        }
    }

    #[test]
    fn mr08_uniform_excess_converges_to_qinf() {
        // Compare both branches against the uniform-plane contract,
        // with constant excess during rain and constant loss after cutoff.
        let h = 0.080 / 60.;
        let t = 60.;
        let f = 1e-6;
        for length in [1., 20., 80.] {
            let p = plane(length, 0.);
            let exact =
                crate::event::recession_runoff(h as f32, t as f32, f as f32, length, 1.) as f64;
            let mut previous = f64::INFINITY;
            for n in [CELLS / 2, CELLS, 2 * CELLS, 4 * CELLS] {
                let mut wave = Wave::new(n);
                let mut room = vec![2.; n];
                let wet = wave.advance(p, t, h, false, &mut room, |_, _| {});
                let dry = wave.advance(Plane { ks: f, ..p }, h / f, 0., true, &mut room, |_, _| {});
                let q = wet.runoff + dry.runoff;
                let error = (q - exact).abs();
                eprintln!(
                    "L={length} n={n} wet={} q={q} exact={exact} error={error} entry={} mobile={}",
                    wet.runoff,
                    dry.entry,
                    wave.mean().mobile_m
                );
                assert!(
                    (q + dry.entry + wave.mean().mobile_m - h).abs()
                        <= (n * n * 64) as f64 * f64::EPSILON * h
                );
                assert!(error < previous);
                previous = error;
            }
        }
    }

    #[test]
    fn midnight_ponding_through_recession() {
        let mut p = plane(1., 1e-6);
        p.suction = 0.01;
        for n in [CELLS / 2, CELLS, 2 * CELLS] {
            let mut wave = Wave::new(n);
            let mut room = vec![2.; n];
            let (mut supplied, mut entered, mut excess, mut q, mut recovered) =
                (0., 0., 0., 0., 0.);
            for i in 1..=120 {
                let rain = if i <= 60 { 0.08 / 60. } else { 0. };
                let a = wave.advance(p, 60., rain, rain == 0., &mut room, |_, _| {});
                entered += a.entry;
                excess += a.excess;
                supplied += rain;
                q += a.runoff;
                recovered += a.reinfiltration;
                let water = wave.mean().mobile_m;
                // Each REAL forcing conversion bounds the accumulated f64 steps.
                assert!(
                    (supplied - entered - q - water).abs() < f64::from(f32::EPSILON) * supplied
                );
                if [30, 31, 60, 61].contains(&i) || !wave.active() {
                    eprintln!(
                        "n={n} minute={i} entry={entered} excess={excess} mobile={water} q={q} recovery={recovered}"
                    );
                }
                if i == 60 {
                    let fp = p.ks * p.suction / (0.08 / 3600. - p.ks);
                    let residual = entered
                        - fp
                        - p.suction * ((entered + p.suction) / (fp + p.suction)).ln()
                        - p.ks * (3600. - fp / (0.08 / 3600.));
                    assert!(residual.abs() < f64::from(f32::EPSILON) * entered);
                    assert!(water > 0.);
                    assert_eq!(recovered, 0.);
                }
                if !wave.active() {
                    break;
                }
            }
            assert!(!wave.active() && recovered > 0.);
            assert!((q + recovered - excess).abs() < f64::from(f32::EPSILON) * supplied);
        }
    }
}
