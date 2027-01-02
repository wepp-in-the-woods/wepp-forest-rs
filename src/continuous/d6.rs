//! D6 competing drainage. See docs/work-packages/20261227_subsurface_hydrology/
//! d4 (time integration), d5_integrated (face bound) and d6 (field geometry).
//! Depths are metres over local OFE area. Only volumes cross OFE boundaries.
use super::Flow;

// The first 200 mm cell is split in two. Profile depth is capped at 1,800 mm.
const MAX_LAYERS: usize = 10;
pub(super) type Layers = [f64; MAX_LAYERS];
// First tested resolution meeting the 0.01 mm six-hour pulse budget.
const STEPS: usize = 8;

// W is signed liquid relative to the mobile threshold. Negative W must
// fill before either loss starts. Input and capacities are depths/hour.
fn losses(
    mut w: f64,
    input: f64,
    mut dt: f64,
    kv: f64,
    kh: f64,
    v_max: f64,
    h_max: f64,
) -> (f64, f64) {
    if w < 0.0 {
        if w + input * dt <= 0.0 {
            return (0., 0.);
        }
        dt += w / input;
        w = 0.;
    }
    let mut v = 0.;
    let mut h = 0.;
    let cut = |k: f64, c: f64| if k > 0. { c / k } else { f64::INFINITY };
    let a = cut(kv, v_max);
    let b = cut(kh, h_max);
    let rising = input > (kv * w).min(v_max) + (kh * w).min(h_max);
    // Monotone trajectory. Each cap can be crossed at most once.
    for _ in 0..3 {
        let capped = |x: f64| w > x || (w == x && rising);
        let (dv, cv) = if capped(a) { (0., v_max) } else { (kv, 0.) };
        let (dh, ch) = if capped(b) { (0., h_max) } else { (kh, 0.) };
        let slope = dv + dh;
        let net = input - cv - ch;
        let speed = net - slope * w;
        let mut boundary = if rising {
            f64::INFINITY
        } else {
            f64::NEG_INFINITY
        };
        for x in [a, b] {
            if rising && x > w {
                boundary = boundary.min(x)
            }
            if !rising && x < w {
                boundary = boundary.max(x)
            }
        }
        let mut t = dt;
        if boundary.is_finite() && speed != 0. {
            let tangent = (boundary - w) / speed;
            if tangent >= 0. && tangent < dt && slope * tangent < 1. {
                t = if slope == 0. {
                    tangent
                } else {
                    -(-slope * tangent).ln_1p() / slope
                }
                .min(dt);
            }
        }
        if slope > 0. {
            let x = slope * t;
            let removed = -(-x).exp_m1();
            // Terms through x^3. First omitted term <= x^4/120.
            static SERIES_LIMIT: std::sync::LazyLock<f64> =
                std::sync::LazyLock::new(|| (60. * f64::EPSILON).cbrt());
            let from_input = if x < *SERIES_LIMIT {
                x * (0.5 + x * (-1. / 6. + x / 24.))
            } else {
                1. - removed / x
            };
            let loss = w * removed + net * t * from_input;
            v += loss * (dv / slope);
            h += loss * (dh / slope);
        }
        v += cv * t;
        h += ch * t;
        if t == dt {
            break;
        }
        dt -= t;
        w = boundary;
    }
    (v, h)
}

// Matrix rows give received fractions of one donor volume.
pub(super) type Overlap = [Layers; MAX_LAYERS];
fn overlap(src: Layers, dst: Layers) -> Overlap {
    let mut map = [[0.; MAX_LAYERS]; MAX_LAYERS];
    let last = dst.iter().rposition(|&z| z > 0.).unwrap();
    let mut a = 0.;
    for (i, d) in src.into_iter().enumerate() {
        if d == 0. {
            break;
        }
        let mut b = 0.;
        let mut left = 1_f64;
        for (j, e) in dst.into_iter().enumerate().take(last) {
            let f = (((a + d).min(b + e) - a.max(b)) / d).clamp(0., left);
            map[i][j] = f;
            left -= f;
            b += e;
        }
        map[i][last] = left;
        a += d;
    }
    map
}
pub(super) fn credit(volumes: Layers, map: &Overlap, area: f64) -> Layers {
    let mut result = [0.; MAX_LAYERS];
    for (v, row) in volumes.into_iter().zip(map) {
        if v != 0. {
            for (x, f) in result.iter_mut().zip(row) {
                *x += v / area * f;
            }
        }
    }
    result
}

