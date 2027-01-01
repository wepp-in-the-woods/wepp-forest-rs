//! Conservative kinematic wave for timed storms. Forest RDAT's local alpha
//! and QINF's q = alpha h^(3/2). See openWEPP ce22bcd ofe_routing/
//! kinematic_wave.rs for the celerity constraint. Here each cell, including
//! the runon boundary, can reinfiltrate under the same Green-Ampt law.
use crate::event::ponding::{Flux, Plane, Ponding};
use crate::infiltration::ponded_depth;

// Adjacent strips often give the Green-Ampt solver identical arguments.
// Only the solved depth is shared. Supply and soil room belong to each strip.
fn reuse_ponded_depth(
    mut solve: impl FnMut(f64, f64, f64) -> f64,
) -> impl FnMut(f64, f64, f64) -> f64 {
    let mut last = None;
    move |driving, front, suction| {
        let key = [driving, front, suction].map(f64::to_bits);
        if let Some((previous, depth)) = last {
            if previous == key {
                return depth;
            }
        }
        let depth = solve(driving, front, suction);
        last = Some((key, depth));
        depth
    }
}

/// Fixed reference, also used by the independent peak and furrow grids.
pub(super) const CELLS: usize = 32;

/// Development grid from the Stage 2A.3 refinement study. Each OFE
/// has equal strips no longer than this target, in metres.
pub(super) const DISTRIBUTED_SPACING_M: f64 = 2.0;

/// Keep soil and management boundaries. The last strip has the same
/// area as its neighbors, even if the OFE is shorter than the target.
/// None retains the fixed grid for the existing timed runner.
pub(super) fn cell_count(length_m: f64, target_m: Option<f64>) -> usize {
    target_m.map_or(CELLS, |dx| ((length_m / dx).ceil() as usize).max(1))
}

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

/// The timestamp starts the receiving interval. For explicit direct
/// packets it is the upstream step end. Connected implicit steps share a
/// start. A return volume supplies the entire receiving hour.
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

/// Strip depths after soil entry and before discharge. Implicit steps
/// include incoming water in the same interval. Explicit steps take it next.
#[derive(Clone, Copy, Debug, Default)]
pub(super) struct Strip {
    pub spill: f64,
    pub mobile: f64,
    pub out: f64,
}

/// Fractions withdrawn from each successive donor by Ponding::step.
/// Only connected chemistry receivers need this history.
#[derive(Default, Clone, Copy, PartialEq)]
pub(super) struct Mixing {
    pub local_entry: f64,
    pub spill: f64,
    pub reinfiltration: f64,
    pub capture: f64,
}

/// Scratch for one OFE solve. Every advance overwrites every strip.
/// An idle day needs soil room, but no hydraulic or mixing records.
pub(super) struct Workspace {
    // Explicit wave inlet in m/s over the first strip and its normal depth.
    pub clean_rate: f64,
    normal_depth: f64,
    pub room: Vec<f64>,
    strips: Vec<Strip>,
    mixing: Vec<Mixing>,
}

impl Workspace {
    pub fn set_return(&mut self, plane: Plane, depth: f64, seconds: f64) {
        self.clean_rate = depth * self.room.len() as f64 / seconds;
        let q = depth * f64::from(plane.length) / seconds;
        self.normal_depth = if q > 0. && plane.alpha > 0. {
            (q / f64::from(plane.alpha)).powf(2. / 3.)
        } else {
            0.
        };
    }
    pub fn step(&self, start: f64, end: f64, rain_rate: f64) -> Step<'_> {
        Step {
            start,
            end,
            dt: end - start,
            rain_rate,
            strips: &self.strips,
            mixing: Some(&self.mixing),
        }
    }
    pub fn new(room: Vec<f64>) -> Self {
        Self {
            room,
            clean_rate: 0.,
            normal_depth: 0.,
            strips: Vec::new(),
            mixing: Vec::new(),
        }
    }
}

/// Borrowed view of one accepted advance, shared by all consumers.
#[derive(Clone, Copy)]
pub(super) struct Step<'a> {
    pub mixing: Option<&'a [Mixing]>,
    pub start: f64,
    pub end: f64,
    pub dt: f64,
    pub rain_rate: f64,
    pub strips: &'a [Strip],
}

struct Interval {
    start: f64,
    end: f64,
    dt: f64,
    rain_rate: f64,
}

/// A single mesh and mixing policy apply for the whole OFE day.
// Distributed sediment uses the clock and direct water at the toe. Keep
// dt explicitly. Subtracting rounded absolute endpoints can change it.
#[derive(Clone, Copy)]
pub(super) struct Face {
    pub start: f64,
    pub end: f64,
    pub dt: f64,
    pub depth: f64,
}

