//! One steady supply on one OFE. Forest src/furrow.for, furgps.for,
//! kostia.for, furadv.for, depirr.for, furrec.for, furlea.for and furrun.for.
//! Lengths in m, times in s, discharge in m³/s per furrow.
use super::portable::{log, pow};
use super::wave::CELLS;
use crate::infiltration::cumulative_infiltration_m;

const N: usize = 30;
const SPACE: f32 = 0.65;
const TIME: f32 = 0.35;
type Result<T> = std::result::Result<T, &'static str>;

#[derive(Clone, Copy, Debug)]
pub(super) struct Supply {
    pub flow: f32,
    pub start: f32,
    pub duration: f32,
    pub deficit: Option<f32>,
}

#[derive(Debug, Default, Clone, Copy)]
pub(super) struct Event {
    pub applied: f32,
    pub arrival: f32,
    pub supply_seconds: f32,
    pub runoff: f32,
    pub peak: f32,
    pub duration: f32,
    // Fractional plan lengths and the times each node is wet.
    pub outline: Option<[(f32, f32, f32); N + 1]>,
}

#[derive(Debug)]
pub(super) struct Field {
    pub length: f32,
    pub width: f32,
    pub ridge: f32,
    pub slope: f32,
    pub friction: f32,
    pub ks: f32,
    pub sm: f32,
    pub dtheta: f32,
}

#[derive(Default)]
struct Fit {
    w: f32,
    x: f32,
    xx: f32,
    y: f32,
    xy: f32,
}
#[derive(Clone, Copy, Debug)]
struct Power {
    scale: f32,
    exponent: f32,
}
impl Fit {
    fn add(&mut self, x: f32, y: f32) {
        let weight = y * y;
        let wx = weight * log(x);
        self.w += weight;
        self.x += wx;
        self.xx += wx * log(x);
        self.y += weight * log(y);
        self.xy += wx * log(y);
    }
    fn finish(self) -> Result<Power> {
        let d = self.x * self.x - self.w * self.xx;
        let exponent = (self.x * self.y - self.w * self.xy) / d;
        let scale = (((self.x * self.xy - self.xx * self.y) / d) as f64).exp() as f32;
        if !scale.is_finite() || !exponent.is_finite() || scale <= 0. || exponent <= 0. {
            return Err("invalid furrow power fit");
        }
        Ok(Power { scale, exponent })
    }
}
impl Power {
    fn at(self, x: f32) -> f32 {
        self.scale * pow(x, self.exponent)
    }
    fn inverse(self, y: f32) -> f32 {
        pow(y / self.scale, 1. / self.exponent)
    }
    // NEWRAP and IRFLOW.
    fn solve(self, mut a: f32, c1: f32, c2: f32) -> Result<f32> {
        for _ in 0..100 {
            let old = a;
            a -= (pow(old, self.exponent) + c1 * old + c2)
                / (self.exponent * pow(old, self.exponent - 1.) + c1);
            if (old - a).abs() <= 1e-6 && a >= 0. {
                return Ok(a);
            }
        }
        Err("furrow flow area did not converge")
    }
}

#[derive(Debug)]
struct Infiltration {
    curve: Power,
    steady: f32,
}
impl Infiltration {
    fn at(&self, t: f32) -> f32 {
        self.curve.at(t) + self.steady * t
    }
    fn derivative(&self, t: f32) -> f32 {
        self.curve.scale * self.curve.exponent * pow(t, self.curve.exponent - 1.) + self.steady
    }
}

impl Field {
    fn bottom(&self) -> f32 {
        0.25 * self.width
    }
    fn side(&self) -> f32 {
        self.bottom() / self.ridge
    }
    fn area(&self, depth: f32) -> f32 {
        (self.bottom() + self.side() * depth) * depth
    }