// The D4 base and hypothetical solutions only predict a shape.
// Only the last returned pair participates in the volume ledger.
#[derive(Clone, Copy)]
struct BinLaw {
    dt: f64,
    kv: f64,
    kh: f64,
    vertical: f64,
    horizontal: f64,
}
impl BinLaw {
    fn solve(self, w: f64, input: f64, kh: f64) -> (f64, f64) {
        losses(
            w,
            input,
            self.dt,
            self.kv,
            kh,
            self.vertical,
            self.horizontal,
        )
    }
    fn integrated(self, [l, w, r]: [f64; 3], input: f64, room: f64) -> (f64, f64) {
        let k = self.kh;
        let base = self.solve(w, input, k);
        if base.1 == 0. || !((l < w && w < r) || (r < w && w < l)) {
            return base;
        }
        let a = base.1 - self.solve(l, input, k).1;
        let b = self.solve(r, input, k).1 - base.1;
        if !(a > 0. && b > 0. || a < 0. && b < 0.) {
            return base;
        }
        let mut size = ((a + b).abs() / 4.).min(a.abs()).min(b.abs());
        // With the same input, the two D4 solutions retain at least
        // this much of their opening difference, even across caps.
        let decay = k + if self.vertical > 0. { self.kv } else { 0. };
        size = size.min((w - l).abs() * (-decay * self.dt).exp());
        let g = size.copysign(a);
        let mut rate = k * ((base.1 + g) / base.1);
        if rate < k && w > 0. {
            // Honour the opening discharge used to credit throughflow.
            let required = (input - room / self.dt - (self.kv * w).min(self.vertical)).max(0.);
            rate = rate.max((required / w).min(k));
        }
        self.solve(w, input, rate)
    }
}

// Liquid thresholds in m, local loss coefficients in 1/h and flux caps in m/h.
#[derive(Clone, Copy, Default, PartialEq)]
pub(super) struct Rates {
    pub guard: f64,
    pub limit: f64,
    pub kv: f64,
    pub kh: f64,
    pub vertical: f64,
    pub horizontal: f64,
}

#[derive(Default)]
pub(super) struct Batch {
    n: usize,
    area: f64,
    pub dz: Layers,
    pub rates: [Rates; MAX_LAYERS],
    pub state: Layers,
    pub opening: Layers,
    pub flows: Option<Vec<Flow>>,
    pub deep: f64,
    source: Layers,
    pub carry: Layers,
    pub diverted: f64, // m³ returned from a receiver without soil
    total: Layers,
    smooth: [bool; MAX_LAYERS],
    pub map: Overlap,
}

impl Batch {
    pub fn new(n: usize, area: f64, flows: Option<Vec<Flow>>) -> Self {
        Self {
            n,
            area,
            flows,
            ..Self::default()
        }
    }
    pub fn set_input(&mut self, input: f64) {
        debug_assert!(
            self.state.iter().all(|s| *s >= 0.) && input >= 0.,
            "input={input:e} state={:?}",
            self.state
        );
        self.opening = self.state;
        // Keep even a subnormal input from overdrawing the second cell.
        self.source[0] = (input * self.dz[0] / (self.dz[0] + self.dz[1])).min(input);
        self.source[1] = input - self.source[0];
    }
    // Reuse the prepared layer laws and overlap map within this day.
    pub fn reset_fluxes(&mut self) {
        self.deep = 0.;
        self.diverted = 0.;
        self.total.fill(0.);
    }
    pub fn lateral(&self) -> f64 {
        self.total[..self.n].iter().sum()
    }
}

// Integrated face eligibility depends on dt. Revisit it when the clock
// changes, even though the layer geometry is constant for the day.
fn prepare_faces(line: &mut [Batch], dt: f64) {
    let count = line.len();
    for x in 0..count {
        let (left, rest) = line.split_at_mut(x);
        let (c, right) = rest.split_first_mut().unwrap();
        if x > 0 && c.n > 0 {
            c.map = overlap(left[x - 1].dz, c.dz);
        }
        for i in 0..c.n {
            // The integrated face bound requires identical local laws
            // and lateral Courant number <= 1/2. Otherwise use the cascade.
            let same = |b: &Batch| b.dz == c.dz && b.area == c.area && b.rates[i] == c.rates[i];
            c.smooth[i] = c.rates[i].kh * dt <= 0.5
                && x > 0
                && x + 1 < count
                && same(&left[x - 1])
                && same(&right[0]);
        }
    }
}

#[cfg(test)]
pub(super) fn sweep(line: &mut [Batch]) {
    let dt = 1. / STEPS as f64;
    prepare_faces(line, dt);
    integrate(line, STEPS, dt);
}