impl Steps {
    pub fn replay(&self) -> impl Iterator<Item = (Face, Option<Step<'_>>)> {
        let outlet = self.faces.iter().map(|&f| (f, None));
        let full = self.strip_records().map(|s| {
            let face = Face {
                start: s.start,
                end: s.end,
                dt: s.dt,
                depth: s.outlet_depth(),
            };
            (face, Some(s))
        });
        outlet.chain(full)
    }
}

/// Store each strip field in step order without per-step allocations.
#[derive(Default)]
pub(super) struct Steps {
    pub faces: Vec<Face>,
    cells: usize,
    intervals: Vec<Interval>,
    strips: Vec<Strip>,
    mixing: Vec<Mixing>,
}

impl Steps {
    pub fn push(&mut self, step: Step<'_>) {
        debug_assert!(self.intervals.is_empty() || self.cells == step.strips.len());
        debug_assert!(self.intervals.is_empty() || self.mixing.is_empty() == step.mixing.is_none());
        self.cells = step.strips.len();
        self.intervals.push(Interval {
            start: step.start,
            end: step.end,
            dt: step.dt,
            rain_rate: step.rain_rate,
        });
        self.strips.extend_from_slice(step.strips);
        if let Some(rows) = step.mixing {
            debug_assert_eq!(rows.len(), self.cells);
            self.mixing.extend_from_slice(rows);
        }
    }

    pub fn len(&self) -> usize {
        self.intervals.len() + self.faces.len()
    }

    pub fn iter(&self) -> impl ExactSizeIterator<Item = Step<'_>> + DoubleEndedIterator {
        assert!(self.faces.is_empty(), "strip consumer needs full recording");
        self.strip_records()
    }

    fn strip_records(&self) -> impl ExactSizeIterator<Item = Step<'_>> + DoubleEndedIterator {
        self.intervals.iter().enumerate().map(|(i, t)| {
            let range = i * self.cells..(i + 1) * self.cells;
            Step {
                start: t.start,
                end: t.end,
                dt: t.dt,
                rain_rate: t.rain_rate,
                strips: &self.strips[range.clone()],
                mixing: (!self.mixing.is_empty()).then(|| &self.mixing[range]),
            }
        })
    }

    #[cfg(test)]
    pub fn prefix(&self, len: usize) -> Self {
        let mut prefix = Self::default();
        for s in self.iter().take(len) {
            prefix.push(s);
        }
        prefix
    }
}

#[derive(Debug, Default, PartialEq)]
pub(super) struct Balance {
    pub entry: f64,
    pub excess: f64,
    pub reinfiltration: f64,
    pub capture: f64,
    pub runoff: f64,
}

