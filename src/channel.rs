//! Parabolic causal Muskingum–Cunge, Forest wshchr, chrqin, mann and chrstate.
use openwepp_climate_runtime_adapter::{
    SharedClimateDailyForcing, SharedNoBreakpointForcing as Day,
    build_forest_climate_runtime_request,
};
use openwepp_input_contract::parsers::{chaninp, climate, slope, watershed_channel as channel};
use rayon::prelude::*;
use std::sync::{
    Mutex, OnceLock,
    atomic::{AtomicUsize, Ordering},
};
use std::{
    error::Error,
    fs,
    io::{BufWriter, Write},
    path::Path,
};
use wepp_forest_rs::continuous::channel_water::{
    ChannelForcing, RoutingWeather, WaterFlux, WeatherMemory,
};
use wepp_forest_rs::continuous::climate_input;
use wepp_forest_rs::pass_day::{INTERVALS as N, STEP_SECONDS};
const DT: f32 = STEP_SECONDS as f32;
// Forest's rounded conversion for chntcr from Pa to lbf/ft².
const CHANNEL_PSF_PER_PA: f64 = 0.021;

#[path = "channel_attribution.rs"]
mod attribution;
#[path = "connected.rs"]
mod connected;
#[path = "channel_interval.rs"]
mod interval;
pub use wepp_forest_rs::runfile::{SedimentMode, SourceSampling};
type Rates = [f32; N + 1];
use wepp_forest_rs::interchange::{ChannelDay, Date, Watershed};
use wepp_forest_rs::{KG_PER_LB, pass_day::HillView as Hill};
trait Inflow {
    fn distribute(
        &self,
        volume: f32,
        start: usize,
        q: &mut Rates,
        sampling: SourceSampling,
    ) -> Result<(), Box<dyn Error>>;
}
impl Inflow for Hill<'_> {
    fn distribute(
        &self,
        volume: f32,
        start: usize,
        q: &mut Rates,
        sampling: SourceSampling,
    ) -> Result<(), Box<dyn Error>> {
        if let Some(rows) = &self.intervals {
            let total = rows.iter().map(|r| r[0]).sum::<f64>();
            if !total.is_finite() || total <= 0. {
                return Err("invalid interval volume".into());
            }
            for (rate, row) in q[1..].iter_mut().zip(rows.iter()) {
                *rate += (f64::from(volume) * row[0] / total / f64::from(DT)) as f32;
            }
            return Ok(());
        }
        if let Some(hours) = &self.hourly {
            // ADR-0036 water volumes in m³. Preserve each clock hour when
            // spreading the admitted volume over the six MC4 intervals.
            let total: f64 = hours.iter().copied().map(f64::from).sum();
            if volume <= 0. {
                return Ok(());
            }
            if !(total > 0. && total.is_finite()) {
                return Err("missing hourly runoff volume".into());
            }
            for (i, rate) in q.iter_mut().enumerate().skip(start) {
                let h = i.saturating_sub(1) / (N / 24);
                *rate += (f64::from(volume) * f64::from(hours[h]) / total / 3600.) as f32;
            }
            return Ok(());
        }
        if let Some(sources) = &self.sources {
            let all = f64::from(sources.storm_volume) + f64::from(sources.return_volume);
            if all <= 0. || sources.return_volume <= 0. {
                return Err("runoff sources have no representable return volume".into());
            }
            let rain = (f64::from(volume) * f64::from(sources.storm_volume) / all) as f32;
            let returned = (f64::from(volume) * f64::from(sources.return_volume) / all) as f32;
            distribute_storm(rain, self.duration, sources.storm_peak, start, q, sampling)?;
            if returned > 0. {
                if !(0.0..=86400.).contains(&self.duration) {
                    return Err("invalid return storm duration".into());
                }
                let total = sources.weights.iter().map(|v| f64::from(*v)).sum::<f64>();
                // Forest mixpass.for MIXWRITELATE writes MIXHOURS. MIXRETURN
                // uses only their sum and maximum, losing the clock hour.
                if !(total > 0. && total.is_finite()) {
                    return Err("empty return-flow weights".into());
                }
                for (i, v) in q.iter_mut().enumerate().skip(start) {
                    let h = i.saturating_sub(1) / (N / 24);
                    *v += (f64::from(returned) * f64::from(sources.weights[h]) / total / 3600.)
                        as f32;
                }
            }
            return Ok(());
        }
        distribute_storm(volume, self.duration, self.peak, start, q, sampling)
    }
}
fn distribute_storm(
    volume: f32,
    td: f32,
    peak: f32,
    start: usize,
    q: &mut Rates,
    sampling: SourceSampling,
) -> Result<(), Box<dyn Error>> {
    if volume == 0. {
        return Ok(());
    }
    if !(td > 0. && td <= 86400.) {
        return Err("invalid runoff duration. For hourly return flow, regenerate passes with outputs.pass_layout = 'forest_sources'".into());
    }
    if volume >= peak * td {
        let rate = f64::from(volume) / f64::from(td);
        if start == 0 {
            q[0] += rate as f32;
        }
        for (i, v) in q.iter_mut().enumerate().skip(1) {
            let lo = (i - 1) as f32 * DT;
            *v += (rate * f64::from((td - lo).clamp(0., DT)) / f64::from(DT)) as f32;
        }
    } else if td < DT {
        q[1] += volume / DT;
    } else {
        let a = f64::from(volume / (peak * td));
        let u = openwepp_climate_runtime_adapter::solve_eqroot(a)? as f32;
        let tc = td / 2.67;
        if sampling == SourceSampling::Point {
            let mut shape = [0.; N + 1];
            let mut sum = 0.;
            for (i, v) in shape.iter_mut().enumerate().skip(start) {
                let t = i as f32 * DT;
                if t <= td {
                    let exponent = if t <= tc {
                        u / tc * (t - tc)
                    } else {
                        u / (td - tc) * (tc - t)
                    };
                    *v = peak * f64::from(exponent).exp() as f32;
                    sum += *v;
                }
            }
            if start == 0 {
                sum -= shape[0];
            }
            let sum = sum * DT;
            if sum > 1e-32 && f64::from(volume) / f64::from(sum) <= f64::from(f32::MAX) {
                for (i, v) in q.iter_mut().enumerate().skip(start) {
                    *v += shape[i] * (volume / sum);
                }
                return Ok(());
            }
        }
        // Integrate when point samples cannot represent the event.
        // src/chrqin.for. The initial sample averages [-DT, 0].
        let rise = f64::from(u / tc);
        let fall = f64::from(u / (td - tc));
        let peak_time = f64::from(tc);
        for (i, value) in q.iter_mut().enumerate().skip(start) {
            let left = (i as f64 - 1.) * f64::from(DT);
            let right = (i as f64 * f64::from(DT)).min(f64::from(td));
            if right <= left {
                break;
            }
            let split = peak_time.clamp(left, right);
            let area = exponential_area(split - left, peak_time - split, rise)
                + exponential_area(right - split, split - peak_time, fall);
            *value += (f64::from(peak) * area / f64::from(DT)) as f32;
        }
    }
    Ok(())
}
// Integrated unit-peak exponential on one side of the peak.
fn exponential_area(span: f64, offset: f64, rate: f64) -> f64 {
    if span == 0. {
        return 0.;
    }
    let z = rate * span;
    let mean_factor = if z == 0. { 1. } else { -(-z).exp_m1() / z };
    span * (-rate * offset).exp() * mean_factor
}

struct Geometry {
    width: f32,
    length: f32,
    slope: f32,
    rough: f32,
    focal: f32,
    critical_outlet: bool,
}
impl Geometry {
    fn top_width(&self, depth: f32) -> f32 {
        4. * (self.focal * depth).sqrt()
    }

    fn celerity(&self, q: f32, y: f32) -> f32 {
        if y <= 0. {
            return 0.;
        }
        (2.5 / y - 4. / (3. * self.perimeter(f64::from(y)) as f32) * (1. + self.focal / y).sqrt())
            * q
            / self.top_width(y)
    }

    // Forest src/mann.for: parabolic_normal_depth and parabolic_perimeter.
    fn normal_depth(&self, q: f32) -> f32 {
        if q <= 0. {
            return 0.;
        }
        let focal = f64::from(self.focal);
        let scale = f64::from(self.slope).sqrt() / f64::from(self.rough);
        let mut depth = 1.;
        for _ in 0..32 {
            let area = (8. / 3.) * depth * (focal * depth).sqrt();
            let perimeter = self.perimeter(depth);
            let rated = scale * area * (area / perimeter).powf(2. / 3.);
            let ratio = f64::from(q) / rated;
            if (ratio - 1.).abs() <= 1e-8 {
                return depth as f32;
            }
            depth *= ratio.sqrt();
        }
        panic!("parabolic Manning depth did not converge for discharge {q}");
    }

    fn perimeter(&self, depth: f64) -> f64 {
        let focal = f64::from(self.focal);
        2. * ((depth * (focal + depth)).sqrt() + focal * (depth / focal).sqrt().asinh())
    }
}

#[derive(Default)]
struct Manning {
    channel: usize,
    previous: Option<([f32; 4], f32)>,
}

impl Manning {
    fn select(&mut self, channel: usize) {
        if self.channel != channel {
            self.channel = channel;
            self.previous = None;
        }
    }

    fn depth(&mut self, g: &Geometry, q: f32) -> f32 {
        let inputs = [q, g.slope, g.rough, g.focal];
        if let Some((prior, depth)) = self.previous
            && prior == inputs
        {
            return depth;
        }
        let depth = g.normal_depth(q);
        self.previous = Some((inputs, depth));
        depth
    }

    fn area(&mut self, g: &Geometry, q: f32) -> f32 {
        if q <= 0. {
            return 0.;
        }
        let y = self.depth(g, q);
        8. / 3. * y * (y * g.focal).sqrt()
    }

    fn storage(&mut self, g: &Geometry, up: f32, down: f32) -> f32 {
        0.5 * (self.area(g, up) + self.area(g, down)) * g.length
    }
}
// CHRQIN supplies amounts over each interval. A tributary supplies
// endpoint discharges instead. Only the latter share a midnight ordinate.
struct Sources {
    upstream: Rates,
    head: Rates,
    side: Rates,
    amounts: [f64; N],
}
impl Sources {
    fn new(
        h: &[Hill; 3],
        upstream: &[&Rates],
        sampling: SourceSampling,
    ) -> Result<Self, Box<dyn Error>> {
        let mut grid = Self {
            upstream: [0.; N + 1],
            head: [0.; N + 1],
            side: [0.; N + 1],
            amounts: [0.; N],
        };
        for flow in upstream {
            for (x, v) in grid.upstream.iter_mut().zip(flow.iter()) {
                *x += *v;
            }
        }
        for (slot, hill) in h.iter().enumerate() {
            let rates = if slot == 2 {
                &mut grid.head
            } else {
                &mut grid.side
            };
            hill.distribute(hill.surface, 1, rates, sampling)?;
            for rate in &mut rates[1..] {
                *rate += hill.slow() / 86400.;
            }
        }
        for t in 1..=N {
            let inherited = 0.5 * (f64::from(grid.upstream[t - 1]) + f64::from(grid.upstream[t]));
            grid.amounts[t - 1] =
                (inherited + f64::from(grid.head[t]) + f64::from(grid.side[t])) * f64::from(DT);
        }
        Ok(grid)
    }
}

// Retain the one-day MC4 peak scale without inspecting a future boundary.
// Monotone queue of (expiry step, inlet proxy in m³/s). Time advances
// during recession as well as during supply, across report boundaries.
#[derive(Default)]
struct Reference {
    step: u64,
    peaks: std::collections::VecDeque<(u64, f32)>,
}
impl Reference {
    fn next(&mut self, inlet: f32, prior: f32, empty: bool) -> f32 {
        self.step += 1;
        if empty {
            self.peaks.clear();
        }
        while self.peaks.front().is_some_and(|p| p.0 <= self.step) {
            self.peaks.pop_front();
        }
        if inlet == 0. {
            // Keep the grid on which a free recession began.
            return if empty { 0. } else { prior };
        }
        while self.peaks.back().is_some_and(|p| p.1 <= inlet) {
            self.peaks.pop_back();
        }
        self.peaks.push_back((self.step + N as u64, inlet));
        0.5 * self.peaks[0].1
    }
}

struct McGrid {
    n: usize,
    dx: f32,
    tk: f32,
    cx: f32,
    c0: f32,
    c1: f32,
    c2: f32,
    c3: f32,
}
impl McGrid {
    fn new(g: &Geometry, qref: f32, manning: &mut Manning, trace: bool) -> Self {
        let y = manning.depth(g, qref);
        let ck = g.celerity(qref, y);
        // WSHCHR has room for 101 cells. At slower wave speeds the
        // cap can force a spacing much longer than one step of travel.
        const MAX_CELLS: usize = 101;
        let ideal = g.length / if ck > 0. { DT * ck } else { 1. };
        let n = ideal.clamp(1., MAX_CELLS as f32) as usize;
        let dx = g.length / n as f32;
        let (tk, cx) = if qref > 0. && ck > 0. {
            let denominator = g.top_width(y) * ck * g.slope * dx;
            let weight = if denominator.abs() > 1e-12 {
                (0.5 * (1. - qref / denominator)).max(-10.)
            } else {
                0.
            };
            let k = dx / ck;
            // When the cap prevents resolving the wave, enforce the
            // Muskingum positivity condition 2KX <= dt. Otherwise an
            // alternating front can cross all 101 cells in a single step.
            let x = if ideal > MAX_CELLS as f32 {
                weight.min(DT / (2. * k))
            } else {
                weight
            };
            (k, x)
        } else {
            (0., 0.)
        };
        let c0 = 1. / (2. * tk * (1. - cx) + DT);
        let c1 = (DT - 2. * tk * cx) * c0;
        let c2 = (DT + 2. * tk * cx) * c0;
        let c3 = 1. - c1 - c2;
        if trace {
            eprintln!(
                "MC qref={qref} depth={y} focal={} width={} ck={ck} n={n} dx={dx} cx={cx} c0={c0} c1={c1} c2={c2} c3={c3}",
                g.focal,
                g.top_width(y)
            );
        }

        Self {
            n,
            dx,
            tk,
            cx,
            c0,
            c1,
            c2,
            c3,
        }
    }

    fn project(&self, nodes: &mut Vec<f32>, stock: f64) -> f32 {
        // Preserve the boundary ordinates during interpolation. The signed
        // difference from physical inventory is a uniform volume per length
        // in this step only, as in the former day-boundary projection.
        let n = self.n;
        if nodes.len() != n + 1 {
            let last = nodes.len() - 1;
            *nodes = (0..=n)
                .map(|j| {
                    let x = j as f64 * last as f64 / n as f64;
                    let i = x as usize;
                    let w = x.fract();
                    ((1. - w) * f64::from(nodes[i]) + w * f64::from(nodes[(i + 1).min(last)]))
                        as f32
                })
                .collect();
        }
        let numerical = f64::from(self.tk)
            * (f64::from(self.cx) * f64::from(nodes[0])
                + nodes[1..n].iter().map(|&v| f64::from(v)).sum::<f64>()
                + (1. - f64::from(self.cx)) * f64::from(nodes[n]));
        (2. * f64::from(self.c0) * (stock - numerical) / n as f64) as f32
    }
}

#[derive(Default)]
struct Reach {
    trace_mc4: bool,
    interval: Option<Box<interval::WaterGrid>>,
    sampling: SourceSampling,
    nodes: Vec<f32>,
    prev_side: f32,
    prev_top: f32,
    reference: Reference,
    prev_outlet: f32,
    prev_ref: f32,
    storage: f64,
    // Signed MC4 undershoot still to be recovered on the current grid (m³/s).
    undershoot: f64,
    capped: bool,
}
impl Reach {
    #[cfg(test)]
    fn route(
        &mut self,
        g: &Geometry,
        h: &[Hill; 3],
        local: f32,
        loss: f32,
    ) -> Result<(Rates, f32, f32), Box<dyn Error>> {
        self.route_network(g, h, local, loss, &[], &mut Manning::default())
    }

    #[cfg(test)]
    fn route_network(
        &mut self,
        g: &Geometry,
        h: &[Hill; 3],
        local: f32,
        loss: f32,
        upstream: &[&Rates],
        manning: &mut Manning,
    ) -> Result<(Rates, f32, f32), Box<dyn Error>> {
        let sources = Sources::new(h, upstream, self.sampling)?;
        let exchange = std::array::from_fn(|i| {
            let add = f64::from(local) / N as f64;
            add - (add + sources.amounts[i]).min(f64::from(loss) / N as f64)
        });
        self.solve(g, sources, &exchange, manning)
    }