    // FURGPS derives the discharge-area relation for a trapezoidal furrow.
    fn rating(&self, q: f32) -> Result<Power> {
        let chezy = (8. * 9.807 / self.friction).sqrt();
        let (b, s) = (self.bottom(), self.side());
        let sides = 2. * (1. + s * s).sqrt();
        let mut depth = 0.5 * self.ridge;
        for _ in 0..20 {
            let a = self.area(depth);
            let p = b + depth * sides;
            // FURGPS uses REAL products. The regression below is sensitive
            // to rounding area cubed before fitting the discharge curve.
            let scaled = p * (q / chezy);
            let delta = (p - (scaled * scaled) / (self.slope * (a * a * a)))
                / (3. * (b + depth * (2. * s)) * p / a - sides);
            let old = depth;
            depth -= delta;
            if (old - depth).abs() <= 1e-6 {
                let mut fit = Fit::default();
                fit.add(self.area(depth), q);
                let step = self.area(depth) / 50.;
                // FURGPS holds the final Newton perimeter for this fit.
                let mut area = 0.;
                for _ in 1..50 {
                    area += step;
                    fit.add(
                        area,
                        chezy * ((self.slope / p) * (area * area * area)).sqrt(),
                    );
                }
                return fit.finish();
            }
        }
        Err("furrow depth did not converge")
    }

    // KOSTIA fits cumulative infiltration per metre of wetted furrow.
    fn kostia(&self, rating: Power, q: f32, duration: f32) -> Result<Infiltration> {
        let (b, s, theta) = (self.bottom(), self.side(), self.dtheta);
        let (k, sm) = (self.ks / theta, self.sm / theta);
        let depth = |q: f32| {
            if q <= 0. {
                0.
            } else if s > 0.001 {
                ((b * b + 4. * s * rating.inverse(q)).sqrt() - b) / 2. / s
            } else {
                rating.inverse(q) / b
            }
        };
        let upper = depth(q);
        let horizontal = (2. * k * sm).sqrt();
        let limit = (self.width - b) * 0.5;
        let crossing = (limit / horizontal).powi(2);
        let vertical = |t: f32| cumulative_infiltration_m(t, t * self.ks, self.ks, self.sm) / theta;
        let at_limit = vertical(crossing);
        let last = vertical(duration);
        let mut z = 0.;
        let mut samples = [(0., 0., 0.); 50];
        let mut steady = self.ks * (b + 2. * upper * (1. + s * s).sqrt());
        #[allow(clippy::approx_constant)]
        const HALF_PI: f32 = 1.57080;
        // Forest fits the endpoint first, then 49 equally spaced depths.
        for (i, sample) in samples.iter_mut().enumerate() {
            let (t, v) = if i == 0 {
                (duration, last)
            } else {
                z += last / 50.;
                (z / k - self.sm / self.ks * log(1. + z / sm), z)
            };
            if t <= 0. || !t.is_finite() {
                return Err("invalid furrow infiltration time");
            }
            let h = if t < crossing {
                horizontal * t.sqrt()
            } else {
                limit
            };
            let rate = k * (1. + sm / v);
            let bound = if duration <= crossing {
                (h * (upper / t + HALF_PI * v / (2. * t) + HALF_PI * rate) + b * rate) * theta
            } else {
                rate * (theta * self.width)
            };
            steady = steady.min(bound);
            *sample = (t, h, v);
        }
        'retry: for _ in 0..1000 {
            let sum = upper + depth(q - self.length * steady);
            let volume = |h: f32, v: f32| (sum * h + b * v + HALF_PI * h * v) * theta;
            let mut fit = Fit::default();
            let mut adjusted = 0.;
            for (i, (t, h, v)) in samples.iter().copied().enumerate() {
                let total = if t <= crossing {
                    volume(h, v)
                } else {
                    volume(limit, at_limit) + (v - at_limit) * self.width * theta
                };
                adjusted = total - steady * t;
                if adjusted < 1e-6 {
                    let test = (total - if i == 0 { 1e-6 } else { adjusted }) / t;
                    steady = test.min(0.999 * steady);
                    continue 'retry;
                }
                fit.add(t, adjusted);
            }
            let mut curve = fit.finish()?;
            if curve.exponent > 1. {
                curve = Power {
                    scale: adjusted / duration,
                    exponent: 1.,
                }
            }
            return Ok(Infiltration { curve, steady });
        }
        Err("furrow infiltration fit did not converge")
    }
}