fn integrate(line: &mut [Batch], steps: usize, dt: f64) {
    let count = line.len();
    if line
        .iter()
        .all(|c| (0..c.n).all(|i| c.source[i] == 0. && c.state[i] <= c.rates[i].guard))
    {
        return;
    }
    for _ in 0..steps {
        let mut upstream = [0.; MAX_LAYERS];
        let mut volume = [0.; MAX_LAYERS];
        for x in 0..count {
            // Save the unmodified left value before advancing this column.
            // The right column has yet to advance. Inflow alone is causal.
            let (c, right) = line[x..].split_first_mut().unwrap();
            let opening = c.state;
            let mut supply = c.source;
            if x > 0 && c.n == 0 {
                c.diverted += volume.iter().sum::<f64>();
            } else if x > 0 {
                let add = credit(volume, &c.map, c.area);
                for i in 0..c.n {
                    supply[i] += add[i] / dt;
                }
            }
            // A full receiver can still accept water as it drains. Estimate
            // the available rate from the bottom up before moving any water.
            let mut allowed = f64::INFINITY;
            let mut caps = [0.; MAX_LAYERS];
            for i in (0..c.n).rev() {
                let Rates {
                    guard,
                    limit,
                    kv,
                    kh,
                    vertical: v,
                    horizontal: h,
                } = c.rates[i];
                let w = (opening[i] - guard).max(0.);
                caps[i] = v.min(allowed);
                allowed = ((limit - opening[i]) / dt + (kv * w).min(caps[i]) + (kh * w).min(h)
                    - supply[i])
                    .max(0.);
            }
            // Supply each layer with the actual percolation from above.
            let mut down = 0.;
            volume = [0.; MAX_LAYERS];
            for i in 0..c.n {
                let Rates {
                    guard,
                    limit,
                    kv,
                    kh,
                    horizontal: h,
                    ..
                } = c.rates[i];
                let recharge = supply[i] + down / dt;
                let w = opening[i] - guard;
                let (q, r) = if c.smooth[i] {
                    let stencil = [upstream[i] - guard, w, right[0].state[i] - guard];
                    BinLaw {
                        dt,
                        kv,
                        kh,
                        vertical: caps[i],
                        horizontal: h,
                    }
                    .integrated(stencil, recharge, limit - opening[i])
                } else {
                    losses(w, recharge, dt, kv, kh, caps[i], h)
                };
                let down_in = down;
                let before = opening[i] + supply[i] * dt + down;
                let side = r.min(before);
                down = q.min(before - side);
                // Compensated addition preserves small repeated transfers.
                let change = (supply[i] * dt + down_in - side - down) - c.carry[i];
                let next = opening[i] + change;
                c.carry[i] = (next - opening[i]) - change;
                debug_assert!(next >= 0. && side >= 0. && down >= 0.);
                c.state[i] = next;
                if let Some(log) = &mut c.flows {
                    if down > 0. {
                        log.push(Flow::Down(i, down));
                    }
                    if side > 0. {
                        log.push(Flow::Lateral(i, side));
                    }
                }
                c.total[i] += side;
                volume[i] = side * c.area;
            }
            c.deep += down;
            upstream = opening;
        }
    }
}

use super::hourly;
use std::cell::{Cell, RefCell};
use std::task::{Context, Poll, Waker};

/// All connected elements share one exchange schedule. Bits 24 and 25
/// hold the next day's selections on rectangles. Mapped widths retain
/// their daily reset. See docs/work-packages/20270101_synthetic_hillslopes/transition.
pub(super) struct Refinement {
    hours: Cell<u32>,
    rectangular: bool,
}

impl Refinement {
    fn begin_day(&self) {
        self.hours.set(if self.rectangular {
            self.hours.get() >> 24
        } else {
            0
        });
    }

    pub fn trigger(&self, hour: usize) {
        self.hours.set(self.hours.get() | (0b11 << hour));
    }

    pub fn active(&self, hour: usize) -> bool {
        self.hours.get() & (1 << hour) != 0
    }

    pub fn finish_hour(&self, hour: usize, previous: f64, direct: f64, mineral: f64) {
        if direct > previous {
            self.trigger(hour + 1);
        } else if self.rectangular && direct > 0. && mineral > 0. && self.active(hour) {
            // Keep crediting space freed by drainage while a soil surface
            // still sheds water. Reconsider after just one more hour.
            self.hours.set(self.hours.get() | (1 << (hour + 1)));
        }
    }
}

/// Each task yields once per soil exchange. The extra initial yield on
/// connected slopes lets all elements register their net liquid forcing.
pub(super) async fn synchronize() {
    let mut first = true;
    std::future::poll_fn(|_| {
        if std::mem::take(&mut first) {
            Poll::Pending
        } else {
            Poll::Ready(())
        }
    })
    .await
}