    fn solve(
        &mut self,
        g: &Geometry,
        sources: Sources,
        exchange: &[f64; N],
        manning: &mut Manning,
    ) -> Result<(Rates, f32, f32), Box<dyn Error>> {
        let start = usize::from(!self.nodes.is_empty());
        let Sources {
            upstream,
            head,
            mut side,
            amounts,
        } = sources;
        let mut top = upstream;
        let mut head_mean = [0.; N + 1];
        for t in 1..=N {
            // A withdrawal uses the available fluxes in proportion to their
            // contributions, before routing. This cannot create a negative
            // lateral source in an empty channel.
            let net = amounts[t - 1] + exchange[t - 1];
            if !net.is_finite() || net < 0. {
                return Err(format!(
                    "invalid water supply at {t}: {} + {}",
                    amounts[t - 1],
                    exchange[t - 1]
                )
                .into());
            }
            let fraction = if amounts[t - 1] > 0. {
                (net / amounts[t - 1]).clamp(0., 1.)
            } else {
                1.
            };
            side[t] =
                (f64::from(side[t]) * fraction + exchange[t - 1].max(0.) / f64::from(DT)) as f32;
            let up = 0.5 * (f64::from(upstream[t - 1]) + f64::from(upstream[t]));
            head_mean[t] = ((up + f64::from(head[t])) * fraction) as f32;
            top[t] = ((f64::from(upstream[t]) + f64::from(head[t])) * fraction) as f32;
        }
        // A cold start has no hill-derived opening stock. Preserve an
        // externally supplied upstream endpoint on the initial grid.
        if start != 0 {
            top[0] = self.prev_top;
            side[0] = self.prev_side;
        }
        let q0 = if start == 0 {
            top[0] + side[0]
        } else {
            self.prev_outlet
        };
        let initial = if start == 0 {
            f64::from(manning.storage(g, top[0], q0))
        } else {
            self.storage
        };

        let mut out = [0.; N + 1];
        let mut raw = [0.; N + 1];
        out[0] = q0.max(0.);
        let mut stock = initial;
        let mut nodes = std::mem::take(&mut self.nodes);
        if nodes.is_empty() {
            nodes = vec![top[0], q0];
        }
        let dt = f64::from(DT);
        let mut grid = McGrid::new(g, self.prev_ref, manning, self.trace_mc4);
        let mut min_c = 1_f32;
        for t in 1..=N {
            let empty = stock == 0. && out[t - 1] == 0.;
            if empty {
                nodes.fill(0.);
                self.undershoot = 0.;
            }
            let inlet = (top[t] + 0.5 * side[t]).max(if start == 0 && t == 1 { q0 } else { 0. });
            let qref = self.reference.next(inlet, self.prev_ref, empty);
            let changed = qref != self.prev_ref;
            if changed {
                grid = McGrid::new(g, qref, manning, self.trace_mc4);
                self.prev_ref = qref;
            }
            let McGrid {
                n,
                dx,
                c0,
                c1,
                c2,
                c3,
                ..
            } = grid;
            let unresolved = stock > 0. && nodes.iter().all(|&q| q == 0.);
            // A positive crest above the water budget was never delivered.
            // Reusing it in the raw profile can create a false undershoot
            // that withholds an entire day of subsequent inflow. Project
            // the physical stock from the accepted boundary at the next step.
            let capped = std::mem::take(&mut self.capped);
            if capped {
                *nodes.last_mut().unwrap() = out[t - 1];
            }
            let remap = if capped || changed || nodes.len() != n + 1 || unresolved {
                self.undershoot = 0.;
                grid.project(&mut nodes, stock)
            } else {
                0.
            };
            if qref > 0. {
                min_c = min_c.min(c1).min(c2).min(c3);
            }
            let lateral = side[t] / g.length;
            let mut old = nodes[0];
            nodes[0] = top[t];
            let c4 = 2. * lateral * dx * DT * c0 + remap;
            for j in 1..=n {
                // Keep the KX boundary-storage difference but use the
                // supplied interval integral in the first cell.
                let correction = if j == 1 {
                    2. * DT * c0 * (head_mean[t] - 0.5 * (old + nodes[0]))
                } else {
                    0.
                };
                let v = c1 * nodes[j - 1] + c2 * old + c3 * nodes[j] + c4 + correction;
                old = nodes[j];
                nodes[j] = v;
            }
            if nodes.iter().any(|q| !q.is_finite()) {
                return Err("nonfinite raw MC4 profile".into());
            }
            raw[t] = nodes[n];
            let signed = f64::from(raw[t]) + self.undershoot;
            self.undershoot = signed.min(0.);
            out[t] = signed.max(0.) as f32;
            // Reserve the shared endpoint's second half before advancing
            // the grid, so a change in reference uses only accepted stock.
            let supplied = amounts[t - 1] + exchange[t - 1];
            let available = stock + supplied - 0.5 * dt * f64::from(out[t - 1]);
            let max_rate = (available / dt).max(0.);
            // If every per-cell projection underflows, the combined
            // volume can still fund a whole shared endpoint. Retain any
            // fraction too small for that endpoint in the f64 ledger.
            if unresolved && remap == 0. && supplied == 0. && available > 0. {
                out[t] = max_rate as f32;
            }
            if f64::from(out[t]) > max_rate {
                out[t] = max_rate as f32;
                self.capped = true;
                if f64::from(out[t]) > max_rate {
                    out[t] = out[t].next_down();
                }
            }
            stock = (available - 0.5 * dt * f64::from(out[t])).max(0.);
            if let Some(grid) = &mut self.interval {
                grid.opening = initial;
                grid.supplied[t - 1] = supplied;
                grid.storage[t - 1] = stock;
            }
        }
        if let Some(grid) = &mut self.interval {
            grid.record(
                head_mean,
                side,
                &raw,
                min_c,
                SourceSampling::IntervalAverage,
            );
        }
        self.storage = stock;
        let volume = (f64::from(DT)
            * (out[1..].iter().map(|&v| f64::from(v)).sum::<f64>()
                + 0.5 * (f64::from(out[0]) - f64::from(out[N])))) as f32;

        self.nodes = nodes;
        self.prev_top = top[N];
        self.prev_side = side[N];
        self.prev_outlet = out[N];

        Ok((out, volume, (self.storage - initial) as f32))
    }
}
// Forest src/wshchr.for, MC4OUT. The opening outlet was passed to the
// receiving reach yesterday. Only today's positive-time samples are mutable.
#[cfg(test)]
fn accept_mc4_outlet(raw_opening: f32, out: &mut Rates, raw_store: f64) -> f32 {
    let weight = |i| {
        if i == N {
            0.5 * f64::from(DT)
        } else {
            f64::from(DT)
        }
    };
    let mut positive = 0.;
    let mut negative = 0.;
    for (i, &q) in out.iter().enumerate().skip(1) {
        positive += weight(i) * f64::from(q.max(0.));
        negative += weight(i) * f64::from(q.min(0.));
    }
    let opening = 0.5 * f64::from(DT) * (f64::from(raw_opening) - f64::from(out[0]));
    let scale = if positive > 0. {
        (1. + (negative + opening + raw_store.min(0.)) / positive).max(0.)
    } else {
        0.
    };
    let mut correction = opening;
    for (i, q) in out.iter_mut().enumerate().skip(1) {
        let raw = f64::from(*q);
        *q = (scale * raw.max(0.)) as f32;
        correction += weight(i) * (raw - f64::from(*q));
    }
    (raw_store + correction).max(0.) as f32
}

#[path = "channel_pollutants.rs"]
mod pollutants;

#[path = "channel_tc.rs"]
mod tc;

#[cfg(test)]
#[path = "channel_confluence_tests.rs"]
mod confluence_tests;

// WSHCHR scans positive-time endpoints first, then compares the entering
// endpoint using strict greater-than. A zero-flow day retains time zero.
fn peak_time(out: &Rates, peak: f32) -> usize {
    if peak == 0. {
        return 0;
    }
    out.iter()
        .skip(1)
        .position(|q| *q == peak)
        .map_or(0, |index| (index + 1) * DT as usize)
}

fn write_samples(
    out: &Rates,
    peak: f32,
    volume: f32,
    peak_only: bool,
    mut sample: impl FnMut(usize, f32) -> Result<(), Box<dyn Error>>,
) -> Result<(), Box<dyn Error>> {
    if peak_only {
        sample(peak_time(out, peak), peak)?;
    } else if peak == 0. {
        sample(86400, volume / 86400.)?;
    } else {
        for (i, q) in out.iter().enumerate().skip(1) {
            sample(i * DT as usize, *q)?;
        }
    }
    Ok(())
}

struct ChannelState {
    profile_slope: f32,
    geometry: Geometry,
    water: wepp_forest_rs::continuous::channel_water::Water,
    particles: [(f64, f64, f64, f64); 5],
    bed: Bed,
    loose: Option<interval::Inventory>,
    reach: Reach,
    hills: [i32; 3],
    parents: Vec<usize>,
    area: f32,
}

// WSHCQI reports baseflow where it first enters the channel network.
fn channel_baseflow(
    hills: &mut [Hill; 3],
    upstream: f32,
    area_m2: f32,
    threshold_ha: Option<f32>,
) -> (f32, f32) {
    let local = hills.iter().map(|hill| hill.base).sum::<f32>();
    let held = match threshold_ha {
        None => 0.,
        Some(threshold) if area_m2 / 10000. < threshold => upstream + local,
        Some(_) => {
            hills[2].base += upstream;
            return (0., local + upstream);
        }
    };
    for hill in hills {
        hill.base = 0.;
    }
    (held, 0.)
}

struct RoutedDay {
    out: Rates,
    volume: f32,
    inlet: f32,
    peak: f32,
    balance: f32,
    admitted_base: f32,
    inlet_sediment: f64,
    sediment: ReachSediment,
    intervals: Option<Box<interval::Transport>>,
    flux: WaterFlux,
    hill_hours: [f32; 3],
}

struct Job<'a> {
    index: usize,
    state: &'a mut ChannelState,
    forcing: ChannelForcing,
    weather: RoutingWeather,
    admitted_base: f32,
    hills: [Hill<'a>; 3],
    hill_hours: [f32; 3],
}

impl<'a> Job<'a> {
    fn route(
        self,
        d: &Day,
        j: u16,
        element: i32,
        section: &channel::ChannelDefinition,
        results: &[OnceLock<RoutedDay>],
        immediate_sediment: Option<[Option<&[f64; 24]>; 3]>,
    ) -> Result<(RoutedDay, &'a mut ChannelState), Box<dyn Error>> {
        let Job {
            index,
            state,
            forcing,
            weather,
            admitted_base,
            hills: h,
            hill_hours,
        } = self;
        let channel_id = index + 1;
        let upstream = state
            .parents
            .iter()
            .map(|&i| results[i].get().expect("upstream result published"));
        let upstream_volume = upstream.clone().map(|v| v.volume).sum::<f32>();
        let inlet = h.iter().map(|v| v.surface + v.slow()).sum::<f32>() + upstream_volume;
        let duration = h
            .iter()
            .map(|v| v.duration)
            .chain(upstream.clone().map(|v| v.flux.duration_s))
            .fold(0., f32::max);
        let subrunon_m3 = upstream.clone().map(|v| v.flux.subsurface_m3).sum();
        let upstream_length = upstream
            .clone()
            .map(|v| v.flux.effective_length_m)
            .fold(0., f32::max);
        let upstream_rates = upstream.clone().map(|v| &v.out).collect::<Vec<_>>();
        let mut sources = Sources::new(&h, &upstream_rates, state.reach.sampling)?;
        let mut inlet = inlet;
        if let Some(bed) = &state.water.receiver {
            let v = bed.local_m3();
            inlet += v as f32;
            // Enter the water once as a local, unsedimented supply. Keep
            // exact volumes for intake and storage, REAL rates for MC4.
            for (i, share) in wepp_forest_rs::groundwater::intervals(v).enumerate() {
                sources.amounts[i] += share;
                sources.side[i + 1] += (share / f64::from(DT)) as f32;
            }
        }
        let subsurface =
            std::array::from_fn(|hour| upstream.clone().map(|v| v.flux.drainage_m3[hour]).sum());
        let flux = state.water.step_on_grid(
            d,
            j,
            forcing,
            weather,
            inlet,
            duration,
            subrunon_m3,
            upstream_length,
            &sources.amounts,
            &subsurface,
        )?;
        let (local, loss) = (flux.local_m3, flux.loss_m3);
        let mut manning = Manning::default();
        manning.select(channel_id);
        let (out, volume, delta) =
            state
                .reach
                .solve(&state.geometry, sources, &flux.exchange_m3, &mut manning)?;
        let peak = out.iter().copied().fold(0., f32::max);
        if !out.iter().all(|v| v.is_finite())
            || ![volume, state.reach.storage as f32, loss]
                .iter()
                .all(|v| v.is_finite())
        {
            return Err(format!(
                "nonfinite routed quantity on {}/{j} element {element}",
                d.year
            )
            .into());
        }
        let year = d.year;
        if state.bed.trace {
            eprintln!(
                "SED event year={year} day={j} depth_ft={:?} erodible_width_ft={:?} bottom_ft={:?} element={element}",
                state.bed.depth_ft, state.bed.erodible_width, state.bed.bottom
            );
        }
        let balance = inlet + local - volume - delta - loss;
        let (sediment, intervals, inlet_sediment) = if let Some(weights) = immediate_sediment {
            let incoming_classes = std::array::from_fn(|k| {
                upstream
                    .clone()
                    .map(|v| v.sediment.downstream_mass_kg[k])
                    .sum::<f64>()
            });
            let (sediment, intervals) = if let Some(grid) = &state.reach.interval {
                let parents = upstream
                    .clone()
                    .map(|p| p.intervals.as_deref().expect("interval parent"))
                    .collect::<Vec<_>>();
                let (daily, steps) = interval::route(
                    grid,
                    &out,
                    &h,
                    weights,
                    &parents,
                    &state.geometry,
                    section.chntcr * CHANNEL_PSF_PER_PA,
                    section.chnnbr,
                    &state.particles,
                    &mut state.bed,
                    state.loose.as_mut(),
                )
                .map_err(|e| format!("sediment {year}/{j} element {element}: {e}"))?;
                (daily, Some(steps))
            } else {
                (
                    sediment_reach(
                        &state.geometry,
                        &h,
                        upstream_volume,
                        incoming_classes,
                        volume,
                        peak,
                        section.chntcr * CHANNEL_PSF_PER_PA,
                        section.chnnbr,
                        &state.particles,
                        &mut state.bed,
                    )?,
                    None,
                )
            };

            let inlet_sediment = incoming_classes.iter().sum::<f64>()
                + h.iter().flat_map(|v| v.classes).sum::<f64>();
            (sediment, intervals, inlet_sediment)
        } else {
            // Downstream water uses only the hydraulic result. The pipeline
            // installs these three fields before reporting or pollutant routing.
            (ReachSediment::default(), None, 0.)
        };
        Ok((
            RoutedDay {
                out,
                volume,
                inlet,
                peak,
                balance,
                admitted_base,
                inlet_sediment,
                sediment,
                intervals,
                flux,
                hill_hours,
            },
            state,
        ))
    }
}

// Each reach can start when its own tributaries finish. An unrelated slow
// branch does not hold up the rest of the network at a depth barrier.
struct RoutingOrder {
    sediment: Option<interval::pipeline::Plan>,
    headwaters: Vec<usize>,
    downstream: Vec<Vec<usize>>,
}

impl RoutingOrder {
    fn new(channels: &mut [ChannelState], threads: usize) -> Self {
        let mut headwaters = Vec::new();
        let mut downstream = vec![Vec::new(); channels.len()];
        for (index, state) in channels.iter().enumerate() {
            if state.parents.is_empty() {
                headwaters.push(index);
            }
            for &parent in &state.parents {
                downstream[parent].push(index);
            }
        }
        for (state, children) in channels.iter_mut().zip(&downstream) {
            if let Some(sources) = state.loose.as_mut().and_then(|s| s.sources.as_mut()) {
                sources.consumers = children.len();
            }
        }
        let sediment = (threads > 1 && channels.len() > 1 && channels[0].loose.is_some())
            .then(|| interval::pipeline::Plan::new(channels, &downstream, &headwaters));
        Self {
            sediment,
            headwaters,
            downstream,
        }
    }
}