#[derive(Clone, Copy, Default)]
struct Node {
    area: f32,
    q: f32,
    z: f32,
}
type Line = [Node; N + 1];

struct Front {
    x: [f32; N + 1],
    arrival: [f32; N + 1],
    retreat: [f32; N + 1],
    nodes: Line,
    loss: Infiltration,
    rating: Power,
    end: usize,
}

impl Front {
    fn new(field: &Field, supply: Supply, rating: Power) -> Result<Self> {
        let mut x = [0.; N + 1];
        let step = 1.5 * field.length / N as f32;
        for j in 1..N {
            x[j] = x[j - 1] + if j <= N / 3 { step } else { step / 2. }
        }
        x[N] = field.length;
        let mut nodes = [Node::default(); N + 1];
        nodes[0] = Node {
            area: rating.inverse(supply.flow),
            q: supply.flow,
            z: 0.,
        };
        let mut arrival = [0.; N + 1];
        arrival[0] = supply.start;
        Ok(Self {
            x,
            arrival,
            retreat: [0.; N + 1],
            nodes,
            rating,
            end: N,
            loss: field.kostia(rating, supply.flow, supply.duration)?,
        })
    }
    fn dx(&self, j: usize) -> f32 {
        self.x[j] - self.x[j - 1]
    }
    fn set_area(&mut self, j: usize, area: f32) {
        self.nodes[j].area = area;
        self.nodes[j].q = self.rating.at(area);
    }

    // Integrate one time strip up to the advancing tip or the wetted outlet.
    fn wet(&mut self, old: &Line, last: usize, t: f32, dt: f32, advancing: bool) -> Result<()> {
        let c = self.rating.scale;
        self.nodes[0].z = self.loss.at(t - self.arrival[0]);
        for j in 1..=last {
            let (left, right, up) = (old[j - 1], old[j], self.nodes[j - 1]);
            let z = self.loss.at(t - self.arrival[j]);
            self.nodes[j].z = z;
            let storage = SPACE * (up.area - left.area) - (1. - SPACE) * right.area
                + SPACE * (up.z - left.z)
                + (1. - SPACE) * (z - right.z);
            let c2 = (TIME / c * (right.q - left.q) - (1. - TIME) / c * up.q
                + storage * self.dx(j) / c / dt)
                / (1. - TIME);
            let area = if c2 >= 0. {
                0.00005
            } else {
                let guess = if advancing {
                    let a = up.area + right.area - left.area;
                    if j == last || a <= 0. { left.area } else { a }
                } else {
                    let a = up.area - left.area + right.area;
                    if a <= 0. { right.area } else { a }
                };
                self.rating
                    .solve(guess, (1. - SPACE) * self.dx(j) / (1. - TIME) / c / dt, c2)?
            };
            self.set_area(j, area);
        }
        Ok(())
    }