pub(super) struct Line {
    pub batches: RefCell<Vec<Batch>>,
    arrivals: Vec<hourly::Arrivals>,
    refinement: Option<Refinement>,
}
impl Line {
    pub fn new(count: usize, variable_width: bool) -> Self {
        Self {
            batches: RefCell::new((0..count).map(|_| Batch::default()).collect()),
            arrivals: (0..count).map(|_| hourly::Arrivals::default()).collect(),
            refinement: (count > 1).then(|| Refinement {
                hours: Cell::new(0),
                rectangular: !variable_width,
            }),
        }
    }

    pub fn adaptive(&self) -> bool {
        self.refinement.is_some()
    }

    pub fn exchanges(&self, hour: usize) -> usize {
        if self.refinement.as_ref().is_some_and(|r| r.active(hour)) {
            crate::pass_day::PER_HOUR
        } else {
            1
        }
    }

    pub fn link(&self, index: usize) -> Option<hourly::SurfaceLink<'_>> {
        (self.arrivals.len() > 1).then(|| hourly::SurfaceLink {
            inbox: &self.arrivals[index],
            outlet: self.arrivals.get(index + 1),
            refinement: self.refinement.as_ref(),
        })
    }
    // Soil overflow becomes available after the synchronized sweep.
    // Its timestamp opens a full receiving hour, including at midnight.
    pub fn send_return(&self, index: usize, h: usize, return_m3: f64) {
        if return_m3 > 0.
            && let Some(next) = self.arrivals.get(index + 1)
        {
            next.borrow_mut().push_back(super::wave::Arrival {
                at_s: (h + 1) as f64 * hourly::HOUR,
                direct_m3: 0.,
                return_m3,
            });
        }
    }
    pub fn advance_day<T, E, F: Future<Output = Result<T, E>> + Unpin>(
        &self,
        tasks: &mut [F],
    ) -> Result<(), E> {
        let mut ctx = Context::from_waker(Waker::noop());
        let mut resume = || {
            for task in tasks.iter_mut() {
                if let Poll::Ready(result) = std::pin::Pin::new(task).poll(&mut ctx) {
                    result?;
                    unreachable!("distributed day closed before its last soil exchange");
                }
            }
            Ok(())
        };
        if let Some(r) = &self.refinement {
            r.begin_day();
            resume()?;
        }
        let mut previous = 0;
        for hour in 0..24 {
            let exchanges = self.exchanges(hour);
            // Two five-minute D6 steps per ten-minute exchange. Ordinary
            // hours keep the eight-step distributed drainage calculation.
            let steps = if exchanges == 1 { STEPS } else { 2 };
            let per_hour = steps * exchanges;
            let dt = 1. / per_hour as f64;
            for b in self.batches.borrow_mut().iter_mut() {
                b.carry.fill(0.);
            }
            for _ in 0..exchanges {
                resume()?;
                let mut batches = self.batches.borrow_mut();
                if per_hour != previous {
                    prepare_faces(&mut batches, dt);
                    previous = per_hour;
                }
                integrate(&mut batches, steps, dt);
            }
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_connected_rectangles_extend_falling_direct_flow() {
        assert!(!Line::new(1, false).adaptive());
        for variable_width in [false, true] {
            let line = Line::new(2, variable_width);
            let clock = line.refinement.as_ref().unwrap();
            clock.trigger(20);
            // A falling hydrograph on a partly mineral section keeps the
            // rectangle selected one hour at a time, including midnight.
            for h in 21..24 {
                clock.finish_hour(h, 0.002, 0.001, 0.5);
                assert_eq!(clock.active(h + 1), !variable_width);
                assert!(!clock.active(h + 2));
            }
            clock.begin_day();
            assert_eq!(clock.active(0), !variable_width);
            clock.finish_hour(0, 0.001, 0., 1.);
            assert!(!clock.active(1));

            // An increase in the last hour still selects two hours.
            clock.finish_hour(23, 0., 0.003, 1.);
            clock.begin_day();
            assert_eq!(clock.active(0), !variable_width);
            assert_eq!(clock.active(1), !variable_width);
            clock.finish_hour(1, 0.003, 0.002, 0.);
            assert!(!clock.active(2)); // no soil to refill
            clock.finish_hour(2, 0.002, 0.001, 1.);
            assert!(!clock.active(3)); // falling flow alone cannot start refinement
            clock.begin_day();
            assert!((0..24).all(|h| !clock.active(h)));
        }
    }

    #[test]
    fn competing_losses_are_continuous_through_legacy_switch() {
        let capacity = 0.04;
        let field_capacity = 0.02;
        for fraction in [0.949999, 0.95, 0.950001] {
            let w = fraction * capacity - field_capacity;
            let (vertical, lateral) = losses(w, 0., 1., 2., 1., 0.1, 0.1);
            let expected = w * (1. - (-3_f64).exp());
            assert!((vertical + lateral - expected).abs() < 1e-16);
            assert_eq!(vertical, 2. * lateral);
        }
        // First half hour fills a 4 mm deficit. Only the remaining
        // half hour of uniform supply can feed drainage.
        assert_eq!(losses(-0.004, 0.008, 0.5, 2., 1., 1., 1.), (0., 0.));
        assert_eq!(
            losses(-0.004, 0.008, 1., 2., 1., 1., 1.),
            losses(0., 0.008, 0.5, 2., 1., 1., 1.)
        );
    }

    #[test]
    fn both_caps_cross_in_recharge_and_recession() {
        for (opening, input) in [(0., 0.04), (0.012, 0.)] {
            let (v, h) = losses(opening, input, 1., 2., 1., 0.006, 0.005);
            // Independent midpoint integration of dW/dt = I - V - H.
            let (mut w, mut vertical, mut lateral) = (opening, 0., 0.);
            let dt = 1. / 100_000.;
            let rates = |w: f64| ((2. * w).min(0.006), w.min(0.005));
            for _ in 0..100_000 {
                let (a, b) = rates(w);
                let (a, b) = rates(w + (input - a - b) * dt / 2.);
                w += (input - a - b) * dt;
                vertical += a * dt;
                lateral += b * dt;
            }
            assert!((v - vertical).abs() < 1e-12 && (h - lateral).abs() < 1e-12);
        }
    }

    #[test]
    fn deep_water_follows_depth_across_unequal_areas() {
        let mut a = Batch::new(4, 20., None);
        a.dz[..4].copy_from_slice(&[0.1, 0.1, 0.2, 0.2]);
        a.state[3] = 0.02;
        a.rates[3] = Rates {
            limit: 0.1,
            kh: 1.,
            horizontal: 0.1,
            ..Rates::default()
        };
        let mut b = Batch::new(3, 10., None);
        b.dz[..3].copy_from_slice(&[0.1, 0.1, 0.1]);
        let mut line = [a, b];
        sweep(&mut line);
        let [a, b] = line;
        let lateral = 0.02 * (1. - (-1_f64).exp());
        assert!((a.lateral() - lateral).abs() < 1e-16);
        assert_eq!(b.state[..2], [0., 0.]);
        assert!((b.state[2] - 2. * lateral).abs() < 1e-16);
        assert!((a.state[3] * 20. + b.state[2] * 10. - 0.4).abs() < 1e-15);
        let split = overlap(b.dz, [0.05, 0.05, 0.2, 0., 0., 0., 0., 0., 0., 0.]);
        assert_eq!(split[0][..2], [0.5, 0.5]);
    }

    #[test]
    fn empty_receiver_returns_once_without_passing_lateral_water_on() {
        let mut donor = Batch::new(2, 20., None);
        donor.dz[..2].fill(0.1);
        donor.state[1] = 0.02;
        donor.rates[1] = Rates {
            limit: 0.1,
            kh: 1.,
            horizontal: 0.1,
            ..Rates::default()
        };
        let mut soil = Batch::new(2, 75., None);
        soil.dz[..2].fill(0.1);
        let mut line = [donor, Batch::default(), soil];
        sweep(&mut line);
        let [a, b, c] = line;
        assert!((b.diverted - 0.4 * (1. - (-1_f64).exp())).abs() < 1e-15);
        assert!((a.state[1] * 20. + b.diverted - 0.4).abs() < 1e-15);
        assert_eq!(b.lateral(), 0.);
        assert_eq!(c.state, [0.; MAX_LAYERS]);
    }

    #[test]
    fn face_bound_requires_compatible_neighbors_and_clock() {
        let mut line = std::array::from_fn::<_, 3, _>(|_| Batch::new(2, 1., None));
        for c in &mut line {
            c.dz[..2].fill(0.1);
            c.rates[0].kh = 4.;
        }
        sweep(&mut line);
        assert_eq!(line.each_ref().map(|c| c.smooth[0]), [false, true, false]);
        line[2].rates[0].kh = 4_f64.next_down();
        sweep(&mut line);
        assert!(!line[1].smooth[0]);
        for c in &mut line {
            c.rates[0].kh = 4_f64.next_up();
        }
        sweep(&mut line);
        assert!(!line[1].smooth[0]);
    }
}