// Preserve Forest's shared weather, baseflow and tributary summation order.
fn route_day(
    order: &RoutingOrder,
    channels: &mut [ChannelState],
    sections: &[channel::ChannelDefinition],
    passes: &crate::pass_store::PassStore,
    d: &Day,
    j: u16,
    day_index: usize,
    humidity: Option<climate_input::Humidity>,
    air: Option<[f32; 24]>,
    threshold_ha: Option<f32>,
    weather: &mut WeatherMemory,
    results: &mut [OnceLock<RoutedDay>],
) -> Result<(), String> {
    weather.start_day();
    let plans = channels
        .iter()
        .map(|state| {
            let mut plan = state.water.plan(d, j);
            plan.humidity = humidity;
            plan.air = air;
            plan
        })
        .collect::<Vec<_>>();
    let forcing = channels
        .par_iter_mut()
        .zip(plans)
        .map(|(state, plan)| {
            state
                .water
                .prepare_planned(d, j, day_index == 0, plan)
                .map_err(|e| e.to_string())
        })
        .collect::<Result<Vec<_>, _>>()?;
    for item in &forcing {
        weather.include(item);
    }

    let mut jobs = Vec::with_capacity(channels.len());
    let mut held = Vec::with_capacity(channels.len());
    for (index, (state, forcing)) in channels.iter_mut().zip(forcing).enumerate() {
        let mut h = std::array::from_fn(|_| Hill::default());
        let mut hill_hours = [0.; 3];
        for (slot, (hill, &id)) in h.iter_mut().zip(&state.hills).enumerate() {
            if id == 0 {
                continue;
            }
            let index = id as usize - 1;
            hill_hours[slot] = passes.get(index, day_index).hours;
            *hill = passes.inflow(index, day_index);
        }
        let upstream_base = state.parents.iter().map(|&i| held[i]).sum();
        let (held_base, admitted_base) = if let Some(bed) = &state.water.receiver {
            (0., bed.local_m3() as f32)
        } else {
            channel_baseflow(&mut h, upstream_base, state.area, threshold_ha)
        };

        held.push(held_base);
        jobs.push(Job {
            index,
            state,
            weather: weather.routing(&forcing, admitted_base),
            forcing,
            admitted_base,
            hills: h,
            hill_hours,
        });
    }
    if let Some(plan) = &order.sediment {
        return plan.route(jobs, sections, passes, day_index, results, d, j);
    }
    let route = |job: Job| {
        let i = job.index;
        let element = (passes.areas.len() + i + 1) as i32;
        let weights = job.state.hills.map(|id| {
            (id > 0)
                .then(|| passes.weights(id as usize - 1, day_index))
                .flatten()
        });
        let (result, _) = job
            .route(d, j, element, &sections[i], results, Some(weights))
            .map_err(|e| e.to_string())?;
        assert!(results[i].set(result).is_ok());
        Ok::<_, String>(())
    };
    if rayon::current_num_threads() == 1 {
        return jobs.into_iter().try_for_each(route);
    }
    let waiting: Vec<_> = jobs
        .iter()
        .map(|j| AtomicUsize::new(j.state.parents.len()))
        .collect();
    let jobs: Vec<_> = jobs.into_iter().map(|job| Mutex::new(Some(job))).collect();
    order.headwaters.par_iter().try_for_each(|&first| {
        let mut ready = vec![first];
        while let Some(i) = ready.pop() {
            // Only the last upstream completion claims the mutable state.
            let job = jobs[i].lock().unwrap().take().unwrap();
            route(job)?;
            for &next in &order.downstream[i] {
                if waiting[next].fetch_sub(1, Ordering::Relaxed) == 1 {
                    ready.push(next);
                }
            }
        }
        Ok::<(), String>(())
    })
}

// Slopes in m/m. Forest input.for uses this CHNSLP value at nonpositive
// means. Extend it to a minimum so a small positive grade cannot route
// more gently than a flat input. See 20261218_channel_routing_minimum.
const MIN_ROUTING_SLOPE: f32 = 1e-4;
// Forest profil.for substitutes AVGSLP only for nonpositive soil profiles.
const FLAT_PROFILE_SLOPE: f32 = 1e-6;

fn channel_slopes(plane: &slope::SlopeOfe) -> (f32, f32) {
    let gradient = plane
        .points
        .windows(2)
        .rev()
        .map(|p| {
            (p[1].xinput as f32 - p[0].xinput as f32) * (p[0].slpinp as f32 + p[1].slpinp as f32)
                / 2.
        })
        .sum::<f32>()
        / plane.points.last().unwrap().xinput as f32;
    let routing = if gradient < MIN_ROUTING_SLOPE {
        MIN_ROUTING_SLOPE
    } else {
        gradient
    };
    let profile = if gradient <= 0. {
        FLAT_PROFILE_SLOPE
    } else {
        gradient
    };
    (routing, profile)
}