    // False means the planning pass cannot reach the end within one day.
    fn advance(&mut self, cutoff: f32, plan: bool) -> Result<bool> {
        for i in 1..=N {
            let prev = self.arrival[i - 1];
            let old = self.nodes;
            let dt = if i == 1 {
                SPACE * old[0].area * self.dx(1) / old[0].q
            } else {
                (prev - self.arrival[i - 2]) * self.dx(i) / self.dx(i - 1) * 1.08
            };
            let mut t = (prev + dt).min(cutoff);
            let mut limited = t == cutoff;
            let mut best = 1e6_f32;
            let mut best_time = 0.;
            let mut retry = false;
            let mut count = 0;
            loop {
                count += 1;
                if count > 200 || !t.is_finite() || t <= prev {
                    return Err("furrow advance did not converge");
                }
                self.wet(&old, i - 1, t, t - prev, true)?;
                let tip = self.nodes[i - 1];
                let storage = SPACE * tip.area + SPACE * tip.z;
                let flow = if i == 1 { tip.q } else { (1. - TIME) * tip.q };
                let delta = if i == 1 {
                    storage * self.dx(i) / flow
                } else {
                    self.dx(i) * storage / (1. - TIME) / tip.q
                };
                let correction = delta - t + prev;
                if correction.abs() <= 1. || retry {
                    break;
                }
                if i > 1 && correction.abs() >= best.abs() {
                    retry = true;
                    t = best_time + best;
                } else {
                    best = correction;
                    best_time = t;
                    t += correction;
                }
                if t >= cutoff {
                    if plan {
                        return Ok(false);
                    }
                    t = cutoff;
                    if limited {
                        let dx = flow * (cutoff - prev) / storage;
                        self.end = if i > 1 && (dx / self.dx(i) <= 0.5 || i == N) {
                            i - 1
                        } else {
                            i
                        };
                        self.x[self.end] = self.x[i - 1] + dx;
                        self.arrival[self.end] = t;
                        self.nodes[self.end] = Node::default();
                        return Ok(true);
                    }
                    limited = true;
                }
            }
            self.arrival[i] = t;
            if (t - cutoff).abs() <= 1. {
                self.end = i;
                return Ok(!plan);
            }
        }
        if !plan {
            let gap = cutoff - self.arrival[N];
            let steps = ((gap / (self.arrival[N] - self.arrival[N - 1])) as usize).min(4) + 1;
            let dt = gap / steps as f32;
            for i in 1..=steps {
                let old = self.nodes;
                self.wet(&old, N, i as f32 * dt + self.arrival[N], dt, false)?;
            }
        }
        Ok(true)
    }

    // FURLEA advances the leading edge after the inlet has closed.
    fn extend(&mut self, old: &Line, weight: f32, t: f32, previous: f32) {
        let tip = self.nodes[self.end];
        let mut distance = (1. - TIME) * tip.q * (t - previous)
            / (weight * tip.area + SPACE * (tip.z - old[self.end].z));
        while self.end < N {
            let i = self.end;
            let ratio = distance / self.dx(i + 1);
            if ratio < 1. {
                if ratio > 0.5 && i < N - 1 {
                    self.end += 1;
                }
                self.x[self.end] = self.x[i] + distance;
                self.arrival[self.end] = t;
                self.nodes[self.end] = Node::default();
                break;
            }
            self.end += 1;
            self.arrival[i + 1] = previous + (t - previous) / ratio;
            self.set_area(i + 1, self.nodes[i].area * (ratio - 1.) / ratio);
            self.nodes[i + 1].z = self.loss.at(t - self.arrival[i + 1]);
            distance -= self.dx(i + 1);
        }
    }