impl Step<'_> {
    pub fn outlet_depth(&self) -> f64 {
        self.strips.last().unwrap().out / self.strips.len() as f64
    }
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

    pub fn len(&self) -> usize {
        self.cells.len()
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

    // Only direct wave crossings are instantaneous. Clean return uses
    // the boundary rate even when both arrive at the same endpoint.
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
        let mut work = Workspace::new(room.to_vec());
        let balance =
            self.advance_observed(plane, dt, rain, dry, &mut work, |_, end, _, _, _, out| {
                if out > 0. {
                    emit(end, out);
                }
            });
        room.copy_from_slice(&work.room);
        balance
    }

    pub fn advance_observed(
        &mut self,
        plane: Plane,
        dt: f64,
        rain: f64,
        dry: bool,
        work: &mut Workspace,
        mut emit: impl FnMut(f64, f64, f64, &[Strip], Option<&[Mixing]>, f64),
    ) -> Balance {
        let n = self.cells.len() as f64;
        let Workspace {
            room,
            clean_rate,
            normal_depth,
            strips,
            mixing,
        } = work;
        debug_assert_eq!(room.len(), self.len());
        strips.resize(self.len(), Strip::default());
        if self.track_runon {
            mixing.resize(self.len(), Mixing::default());
        }
        let dx = f64::from(plane.length) / n;
        let alpha = f64::from(plane.alpha);
        let mut sum = Balance::default();
        let mut elapsed = 0.;
        while elapsed < dt {
            // Bound the largest characteristic speed dq/dh over the
            // proposed step, even on a dry start or a capacity reduction.
            let peak = self
                .cells
                .iter()
                .map(|c| c.mobile_m + (c.retained_m - plane.depression).max(0.))
                .fold(0., f64::max);
            let left = dt - elapsed;
            // Under this CFL bound the inlet adds at most 2/3 of
            // its normal depth in one step, even on an empty strip.
            let speed = 1.5 * alpha * (peak + *normal_depth + rain * (left / dt)).sqrt();
            let step = if speed > 0. {
                left.min(dx / speed)
            } else {
                left
            };
            assert!(elapsed + step > elapsed, "non-advancing wave step");
            self.cells[0].mobile_m += *clean_rate * step;
            let mut incoming = 0.;
            let mut solve = reuse_ponded_depth(ponded_depth);
            for (i, ((cell, space), strip)) in self
                .cells
                .iter_mut()
                .zip(room.iter_mut())
                .zip(strips.iter_mut())
                .enumerate()
            {
                let start = cell.mobile_m;
                let local = cell.retained_m + rain * (step / dt);
                *space += plane.percolation * step;
                // With no soil room or moving water, a supply that fits
                // in storage stays put. The upstream face still arrives
                // at the end of this step and can sustain the front.
                if *space == 0. && start == 0. && local <= plane.depression {
                    cell.retained_m = local;
                    cell.mobile_m = incoming;
                    cell.ponded = local > 0. || incoming > 0.;
                    if dry && !cell.ponded {
                        cell.front_m = 0.;
                    }
                    *strip = Strip::default();
                    if self.track_runon {
                        mixing[i] = Mixing::default();
                    }
                    incoming = 0.;
                    continue;
                }
                let f = if *space == 0. && local >= plane.depression {
                    // Full depressions cannot capture moving water.
                    // Only the local surplus joins the existing flow.
                    let excess = local - plane.depression;
                    cell.retained_m = plane.depression;
                    cell.mobile_m += excess;
                    Flux {
                        excess,
                        ..Default::default()
                    }
                } else {
                    // An arrival sustains the front even after rain stops.
                    cell.step(
                        plane,
                        step,
                        rain * (step / dt),
                        dry && incoming == 0. && (i > 0 || *clean_rate == 0.),
                        *space,
                        &mut solve,
                    )
                };
                if self.track_runon {
                    mixing[i] = Mixing::from_flux(&f, local, start);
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
            emit(
                start,
                elapsed,
                step,
                strips,
                self.track_runon.then_some(mixing.as_slice()),
                incoming / n,
            );
        }
        sum.entry /= n;
        sum.excess /= n;
        sum.reinfiltration /= n;
        sum.capture /= n;
        sum.runoff /= n;
        sum
    }
}

// Set x = k sqrt(supply), w = sqrt(h/supply). Tabulate the positive
// solution of w²(1 + xw) = 1. The exponent and high fraction bits of
// 1 + x select the interval. With 64 intervals per doubling the relative
// interpolation error is at most (5/4) sqrt(65/64) / (8 * 64²).
// See stage4c/hourly/discharge.md in the variable-width work package.
const FRACTION_BITS: u32 = 6;
const INDEX_SHIFT: u32 = f64::MANTISSA_DIGITS - 1 - FRACTION_BITS;
const INTERVALS: usize = 32 << FRACTION_BITS; // 16 KiB plus the final knot
static ROOTS: [f64; INTERVALS + 1] = {
    let mut table = [0.; INTERVALS + 1];
    let mut i = 0;
    while i <= INTERVALS {
        let x = f64::from_bits(1f64.to_bits() + ((i as u64) << INDEX_SHIFT)) - 1.;
        let (mut lo, mut hi) = (0., 1.);
        table[i] = loop {
            let w = (lo + hi) / 2.;
            if w == lo || w == hi {
                break w;
            }
            if w * w * (1. + x * w) < 1. {
                lo = w;
            } else {
                hi = w;
            }
        };
        i += 1;
    }
    table
};

// Divide the supply using u = k sqrt(h). Compute the smaller depth
// directly, including during long recessions, and subtract it once.
fn discharge(supply: f64, k: f64) -> (f64, f64) {
    if supply == 0. {
        return (0., 0.);
    }
    let x = k * supply.sqrt();
    let bits = (1. + x).to_bits() - 1f64.to_bits();
    let index = bits >> INDEX_SHIFT;
    let u = if index < INTERVALS as u64 {
        let i = index as usize;
        const SCALE: u64 = 1 << INDEX_SHIFT;
        let t = (bits & (SCALE - 1)) as f64 / SCALE as f64;
        x * (ROOTS[i] + t * (ROOTS[i + 1] - ROOTS[i]))
    } else {
        newton_ratio(supply, k)
    };
    if u <= 1. {
        let out = supply * u / (1. + u);
        (supply - out, out)
    } else {
        let stored = supply / (1. + u);
        (stored, supply - stored)
    }
}

// Above the table, solve h + k h^(3/2) = supply from the upper bound.
// The root is unique and the Newton iterates decrease.
fn newton_ratio(supply: f64, k: f64) -> f64 {
    let mut h = supply;
    loop {
        let c = k * h.sqrt();
        let next = (supply + 0.5 * c * h) / (1. + 1.5 * c);
        // One final Newton update squares a sqrt(epsilon) relative error.
        if h - next <= f64::EPSILON.sqrt() * h {
            return k * next.sqrt();
        }
        h = next;
    }
}

impl Mixing {
    fn from_flux(f: &Flux, local: f64, start: f64) -> Self {
        let share = |taken: f64, supply: f64| {
            if supply > 0. {
                (taken / supply).min(1.)
            } else {
                0.
            }
        };
        Self {
            local_entry: share(f.entry, local),
            spill: share(f.excess, local - f.entry),
            reinfiltration: share(f.reinfiltration, start),
            capture: share(f.capture, start - f.reinfiltration),
        }
    }
}

impl Wave {
    // Backward upwind finite volumes. All incoming depths are integrated
    // over dt. Strip outflow is immediately available on the same interval.
    pub fn interval(
        &mut self,
        p: Plane,
        dt: f64,
        rain: f64,
        dry: bool,
        inlet: f64,
        w: &mut Workspace,
    ) -> Balance {
        let mut sum = Balance::default();
        let n = self.len() as f64;
        let mut incoming = inlet * n;
        let k = f64::from(p.alpha) * dt * n / f64::from(p.length);
        if self.track_runon {
            w.strips.resize(self.len(), Strip::default());
            w.mixing.resize(self.len(), Mixing::default());
        }
        for (i, (cell, room)) in self.cells.iter_mut().zip(&mut w.room).enumerate() {
            cell.mobile_m += incoming;
            let start = cell.mobile_m;
            let local = rain + cell.retained_m;
            let f = if *room == 0. {
                // No entry. Fill depression storage from local water first.
                let (excess, capture) = if local >= p.depression {
                    let excess = local - p.depression;
                    cell.retained_m = p.depression;
                    cell.mobile_m += excess;
                    (excess, 0.)
                } else {
                    let capture = start.min(p.depression - local);
                    cell.retained_m = local + capture;
                    cell.mobile_m = start - capture;
                    (0., capture)
                };
                if dry && incoming == 0. && cell.retained_m == 0. && cell.mobile_m == 0. {
                    cell.front_m = 0.;
                }
                Flux {
                    excess,
                    capture,
                    ..Default::default()
                }
            } else {
                let f = cell.step_bounded(p, dt, rain, dry && incoming == 0., *room);
                *room -= f.entry;
                sum.entry += f.entry;
                sum.reinfiltration += f.reinfiltration;
                f
            };
            sum.excess += f.excess;
            sum.capture += f.capture;
            let mobile = cell.mobile_m;
            (cell.mobile_m, incoming) = discharge(mobile, k);
            cell.ponded = cell.mobile_m > 0. || cell.retained_m > 0.;
            if self.track_runon {
                w.strips[i] = Strip {
                    spill: f.excess,
                    mobile,
                    out: incoming,
                };
                w.mixing[i] = Mixing::from_flux(&f, local, start);
            }
        }
        sum.entry /= n;
        sum.excess /= n;
        sum.capture /= n;
        sum.reinfiltration /= n;
        sum.runoff = incoming / n;
        sum
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    // Linear interpolation of w (see ROOTS). The relative law residual
    // is bounded by 1 - (1 + error)^(-3/2) <= 1.5 * error.
    fn interpolation_bound() -> f64 {
        let n = (1 << FRACTION_BITS) as f64;
        1.25 * (1. + 1. / n).sqrt() / (8. * n * n)
    }

    #[test]
    fn implicit_discharge_closes_storage_and_the_kinematic_law() {
        // Include very shallow recession, dry and level strips and fast
        // drainage. The upper bound on outflow is the actual supply.
        for s in [0., 1e-24, 1e-12, 0.001, 0.25] {
            for k in [0., 0.1, 1., 1e3, 1e6] {
                let (h, out) = discharge(s, k);
                assert!(h >= 0. && out >= 0. && h <= s && out <= s);
                assert!((h + out - s).abs() <= f64::EPSILON * s);
                let tolerance = 1.5 * interpolation_bound() + 8. * f64::EPSILON;
                assert!((k * h.sqrt() * h - out).abs() <= tolerance * out);
            }
        }
    }

    #[test]
    fn lookup_preserves_both_depths_through_the_newton_boundary() {
        let mut previous = (1., 0.);
        let n = (1 << FRACTION_BITS) as f64;
        for exponent in 0..32 {
            for j in 0..2 << FRACTION_BITS {
                let k = 2f64.powi(exponent) * (1. + f64::from(j) / (2. * n)) - 1.;
                let (h, q) = discharge(1., k);
                assert!(0. < h && h <= previous.0 && q >= previous.1 && q < 1.);
                assert!((h + q - 1.).abs() <= f64::EPSILON);
                let u = newton_ratio(1., k);
                for (actual, reference) in [(h, 1. / (1. + u)), (q, u / (1. + u))] {
                    assert!(
                        (actual - reference).abs()
                            <= (interpolation_bound() + 8. * f64::EPSILON) * reference
                    );
                }
                previous = (h, q);
            }
        }
        let edge = 2f64.powi(32) - 1.;
        for k in [edge.next_down(), edge, edge.next_up(), 2. * edge] {
            let (h, q) = discharge(1., k);
            assert!(h > 0. && q < 1.);
            assert!((h + q - 1.).abs() <= f64::EPSILON);
            assert!((k * h.sqrt() * h - q).abs() <= 8. * f64::EPSILON * q);
        }
    }

    #[test]
    fn full_soil_still_captures_runon_and_retires_a_dry_front() {
        let mut p = plane(2., 1e-7);
        p.depression = 0.002;
        for rain in [
            0.,
            p.depression.next_down(),
            p.depression,
            p.depression.next_up(),
        ] {
            for inlet in [0., 1e-24, 0.001, 0.01] {
                for dry in [false, true] {
                    let mut wave = Wave::new(1);
                    wave.track_runon = true;
                    wave.cells[0].front_m = 0.04;
                    let mut reference = wave.cells[0];
                    reference.mobile_m += inlet;
                    let f = reference.step(p, 600., rain, dry && inlet == 0., 0., ponded_depth);
                    let mut w = Workspace::new(vec![0.]);
                    let balance = wave.interval(p, 600., rain, dry, inlet, &mut w);
                    assert_eq!(balance.entry, 0.);
                    assert_eq!(balance.reinfiltration, 0.);
                    assert_eq!((balance.capture, balance.excess), (f.capture, f.excess));
                    assert_eq!(wave.cells[0].front_m, reference.front_m);
                    assert_eq!(wave.cells[0].retained_m, reference.retained_m);
                    assert!(w.mixing[0] == Mixing::from_flux(&f, rain, inlet));
                    let total = wave.cells[0].retained_m + wave.cells[0].mobile_m + balance.runoff;
                    assert!((total - (rain + inlet)).abs() <= 2. * f64::EPSILON * (rain + inlet));
                }
            }
        }
    }

    #[test]
    fn physical_mesh_preserves_short_elements_and_spacing_multiples() {
        for dx in [1_f64, 2., 5., 10., 20.] {
            assert_eq!(cell_count(dx / 2., Some(dx)), 1);
            for n in [1, 2, 7, 32] {
                let length = dx * n as f64;
                for (l, count) in [
                    (length.next_down(), n),
                    (length, n),
                    (length.next_up(), n + 1),
                ] {
                    let cells = cell_count(l, Some(dx));
                    assert_eq!(cells, count);
                    assert!(l / cells as f64 <= dx);
                }
            }
        }
        assert_eq!(cell_count(1., None), CELLS);
    }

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
    fn saturated_storage_spills_only_above_capacity_and_clears_old_records() {
        let p = Plane {
            depression: 0.01,
            ..plane(2., 1e-6)
        };
        let mut work = Workspace::new(vec![0.]);
        let mut w = Wave::new(1);
        w.track_runon = true;
        for rain in [
            p.depression.next_up(),
            p.depression,
            p.depression.next_down(),
        ] {
            w.cells[0] = Ponding::default();
            let b = w.advance_observed(p, 1., rain, false, &mut work, |_, _, _, strips, mix, _| {
                let spill = (rain - p.depression).max(0.);
                assert_eq!(strips[0].spill, spill);
                assert_eq!(strips[0].mobile, spill);
                assert_eq!(mix.unwrap()[0].spill, spill / rain);
            });
            assert_eq!(b.entry, 0.);
            assert_eq!(w.cells[0].retained_m, rain.min(p.depression));
        }
    }

    #[test]
    fn saturated_moving_water_fills_only_the_remaining_depression() {
        let p = Plane {
            depression: 0.125,
            alpha: 0.,
            ..plane(3., 1e-6)
        };
        let mut wave = Wave::new(3);
        wave.track_runon = true;
        let mut work = Workspace::new(vec![0.; 3]);
        for (cell, retained) in wave.cells.iter_mut().zip([0., 0.0625, 0.125]) {
            cell.mobile_m = 0.25;
            cell.retained_m = retained;
        }
        let b = wave.advance_observed(
            p,
            1.,
            0.0625,
            false,
            &mut work,
            |_, _, _, strips, mix, _| {
                let mix = mix.unwrap();
                assert_eq!(mix[0].capture, 0.25);
                assert!(mix[1] == Mixing::default());
                assert_eq!(mix[2].spill, 1. / 3.);
                assert_eq!(strips[2].spill, 0.0625);
            },
        );
        assert_eq!(b.excess, 0.0625 / 3.);
        assert_eq!(b.capture, b.excess);
        for (cell, mobile) in wave.cells.iter().zip([0.1875, 0.25, 0.3125]) {
            assert_eq!(cell.mobile_m, mobile);
            assert_eq!(cell.retained_m, p.depression);
        }
    }

    #[test]
    fn saturated_arrival_preserves_front_but_does_not_cross_twice() {
        let mut w = Wave::new(3);
        for cell in &mut w.cells {
            cell.front_m = 0.1;
        }
        w.cells[0].mobile_m = 0.25;
        let mut room = [0.; 3];
        let b = w.advance(
            plane(3., 1e-6),
            1.,
            0.,
            true,
            &mut room,
            |_, _| unreachable!(),
        );
        assert_eq!(b, Balance::default());
        assert_eq!(w.cells[1].mobile_m, 0.125);
        assert!(w.cells[1].ponded);
        assert_eq!(w.cells[1].front_m, 0.1);
        assert_eq!(w.cells[2], Ponding::default());
    }

    #[test]
    fn ponded_depth_reuse_requires_all_three_exact_inputs() {
        // A bisection can return the same depth for different inputs.
        // Return the call number so even those misses are observable.
        let (driving, front, suction) = (0.125_f64, 0.25_f64, 0.5_f64);
        for changed in [
            (driving.next_up(), front, suction),
            (driving, front.next_up(), suction),
            (driving, front, suction.next_up()),
        ] {
            let mut calls = 0;
            let mut solve = reuse_ponded_depth(|_, _, _| {
                calls += 1;
                f64::from(calls)
            });
            assert_eq!(solve(driving, front, suction), 1.);
            assert_eq!(solve(driving, front, suction), 1.);
            assert_eq!(solve(changed.0, changed.1, changed.2), 2.);
            assert_eq!(solve(driving, front, suction), 3.);
        }
    }

    #[test]
    fn ponded_depth_reuse_keeps_supply_and_room_local() {
        // Same front and driving depth. Limit by capacity, water and soil
        // room respectively. Disable routing to inspect each strip directly.
        let p = Plane {
            suction: 0.01,
            alpha: 0.,
            ..plane(6., 1e-6)
        };
        let dt = 60.;
        let depth = ponded_depth(p.ks * dt, 0., p.suction);
        let supply = [2. * depth, depth / 2., 2. * depth];
        let mut room = [2. * depth, 2. * depth, depth / 4.];
        let mut wave = Wave::new(3);
        for (cell, water) in wave.cells.iter_mut().zip(supply) {
            cell.mobile_m = water;
            cell.ponded = true;
        }
        let initial_room = room;
        wave.advance(p, dt, 0., false, &mut room, |_, _| {});
        for (i, entry) in [depth, depth / 2., depth / 4.].into_iter().enumerate() {
            assert_eq!(wave.cells[i].front_m, entry);
            assert_eq!(wave.cells[i].mobile_m, supply[i] - entry);
            assert_eq!(room[i], initial_room[i] - entry);
        }
    }

    // Adapted from openWEPP ce22bcd ofe_routing/d10b_reconciliation_tests.rs.
    // Same dx and step across every seam. Boundary water is accepted at
    // the start of the next step just as for an interior upwind face.
    fn uniform(parts: usize, cells: usize) -> (f64, f64) {
        let length = 10.;
        let width = 4.;
        let rate = 1e-4;
        let steady_h: f64 = 0.01; // alpha=1, h^(3/2) = rate * length
        let tc = steady_h / rate;
        let dx = length / cells as f64;
        let area = width * length / parts as f64;
        let n = cell_count(length / parts as f64, Some(dx));
        assert_eq!(n * parts, cells);
        let mut waves = vec![Wave::new(n); parts];
        let mut pending = vec![0.; parts];
        let mut room = Workspace::new(vec![0.; n]);
        let p = plane((length / parts as f64) as f32, 0.);
        let mut outlet = 0.;
        let mut supplied = 0.;
        let mut errors = [0.; 2];
        let mut peak = 0_f64;
        let mut steps = 0;
        // After cutoff x=h^(3/2)/R + 1.5 sqrt(h) t. At t=7Tc/6
        // the toe depth is h_eq/4. Integrate h dx along this profile.
        for (stage, (duration, r, h)) in
            [(2. * tc, rate, steady_h), (7. * tc / 6., 0., steady_h / 4.)]
                .into_iter()
                .enumerate()
        {
            let mut left = duration;
            while left > 0. {
                // No strip can exceed total rain at any time.
                let dt = left.min(dx / (1.5 * (rate * 2. * tc).sqrt()));
                left -= dt;
                steps += 1;
                supplied += r * dt * width * length;
                let mut arriving = 0.;
                for (i, w) in waves.iter_mut().enumerate() {
                    let before = w.mean().mobile_m * area;
                    w.accept(pending[i], area);
                    let mut calls = 0;
                    let b = w.advance_observed(
                        p,
                        dt,
                        r * dt,
                        r == 0.,
                        &mut room,
                        |start, end, s, strips, _, _| {
                            calls += 1;
                            assert!(end > start);
                            for strip in strips {
                                assert!(strip.mobile >= strip.out && strip.out >= 0.);
                                assert!(
                                    1.5 * strip.mobile.sqrt() * s / dx <= 1. + 4. * f64::EPSILON
                                );
                            }
                        },
                    );
                    assert_eq!(calls, 1);
                    assert!(
                        w.cells
                            .iter()
                            .all(|c| c.mobile_m >= 0. && c.retained_m == 0.)
                    );
                    let actual = w.mean().mobile_m * area;
                    let out = b.runoff * area;
                    let input = before + pending[i] + r * dt * area;
                    assert!(
                        (input - out - actual).abs() <= (2 * n + 16) as f64 * f64::EPSILON * input
                    );
                    pending[i] = arriving;
                    arriving = out;
                }
                if stage == 0 {
                    peak = peak.max(arriving / dt);
                }
                outlet += arriving;
            }
            let stock = waves.iter().map(|w| w.mean().mobile_m * area).sum::<f64>()
                + pending.iter().sum::<f64>();
            assert!(
                (supplied - stock - outlet).abs()
                    <= ((steps + cells) * 32) as f64 * f64::EPSILON * supplied
            );
            let exact = width
                * (0.6 * h.powf(2.5) / rate
                    + if stage == 1 {
                        0.5 * duration * h.powf(1.5)
                    } else {
                        0.
                    });
            errors[stage] = (stock - exact).abs();
        }
        // Once the rising characteristic reaches the outlet the exact
        // rate is R W L. Resolve that contributing length to within dx.
        assert!((peak - width * rate * length).abs() <= width * rate * dx);
        eprintln!(
            "parts={parts} cells={cells} peak_m3_s={peak} out_m3={outlet} errors_m3={errors:?}"
        );
        (outlet, errors.iter().sum())
    }

    #[test]
    fn equal_mesh_subdivision_and_recession() {
        let (reference, _) = uniform(1, 320);
        for parts in [2, 5, 10, 20, 40] {
            let (out, _) = uniform(parts, 320);
            assert!((reference - out).abs() <= 320. * 32. * f64::EPSILON * reference);
        }
        let mut last = f64::INFINITY;
        for cells in [40, 80, 160, 320] {
            let (_, error) = uniform(1, cells);
            assert!(error < last);
            last = error;
        }
    }
    // No soil exchange. Compare the same 40 faces on a shared clock with
    // every possible number of reaches, including uneven subdivisions.
    #[test]
    fn shared_face_has_one_step_residence_on_either_side_of_a_seam() {
        let cells = 40;
        let dt = 1.;
        let dx = 1.;
        let width = 4.;
        let pulse = 0.25; // m³, gives c dt/dx = 0.375 at the wettest face.
        let mut reference = vec![];
        for parts in 1..=cells {
            let mut reaches: Vec<_> = (0..parts)
                .map(|i| {
                    let n = (i + 1) * cells / parts - i * cells / parts;
                    (Wave::new(n), Workspace::new(vec![0.; n]), 0.)
                })
                .collect();
            reaches[0].2 = pulse;
            for tick in 0..2 * cells {
                let mut release = 0.;
                let mut faces = vec![];
                for (wave, work, pending) in &mut reaches {
                    let area = wave.len() as f64 * dx * width;
                    wave.accept(*pending, area);
                    *pending = release;
                    let b = wave.advance_observed(
                        plane(wave.len() as f32, 0.),
                        dt,
                        0.,
                        true,
                        work,
                        |_, _, step, strips, _, _| {
                            assert_eq!(step, dt);
                            faces.extend(strips.iter().map(|s| s.out * width * dx));
                        },
                    );
                    release = b.runoff * area;
                }
                if parts == 1 {
                    assert!(faces[tick.min(cells - 1) + 1..].iter().all(|q| *q == 0.));
                    reference.push(faces);
                } else {
                    // Each seam divides and multiplies by reach count on
                    // release and admission. Propagate over elapsed steps.
                    for (a, b) in faces.iter().zip(&reference[tick]) {
                        assert!((a - b).abs() <= (tick + 1) as f64 * 16. * f64::EPSILON * pulse);
                    }
                }
            }
        }
    }

    // Isolate the first step after an instantaneous direct packet from the
    // donor. At fixed packet volume V, h=V/(W dx) and Q=W alpha h^(3/2).
    #[test]
    fn first_contact_after_direct_packet_scales_with_receiving_strip() {
        let width = 4.;
        let length = 4.;
        let volume = 0.03125;
        for cells in [1, 2, 4, 8, 16, 32, 64] {
            let dx = length / cells as f64;
            let h: f64 = volume / (width * dx);
            for alpha in [0.5, 2.] {
                let mut p = plane(length as f32, 0.);
                p.alpha = alpha;
                let mut wave = Wave::new(cells);
                wave.accept(volume, length * width);
                let mut work = Workspace::new(vec![0.; cells]);
                let mut first = None;
                wave.advance_observed(p, 1., 0., true, &mut work, |_, _, dt, strips, _, _| {
                    first.get_or_insert((dt, strips[0].out * dx * width / dt));
                });
                let (dt, q) = first.unwrap();
                let exact = width * f64::from(alpha) * h.powf(1.5);
                assert!((q - exact).abs() <= 16. * f64::EPSILON * exact);
                assert_eq!(dt, 1_f64.min(dx / (1.5 * f64::from(alpha) * h.sqrt())));
                eprintln!("PULSE {cells} {alpha} {dt} {q} {exact}");
            }
        }
    }

    // q = h^(3/2), R = 1e-4 m/s, L = 10 m. Tc = 100 s. The average
    // discharge to Tc/2 follows by integrating (Rt)^(3/2) in time.
    // After 2Tc of rain, the recession characteristic from L/8 has
    // h=0.0025 m and reaches L at 7Tc/6 after cutoff.
    #[test]
    #[ignore = "manual spatial and temporal convergence matrix"]
    fn separate_space_and_time_on_rise_and_recession() {
        let rate: f64 = 1e-4;
        let exact_rise = (rate * 50.).powf(1.5) / 2.5;
        let exact_fall = 0.0025_f64.powf(1.5);
        for dt in [0.125_f64, 0.0625, 0.03125] {
            let mut previous = f64::INFINITY;
            for cells in [40, 80, 160, 320] {
                let mut wave = Wave::new(cells);
                let mut work = Workspace::new(vec![0.; cells]);
                let mut rise = 0.;
                for (duration, r) in [(50., rate), (150., rate), (700. / 6., 0.)] {
                    let mut left: f64 = duration;
                    while left > 0. {
                        let step = left.min(dt);
                        let b = wave.advance_observed(
                            plane(10., 0.),
                            step,
                            r * step,
                            r == 0.,
                            &mut work,
                            |_, _, s, _, _, _| assert_eq!(s, step),
                        );
                        if duration == 50. {
                            rise += b.runoff * 10. / duration;
                        }
                        left -= step;
                    }
                }
                let fall = wave.cells.last().unwrap().mobile_m.powf(1.5);
                eprintln!("PLANE {cells} {dt} {rise} {exact_rise} {fall} {exact_fall}");
                // One unresolved strip contributes at most R dx in equilibrium.
                assert!((rise - exact_rise).abs() <= rate * 10. / cells as f64);
                assert!((fall - exact_fall).abs() < previous);
                previous = (fall - exact_fall).abs();
            }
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