pub fn run(
    deck: &Path,
    output: &Path,
    threads: usize,
    pass_mib: usize,
    read_ahead: bool,
) -> Result<(), Box<dyn Error>> {
    replay(deck, output, threads, pass_mib, read_ahead, None)
}
pub fn replay(
    deck: &Path,
    output: &Path,
    threads: usize,
    pass_mib: usize,
    read_ahead: bool,
    resume: Option<&Path>,
) -> Result<(), Box<dyn Error>> {
    use wepp_forest_rs::runfile;
    let run = runfile::Watershed::read(deck)?;
    let i = &run.inputs;
    let mode = run.routing.sediment_mode.unwrap_or_default();
    let sampling = run.routing.source_sampling;
    let parquet = run.outputs.format == runfile::Format::Parquet;
    let trace_hills = parquet && run.routing.trace_hillslope_sediment;
    let reports = &run.outputs.channel_sediment;
    let dir = deck.parent().unwrap_or(Path::new("."));
    let network = super::pass_boundary::Network::open(deck, i)?;
    let topology = &network.topology;
    if topology.summary.impoundment_count > 0 {
        return Err("watershed impoundment routing is unsupported".into());
    }
    let definition = run
        .recharge()
        .then(|| connected::Definition::read(&dir.join(&i.channel), topology.rows.len()))
        .transpose()?;
    if resume.is_some() && definition.is_none() {
        return Err("expected v3 for recharge restart".into());
    }
    let hydraulic = definition
        .as_ref()
        .map_or_else(|| dir.join(&i.channel), |v| v.hydraulics.clone());
    let params = channel::parse_watershed_channel_from_path(
        &hydraulic,
        channel::WatershedChannelParseOptions {
            expected_channel_count: Some(topology.rows.len()),
            ..Default::default()
        },
    )?;
    let routing = chaninp::parse_chaninp_from_path(
        dir.join(&i.chaninp),
        chaninp::ChaninpParseOptions::strict(params.ipeak, params.nchan),
        &topology.rows.iter().map(|r| r.element_id).collect(),
    )?
    .options
    .ok_or("expected MC4 channel routing options")?;
    if params.channels.iter().any(|c| c.ishape != 2)
        || params.ipeak != 4
        || routing.dtchr_norm_s != DT as i32
        || routing.cbase_m3_s_m2 != 0.
        || !matches!(routing.ichout, 1 | 3)
    {
        return Err(
            "expected parabolic MC4 channels at 600 seconds with peak or timestep output".into(),
        );
    }
    let threshold = if definition.is_none() {
        runfile::groundwater(dir, i.gwcoeff.as_deref())?
            .bftharea
            .map(|v| v as f32)
    } else {
        None
    };
    let slopes = slope::parse_slope_file(
        &dir.join(&i.slope),
        slope::SlopeParserOptions::compatibility(),
    )?;
    if slopes.ofes.len() != topology.rows.len() {
        return Err("channel slope count differs from network".into());
    }
    let climate_input::Input {
        climate: cli,
        days,
        hourly_air,
    } = climate_input::read(&dir.join(&i.climate))?;
    let forcing = build_forest_climate_runtime_request(&cli)?;
    let years = run.years;
    let end_year = cli
        .metadata
        .ibyear
        .checked_add(years)
        .ok_or("simulation year overflow")?;
    let mut calendar = Vec::new();
    for d in &forcing.daily_forcing {
        let SharedClimateDailyForcing::NoBreakpoint(d) = d else {
            return Err("unsupported breakpoint climate".into());
        };
        if d.year >= end_year {
            break;
        }
        let mut j = d.day;
        let leap = d.year % 4 == 0 && (d.year % 100 != 0 || d.year % 400 == 0);
        for days in [
            31,
            28 + i32::from(leap),
            31,
            30,
            31,
            30,
            31,
            31,
            30,
            31,
            30,
            31,
        ]
        .iter()
        .take(d.mon as usize - 1)
        {
            j += days;
        }
        calendar.push((d.year, u16::try_from(j)?));
    }
    let last = end_year - 1;
    let leap = last % 4 == 0 && (last % 100 != 0 || last % 400 == 0);
    if calendar.last() != Some(&(last, if leap { 366 } else { 365 })) {
        return Err("climate ended before requested years".into());
    }
    let temperatures = wepp_forest_rs::continuous::temperature::resolve(
        i.hourly_temperature,
        hourly_air,
        cli.metadata.deglat,
        &forcing.daily_forcing[..calendar.len()],
        &[],
    )?;
    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(threads)
        .build()?;
    let (mut passes, mode) = if definition.is_some() {
        crate::pass_store::PassStore::groundwater(&network, &calendar, &pool, pass_mib, read_ahead)?
    } else {
        crate::pass_store::PassStore::open(&network, &calendar, &pool, pass_mib, mode)?
    };
    let panel_size = passes.panels[0].len();
    if panel_size != 0 && !parquet {
        return Err("pollutants require Parquet reports".into());
    }
    let mut inputs = wepp_forest_rs::continuous::channel_water::Inputs::read(
        dir,
        &i.soil,
        &i.management,
        i.pmetpara.as_deref(),
        i.snow.as_ref(),
        i.frost.as_deref(),
    )?;
    if definition.is_some() {
        inputs.validate_free_bed(topology.rows.len())?;
    }
    if !interval::stores_bed(mode)
        && (reports.requested() || i.channel_sediment.is_some() || i.r3_response.is_some())
    {
        return Err(
            "channel_sediment reports and inputs, including r3_response, require interval sediment with hourly passes"
                .into(),
        );
    }
    let response = i.r3_response.unwrap_or_default();
    if response.active() {
        for (index, section) in params.channels.iter().enumerate() {
            let onset = section.chntcr * CHANNEL_PSF_PER_PA * response.onset_ratio;
            if !onset.is_finite() || onset <= 0. {
                return Err(format!(
                    "inputs.r3_response requires a positive finite onset in channel {}",
                    index + 1
                )
                .into());
            }
        }
    }
    let exchange = interval::stores_bed(mode).then(|| i.channel_sediment.unwrap_or_default());
    let mut channels: Vec<ChannelState> = Vec::new();
    for (index, row) in topology.rows.iter().enumerate() {
        let plane = &slopes.ofes[index];
        let section = &params.channels[index];
        let (routing_slope, profile_slope) = channel_slopes(plane);
        let g = Geometry {
            width: plane.fwidth as f32,
            length: plane.slplen as f32,
            slope: routing_slope,
            rough: section.chnn as f32,
            focal: plane.fwidth as f32 * section.chnz as f32 / 8.,
            critical_outlet: section.icntrl == 1 && section.ienslp == 1,
        };
        let mut water = wepp_forest_rs::continuous::channel_water::Water::from_inputs(
            &mut inputs,
            index,
            g.length,
            g.width,
            profile_slope,
            slopes.ofes[0].azm as f32,
            cli.metadata.deglat as f32,
            cli.metadata.elev as f32,
            &cli.monthly,
        )?;
        water.trace = run.outputs.trace;
        let particles = water.particles()?;
        let mut bed = Bed::new(
            section.chnedm,
            section.chneds,
            section.chnk,
            f64::from(g.width) * 3.281,
        );
        bed.trace = run.outputs.trace.sediment;
        bed.trace_daily_sources = trace_hills && mode == SedimentMode::Daily;
        let hills = [row.nhleft, row.nhrght, row.nhtop];
        let parents = [row.nctop, row.ncleft, row.ncrght]
            .into_iter()
            .filter(|id| *id > 0)
            .map(|id| {
                (id as usize)
                    .checked_sub(topology.nhill + 1)
                    .filter(|i| *i < index)
                    .ok_or("channel references missing or unprocessed upstream channel")
            })
            .collect::<Result<Vec<_>, _>>()?;
        let hill_area = |hill: i32| {
            if hill > 0 {
                passes.areas[hill as usize - 1]
            } else {
                0.
            }
        };
        let upper_area = if parents.is_empty() {
            hill_area(hills[2])
        } else {
            parents.iter().map(|&i| channels[i].area).sum()
        };
        let area = upper_area + (hill_area(hills[0]) + hill_area(hills[1]) + g.length * g.width);
        channels.push(ChannelState {
            profile_slope,
            geometry: g,
            water,
            particles,
            bed,
            loose: exchange.map(|params| {
                let mut inventory = interval::Inventory::new(params, response);
                inventory.trace_pollutants = panel_size != 0;
                if trace_hills {
                    inventory.track_sources(
                        hills,
                        index + 1 == topology.rows.len(),
                        run.routing.hillslope_event_threshold_kg,
                    );
                }
                inventory
            }),
            reach: Reach {
                trace_mc4: run.outputs.trace.mc4,
                interval: (mode != SedimentMode::Daily).then(Box::default),
                sampling,
                ..Reach::default()
            },
            hills,
            parents,
            area,
        });
    }
    drop(inputs);
    let order = RoutingOrder::new(&mut channels, threads);
    let selected: std::collections::HashSet<_> = routing.ichnum_norm.iter().copied().collect();
    let mut tables = if parquet {
        Some(Watershed::new(
            output,
            years,
            passes.areas.clone(),
            channels.iter().map(|c| c.area).collect(),
            mode,
            trace_hills.then_some(run.routing.hillslope_event_threshold_kg),
            &channels.last().ok_or("missing outlet")?.water,
        )?)
    } else {
        None
    };
    let mut stores = if let Some(def) = definition {
        let stage = tables.as_ref().unwrap().staging_directory();
        let dimensions = slopes
            .ofes
            .iter()
            .map(|p| (p.slplen, p.fwidth))
            .collect::<Vec<_>>();
        Some(connected::System::new(
            def,
            &channels,
            &dimensions,
            &passes,
            &run,
            stage,
            deck,
            &network.passes,
            resume,
        )?)
    } else {
        None
    };
    let mut pollutants = if panel_size > 0 {
        tables.as_mut().unwrap().enable_pollutants()?;
        Some(pollutants::Router::new(channels.len(), panel_size))
    } else {
        None
    };
    let mut text = if parquet {
        None
    } else {
        fs::create_dir(output)?;
        let mut wb = BufWriter::new(fs::File::create(output.join("chanwb.out"))?);
        let mut ts = BufWriter::new(fs::File::create(output.join("chan.out"))?);
        let mut ebe = BufWriter::new(fs::File::create(output.join("water_events.csv"))?);
        writeln!(
            wb,
            "Year Day Element Channel Inflow Outflow Storage Baseflow Loss Balance"
        )?;
        writeln!(ts, "Year Day Element Channel Seconds Q")?;
        writeln!(
            ebe,
            "year,day,element,volume_m3,peak_m3_s,inlet_sediment_kg,outlet_sediment_kg,detached_kg,deposited_kg"
        )?;
        Some((wb, ts, ebe))
    };
    let mut diagnostics = if reports.requested() {
        let dir = tables.as_ref().map_or(output, |t| t.staging_directory());
        Some(interval::Diagnostics::new(dir, reports)?)
    } else {
        None
    };
    let timing = parquet && run.outputs.outlet_timing;
    let mut paths = Vec::new();
    let mut results = (0..channels.len())
        .map(|_| OnceLock::new())
        .collect::<Vec<_>>();
    let mut weather = wepp_forest_rs::continuous::channel_water::WeatherMemory::default();
    let mut delivery = if trace_hills {
        vec![0.; topology.nhill]
    } else {
        Vec::new()
    };
    let mut daily_weights = if trace_hills && mode == SedimentMode::Daily {
        vec![[0.; 5]; channels.len()]
    } else {
        Vec::new()
    };
    for (day_index, &(_, julian)) in calendar.iter().enumerate() {
        let SharedClimateDailyForcing::NoBreakpoint(d) = &forcing.daily_forcing[day_index] else {
            unreachable!("calendar checked above");
        };
        let j = i32::from(julian);
        passes.start_day(day_index)?;
        if let Some(s) = &mut stores {
            s.open(&mut channels)?;
        }
        if let Some(tables) = &mut tables {
            for index in 0..topology.nhill {
                tables
                    .loss
                    .hill_flux(index, &passes.get(index, day_index).loss);
            }
        }
        pool.install(|| {
            route_day(
                &order,
                &mut channels,
                &params.channels,
                &passes,
                d,
                julian,
                day_index,
                days.as_ref().map(|rows| rows[day_index].humidity),
                temperatures.as_ref().map(|rows| rows[day_index]),
                threshold,
                &mut weather,
                &mut results,
            )
        })?;
        if let Some(s) = &mut stores {
            s.close(
                &mut channels,
                &passes,
                day_index,
                &results,
                d.year,
                julian,
                day_index + 1 == calendar.len(),
            )?;
        }
        if let Some(router) = &mut pollutants {
            router
                .route(&channels, &passes, day_index, &results)
                .map_err(|e| format!("pollutants {}/{julian}: {e}", d.year))?;
        }
        if !daily_weights.is_empty() {
            attribution::daily(
                &channels,
                &results,
                &passes,
                day_index,
                run.routing.hillslope_event_threshold_kg,
                &mut daily_weights,
                &mut delivery,
            );
        }
        if trace_hills
            && (d.mon, d.day) == (12, 31)
            && let Some(tables) = &mut tables
        {
            if let Some(stock) = &mut channels.last_mut().unwrap().loose
                && let Some(sources) = &mut stock.sources
            {
                sources.finish_year(&mut delivery);
            }
            tables.loss.hill_delivery(d.year.try_into()?, &delivery)?;
            delivery.fill(0.);
        }
        // LOSS has one catchment precipitation series. Use the outlet
        // climate clock, including arrivals from the preceding year.
        let mut precipitation_m = d.prcp;
        paths.clear();
        // Publish in original deck order, including TC path tie-breaking.
        for (index, state) in channels.iter().enumerate() {
            let RoutedDay {
                out,
                volume,
                inlet,
                peak,
                balance,
                admitted_base,
                inlet_sediment,
                sediment,
                intervals,
                flux,
                hill_hours,
            } = results[index].take().expect("routed channel");
            precipitation_m = flux.precip_mm / 1000.;
            let (local, loss) = (flux.local_m3, flux.loss_m3);
            let element = topology.rows[index].element_id;
            let channel_id = index + 1;
            if day_index + 1 == calendar.len() {
                state.water.report_terminal(element, parquet);
                let selected_reach = selected.contains(&element);
                // Text chanwb rounds storage to hundredths of a cubic metre.
                if (!selected_reach || !parquet) && state.reach.storage > 0. {
                    eprintln!(
                        "channel_element={element} storage_m3={}",
                        state.reach.storage
                    );
                }
                if (!selected_reach || reports.storage.is_none())
                    && let Some(stock) = &state.loose
                {
                    stock.report_terminal(element, &mut std::io::stderr().lock())?;
                }
            }
            let year = d.year;
            if let (Some(log), Some(steps), Some(grid)) =
                (&mut diagnostics, intervals, &state.reach.interval)
            {
                log.add(grid, &steps, &sediment, balance, flux.unmet_m3);
                if let Some(report) = &mut log.storage {
                    report.record(
                        year,
                        j,
                        element,
                        steps.history.as_ref().expect("storage history"),
                        selected.contains(&element),
                        channel_id == channels.len(),
                    )?;
                }
                if channel_id == channels.len() {
                    log.finish_day(year, j, element, &out, &steps, &sediment, grid)?;
                }
            }
            let report = if let Some(tables) = &mut tables {
                let report = ChannelDay {
                    date: Date::new(d, j, day_index)?,
                    simulation_year: (year - cli.metadata.ibyear + 1).try_into()?,
                    element,
                    channel: channel_id.try_into()?,
                    precip_mm: flux.precip_mm,
                    inflow_m3: inlet + local,
                    volume_m3: volume,
                    storage_m3: state.reach.storage as f32,
                    baseflow_m3: admitted_base,
                    loss_m3: loss,
                    balance_m3: balance,
                    peak_m3_s: peak,
                    sediment_kg: sediment.export_kg,
                };
                if let Some(router) = &mut pollutants {
                    router.report(
                        index,
                        &report,
                        &passes.panels[0],
                        tables,
                        (d.mon, d.day) == (12, 31),
                    )?;
                }
                if timing {
                    let row = &topology.rows[index];
                    let parents = [row.ncleft, row.nctop, row.ncrght]
                        .map(|id| (id > 0).then(|| paths[id as usize - topology.nhill - 1]));
                    let path = tc::Path::reach(
                        state.geometry.length,
                        state.profile_slope,
                        state.geometry.rough,
                        flux.routed,
                        flux.duration_s,
                        hill_hours,
                        parents,
                    );
                    paths.push(path);
                    if channel_id == topology.rows.len() && tc::report_outlet(volume) {
                        // Before the first IDAT call, WSHDRV still holds the
                        // climate record's original normalized peak time.
                        let (duration_h, peak_h) = match weather.storm_hours {
                            Some(storm) => storm,
                            None => {
                                let climate::ClimateDailyRecord::NoBreakpoint(raw) =
                                    &cli.daily_records[day_index]
                                else {
                                    return Err("unsupported breakpoint climate".into());
                                };
                                let duration = d.stmdur as f32 / 3600.;
                                (duration, duration * raw.timep as f32)
                            }
                        };
                        tables.timing(report.date, path.hours, duration_h, peak_h)?;
                    }
                }
                let bed = state
                    .loose
                    .as_ref()
                    .map(|stock| (sediment.exchange.release.iter().sum(), stock.loose_mass()));
                tables.channel_sediment(&report, sediment.deposited_kg, bed)?;
                tables.loss.channel(
                    &report,
                    inlet,
                    flux.subsurface_m3,
                    sediment.detached_kg,
                    sediment.export_by_class_kg,
                );
                state.water.report(tables, &report, &flux)?;
                Some(report)
            } else {
                None
            };
            if selected.contains(&element) {
                if let (Some(tables), Some(report)) = (&mut tables, &report) {
                    tables.daily(report)?;
                }
                if let Some((wb, _, ebe)) = &mut text {
                    writeln!(
                        ebe,
                        "{year},{j},{element},{volume},{peak},{inlet_sediment},{},{},{}",
                        sediment.export_kg, sediment.detached_kg, sediment.deposited_kg
                    )?;
                    writeln!(
                        wb,
                        "{year} {j} {element} {channel_id} {:.2} {volume:.2} {:.2} {admitted_base:.2} {loss:.2} {:.2}",
                        inlet + local,
                        state.reach.storage,
                        balance
                    )?;
                }
                let mut sample = |seconds: usize, q: f32| -> Result<(), Box<dyn Error>> {
                    if let Some((_, ts, _)) = &mut text {
                        writeln!(ts, "{year} {j} {element} {channel_id} {seconds} {q:.2e}")?;
                    }
                    if let (Some(tables), Some(report)) = (&mut tables, &report) {
                        tables.sample(report, seconds, q)?;
                    }
                    Ok(())
                };
                write_samples(&out, peak, volume, routing.ichout == 1, &mut sample)?;
            }
        }
        if let Some(tables) = &mut tables {
            tables
                .loss
                .end_day(Date::new(d, j, day_index)?, precipitation_m)?;
        }
    }
    if let Some(log) = diagnostics {
        log.flush()?;
    }
    if let Some((mut wb, mut ts, mut ebe)) = text {
        ts.flush()?;
        wb.flush()?;
        ebe.flush()?;
    }
    if let Some(tables) = tables {
        if let Some(s) = stores {
            s.finish()?;
        }
        tables.finish()?;
    }
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn flat_channel_uses_distinct_routing_and_soil_gradients() {
        // declassified-ruse, channel 20, element 78. Day 1 failed at MANN.
        let mut profile = slope::parse_slope_str(
            "99.1\n1\n301.9759 2.0\n2 21.2\n0.0000, 0.0000 1.0000, 0.0000\n",
            slope::SlopeParserOptions::compatibility(),
        )
        .unwrap();
        let plane = &mut profile.ofes[0];
        let (routing, soil) = channel_slopes(plane);
        assert_eq!((routing, soil), (1e-4, 1e-6));
        let reach = Geometry {
            width: plane.fwidth as f32,
            length: plane.slplen as f32,
            slope: routing,
            rough: 0.04,
            focal: 2. * 19.99 / 8.,
            critical_outlet: true,
        };
        // Forest parabolic_normal_depth with the Rust parent discharge.
        let depth = reach.normal_depth(0.02177449);
        assert!((depth - 0.16136785).abs() < 1e-7);
        assert!((reach.top_width(depth) - 3.5920708).abs() < 1e-6);

        // Only routing uses the minimum. Soil and WSHTC retain the small positive mean.
        plane.points[1].slpinp = 1e-6;
        assert_eq!(channel_slopes(plane), (1e-4, 5e-7));
    }

    #[test]
    fn channel_routing_minimum_applies_after_profile_integration() {
        let limit = 1e-4_f32;
        for (mean, routing) in [
            (limit.next_down(), limit),
            (limit, limit),
            (limit.next_up(), limit.next_up()),
            (0.0011, 0.0011),
        ] {
            // A flat first ordinate makes clamping before integration observable.
            let profile = slope::parse_slope_str(
                &format!("99.1\n1\n90 5\n2 30\n0 0 1 {}\n", 2. * mean),
                slope::SlopeParserOptions::compatibility(),
            )
            .unwrap();
            assert_eq!(channel_slopes(&profile.ofes[0]), (routing, mean));
        }
    }

    #[test]
    fn channel_profile_drop_and_hydraulic_response() {
        let read = |points: &str| {
            let count = points.split_whitespace().count() / 2;
            slope::parse_slope_str(
                &format!("99.1\n1\n90 5\n{count} 32\n{points}\n"),
                slope::SlopeParserOptions::compatibility(),
            )
        };
        let slopes = |points: &str| channel_slopes(&read(points).unwrap().ofes[0]);
        // First 8 m fall 1 m, last 24 m fall 3 m. Also check a mixed profile with an adverse tail.
        assert_eq!(slopes("0 0 0.25 0.25 1 0"), (0.125, 0.125));
        assert_eq!(slopes("0 0.375 32 -0.125"), (0.125, 0.125));
        for points in ["0 0 1 0", "0 -0.25 1 0.25", "0 -0.25 1 0.24999999"] {
            assert_eq!(slopes(points), (1e-4, 1e-6));
        }
        let next = 0.25_f32.next_up();
        let mean = (next - 0.25) / 2.;
        assert_eq!(slopes(&format!("0 -0.25 1 {next}")), (1e-4, mean));
        let small = 1e-5_f32;
        assert_eq!(slopes(&format!("0 {small} 1 {small}")), (1e-4, small));
        assert_eq!(slopes(&format!("0 {small:.4} 1 {small:.4}")), (1e-4, 1e-6));
        for bad in ["0 0 1 NaN", "0 0 0.75 0 0.5 0 1 0", "0 0 1", "0.1 0 1 0"] {
            assert!(read(bad).is_err());
        }

        let flow = 1_f32;
        let mut previous = (f32::INFINITY, 0.);
        for input in [0., mean, 5e-7, small, 1e-4, 0.01, 0.25] {
            let (grade, _) = slopes(&format!("0 {input} 1 {input}"));
            let g = Geometry {
                width: 5.,
                length: 32.,
                slope: grade,
                rough: 0.04,
                focal: 5. * 19.99 / 8.,
                critical_outlet: false,
            };
            let depth = g.normal_depth(flow);
            // Parabola area = 2/3 top width x depth. Re-rate the rounded depth.
            let area = (2. / 3.) * f64::from(g.top_width(depth)) * f64::from(depth);
            let q =
                area * (area / g.perimeter(depth.into())).powf(2. / 3.) * f64::from(grade).sqrt()
                    / f64::from(g.rough);
            assert!((q - f64::from(flow)).abs() < 8. * f64::from(f32::EPSILON * flow));
            let (_, tau) = sediment_section(
                f64::from(flow * CHANNEL_FT3_PER_M3),
                f64::from(grade).atan().sin(),
                19. * CHANNEL_PSF_PER_PA,
                0.03,
                g.rough.into(),
                f64::from(g.width) * 3.281,
                false,
            );
            if input > 0. && input <= 1e-4 {
                assert_eq!((depth, tau), previous);
            } else {
                assert!(depth < previous.0 && tau > previous.1);
            }
            previous = (depth, tau);
        }
    }

    #[test]
    fn peak_time_preserves_the_wshchr_endpoint_tie_order() {
        let mut flow = [0.; N + 1];
        assert_eq!(peak_time(&flow, 0.), 0);
        flow[0] = 0.2;
        assert_eq!(peak_time(&flow, 0.2), 0);
        flow[2] = 0.2;
        flow[3] = 0.2;
        assert_eq!(peak_time(&flow, 0.2), 1200);
    }

    #[test]
    fn mr14_writer_keeps_the_first_positive_tie_across_midnight() {
        let mut closing = [0.; N + 1];
        closing[N - 1] = 0.5;
        closing[N] = 1.;
        let mut opening = [0.; N + 1];
        opening[..3].fill(1.);
        let mut rows = Vec::new();
        for out in [closing, opening] {
            let peak = out.into_iter().fold(0., f32::max);
            write_samples(&out, peak, 0., true, |seconds, q| {
                writeln!(rows, "{seconds} {q:.2e}")?;
                Ok(())
            })
            .unwrap();
        }
        assert_eq!(rows, b"86400 1.00e0\n600 1.00e0\n");
    }

    pub(super) fn matched_water_fixture() -> (Geometry, [(f64, f64, f64, f64); 5]) {
        // Low-gradient P23, measured HBP class supplies and CHNRT outlet water.
        let geometry = Geometry {
            width: 0.7,
            length: 894.,
            slope: 0.001,
            rough: 0.04,
            focal: 1.749125,
            critical_outlet: true,
        };
        let particles = [
            (6.562e-6, 2.6, 0.0182000001, 1.14406283e-5),
            (3.281e-5, 2.65, 0.1360000163, 0.000294953698),
            (9.843e-5, 1.8, 0.1260000005, 0.00140408055),
            (0.0009843, 1.6, 0.2550801650, 0.0636730013),
            (0.0006562, 2.65, 0.4647198180, 0.0812372008),
        ];
        (geometry, particles)
    }

    #[test]
    fn blackwood_capacity_at_the_first_segment() {
        // Same REAL inputs as 20261214_blackwood_negative_sediment/probe.for.
        let (_, particles) = matched_water_fixture();
        let upper = [
            -2.81480834e-5_f32,
            -1.78472655e-5,
            -3.65187448e-5,
            -4.72507719e-5,
            -7.60212728e-6,
        ];
        let potential = upper.map(|du| f64::from(du * 95.050537109375 / 2. / 0.025312547293551174));
        let capacity = super::super::channel_capacity::ws18_trncap(
            f64::from(0.17200918_f32),
            &potential,
            &particles.map(|p| f64::from(p.0 as f32)),
            &particles.map(|p| f64::from(p.1 as f32)),
        );
        let native = [
            0.176441565,
            0.126737088,
            0.329087973,
            0.0780972093,
            0.0263099670,
        ];
        for (actual, expected) in capacity.into_iter().zip(native) {
            // Compare at six significant digits for native REAL arithmetic.
            assert!(
                (actual - expected).abs() <= 1e-6 * expected,
                "{actual} vs {expected}"
            );
        }
    }

    #[test]
    fn blackwood_low_flow_cannot_export_negative_sediment() {
        // Blackwood 1984/281, element 592. No sediment supply, and all
        // lower endpoints are below the 10 Pa detachment threshold.
        let geometry = Geometry {
            width: 0.305,
            length: 289.7,
            slope: 0.34062362,
            rough: 0.04,
            focal: 0.305 * 19.99 / 8.,
            critical_outlet: true,
        };
        let (_, particles) = matched_water_fixture();
        let hills = std::array::from_fn(|_| Hill::default());
        let replay = |incoming| {
            let mut bed = Bed::new(900., 0.0001, 1e-6, 0.305 * 3.281);
            sediment_reach(
                &geometry,
                &hills,
                1.701557,
                incoming,
                2.534095,
                0.000030901832,
                10. * 0.021,
                0.03,
                &particles,
                &mut bed,
            )
            .unwrap()
        };
        let result = replay([0.; 5]);
        for mass in [result.export_kg, result.detached_kg, result.deposited_kg]
            .into_iter()
            .chain(result.export_by_class_kg)
            .chain(result.downstream_mass_kg)
        {
            assert_eq!(mass, 0.);
        }

        // With a small supply, deposition can exhaust each class exactly once.
        let supplied = [1.; 5];
        let loaded = replay(supplied);
        assert_eq!(loaded.downstream_mass_kg, [0.; 5]);
        assert_eq!(loaded.detached_kg, 0.);
        assert_eq!(loaded.deposited_kg, supplied.iter().sum::<f64>());
    }

    // These archived Forest probes measured reach response to a
    // prescribed inlet flux in lb/s. Hold that flux fixed as the boundary
    // conversion changes. Test the kg round trip separately below.
    fn historical_head_flux_kg(classes: [f64; 5]) -> [f64; 5] {
        classes.map(|kg| kg * 2.2064 / CHANNEL_LB_PER_KG)
    }

    fn historical_lateral_flux_kg(classes: [f64; 5]) -> [f64; 5] {
        classes.map(|kg| kg * 35.31984 * 0.06241818 / CHANNEL_LB_PER_KG)
    }

    // Re-express archived GGS reports with today's mass and volume units.
    fn updated_export_kg(archived: f64) -> f64 {
        archived * (KG_PER_LB / 0.4536) * (f64::from(CHANNEL_FT3_PER_M3) / 35.319837)
    }

    #[test]
    fn fractious_headwater_near_equilibrium() {
        // Element 196, January 10, 1995. Adjacent routed volumes straddle a
        // zero exchange rate for the third sediment class in the first segment.
        let (_, particles) = matched_water_fixture();
        let geometry = Geometry {
            width: 0.5,
            length: 559.7,
            slope: 0.03203454,
            rough: 0.04,
            focal: 1.249375,
            critical_outlet: true,
        };
        let mut hills: [Hill; 3] = Default::default();
        hills[0].classes = historical_lateral_flux_kg([
            842.2095723502955,
            4612.100581160477,
            5830.681673978946,
            3601.73742446663,
            536.0419591120689,
        ]);
        hills[1].classes = historical_lateral_flux_kg([
            3.5135107437630206,
            19.24065278659015,
            24.32430676265564,
            14.434846210735635,
            2.148319696107619,
        ]);
        hills[2].classes = historical_head_flux_kg([
            1134.1227574682305,
            6210.67269272588,
            7851.619604674501,
            4851.569988392278,
            722.0528995653193,
        ]);
        hills[2].surface = 311.71265;
        for volume in [1050.2605, 1050.2606] {
            let mut bed = Bed::new(900., 0.0001, 1e-6, 1.6405);
            let (export, _, _) = sediment(
                &geometry, &hills, volume, 0.23922649, 0.399, 0.03, &particles, &mut bed,
            )
            .unwrap();
            assert!(
                (export - updated_export_kg(33612.3672)).abs() < 0.05,
                "{volume}: {export}"
            );
        }
    }

    #[test]
    fn subtle_shipowner_outlet_at_matched_confluence_water() {
        // Forest b96bfced CHNRT, 1986/016: channels 50 and 51 feed element 52.
        let (_, particles) = matched_water_fixture();
        let geometry = Geometry {
            width: 0.4,
            length: 319.7,
            slope: 0.03326023,
            rough: 0.04,
            focal: 0.4 * 19.99 / 8.,
            critical_outlet: true,
        };
        let left_volume = 5863.77148_f32;
        let left = [
            3.35859622e-5_f32,
            0.000250971963,
            0.000232518156,
            0.000470720639,
            0.000857585925,
        ];
        let right_volume = 274.887909_f32;
        let right = [
            1.7740007e-5_f32,
            0.00013256268,
            0.000122815458,
            0.000248633267,
            0.000452974491,
        ];
        let incoming =
            std::array::from_fn(|k| f64::from(left_volume * left[k] + right_volume * right[k]));
        let hills = std::array::from_fn(|_| Hill::default());
        let volume = 6323.33203;
        let mut bed = Bed::new(900., 0.0001, 1e-6, 1.31239998);
        let result = sediment_reach(
            &geometry,
            &hills,
            left_volume + right_volume,
            historical_head_flux_kg(incoming),
            volume,
            0.30562216,
            19. * 0.021,
            0.03,
            &particles,
            &mut bed,
        )
        .unwrap();
        let concentration = [
            5.41458612e-5_f32,
            0.00040460634,
            0.000374855852,
            0.000758875685,
            0.0013825635,
        ];
        for (mass, expected) in result.downstream_mass_kg.into_iter().zip(concentration) {
            assert!(
                (mass - f64::from(volume * expected)).abs() < 0.001,
                "{mass} vs {}",
                volume * expected
            );
        }
        assert!(
            (result.export_kg - 18.81).abs() < 0.005,
            "{}",
            result.export_kg
        );
    }

    #[test]
    fn critical_outlet_uses_the_last_segment_when_its_coordinate_rounds_short() {
        // Candidate 2219599f, 1987/027 element 51. The final CHNRT station
        // is 1665.40259 ft while its effective length is 1665.40271 ft.
        let geometry = Geometry {
            width: 0.305,
            length: 217.3,
            slope: 0.08231,
            rough: 0.04,
            focal: 0.305 * 19.99 / 8.,
            critical_outlet: true,
        };
        let effective = 1665.40271_f32;
        let position = 1665.40259_f32 / effective;
        assert!(position < 1.);
        let mut slope =
            sediment_friction_slope(&geometry, 0.83449614, effective.into(), true, 0.03);
        assert!((slope(0.834496021, position.into(), true) - 0.0334999524).abs() < 1e-7);
    }

    #[test]
    fn fractious_1992_day_201_case3_preserves_classes_at_capacity() {
        // Dated and candidate CHNRT element 156, endpoint 11. Effective
        // lateral volume is -0.491458088 m³; all five upper exchange rates are zero.
        let stations = [427.8751526, 475.4168701];
        let width = 1.31239998_f32;
        let potential = 2.095862699e-31_f32;
        let entering = 2.750610231e-31_f32;
        let upper_capacity = [
            0.00018576927,
            7.40075557e-5,
            0.000184847566,
            3.98906741e-5,
            1.74907655e-9,
        ];
        let phi = [0.0738138333, 1.90301311, 9.05899525, 410.812225, 524.134888];
        for k in 0..5 {
            let class = DepositionClass {
                entering_flux: entering,
                upper_capacity_flux: upper_capacity[k] * width,
                lower_capacity: if k < 4 { potential } else { 0. },
                potential,
                lateral_supply: 0.,
                upper_exchange: 0.,
                phi: phi[k],
            };
            let (onset, load, rate) = class.at_outlet(stations, width, false, false);
            assert_eq!(rate, 0.);
            if k < 4 {
                assert_eq!(load, entering);
            } else {
                assert_eq!(onset, stations[1]);
                assert_eq!(load, 0.);
            }
        }
    }

    #[test]
    fn fractious_1995_day_49_routes_all_five_depositing_classes() {
        // Forest element 147, lower endpoint 11. QLAT = 0.004016525 ft³/s/ft.
        let stations = [830.8026123, 880.0175781];
        let wfu = 1.17928052;
        let wfl = 1.360351324;
        let entering = [2.44866872, 11.058959, 16.9523239, 12.7711802, 2.63851452];
        let upper = [2.68137884, 12.109951, 18.5633926, 13.9848938, 2.88926649];
        let lower = [1.42931855, 1.03721619, 2.6276083, 0.345278919, 0.122184791];
        let potential = [1.89738536, 8.3892622, 13.135747, 9.98783779, 2.08134031];
        let supply = [
            0.0026910929,
            0.00718044629,
            0.0186306443,
            0.0165760145,
            0.00391830783,
        ];
        let du = [
            2.35899176e-08,
            1.76276274e-07,
            1.63314837e-07,
            3.30622015e-07,
            6.02346347e-07,
        ];
        let phi = [
            0.00361692999,
            0.0932489783,
            0.443897128,
            20.1300888,
            25.6829758,
        ];
        let onsets = [856.807861, 842.794495, 843.440674, 841.678223, 841.820312];
        let rates = [
            -2.61690116e-06,
            -0.00105765532,
            -0.00714349281,
            -0.198776498,
            -0.0466056354,
        ];
        let loads = [2.58108085, 11.392378, 17.7363087, 9.15951893, 1.76313889];
        let mut deposition = 0.;
        for k in 0..5 {
            let class = DepositionClass {
                entering_flux: entering[k],
                upper_capacity_flux: upper[k] * wfu,
                lower_capacity: lower[k],
                potential: potential[k],
                lateral_supply: supply[k],
                upper_exchange: du[k],
                phi: phi[k],
            };
            let (station, load, rate) = class.at_outlet(stations, wfl, false, true);
            assert_eq!(station, onsets[k]);
            assert!((load - loads[k]).abs() < 2e-6, "class {k}: {load}");
            assert!((rate - rates[k]).abs() < 1e-7, "class {k}: {rate}");
            deposition += (entering[k] + supply[k] * (stations[1] - stations[0]) - load)
                * 4837.4418945
                * KG_PER_LB as f32;
        }
        // 27,324.6886 lb in the historical reach calculation.
        assert!((deposition - 12_394.2703).abs() < 0.01, "{deposition}");
    }

    #[test]
    fn case3_interior_onset_integrates_the_remaining_span() {
        // Capacity declines from 4 to 2 lb/s over 10 ft. The unbalanced
        // incoming class crosses it 5/3 ft from the inlet; its excess then
        // satisfies E' = 0.25 - 0.25 E with zero excess at the crossing.
        let class = DepositionClass {
            entering_flux: 3.5,
            upper_capacity_flux: 4.,
            lower_capacity: 1.,
            potential: 2.,
            lateral_supply: 0.05,
            upper_exchange: 0.1,
            phi: 0.25,
        };
        let (onset, load, rate) = class.at_outlet([10., 20.], 2., false, false);
        let excess = 1. - (-25_f32 / 12.).exp();
        assert!((onset - (10. + 5. / 3.)).abs() < 1e-6);
        assert!((load - (2. + excess)).abs() < 1e-6);
        assert!((rate + 0.25 * excess).abs() < 1e-6);

        // For the all-at-capacity cohort, onset is at 12 ft. With positive
        // lateral water the native exchange uses the (12/20)^3 power.
        let lateral = DepositionClass {
            entering_flux: 3.,
            upper_capacity_flux: 3.,
            lower_capacity: 1.,
            potential: 3.5,
            lateral_supply: 0.4,
            upper_exchange: 0.2,
            phi: 2.,
        };
        let (onset, load, rate) = lateral.at_outlet([10., 20.], 2., true, true);
        assert_eq!(onset, 12.);
        let expected_rate = -(1. - 0.6_f32.powi(3)) / 3.;
        assert!((rate - expected_rate).abs() < 1e-6);
        assert!((load - (2. - 10. * expected_rate)).abs() < 1e-6);
    }

    #[test]
    fn confluence_lengths_follow_the_offset_coordinates() {
        // Subtle-shipowner, 1998/014 element 47, b96bfced CHNRT.
        let top = 5371.7978515625_f32;
        let volume = 5372.64794921875_f32;
        let length = 392.1;
        let x = segment_positions_ft(length, length * (1. + top / (volume - top)));
        assert_eq!(x[0], 8_129_314.5);
        assert_eq!(x[1] - x[0], 129.);
        assert_eq!(x[2] - x[1], 128.5);
        assert_eq!(x[10] - x[9], 127.5);
        assert_eq!(x[10], 8_130_600.5);
    }

    #[test]
    fn ten_class_reach_conserves_a_pulse_in_the_last_class() {
        let (mut geometry, normal) = matched_water_fixture();
        geometry.critical_outlet = false;
        let mut particles = [normal[0]; 10];
        particles[9] = normal[4];
        for p in &mut particles {
            p.2 = 0.1;
        }
        let mut supplied = [0.; 10];
        supplied[9] = 100.;
        for clock in [Clock::Daily(600.), Clock::Interval(600.)] {
            let mut bed = Bed::new(900., 0.0001, 0., 2.29669996);
            let r = sediment_step(
                &geometry,
                supplied,
                [0.; 10],
                1.,
                0.,
                60.,
                0.1,
                clock,
                19. * 0.021,
                0.03,
                &particles,
                &mut bed,
            )
            .unwrap();
            assert!(r.deposited_kg > 0. && r.deposited_kg < supplied[9]);
            assert_eq!(r.detached_kg, 0.);
            assert_eq!(&r.export_by_class_kg[..9], &[0.; 9]);
            // The daily volume/peak conversion uses single-precision discharge.
            assert!(
                (r.export_by_class_kg[9] + r.deposited_kg - supplied[9]).abs()
                    < f64::from(f32::EPSILON) * supplied[9]
            );
        }
    }

    #[test]
    fn channel_head_conserves_class_mass_without_bed_exchange() {
        let (geometry, particles) = matched_water_fixture();
        let mut bed = Bed::new(900., 0.0001, 0., 2.29669996);
        let hills: [Hill; 3] = Default::default();
        let supplied = [1., 2., 0., 4., 5.];
        let result = sediment_reach(
            &geometry, &hills, 100., supplied, 100., 1., 0.0105, 0.03, &particles, &mut bed,
        )
        .unwrap();
        assert_eq!((result.detached_kg, result.deposited_kg), (0., 0.));
        assert!((result.export_kg - supplied.iter().sum::<f64>()).abs() < 5e-6);
        for (mass, input) in result.downstream_mass_kg.into_iter().zip(supplied) {
            assert!((mass - input).abs() <= 5e-7 * input, "{mass} vs {input}");
        }
    }

    #[test]
    fn top_fed_day_211_and_high_ratio_fallback() {
        let (geometry, particles) = matched_water_fixture();
        let volume = 65.6253_f32;
        let peak = 0.015736727;
        let duration = f64::from(volume / peak);
        let mut hills = std::array::from_fn(|_| Hill::default());
        hills[2].classes = [0.00388860, 0.0171602, 0.0269211, 0.0560395, 0.0927822]
            .map(|load| load * duration / CHANNEL_LB_PER_KG);
        let route = |hills: &[Hill; 3]| {
            let mut bed = Bed::new(900., 0.0001, 1e-6, 2.29669996);
            sediment(
                &geometry, hills, volume, peak, 0.0105, 0.03, &particles, &mut bed,
            )
            .unwrap()
        };
        hills[2].surface = volume + 0.33181;
        let (export, detached, deposited) = route(&hills);
        assert!((export - updated_export_kg(53.2913)).abs() < 0.001);
        assert!(detached > 0. && deposited > 319.);
        hills[2].surface = volume - 0.0001;
        assert_eq!(route(&hills), (export, detached, deposited));
        hills[0].classes[0] = 1.;
        let (out, gain, loss) = route(&hills);
        let supplied = out - export - (gain - detached) + (loss - deposited);
        assert!((supplied - 1.).abs() < 0.001, "{supplied}");
    }

    #[test]
    fn top_fed_residual_events_at_matched_water() {
        // Forest-pass H3 delivery and corrected CHNRT volume, peak and mass.
        let (geometry, particles) = matched_water_fixture();
        for (surface, classes, volume, peak, expected) in [
            (
                43.072453,
                [
                    0.901426749577084,
                    3.977955947411418,
                    6.240646789555732,
                    12.990662353238871,
                    21.50806920977355,
                ],
                61.487255,
                0.0087566255,
                34.6906815,
            ),
            (
                72.98796,
                [1.24971390, 5.51493142, 8.65186537, 18.00990528, 29.81821080],
                79.29335785,
                0.01112651639,
                63.0030448454,
            ),
            (
                165.1528,
                [21.786707, 96.143764, 150.831039, 313.973081, 519.831491],
                168.3677521,
                0.0310582146,
                148.410416,
            ),
        ] {
            let mut hills = std::array::from_fn(|_| Hill::default());
            hills[2].surface = surface;
            hills[2].classes = historical_head_flux_kg(classes);
            let mut bed = Bed::new(900., 0.0001, 1e-6, 2.29669996);
            let (export, _, _) = sediment(
                &geometry, &hills, volume, peak, 0.0105, 0.03, &particles, &mut bed,
            )
            .unwrap();
            assert!(
                (export - updated_export_kg(expected)).abs() < 0.001,
                "{export} versus {expected}"
            );
        }
    }

    #[test]
    fn constant_flow_crossings_and_settling_limits() {
        assert_eq!(constant_flow_phase(2., 1., 2., 3., 0., 1.), (0., 1., 0.));
        assert_eq!(constant_flow_phase(2., 2., 1., 3., 0., 0.), (1., 2., 0.));
        // Passive for the first foot, then deposition at constant capacity.
        let (stop, mass, rate) = constant_flow_phase(2., 1., 2., 2., 1., 1.);
        assert_eq!(stop, 2.);
        assert!((mass - (3. - (-1_f64).exp())).abs() < 1e-14);
        assert!((rate + mass - 2.).abs() < 1e-14);
        let (_, mass, rate) = constant_flow_phase(3., 2., 1., 0., 0., 1e9);
        assert!((mass - 1. / 3e9).abs() < 1e-23);
        assert!((rate + 1. / 3.).abs() < 1e-14);
    }

    #[test]
    fn enddet_at_matched_forest_water() {
        let (geometry, particles) = matched_water_fixture();
        for (erodibility, volume, peak, classes, expected_kg, width, trials) in [
            (
                0.003,
                79.45327759,
                0.009688227437,
                [1.24971390, 5.51493142, 8.65186537, 18.00990528, 29.81821080],
                67.73875324,
                1.02092719,
                &[(2542.197, 0.00663674157, 0.00575808)][..],
            ),
            (
                0.01,
                1412.473633,
                0.01717187464,
                [0.; 5],
                1322.53133445,
                1.32720852,
                &[
                    (2566.808, 0.0103692506, 0.022767),
                    (2603.350, 0.0103681944, 0.000201),
                ][..],
            ),
        ] {
            let mut hills = std::array::from_fn(|_| Hill::default());
            hills[1].classes = historical_lateral_flux_kg(classes);
            let mut bed = Bed::new(900., 0.0001, erodibility, 2.29669996);
            let before = bed.clone();
            let (export, _, _) = sediment(
                &geometry, &hills, volume, peak, 0.0105, 0.03, &particles, &mut bed,
            )
            .unwrap();
            assert!(
                (export - updated_export_kg(expected_kg)).abs() < 0.002,
                "{export}"
            );
            assert_eq!(bed.enddet_trials.len(), trials.len());
            for (&(segment, position, fifth_flux, error), &(x, capacity, relative)) in
                bed.enddet_trials.iter().zip(trials)
            {
                assert_eq!(segment, 9);
                assert!((position - x).abs() < 0.02, "{position}");
                assert!((fifth_flux - capacity * width).abs() < 2e-8);
                assert!((error - relative).abs() < 2e-6);
            }
            assert_eq!(bed.depth_ft[9], before.depth_ft[9]);
            assert_eq!(bed.bottom[9], before.bottom[9]);
            assert_eq!(bed.erodible_width[9], before.erodible_width[9]);
        }
    }

    #[test]
    fn limited_detachment_at_matched_forest_water() {
        let (geometry, particles) = matched_water_fixture();
        for (volume, peak, classes, depth, accepted_depth, forest_kg) in [
            // Year 1/day 201, CASE12 II. Year 2/day 88, CASE34 IV.
            (
                44.17327118,
                0.005570152309,
                [0.84298967, 3.72007578, 5.83608230, 12.14851205, 20.11376077],
                2952.584,
                2952.5837,
                32.99597943,
            ),
            (
                79.45327759,
                0.009688227437,
                [1.24971390, 5.51493142, 8.65186537, 18.00990528, 29.81821080],
                2952.5833,
                2952.583,
                67.69711602,
            ),
        ] {
            let mut hills = std::array::from_fn(|_| Hill::default());
            hills[1].classes = historical_lateral_flux_kg(classes);
            let mut bed = Bed::new(900., 0.0001, 0.002, 2.29669996);
            bed.depth_ft[10] = f64::from(depth as f32);
            let (export, _, _) = sediment(
                &geometry, &hills, volume, peak, 0.0105, 0.03, &particles, &mut bed,
            )
            .unwrap();
            assert!(
                (export - updated_export_kg(forest_kg)).abs() < 2e-5,
                "{export} versus {forest_kg}"
            );
            assert_eq!(bed.depth_ft[10] as f32, accepted_depth);
        }
    }

    // P23 generated HBP inputs and printed losses on year 1, days 1 and 2.
    // Supplying measured loss isolates the MC routing and midnight state.
    #[test]
    fn day_one_first_segment_detaches_from_the_floor() {
        // Corrected Forest P23 probe, first lower endpoint (CHNRT i=2).
        let (w, shear) =
            sediment_section(0.07214502, 0.019930875, 0.0105, 0.03, 0.04, 2.2967, false);
        assert!((w - 0.40668133).abs() < 1e-6);
        assert!((shear - 0.10096408).abs() < 1e-6);
        let mut bed = Bed::new(900., 0.0001, 1e-6, 2.2967);
        let depth = bed.depth_ft[1];
        let rate = bed
            .rate(
                1,
                shear,
                0.0105,
                w,
                Clock::Daily(86399.9765),
                1.,
                f64::INFINITY,
                0.07214502,
                0.019930875,
                0.03,
            )
            .unwrap();
        assert!((rate - 3.2964e-8).abs() < 1e-11);
        assert!(bed.depth_ft[1] < depth);
        assert_eq!(bed.depth_ft[2], depth);
    }

    #[test]
    fn subsurface_hydrograph_with_measured_channel_loss() {
        let g = Geometry {
            width: 0.7,
            length: 894.,
            slope: 0.019934835,
            critical_outlet: true,
            rough: 0.04,
            focal: 0.7 * 19.99 / 8.,
        };
        let mut r = Reach::default();
        for (inflows, loss, volume) in [
            (
                [
                    (125.6349, 712.7118),
                    (8.492276, 86.370895),
                    (100.862366, 741.61365),
                ],
                10.86,
                1733.5981,
            ),
            (
                [
                    (175.22482, 684.2905),
                    (11.191285, 82.92663),
                    (131.70357, 712.0399),
                ],
                2.48,
                // The inlet peak now excludes yesterday's downstream
                // peak. The former 1797.2936 m³ drew down the profile.
                1794.6033,
            ),
        ] {
            let hills = inflows.map(|(lateral, base)| Hill {
                lateral,
                base,
                ..Default::default()
            });
            let entering = r.prev_outlet;
            let (out, v, delta) = r.route(&g, &hills, 0., loss).unwrap();
            assert!((v - volume).abs() < 0.015, "{v} != {volume}");
            let today = inflows.iter().map(|(lat, base)| lat + base).sum::<f32>() - loss;
            assert_eq!(out[0], entering);
            assert!((v + delta - today).abs() < 0.01);
            if loss == 10.86 {
                assert!((r.storage - 31.22767).abs() < 0.01);
            }
            if loss == 2.48 {
                let first = out.iter().position(|&q| q >= 0.02075).unwrap();
                assert_eq!(first * 600, 1800);
                // The reference for a uniform day is half the admitted
                // head plus one quarter of lateral discharge. Check
                // equilibrium against the independent net daily flux.
                let up = hills[2].slow();
                let gross = today + loss;
                let reference = 0.25 * (gross + up) * (today / gross) / 86400.;
                assert!((r.prev_ref - reference).abs() <= 4. * f32::EPSILON * reference);
                assert!((out[N] * 86400. - today).abs() < N as f32 * f32::EPSILON * today);
            }
        }
    }
    #[test]
    fn hourly_pass_spreads_only_within_each_clock_hour() {
        let mut hours = [0.; 24];
        hours[7] = 36.;
        hours[23] = 72.;
        let hill = Hill {
            hourly: Some(&hours),
            ..Default::default()
        };
        for start in [0, 1] {
            let mut rates = [0.; N + 1];
            hill.distribute(108., start, &mut rates, SourceSampling::Point)
                .unwrap();
            for (block, volume) in rates[1..].chunks_exact(N / 24).zip(hours) {
                for &q in block {
                    assert_eq!(q, volume / 3600.);
                }
            }
            assert_eq!(rates[0], 0.);
        }
    }

    #[test]
    fn dated_return_and_trace_storm_keep_their_support() {
        for sampling in [SourceSampling::Point, SourceSampling::IntervalAverage] {
            for h in [0, 23] {
                let mut weights = [0.; 24];
                weights[h] = 1.;
                let hill = Hill {
                    sources: Some(&wepp_forest_rs::pass_day::ForestSources {
                        weights,
                        return_volume: 36.,
                        ..Default::default()
                    }),
                    ..Default::default()
                };
                let mut rates = [0.; N + 1];
                hill.distribute(36., 1, &mut rates, sampling).unwrap();
                for i in 1..=N {
                    assert_eq!(rates[i], if (i - 1) / 6 == h { 0.01 } else { 0. });
                }
            }
            let edge = 1e-6_f32;
            for v in [0., edge.next_down(), edge, edge.next_up()] {
                let mut q = [0.; N + 1];
                distribute_storm(v, DT, v / DT, 1, &mut q, sampling).unwrap();
                assert!((q[1] * DT - v).abs() <= f32::EPSILON * v);
            }
        }
    }

    #[test]
    fn first_and_last_hour_volumes_close_at_both_inlets() {
        let g = Geometry {
            width: 1.,
            length: 100.,
            slope: 0.01,
            rough: 0.04,
            focal: 0.5,
            critical_outlet: false,
        };
        for source in 0..3 {
            for sampling in [SourceSampling::Point, SourceSampling::IntervalAverage] {
                let mut reach = Reach {
                    sampling,
                    ..Default::default()
                };
                for h in [0, 23, 0, 23] {
                    let mut hills: [Hill; 3] = Default::default();
                    let mut bins = [0.; 24];
                    bins[h] = 36.;
                    hills[source] = Hill {
                        surface: 36.,
                        hourly: Some(&bins),
                        ..Default::default()
                    };
                    let (_, v, ds) = reach.route(&g, &hills, 0., 0.).unwrap();
                    assert!(
                        (v + ds - 36.).abs() <= 32. * f32::EPSILON * 36.,
                        "{source} {h} {v} {ds}"
                    );
                }
            }
        }
    }

    #[test]
    fn native_sources_route_storm_and_return_volumes_separately() {
        let mut weights = [0.; 24];
        weights[22] = 1.;
        weights[23] = 0.25;
        for storm in [0., 30.] {
            let hill = Hill {
                duration: if storm == 0. { 0. } else { 1200. },
                sources: Some(&wepp_forest_rs::pass_day::ForestSources {
                    storm_volume: storm,
                    storm_peak: storm / 1200.,
                    return_volume: 45.,
                    weights,
                }),
                ..Default::default()
            };
            for start in [0, 1] {
                let mut rates = [0.; N + 1];
                hill.distribute(storm + 45., start, &mut rates, SourceSampling::Point)
                    .unwrap();
                let total = rates[1..]
                    .iter()
                    .map(|v| f64::from(*v) * f64::from(DT))
                    .sum::<f64>();
                assert!(
                    (total - f64::from(storm + 45.)).abs() <= 2. * f64::from(f32::EPSILON) * total
                );
                assert_eq!(rates[1], storm / 1200.);
                assert_eq!(&rates[3..133], &[0.; 130]);
                assert_eq!(&rates[133..139], &[0.01; 6]);
                assert_eq!(&rates[139..], &[0.0025; 6]);
                assert_eq!(rates[0], if start == 0 { rates[1] } else { 0. });
            }
        }
    }

    #[test]
    fn slow_interval_averages_match_native_forest() {
        let hill = Hill {
            duration: 86400.,
            surface: 8511.6865234375,
            peak: 0.1,
            ..Default::default()
        };
        for start in [0, 1] {
            let mut q = [0.; N + 1];
            hill.distribute(hill.surface, start, &mut q, SourceSampling::IntervalAverage)
                .unwrap();
            // Native CHRQIN replay, 144 intervals. Includes the cell crossing the peak.
            for (i, expected) in [(1, 0.0970715582), (54, 0.0999757424), (144, 0.0970607251)] {
                assert!((q[i] - expected).abs() < 2e-8);
            }
            let total = q[1..]
                .iter()
                .map(|&rate| f64::from(rate) * 600.)
                .sum::<f64>();
            assert!((total - f64::from(hill.surface)).abs() < 0.001_f64);
            assert!((q[0] - if start == 0 { 0.0970175713 } else { 0. }).abs() < 2e-8);
        }
    }

    #[test]
    fn interval_averages_preserve_event_support_and_return_flow() {
        let mut weights = [0.; 24];
        weights[23] = 1.;
        let hill = Hill {
            duration: 1500.,
            sources: Some(&wepp_forest_rs::pass_day::ForestSources {
                storm_volume: 100.,
                storm_peak: 0.1,
                return_volume: 36.,
                weights,
            }),
            ..Default::default()
        };
        let mut q = [0.; N + 1];
        q[0] = 0.25;
        hill.distribute(136., 1, &mut q, SourceSampling::IntervalAverage)
            .unwrap();
        assert_eq!(q[0], 0.25);
        for (i, expected) in [41.206214, 44.353766, 14.440022].into_iter().enumerate() {
            assert!((q[i + 1] * DT - expected).abs() < 0.00003);
        }
        assert_eq!(&q[4..139], &[0.; 135]);
        assert_eq!(&q[139..], &[0.01; 6]);
        for sampling in [SourceSampling::Point, SourceSampling::IntervalAverage] {
            let mut short = [0.; N + 1];
            distribute_storm(100., 300., 1., 0, &mut short, sampling).unwrap();
            assert_eq!(short[0], 0.);
            assert_eq!(short[1], 100. / DT);
            assert!(short[2..].iter().all(|&v| v == 0.));
        }
    }

    #[test]
    fn unresolved_point_peak_conserves_volume_in_its_source_interval() {
        for (volume, peak, duration, cell) in [
            (60., 10., 599., 1),
            (60., 10., 600., 1),
            (60., 10., 601., 1),
            (60., 40., 3600., 3),
            (6e11, 1e11, 600., 1),
        ] {
            for start in [0, 1] {
                let mut point = [0.; N + 1];
                point[0] = 0.25;
                let mut averaged = point;
                distribute_storm(
                    volume,
                    duration,
                    peak,
                    start,
                    &mut point,
                    SourceSampling::Point,
                )
                .unwrap();
                distribute_storm(
                    volume,
                    duration,
                    peak,
                    start,
                    &mut averaged,
                    SourceSampling::IntervalAverage,
                )
                .unwrap();
                assert_eq!(point, averaged);
                assert_eq!(point[0], 0.25);
                let total = point[1..]
                    .iter()
                    .map(|&q| f64::from(q) * f64::from(DT))
                    .sum::<f64>();
                assert!((total - f64::from(volume)).abs() <= 3e-7 * f64::from(volume));
                assert!((point[cell] * DT - volume).abs() <= 3e-7 * volume);
            }
        }
    }

    #[test]
    fn parabolic_celerity_matches_manning_rating_curve() {
        // Fractious element 146 on 1986-01-01 and a deeper, narrower section.
        for (y, focal, slope, rough) in [
            (0.00200207555_f64, 0.762118757_f64, 0.0972647816_f64, 0.04),
            (0.6, 0.15, 0.01, 0.035),
        ] {
            let g = Geometry {
                width: 0.305,
                length: 174.9,
                slope: slope as f32,
                rough: rough as f32,
                focal: focal as f32,
                critical_outlet: false,
            };
            let rating = |depth: f64| {
                let area = 8. / 3. * depth * (focal * depth).sqrt();
                let perimeter = 2. * (depth * (focal + depth)).sqrt()
                    + 2. * focal * (depth / focal).sqrt().asinh();
                (
                    area,
                    slope.sqrt() / rough * area * (area / perimeter).powf(2. / 3.),
                )
            };
            let (a1, q1) = rating(y * (1. - 1e-5));
            let (a2, q2) = rating(y * (1. + 1e-5));
            let expected = (q2 - q1) / (a2 - a1);
            let actual = g.celerity(rating(y).1 as f32, y as f32);
            assert!((f64::from(actual) - expected).abs() < 1e-6);
            assert_eq!(g.celerity(0., 0.), 0.);
        }
    }

    #[test]
    fn flat_pulse_preserves_partial_bin_and_travel_time() {
        let hill = Hill {
            duration: 1500.,
            surface: 30.,
            peak: 0.02,
            ..Default::default()
        };
        let mut q = [0.; N + 1];
        hill.distribute(30., 1, &mut q, SourceSampling::Point)
            .unwrap();
        assert_eq!(&q[..5], &[0., 0.02, 0.02, 0.01, 0.]);
        let g = Geometry {
            length: 894.,
            width: 0.7,
            slope: 0.02,
            critical_outlet: true,
            rough: 0.04,
            focal: 0.7 * 19.99 / 8.,
        };
        let mut r = Reach::default();
        let (dry, volume, change) = r.route(&g, &Default::default(), 0., 0.).unwrap();
        assert!(dry.iter().all(|q| *q == 0.));
        assert_eq!((volume, change), (0., 0.));
        let (out, vol, _) = r
            .route(&g, &[Hill::default(), Hill::default(), hill], 0., 0.)
            .unwrap();
        let peak = out
            .iter()
            .enumerate()
            .max_by(|a, b| a.1.total_cmp(b.1))
            .unwrap();
        assert_eq!(peak.0, 4);
        assert_eq!(r.nodes.len(), 4);
        let depth = g.normal_depth(r.prev_ref);
        assert!((g.top_width(depth) - 1.08744).abs() < 1e-5);
        assert!((*peak.1 - 0.019266803).abs() < 1e-5, "{peak:?} {vol}");
        assert!((vol - 30.).abs() < 0.002, "{vol} {peak:?}");
    }
}