    // FURREC solves inlet drying first. Each subsequent retreat time
    // defines a new time strip downstream of the first wet node.
    fn recede(&mut self, field: &Field, q: f32, cutoff: f32) -> Result<()> {
        if self.end < 2 {
            return Ok(());
        }
        let mut k = 0;
        self.retreat[self.end] = cutoff;
        while k <= self.end {
            let old = self.nodes;
            self.set_area(k, 0.);
            let previous = if k == 0 { cutoff } else { self.retreat[k - 1] };
            let mut t = if k == 0 {
                let depth = field.slope * self.dx(1);
                self.set_area(1, old[1].area.min(field.area(depth)));
                cutoff + old[0].area * self.dx(1) / (2. * old[1].q)
            } else if k == 1 {
                previous + self.retreat[0] - cutoff
            } else {
                (2. * previous - self.retreat[k - 2]).max(previous + 1.)
            };
            let mut best = 1e6;
            let mut bisect = false;
            let mut iterations = 0;
            loop {
                iterations += 1;
                if iterations > 200 || !t.is_finite() || t < self.arrival[k] {
                    return Err("furrow recession did not converge");
                }
                let elapsed = t - self.arrival[k];
                self.nodes[k].z = self.loss.at(elapsed);
                let next = if k == 0 {
                    self.nodes[1].z = self.loss.at(t - self.arrival[1]);
                    let weight = if old[1].area <= old[0].area {
                        SPACE
                    } else {
                        1. - SPACE
                    };
                    let c3 = SPACE * self.nodes[1].area
                        - weight * old[0].area
                        - SPACE * old[1].area
                        - SPACE * old[0].z
                        - (1. - SPACE) * old[1].z;
                    let c4 = TIME * old[1].q + 0.65 * self.nodes[1].q;
                    cutoff
                        - (c3 + SPACE * self.nodes[0].z + (1. - SPACE) * self.nodes[1].z)
                            * self.dx(1)
                            / c4
                } else {
                    let factor = self.dx(k) / (TIME * old[k].q);
                    let residual = t
                        - previous
                        - factor
                            * (SPACE * old[k].area - (1. - SPACE) * (self.nodes[k].z - old[k].z));
                    t - residual / (1. + factor * (1. - SPACE) * self.loss.derivative(elapsed))
                };
                let delta = (next - t).abs();
                if delta < 0.1 || (k == 0 && delta == 0.1) {
                    break;
                }
                if k == 0 && (bisect || delta >= best) {
                    bisect = true;
                    t = 0.5 * (next + t);
                } else {
                    best = delta;
                    t = next;
                }
            }
            if k > 0 && t <= previous {
                t = previous + 0.1
            }
            self.retreat[k] = t;
            let mut weight = 1. - SPACE;
            let mut dry = k;
            let mut wet = k == 0;
            let c = self.rating.scale;
            for j in (k + 1).max(2)..=self.end {
                let (left, right, up) = (old[j - 1], old[j], self.nodes[j - 1]);
                let prior = if right.area <= left.area {
                    SPACE
                } else {
                    1. - SPACE
                };
                let z = self.loss.at(t - self.arrival[j]);
                self.nodes[j].z = z;
                loop {
                    let storage = weight * up.area - prior * left.area - (1. - prior) * right.area
                        + SPACE * (up.z - left.z)
                        + (1. - SPACE) * (z - right.z);
                    let c2 = (TIME / c * (right.q - left.q) - 0.65 / c * up.q
                        + storage * self.dx(j) / c / (t - previous))
                        / 0.65;
                    if c2 >= 0. {
                        self.set_area(j, 0.);
                        if k > 0 && j == dry + 1 {
                            dry += 1
                        }
                        if k == 0 || self.retreat[j] < self.retreat[0] {
                            self.retreat[j] = t
                        }
                    } else {
                        wet = true;
                        let a = up.area - left.area + right.area;
                        let guess = if a <= 0. { right.area } else { a };
                        let c1 = (1. - weight) * self.dx(j) / 0.65 / c / (t - previous);
                        self.set_area(j, self.rating.solve(guess, c1, c2)?);
                        if k > 0 {
                            self.retreat[j] = 0.
                        }
                    }
                    if weight == SPACE || self.nodes[j].area >= up.area {
                        break;
                    }
                    weight = SPACE;
                }
                if k > 0 {
                    let max = self
                        .rating
                        .inverse((q - self.loss.steady * self.x[j]).max(0.));
                    if self.nodes[j].area > max {
                        let excess = (self.nodes[j].area - max)
                            * 0.5
                            * (self.x[(j + 1).min(N)] - self.x[j - 1]);
                        self.set_area(
                            j - 1,
                            up.area + excess / (0.5 * (self.x[j] - self.x[j - 2])),
                        );
                        self.set_area(j, max);
                    }
                }
            }
            if !wet {
                break;
            }
            if self.end < N && self.nodes[self.end].area > 0.0001 {
                self.extend(&old, weight, t, previous);
            }
            k = dry + 1;
        }
        Ok(())
    }
}