// In this single reach CHNRT starts a new profile at the inlet (B, index 0).
// Each subsequent segment inherits its upstream flux/rate and updates its own
// lower endpoint (A, indices 1..=10) once on the accepted detachment path.
#[derive(Clone)]
struct Bed {
    depth_ft: [f64; 11],
    erodible_width: [f32; 11],
    bottom: [f64; 11],
    side_ft: f64,
    erodibility: f64,
    trace: bool,
    trace_daily_sources: bool,
    #[cfg(test)]
    enddet_trials: Vec<(usize, f64, f64, f64)>,
}

impl Bed {
    fn new(depth_m: f64, side_m: f64, erodibility: f64, bottom: f64) -> Self {
        Self {
            depth_ft: [f64::from(depth_m as f32 * 3.281); 11],
            erodible_width: [0.; 11],
            bottom: [bottom; 11],
            side_ft: side_m * 3.281,
            erodibility,
            #[cfg(test)]
            enddet_trials: Vec::new(),
            trace: false,
            trace_daily_sources: false,
        }
    }

    // DCAP incision and widening, adapted from openWEPP ce22bcd routing/
    // 01_ws22_ws23_ws26_detachment.rs. The triangular event lasts 2*RUNDUR.
    fn rate(
        &mut self,
        i: usize,
        shear: f64,
        critical: f64,
        width: f64,
        clock: Clock,
        excess: f64,
        max_rate: f64,
        q: f64,
        sf: f64,
        bare: f64,
    ) -> Result<f64, Box<dyn Error>> {
        if shear <= critical || excess <= 0. || self.erodibility == 0. {
            return Ok(0.);
        }
        // openWEPP kernel/routing/01_ws22_ws23_ws26_detachment.rs
        // ws26_dcap_interval uses the actual step for both DCAP clocks.
        let (interval, exposure) = match clock {
            Clock::Daily(d) => (2. * d, 2. * d * (1. - critical / shear)),
            Clock::Interval(dt) => (dt, dt),
        };
        let store = |depth: f64| match clock {
            Clock::Daily(_) => f64::from(depth as f32),
            Clock::Interval(_) => depth,
        };
        let incision = excess * self.erodibility * (shear - critical);
        let depth = self.depth_ft[i];
        let floor_time = depth * 96. / incision;
        let was_rectangular = depth <= 1e-4;
        let ab = q * bare / (1.49 * sf.sqrt());
        if depth > 0. {
            self.erodible_width[i] = width as f32;
        } else if self.erodible_width[i] == 0. {
            self.erodible_width[i] =
                sediment_section(q, sf, critical, bare, bare, width, false).0 as f32;
        }
        let erodible = f64::from(self.erodible_width[i]);
        if floor_time >= exposure {
            let incision = incision.min(max_rate * interval / exposure);
            // Individual interval increments can be below one f32 ulp of a
            // deep bed. Preserve the original REAL updates only for daily runs.
            let remaining = store(depth - store(incision * exposure / 96.));
            self.depth_ft[i] = if remaining < f64::from(0.005_f32) {
                0.
            } else {
                remaining
            };
            return Ok(incision * exposure / interval * width);
        }
        let xb = inverse_table((ab / erodible.powf(8. / 3.)).min(9999.99), &H, &X);
        let log = xb.ln();
        let distribution = if xb < 0.02 {
            0.13 * xb / 0.02
        } else {
            (0.12692 - 0.51634 * log - 0.40825 * log.powi(2) - 0.03442 * log.powi(3)).exp()
        };
        let side_shear = shear * distribution - critical;
        if side_shear <= 0. {
            let removed = depth.min(max_rate * width * interval / (96. * erodible));
            self.depth_ft[i] = store(depth - removed);
            return Ok(removed * erodible * 96. / interval);
        }
        const F: [f64; 17] = [
            1000., 33.872, 12.571, 7.303, 5.1102, 3.9575, 3.2659, 2.8419, 2.504, 2.2818, 2.1194,
            1.9997, 1.9118, 1.8489, 1.8068, 1.7829, 1.7758,
        ];
        let ad = ab.powf(0.375) * 62.4 * sf / critical;
        if ad <= F[16] {
            return Ok(0.);
        }
        let xcf = inverse_table(
            ad.min(999.999),
            &F,
            &[
                0., 0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.14, 0.16, 0.18, 0.20, 0.22, 0.24, 0.26,
                0.28, 0.30, 0.32,
            ],
        );
        let limit = ab.powf(0.375) * (xcf * (1. - 2. * xcf) / xcf.powf(8. / 3.)).powf(0.375);
        if limit <= erodible {
            return Ok(0.);
        }
        let speed = excess * 2. * self.erodibility * side_shear / 96.;
        let tstar = (exposure - floor_time) * speed / (limit - erodible);
        let growth = (limit - erodible) * -(-1.0176 * tstar).exp_m1() / 1.0176;
        let erosion = growth * self.side_ft + depth * erodible;
        let limit_area = max_rate * width * interval / 96.;
        if limit_area < depth * erodible {
            self.depth_ft[i] = store(depth - limit_area / erodible);
            return Ok(max_rate * width);
        }
        let growth = if erosion > limit_area {
            (limit_area - depth * erodible) / self.side_ft
        } else {
            growth
        };
        self.erodible_width[i] = (erodible + growth) as f32;
        self.depth_ft[i] = 0.;
        if (i > 0 || was_rectangular) && erodible + growth > width {
            self.bottom[i] = f64::from(self.erodible_width[i]);
        }
        Ok((growth * self.side_ft + depth * erodible) * 96. / interval)
    }
}

// Forest HYDCHN uses linear inverse lookup on the tabulated section factors.
fn inverse_table(value: f64, keys: &[f64], points: &[f64]) -> f64 {
    let i = keys
        .windows(2)
        .position(|k| (value - k[0]) * (value - k[1]) <= 0.)
        .unwrap();
    points[i] + (value - keys[i]) / (keys[i + 1] - keys[i]) * (points[i + 1] - points[i])
}

const X: [f64; 27] = [
    0., 0.01, 0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.14, 0.16, 0.18, 0.20, 0.22, 0.24, 0.26, 0.28,
    0.30, 0.32, 0.34, 0.36, 0.38, 0.40, 0.42, 0.44, 0.46, 0.48, 0.50,
];
const G: [f64; 16] = [
    100000., 32.91, 15.487, 7.307, 4.849, 3.713, 3.075, 2.676, 2.408, 2.222, 2.089, 1.994, 1.928,
    1.884, 1.858, 1.84866,
];
const H: [f64; 27] = [
    0., 0.000474, 0.00154, 0.00509, 0.0104, 0.0177, 0.0269, 0.0384, 0.0524, 0.0693, 0.0897, 0.114,
    0.1432, 0.1782, 0.2207, 0.2724, 0.3361, 0.4159, 0.5176, 0.6506, 0.8307, 1.0858, 1.4722, 2.1212,
    3.4264, 7.3566, 10000.,
];
fn sediment_section(
    q: f64,
    sf: f64,
    critical: f64,
    bare: f64,
    rough: f64,
    bottom: f64,
    rectangular: bool,
) -> (f64, f64) {
    let base = q / (1.49 * sf.sqrt());
    let ap = (base * bare).powf(0.375);
    let glc = ap * 62.4 * sf / critical;
    let (width, xb) = if !rectangular && glc > G[15] {
        let lc = inverse_table(glc.min(G[0]), &G, &X);
        let b = 0.5 - lc;
        let r = -0.34707 * b.powi(3) - 0.54213 * b * b + 0.66383 * b;
        let w = ap / r.powf(0.625) * (0.73 - 1.46 * lc);
        (
            w,
            inverse_table(((ap / w).powf(8. / 3.)).min(9999.99), &H, &X),
        )
    } else {
        let h = base * rough / bottom.powf(8. / 3.);
        let xb = if h <= 0.114 {
            let mut x = 0.2;
            for _ in 0..25 {
                let next = ((1. - 2. * x) * h).powf(0.6);
                let done = (1. - x / next).abs() <= 0.001;
                x = next;
                if done {
                    break;
                }
            }
            x
        } else {
            inverse_table(h.min(9999.99), &H, &X)
        };
        (bottom, xb)
    };
    let area = width * width * xb / (1. - 2. * xb);
    (width, 62.4 * (base * bare / area).powf(1.5) * sf)
}