impl Field {
    pub fn irrigate(&self, mut supply: Supply) -> Result<Event> {
        if [
            self.length,
            self.width,
            self.slope,
            self.ridge,
            self.friction,
            self.ks,
            self.sm,
            self.dtheta,
            supply.duration,
            supply.flow,
        ]
        .iter()
        .any(|&v| !v.is_finite() || v <= 0.)
        {
            return Err("invalid furrow geometry, infiltration or supply");
        }
        let rating = self.rating(supply.flow)?;
        // DEPiRR uses an initial pass to estimate arrival. Refit with
        // the resulting cutoff before accounting for any applied volume.
        if let Some(deficit) = supply.deficit {
            let mut plan = Front::new(self, supply, rating)?;
            if !plan.advance(86400., true)? {
                return Ok(Event::default());
            }
            let extra = (deficit - self.sm * log(1. + deficit / self.sm)) / self.ks;
            supply.duration = plan.arrival[N] + extra;
            if supply.duration > 86400. {
                return Err("depletion furrow supply would extend past 86400 s");
            }
        }
        let mut front = Front::new(self, supply, rating)?;
        let cutoff = supply.start + supply.duration;
        front.advance(cutoff, false)?;
        front.recede(self, supply.flow, cutoff)?;
        // FURRUN treats a front short of the outlet as full infiltration.
        // Report supply over the entire field, even on partial advances.
        let volume = supply.flow * supply.duration;
        let applied = volume / self.length / self.width;
        let mut result = Event {
            applied,
            supply_seconds: supply.duration,
            ..Event::default()
        };
        if front.end == N {
            let mut infiltrated = 0.;
            for i in 1..=N {
                infiltrated +=
                    (SPACE * front.nodes[i - 1].z + (1. - SPACE) * front.nodes[i].z) * front.dx(i);
            }
            if !infiltrated.is_finite() || infiltrated < 0. {
                return Err("invalid furrow infiltration volume");
            }
            if infiltrated < volume {
                // Forest src/furrun.for:170 bounds the duration divisor
                // at the cutoff itself. Its magnitude is undocumented.
                const LEGACY_FURROW_MIN_PEAK_M_S: f32 = 3.6e-8;
                let tail = volume - infiltrated;
                let runoff = tail / self.length / self.width;
                let peak =
                    (tail / (front.retreat[N] - front.arrival[N]) / self.length / self.width)
                        .max(LEGACY_FURROW_MIN_PEAK_M_S);
                let duration = (runoff / peak).min(86400.);
                if !(duration > 0. && duration.is_finite()) {
                    return Err("invalid furrow runoff duration");
                }
                result = Event {
                    applied,
                    arrival: front.arrival[N],
                    supply_seconds: supply.duration,
                    runoff,
                    peak: runoff / duration,
                    duration,
                    outline: Some(std::array::from_fn(|i| {
                        (front.x[i] / self.length, front.arrival[i], front.retreat[i])
                    })),
                };
            }
        }
        Ok(result)
    }
}

// FURRUN supplies an effective rectangular hydrograph, not another
// rainfall excess. Keep times relative to the source date to preserve
// subsecond endpoints even late in a simulation.
const DAY: f64 = 24. * super::hourly::HOUR;

#[derive(Clone, Debug, PartialEq)]
struct Tail {
    source_day: usize,
    start: f64,
    cutoff: f64,
    arrival: f64,
    end: f64,
    applied: f64,
    runoff: f64,
    remaining_m: f64,
    outline: Option<[(f32, f32, f32); N + 1]>,
}

#[derive(Clone, Default, Debug, PartialEq)]
pub(super) struct Recession(Vec<Tail>);

#[derive(Clone, Copy, Debug, PartialEq)]
pub(super) struct Interval {
    pub source_day: usize,
    pub end: f64,
    pub dt: f64,
    pub head: f64,
    pub entry: f64,
    pub outlet: f64,
    pub closing: f64,
    pub wetted_fraction: f64,
    pub wet: [f64; CELLS], // fraction of whole plan area per strip
}

impl Tail {
    // An interval's budget comes from differences of cumulative volumes,
    // so the last withdrawal empties the store without a dry cutoff.
    fn cumulative(&self, t: f64) -> (f64, f64, f64) {
        let fraction = |start: f64, end: f64| ((t - start) / (end - start)).clamp(0., 1.);
        let head = self.applied * fraction(self.start, self.cutoff);
        let out = self.runoff * fraction(self.arrival, self.end);
        // Spread the infiltrated remainder over the steady supply. If the
        // effective tail finishes early, fund it by that endpoint and
        // infiltrate all later head water.
        let funded = self.runoff * fraction(self.start, self.cutoff.min(self.end));
        (head, head - funded, funded - out)
    }

    fn step(&self, start: f64, end: f64, origin: f64) -> Interval {
        let (a, i, opening) = self.cumulative(start);
        let (b, j, closing) = self.cumulative(end);
        let outlet = if start < self.arrival || start >= self.end {
            0.
        } else if end == self.end {
            opening + (b - a) - (j - i)
        } else {
            self.runoff * ((end - start) / (self.end - self.arrival))
        };
        let (wetted_fraction, wet) = self.wet_areas(start, end);
        Interval {
            source_day: self.source_day,
            end: end - origin,
            dt: end - start,
            head: b - a,
            entry: j - i,
            outlet,
            closing,
            wetted_fraction,
            wet,
        }
    }

    // Integrate the piecewise linear FURADV/FURREC wet-time fractions
    // exactly over each erosion strip. Their sum is the original
    // trapezoidal integral over the wetted length.
    fn wet_areas(&self, start: f64, end: f64) -> (f64, [f64; CELLS]) {
        let Some(nodes) = &self.outline else {
            return (1., [1. / CELLS as f64; CELLS]);
        };
        let wet = |(_, a, b): (f32, f32, f32)| {
            (end.min(b.into()) - start.max(a.into())).max(0.) / (end - start)
        };
        let mut area = [0.; CELLS];
        let mut total = 0.;
        for pair in nodes.windows(2) {
            let (a, b) = (pair[0], pair[1]);
            let (x, y) = (f64::from(a.0), f64::from(b.0));
            // Preserve the original integration order for mixed runs.
            total += (y - x) * (wet(a) + wet(b)) * 0.5;
            let first = (x * CELLS as f64) as usize;
            for (i, value) in area.iter_mut().enumerate().skip(first) {
                let lo = x.max(i as f64 / CELLS as f64);
                let hi = y.min((i + 1) as f64 / CELLS as f64);
                if hi <= lo {
                    break;
                }
                let r = ((lo + hi) * 0.5 - x) / (y - x);
                *value += (hi - lo) * ((1. - r) * wet(a) + r * wet(b));
            }
        }
        (total, area)
    }
}

impl Recession {
    pub fn depth(&self) -> f64 {
        self.0.iter().map(|r| r.remaining_m).sum()
    }

    pub fn advance(&mut self, day: usize, start: f32, event: Event) -> Result<Vec<Interval>> {
        self.advance_to(day, start, event, DAY)
    }