fn sediment_friction_slope(
    g: &Geometry,
    qe: f64,
    effective_length: f64,
    has_lateral: bool,
    bare: f64,
) -> impl FnMut(f64, f64, bool) -> f64 + '_ {
    let sf = f64::from(g.slope).atan().sin();
    let bank_slope = f64::from(8. * g.focal / g.width);
    let critical_depth =
        move |flow: f64| (2. * 1.56 * flow.powi(2) / (32.2 * bank_slope.powi(2))).powf(0.2);
    let section_factor =
        (bank_slope.powf(2.5) / (2. * (1. + bank_slope.powi(2)).sqrt())).powf(2. / 3.);
    let critical_slope = move |flow: f64| {
        (flow * f64::from(g.rough) / (1.49 * section_factor * critical_depth(flow).powf(8. / 3.)))
            .powi(2)
    };
    let outlet_depth = critical_depth(qe);
    let normalized = sf * effective_length / outlet_depth;
    let mut previous_ssf = 0.;
    move |flow: f64, position: f64, at_outlet: bool| {
        if at_outlet && g.critical_outlet {
            // FSLPAR: when normal depth is below critical, route with bed
            // slope up to the last endpoint, then use the critical control.
            let control_slope = critical_slope(qe);
            if sf > control_slope {
                return control_slope;
            }
            if !has_lateral && sf < control_slope {
                return control_slope * (bare / f64::from(g.rough)).powi(2);
            }
        }
        if !g.critical_outlet
            || !has_lateral
            || at_outlet
            || flow <= 0.
            || sf >= critical_slope(qe)
            || sf >= critical_slope(flow)
            || normalized > 20.
        {
            return sf;
        }
        if position <= 0.90001 {
            let coefficients = if normalized <= 1.2 {
                [0.2777, -3.3110, 9.1683, -8.9551]
            } else if normalized <= 4.8 {
                [2.6002, -8.0678, 15.6502, -11.7998]
            } else {
                [3.8532, -12.9501, 21.1788, -12.1143]
            };
            let [constant, linear, quadratic, cubic] = coefficients;
            previous_ssf =
                constant + position * (linear + position * (quadratic + position * cubic));
        }
        (sf - previous_ssf * outlet_depth / effective_length).max(0.00006)
    }
}

// Forest case12.for CHNC12/CHNCST. Return the position, transported
// flux and bed exchange at cessation (or at the downstream boundary).
fn constant_flow_phase(
    dx: f64,
    entering: f64,
    upper: f64,
    lower: f64,
    source: f64,
    decay: f64,
) -> (f64, f64, f64) {
    let gap = entering - upper;
    let slope = (lower - upper) / dx - source;
    let capacity_at = |x: f64| upper * (1. - x / dx) + lower * (x / dx);
    let (span, load, capacity) = if gap < 0. {
        if slope >= 0. || gap / slope >= dx {
            return (0., entering, 0.);
        }
        let crossing = gap / slope;
        let cap = capacity_at(crossing);
        (dx - crossing, cap, cap)
    } else {
        if slope > 0. {
            let linear = gap / slope;
            let z = decay * linear;
            let crossing = if z == 0. { linear } else { z.ln_1p() / decay };
            if crossing < dx {
                return (crossing, capacity_at(crossing), 0.);
            }
        }
        (dx, entering, upper)
    };
    let (mass, rate) = constant_deposition(span, load, capacity, lower, source, decay);
    (dx, mass, rate)
}

// CHNCST integrates G' = decay * (T - G) + source for linear capacity T.
fn constant_deposition(
    span: f64,
    load: f64,
    capacity: f64,
    lower: f64,
    source: f64,
    decay: f64,
) -> (f64, f64) {
    if span == 0. {
        return (load, -decay * (load - capacity));
    }
    let z = decay * span;
    let e = (-z).exp();
    let (r, h, j) = if z.abs() < 0.01 {
        let (mut r, mut h, mut j, mut term) = (1., 0., 0., 1.);
        for n in 1..=12 {
            term *= -z / f64::from(n + 1);
            r += term;
            h -= term;
            j -= f64::from(n) * term;
        }
        (r, h, j)
    } else {
        let r = -(-z).exp_m1() / z;
        (r, 1. - r, r - e)
    };
    let mass = load * e + capacity * j + lower * h + source * span * r;
    let end_gap = (load - capacity) * e - (lower - capacity - source * span) * r;
    (mass, -decay * end_gap)
}

// Forest CASE34 III and openWEPP WS20: detachment at the upper boundary
// can turn into deposition at a different station for each particle class.
struct DepositionClass {
    entering_flux: f32,       // lb/s
    upper_capacity_flux: f32, // lb/s
    lower_capacity: f32,      // lb/s/ft of flow width
    potential: f32,           // lb/s/ft of flow width
    lateral_supply: f32,      // lb/s/ft of channel length
    upper_exchange: f32,      // lb/s/ft of channel length
    phi: f32,                 // dimensionless for lateral inflow, 1/ft for constant discharge
}

impl DepositionClass {
    fn at_outlet(
        &self,
        stations: [f32; 2],
        width: f32,
        all_at_capacity: bool,
        lateral: bool,
    ) -> (f32, f32, f32) {
        let Self {
            entering_flux: entering,
            upper_capacity_flux: upper_capacity,
            lower_capacity,
            potential,
            lateral_supply: source,
            upper_exchange: du,
            phi,
        } = *self;
        let [x0, x1] = stations;
        if potential <= lower_capacity {
            return (x1, potential * width, 0.);
        }
        let lower_flux = lower_capacity * width;
        let dx = x1 - x0;
        let gradient = (lower_flux - upper_capacity) / dx;
        let (numerator, denominator) = if all_at_capacity {
            (dx * du, 2. * source + du)
        } else {
            (upper_capacity - entering, du / 2. + source - gradient)
        };
        let start = if denominator.abs() > 1e-12 {
            x0 + numerator / denominator
        } else {
            x0
        };
        if lateral {
            let ratio = if x1.abs() <= 1e-12 { 0. } else { start / x1 };
            let exponent = 1. + phi;
            let power = if ratio > 0. && (exponent * ratio.log10()).abs() > 30. {
                0.
            } else {
                ratio.powf(exponent)
            };
            let rate = if exponent.abs() > 1e-12 {
                phi / exponent * (gradient - source) * (1. - power)
            } else {
                0.
            };
            let den = phi * width;
            let load_per_width = if den.abs() > 1e-12 {
                lower_capacity - rate * x1 / den
            } else {
                lower_capacity
            };
            (start, load_per_width * width, rate)
        } else {
            // The pinned Forest constant-discharge branch starts at capacity at
            // the onset station. Interpolate in double as in CASE34 and CHNCST.
            let fraction = f64::from(start - x0) / f64::from(dx);
            let c0 = f64::from(upper_capacity);
            let c1 = f64::from(lower_flux);
            let start_load = ((1. - fraction) * c0 + fraction * c1) as f32;
            let distance = x1 - start;
            let (mass, rate) = if f64::from(source) <= (c1 - c0) / f64::from(dx) {
                (start_load + source * distance, 0.)
            } else {
                let (load, rate) = constant_deposition(
                    distance.into(),
                    start_load.into(),
                    start_load.into(),
                    c1,
                    source.into(),
                    phi.into(),
                );
                (load as f32, rate as f32)
            };
            // CASE34 hands GSL (lb/s/ft) to CHNRT, which forms GSTL in REAL.
            (start, (mass / width) * width, rate)
        }
    }
}

// Channel sediment is integrated over the ten CHNRT segments. Source rates
// use RUNDUR (volume/peak) and the actual lateral contributing span.
#[cfg(test)]
fn sediment(
    g: &Geometry,
    h: &[Hill; 3],
    volume: f32,
    peak: f32,
    critical: f64,
    bare: f64,
    particles: &[(f64, f64, f64, f64); 5],
    bed: &mut Bed,
) -> Result<(f64, f64, f64), Box<dyn Error>> {
    let result = sediment_reach(
        g, h, 0., [0.; 5], volume, peak, critical, bare, particles, bed,
    )?;
    Ok((result.export_kg, result.detached_kg, result.deposited_kg))
}

#[derive(Default)]
struct ReachSediment<const C: usize = 5>
where
    [f64; C]: Default,
{
    delivery_factors: [[f64; C]; 2],
    exchange: interval::Exchange<C>,
    export_kg: f64,
    detached_kg: f64,
    deposited_kg: f64,
    export_by_class_kg: [f64; C],
    downstream_mass_kg: [f64; C],
}

// CHNCON accumulates the interior distances in metres and sets the last
// point to the surveyed length. CHNERO shifts each point before converting
// to feet. At confluences the offset can exceed the channel length by 10⁴.
fn segment_positions_ft(length_m: f32, effective_length_m: f32) -> [f32; 11] {
    let mut positions_m = [0.; 11];
    let step = length_m / 10.;
    for i in 1..10 {
        positions_m[i] = positions_m[i - 1] + step;
    }
    positions_m[10] = length_m;
    let offset_m = effective_length_m - length_m;
    positions_m.map(|x| (x + offset_m) * 3.281)
}

// CHNRT uses the same volume scale for discharge, export and concentration.
const CHANNEL_FT3_PER_M3: f32 = 35.31984;
const CHANNEL_LB_PER_KG: f64 = 1. / KG_PER_LB;

#[derive(Clone, Copy)]
enum Clock {
    Daily(f64),
    Interval(f64),
}

// Forest chnero.for:103-118, CHNERO_TOP_LIMIT. The original crash guard
// limits the virtual profile length for near-uniform flow. The reason for
// this particular dimensionless ratio is unknown. Keep both sediment inputs.
const HEAD_LATERAL_LIMIT: f32 = 1e5;
fn profile_lateral(head: f32, side: f32) -> f32 {
    if side > 0. && head / side <= HEAD_LATERAL_LIMIT {
        side
    } else {
        0.
    }
}

fn sediment_reach(
    g: &Geometry,
    h: &[Hill; 3],
    upstream_volume_m3: f32,
    upstream_mass_kg: [f64; 5],
    volume: f32,
    peak: f32,
    critical: f64,
    bare: f64,
    particles: &[(f64, f64, f64, f64); 5],
    bed: &mut Bed,
) -> Result<ReachSediment, Box<dyn Error>> {
    if volume <= 0.001 || peak <= 0. {
        return Ok(ReachSediment::default());
    }
    let duration = f64::from(volume / peak);
    let topvol = h[2].surface + upstream_volume_m3;
    let lateral = profile_lateral(topvol, volume - topvol);
    sediment_step(
        g,
        std::array::from_fn(|k| h[2].classes[k] + upstream_mass_kg[k]),
        std::array::from_fn(|k| h[0].classes[k] + h[1].classes[k]),
        topvol,
        lateral,
        volume,
        peak,
        Clock::Daily(duration),
        critical,
        bare,
        particles,
        bed,
    )
}