    pub fn advance_to(
        &mut self,
        day: usize,
        start: f32,
        event: Event,
        until: f64,
    ) -> Result<Vec<Interval>> {
        if event.runoff > 0. {
            if event.peak > 0.
                && (event.peak * event.duration - event.runoff).abs()
                    > 2. * f32::EPSILON * event.runoff
            {
                return Err("furrow peak and duration disagree with tail volume");
            }
            let start = f64::from(start);
            let arrival = f64::from(event.arrival);
            let end = arrival + f64::from(event.duration);
            let cutoff = start + f64::from(event.supply_seconds);
            let runoff = f64::from(event.runoff);
            let applied = f64::from(event.applied);
            if !(arrival >= start
                && end > arrival
                && cutoff > start
                && cutoff <= DAY
                && runoff <= applied * ((end - start) / (cutoff - start)).min(1.))
            {
                return Err("furrow outlet cannot be funded by the scheduled supply");
            }
            self.0.push(Tail {
                source_day: day,
                start,
                cutoff,
                arrival,
                end,
                applied,
                runoff,
                remaining_m: 0.,
                outline: event.outline,
            });
        }
        let mut steps = Vec::new();
        for r in &mut self.0 {
            let origin = (day - r.source_day) as f64 * DAY;
            let mut t = origin.max(r.start);
            let stop = (origin + until).min(r.end.max(r.cutoff));
            // Use the timed rainfall calculation grid with extra endpoints
            // at every hydraulic transition, including fractional seconds.
            const MINUTE: f64 = 60.;
            while t < stop {
                let mut next = stop.min(((t / MINUTE).floor() + 1.) * MINUTE);
                for boundary in [r.arrival, r.cutoff, r.end] {
                    if boundary > t {
                        next = next.min(boundary);
                    }
                }
                let step = r.step(t, next, origin);
                let residual = r.remaining_m + step.head - step.entry - step.outlet - step.closing;
                if step.outlet < 0.
                    || step.closing < 0.
                    || residual.abs() > 16. * f64::EPSILON * r.applied
                {
                    return Err("unbalanced furrow recession interval");
                }
                r.remaining_m = step.closing;
                steps.push(step);
                t = next;
            }
        }
        self.0.retain(|r| r.remaining_m > 0.);
        steps.sort_by(|a, b| a.end.total_cmp(&b.end));
        Ok(steps)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn depletion_at_matched_day_150_inputs() {
        let field = Field {
            width: 1.2,
            length: 135.9,
            ridge: 0.061966337,
            slope: 0.094575,
            friction: 2.876277,
            ks: 8.69797e-6,
            sm: 0.12845138,
            dtheta: 0.41121113,
        };
        let supply = Supply {
            flow: 0.003,
            start: 0.,
            duration: 3600.,
            deficit: Some(0.0183797),
        };
        let rating = field.rating(supply.flow).unwrap();
        let mut front = Front::new(&field, supply, rating).unwrap();
        assert!(front.advance(86400., true).unwrap());
        assert!(
            (front.arrival[N] - 2051.2065).abs() < 0.01,
            "arrival {} s",
            front.arrival[N]
        );
        assert!(front.arrival.windows(2).all(|t| t[1] > t[0]));
        let event = field.irrigate(supply).unwrap();
        assert!((event.applied - 0.04027509).abs() < 1e-6, "{event:?}");
        assert!((event.runoff - 0.001509154).abs() < 1e-6, "{event:?}");
        assert!((event.duration - 854.868).abs() < 0.1, "{event:?}");
        assert!((event.runoff - event.peak * event.duration).abs() < 1e-9);
        assert!((event.applied - event.runoff - 0.038765933).abs() < 1e-6);
    }

    #[test]
    fn short_fixed_event_has_no_tailwater() {
        let field = Field {
            length: 135.9,
            width: 1.2,
            ridge: 0.061966337,
            slope: 0.094575,
            friction: 4.140381,
            ks: 8.25845e-6,
            sm: 0.12603843,
            dtheta: 0.40348655,
        };
        let event = field
            .irrigate(Supply {
                flow: 0.001,
                start: 0.,
                duration: 3600.,
                deficit: None,
            })
            .unwrap();
        assert_eq!(event.runoff, 0.);
        assert!((event.applied * field.width * field.length - 3.6).abs() < 1e-6);
    }
}