// For an interval the hydraulic ratio uses the head and distributed source
// rates. Storage makes outlet minus head an unsuitable lateral-flow estimate.
fn sediment_step<const C: usize>(
    g: &Geometry,
    head: [f64; C],
    sides: [f64; C],
    topvol: f32,
    lateral: f32,
    volume: f32,
    peak: f32,
    clock: Clock,
    critical: f64,
    bare: f64,
    particles: &[(f64, f64, f64, f64); C],
    bed: &mut Bed,
) -> Result<ReachSediment<C>, Box<dyn Error>>
where
    [f64; C]: Default,
{
    const {
        assert!(C > 0);
    }
    let duration = match clock {
        Clock::Daily(d) | Clock::Interval(d) => d,
    };
    let daily = matches!(clock, Clock::Daily(_));
    let track_sources = daily && bed.trace_daily_sources;
    let mut delivery = [[1., 0.]; C];
    let mut exchange_kg = interval::Exchange::default();
    let qe = peak * CHANNEL_FT3_PER_M3;
    let ratio = if lateral > 0. { topvol / lateral } else { 0. };
    let effective_m = g.length * (1. + ratio);
    let x = segment_positions_ft(g.length, effective_m);
    // Normalize the distributed load by the sum of the actual segment
    // lengths. Daily Forest uses a REAL subtraction before conversion.
    let span = match clock {
        Clock::Daily(_) => f64::from(x[10] - x[0]),
        Clock::Interval(_) => f64::from(x[10]) - f64::from(x[0]),
    };
    let effective_ft = effective_m * 3.281;
    let mut friction_slope =
        sediment_friction_slope(g, qe.into(), effective_ft.into(), lateral > 0., bare);
    let diam = particles.map(|p| p.0);
    let spg = particles.map(|p| p.1);
    let mut flux: [f64; C] = std::array::from_fn(|k| head[k] * CHANNEL_LB_PER_KG / duration);
    let side: [f64; C] = std::array::from_fn(|k| sides[k] * CHANNEL_LB_PER_KG / (duration * span));

    let mut upper_capacity = [0.; C];
    let mut previous = [0.; C];
    let mut detached = 0.;
    let mut deposited = 0.;
    let mut upper_width = 0.;
    let inlet_q = if lateral > 0. {
        f64::from(qe * x[0] / effective_ft)
    } else {
        f64::from(qe)
    };
    if inlet_q > 0.00001 {
        let sf = friction_slope(inlet_q, f64::from(x[0] / effective_ft), false);
        let (w, shear) = sediment_section(
            inlet_q,
            sf,
            critical,
            bare,
            f64::from(g.rough),
            bed.bottom[0],
            bed.depth_ft[0] <= 1e-4,
        );
        let load = flux.map(|f| f / w);
        upper_width = w;
        let cap = super::channel_capacity::ws18_trncap(shear, &load, &diam, &spg);
        upper_capacity = std::array::from_fn(|k| cap[k] * w);
        let excess = (0..C)
            .map(|k| {
                if cap[k] <= 1e-8 {
                    0.
                } else {
                    1. - load[k] / cap[k]
                }
            })
            .fold(1., f64::min);
        let rate = bed.rate(
            0,
            shear,
            critical,
            w,
            clock,
            excess,
            f64::INFINITY,
            inlet_q,
            sf,
            bare,
        )?;
        previous = particles.map(|p| rate * p.2);
        if excess <= 0. {
            previous = std::array::from_fn(|k| {
                (particles[k].3 * w / inlet_q * (upper_capacity[k] - flux[k])).min(0.)
            });
        }
    }
    for i in 1..=10 {
        let upper_x = f64::from(x[i - 1]);
        let lower_x = f64::from(x[i]);
        let dx = lower_x - upper_x;
        let q = if lateral > 0. {
            f64::from(qe * x[i] / effective_ft)
        } else {
            f64::from(qe)
        };
        let sf = friction_slope(q, f64::from(x[i] / effective_ft), i == 10);
        let (w, shear) = sediment_section(
            q,
            sf,
            critical,
            bare,
            f64::from(g.rough),
            bed.bottom[i],
            bed.depth_ft[i] <= 1e-4,
        );
        let supply: [f64; C] = std::array::from_fn(|k| (flux[k] + side[k] * dx) / w);
        let cap = super::channel_capacity::ws18_trncap(shear, &supply, &diam, &spg);
        // CHNRT selects CASE34 when every upper load is below capacity or
        // every upper detachment rate is positive. In CASE12 an immobile
        // class can hold the transition at the lower endpoint (xdemax=x[i]).
        let mut lower_capacity: [f64; C] = std::array::from_fn(|k| cap[k] * w);
        let settling_discharge = if lateral > 0. {
            f64::from(qe / effective_ft)
        } else {
            q
        };
        let phi = particles.map(|p| p.3 * (w + upper_width) * 0.5 / settling_discharge);
        let gradient: [f64; C] =
            std::array::from_fn(|k| (lower_capacity[k] - upper_capacity[k]) / dx);
        if lateral > 0. && i == 1 && inlet_q < 0.001 {
            for k in 0..C {
                if gradient[k] < side[k] {
                    previous[k] = phi[k] / (1. + phi[k]) * (gradient[k] - side[k]);
                }
            }
        }
        let case34 =
            (0..C).all(|k| upper_capacity[k] > flux[k]) || previous.iter().all(|&v| v > 0.);
        let mut remaining = dx;
        let mut start_flux = flux;
        let mut downstream = [0.; C];
        if !case34 {
            let mut transitions = [upper_x; C];
            for k in 0..C {
                if lateral <= 0. {
                    let (stop, mass, rate) = constant_flow_phase(
                        dx,
                        flux[k],
                        upper_capacity[k],
                        lower_capacity[k],
                        side[k],
                        phi[k],
                    );
                    transitions[k] = f64::from((upper_x + stop) as f32);
                    start_flux[k] = mass;
                    downstream[k] = rate;
                    continue;
                }
                // Forest src/case12.for (3e2f2bf3a). Carry an initially
                // undersaturated class passively until it reaches capacity.
                let deficit = upper_capacity[k] - flux[k];
                if deficit > 0. {
                    let excess = flux[k] + side[k] * dx - lower_capacity[k];
                    if cap[k] < supply[k] && excess > 0. && phi[k] > 0. {
                        let fraction = excess / (deficit + excess) * (dx / lower_x);
                        let power = 1. + phi[k];
                        let gap = if fraction * power < 1e-8 {
                            excess
                        } else if fraction >= 1. {
                            excess / power
                        } else {
                            -excess * (power * (-fraction).ln_1p()).exp_m1() / (power * fraction)
                        };
                        transitions[k] = lower_x;
                        start_flux[k] = lower_capacity[k] + gap;
                        downstream[k] = -phi[k] * gap / lower_x;
                    }
                    continue;
                }
                // TRNCAP can allocate exactly the supplied load to a class at
                // both ends. Its linear capacity then tracks the lateral input
                // throughout the segment. Subtracting those slopes can leave a
                // spurious negative deposition rate and delay other classes.
                if previous[k] == 0.
                    && upper_capacity[k] == flux[k]
                    && cap[k] == supply[k]
                    && side[k] > 0.
                {
                    continue;
                }
                let gradient = gradient[k];
                let phi = phi[k];
                let change = gradient - side[k];
                let steady = phi / (1. + phi) * change;
                let power = (upper_x / lower_x).powf(1. + phi);
                let power = if power < 1e-30 { 0. } else { power };
                let dl = steady * (1. - power) + previous[k] * power;
                if dl <= 0. {
                    transitions[k] = lower_x;
                    start_flux[k] = lower_capacity[k] - dl * lower_x / phi;
                    downstream[k] = dl;
                } else if previous[k] != 0. {
                    // CASE12 stores each crossing in REAL XDE before computing
                    // GSTDE and choosing the start of detachment (XDEMAX).
                    let crossing =
                        upper_x * (1. - previous[k] / steady).abs().powf(1. / (1. + phi));
                    transitions[k] = f64::from(crossing as f32);
                    start_flux[k] = upper_capacity[k] + gradient * (transitions[k] - upper_x);
                }
            }
            let end = transitions
                .iter()
                .copied()
                .fold(upper_x, f64::max)
                .min(lower_x);
            remaining = lower_x - end;
            for k in 0..C {
                start_flux[k] += side[k] * (end - transitions[k]);
                if track_sources {
                    let distance = end - upper_x;
                    attribution::segment(
                        &mut delivery[k],
                        distance / span,
                        flux[k] + side[k] * distance,
                        start_flux[k],
                    );
                }
                let change = start_flux[k] - flux[k] - side[k] * (end - upper_x);
                exchange_kg.add(k, change * duration * KG_PER_LB);
                deposited += (-change).max(0.) * duration * KG_PER_LB;
                detached += change.max(0.) * duration * KG_PER_LB;
            }
            if bed.trace {
                eprintln!(
                    "SED case12 segment={i} upper_ft={upper_x} lower_ft={lower_x} transitions_ft={transitions:?} upper_capacity_lb_s={upper_capacity:?} fall_ft_s={:?} transition_flux_lb_s={start_flux:?}",
                    particles.map(|p| p.3)
                );
            }
            previous = [0.; C];
        }
        let mut accepted_flux = None;
        if case34 && (0..C).all(|k| cap[k] as f32 <= supply[k] as f32) {
            let all_at_capacity = previous.iter().all(|rate| *rate > 0.)
                && (0..C).all(|k| {
                    (flux[k] / upper_width) as f32 == (upper_capacity[k] / upper_width) as f32
                });
            let mut crossings = [None; C];
            let accepted = std::array::from_fn(|k| {
                let class = DepositionClass {
                    entering_flux: flux[k] as f32,
                    upper_capacity_flux: upper_capacity[k] as f32,
                    lower_capacity: cap[k] as f32,
                    potential: supply[k] as f32,
                    lateral_supply: side[k] as f32,
                    upper_exchange: previous[k] as f32,
                    phi: phi[k] as f32,
                };
                let (start, load, rate) =
                    class.at_outlet([x[i - 1], x[i]], w as f32, all_at_capacity, lateral > 0.);
                crossings[k] = (class.potential > class.lower_capacity).then_some(start);
                downstream[k] = rate.into();
                f64::from(load)
            });
            if bed.trace {
                eprintln!(
                    "SED case3 segment={i} onset_ft={crossings:?} outlet_lb_s={accepted:?} rate_lb_s_ft={downstream:?}"
                );
            }
            accepted_flux = Some(accepted);
        } else if case34 {
            let mut potential: [f64; C] =
                std::array::from_fn(|k| supply[k] + previous[k] * dx / (2. * w));
            let mut capacity = super::channel_capacity::ws18_trncap(shear, &potential, &diam, &spg);
            if (0..C).all(|k| capacity[k] <= potential[k]) {
                // openWEPP ce22bcd ws27_case4_enddet_bracket_closure.
                // Positions here are spans measured from the upper endpoint.
                let mut low = 0.;
                let mut high = dx;
                let mut span = dx;
                let mut propose = true;
                for evaluation in 1..=4 {
                    if propose {
                        span = (0..C)
                            .filter(|&k| potential[k] > capacity[k] && previous[k].abs() > 1e-12)
                            .map(|k| 2. * (capacity[k] * w - flux[k] - side[k] * dx) / previous[k])
                            .fold(dx, f64::min)
                            .max(low);
                    }
                    potential = std::array::from_fn(|k| {
                        (flux[k] + side[k] * dx + previous[k] * span / 2.) / w
                    });
                    capacity = super::channel_capacity::ws18_trncap(shear, &potential, &diam, &spg);
                    let total = capacity.iter().sum::<f64>();
                    let error = (total - potential.iter().sum::<f64>()).abs();
                    #[cfg(test)]
                    bed.enddet_trials
                        .push((i, upper_x + span, capacity[C - 1] * w, error / total));
                    if bed.trace {
                        eprintln!(
                            "SED enddet segment={i} evaluation={evaluation} position_ft={} tapered_detachment_kg={} width_ft={w} potential={potential:?} capacity={capacity:?} relative_error={}",
                            upper_x + span,
                            previous.iter().sum::<f64>() * span * 0.5 * duration * KG_PER_LB,
                            error / total
                        );
                    }
                    if evaluation == 4 || (total > 1e-12 && error < 0.01 * total) {
                        break;
                    }
                    propose = (0..C).all(|k| capacity[k] <= potential[k]);
                    if propose {
                        high = span;
                    } else {
                        low = span;
                        span = (low + high) / 2.;
                    }
                }
                lower_capacity = std::array::from_fn(|k| capacity[k] * w);
                accepted_flux = Some(lower_capacity);
            }
        }
        if remaining > 0. && accepted_flux.is_none() {
            // Forest DETACH and openWEPP ce22bcd ws23_detach_case4_iterative_closure.
            // Every DCAP evaluation starts from the same endpoint geometry.
            let evaluate = |excess, max_rate| -> Result<_, Box<dyn Error>> {
                let mut trial = bed.clone();
                let rate =
                    trial.rate(i, shear, critical, w, clock, excess, max_rate, q, sf, bare)?;
                let rates = particles.map(|p| rate * p.2);
                // At a low-flow inlet the upper exchange can be negative.
                // Deposition cannot consume more than the supplied class.
                // Forest DETACH sees TRNCAP's in-place underflow floor on
                // POTLD. Keep that seed internal to capacity so an absent
                // class carries exactly zero mass through the reach.
                let candidate: [f64; C] = std::array::from_fn(|k| {
                    let supplied = start_flux[k] + side[k] * remaining;
                    let exchange = (previous[k] + rates[k]) * remaining / 2.;
                    (supplied + exchange).max(0.)
                });
                let potential = candidate.map(|flux| flux / w);
                let capacity = super::channel_capacity::ws18_trncap(shear, &potential, &diam, &spg);
                Ok((trial, rates, potential, capacity, candidate))
            };
            let (mut trial, rates, mut potential, mut capacity, candidate) =
                evaluate(1., f64::INFINITY)?;
            downstream = rates;
            if (0..C).any(|k| potential[k] > capacity[k]) {
                if bed.trace {
                    eprintln!(
                        "SED limited segment={i} case34={case34} span_ft={remaining} width_ft={w} start={start_flux:?} lateral={side:?} previous={previous:?} potential={potential:?} capacity={capacity:?} depth_ft={}",
                        bed.depth_ft[i]
                    );
                }
                let mut excess = capacity.iter().sum::<f64>() / potential.iter().sum::<f64>();
                for _ in 0..20 {
                    (trial, downstream, potential, capacity, _) = evaluate(excess.max(0.), 1000.)?;
                    if bed.trace {
                        eprintln!(
                            "SED trial excess={excess} potential={potential:?} capacity={capacity:?} depth_ft={}",
                            trial.depth_ft[i]
                        );
                    }
                    let total = capacity.iter().sum::<f64>();
                    let load = potential.iter().sum::<f64>();
                    if (total - load).abs() < 0.01 * total {
                        break;
                    }
                    let sumdf = downstream.iter().sum::<f64>() / w;
                    let required: f64 = (0..C)
                        .map(|k| {
                            ((capacity[k] * w - start_flux[k] - side[k] * remaining) * 2.
                                / remaining
                                - previous[k])
                                / w
                        })
                        .sum();
                    let ratio = required / sumdf;
                    excess *= if sumdf.abs() > 1e-8 && ratio.is_finite() && ratio > 0. {
                        ratio
                    } else {
                        total / load
                    };
                }
                let accepted: [f64; C] = std::array::from_fn(|k| capacity[k] * w);
                if bed.trace {
                    eprintln!(
                        "SED accepted flux={accepted:?} depth_ft={}",
                        trial.depth_ft[i]
                    );
                }
                accepted_flux = Some(accepted);
            } else {
                accepted_flux = Some(candidate);
            }
            lower_capacity = std::array::from_fn(|k| capacity[k] * w);
            *bed = trial;
        }
        if bed.trace {
            eprintln!(
                "SED segment={i} q_cfs={q} shear_psf={shear} critical_psf={critical} width_ft={w} upstream_lb_s={flux:?} lateral_lb_s_ft={side:?} capacity_lb_s_ft={cap:?} downstream_rate_lb_s_ft={downstream:?}"
            );
        }
        // With no detaching span CASE12 has already accounted for exchange.
        flux = accepted_flux.unwrap_or(start_flux);
        for k in 0..C {
            let supplied = start_flux[k] + side[k] * remaining;
            if track_sources {
                attribution::segment(&mut delivery[k], remaining / span, supplied, flux[k]);
            }
            let exchange = (flux[k] - supplied) * duration * KG_PER_LB;
            exchange_kg.add(k, exchange);
            detached += exchange.max(0.);
            deposited += (-exchange).max(0.);
        }
        if bed.trace && lateral <= 0. {
            eprintln!(
                "SED constant segment={i} lower_flux_lb_s={flux:?} detaching_span_ft={remaining}"
            );
        }
        previous = downstream;
        upper_width = w;
        upper_capacity = lower_capacity;
    }
    if let Clock::Interval(dt) = clock {
        let kg = flux.map(|rate| rate * dt * KG_PER_LB);
        return Ok(ReachSediment {
            export_kg: kg.iter().sum(),
            detached_kg: detached,
            deposited_kg: deposited,
            export_by_class_kg: kg,
            downstream_mass_kg: kg,
            exchange: exchange_kg,
            delivery_factors: Default::default(),
        });
    }
    let report_mass = |rate: f64| {
        rate / f64::from(qe) * f64::from(volume) * f64::from(CHANNEL_FT3_PER_M3) * KG_PER_LB
    };
    // CHNRT writes SEDCON in kg/m³ (REAL) for the next channel while
    // daily reported export uses GGS in pounds. Preserve both conversions.
    let downstream_mass_kg = flux.map(|rate| {
        let concentration = (rate / f64::from(qe)) as f32 * (CHANNEL_FT3_PER_M3 * KG_PER_LB as f32);
        f64::from(volume * concentration)
    });
    let delivery_factors = if track_sources {
        let scale = report_mass(CHANNEL_LB_PER_KG / duration);
        std::array::from_fn(|slot| delivery.map(|d| d[slot] * scale))
    } else {
        [[0.; C]; 2]
    };
    Ok(ReachSediment {
        delivery_factors,
        exchange: exchange_kg,
        export_kg: report_mass(flux.iter().sum()),
        export_by_class_kg: flux.map(report_mass),
        detached_kg: detached,
        deposited_kg: deposited,
        downstream_mass_kg,
    })
}
