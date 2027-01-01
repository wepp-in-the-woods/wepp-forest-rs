//! Hourly water supplied to erosion. WB16 from openWEPP ce22bcd,
//! crates/openwepp-hillslope-orchestrator/src/direct_runtime/runoff.rs.
//! Forest GRNA/DEPSTO/QINF own the daily partition. All depths are metres.
#[cfg(test)]
use super::wave::CELLS;
use super::wave::{Arrival, Step, Wave, Workspace};
use crate::event::{Row, ponding::Plane};
use openwepp_input_contract::parsers::slope::SlopeOfe;

pub(super) const HOUR: f64 = 3600.;
const N: usize = 24;
type Bins = [f64; N];

#[derive(Default)]
pub(super) struct Partition {
    pub soil: [f32; N],
    pub direct: Bins,
    pub rain: Bins,
    // Local excess alone enables rainfall-driven interrill detachment.
    excess: Bins,
}

/// Depths in metres on the distributed erosion clock.
#[derive(Clone, Copy, Default)]
pub(super) struct Minute {
    pub direct: f64,
    pub rain: f64,
    pub excess: f64,
}

// The accepted contour or field trial owns both the closing surface and
// the time-resolved hydrograph until the next OFE takes it.
#[derive(Default)]
pub(super) struct History {
    // Water closure counts every accepted step, including those where
    // no mineral, dissolved or reporting state could change.
    pub minute: Vec<Minute>,
    pub water_steps: usize,
    pub steps: super::wave::Steps,
    pub area_m2: f64,
    pub furrow: Vec<super::furrow::Interval>,
    pub spatial_furrow: bool,
    pub returns_m3: [f64; N],
    // Post-interception local runoff over the exposed footprint (m).
    pub rock_m: Bins,
    // With a supplied rain clock, outcrop runoff follows the actual
    // receiving intervals. Unclocked return needs only the hourly total.
    pub rock_intervals: Vec<Arrival>,
    pub connected: bool,
    pub intake: Vec<Arrival>,
}

/// Replay policy has no authority over hydraulic advances or transfers.
#[derive(Clone, Copy)]
pub(super) enum Recording {
    Full,
    Sparse,
}

impl History {
    // The first advance processes opening suspension. The first quiet
    // advance after motion settles any remaining material. Keep arrivals
    // even on complete absorption, and mixing even without discharge.
    fn record(
        &mut self,
        policy: Recording,
        settling: &mut bool,
        start: f64,
        strips: &[super::wave::Strip],
        mixing: Option<&[super::wave::Mixing]>,
    ) -> bool {
        self.water_steps += 1;
        if matches!(policy, Recording::Full) {
            return true;
        }
        let moving = strips.iter().any(|w| w.mobile > 0. || w.spill > 0.);
        let settle = std::mem::replace(settling, moving);
        settle
            || moving
            || self.intake.last().is_some_and(|a| a.at_s == start)
            || mixing.is_some_and(|rows| rows.iter().any(|m| *m != Default::default()))
    }
}

/// The storm uses elapsed seconds. Melt keeps the original hourly gaps.
pub(super) enum Forcing<'a> {
    Rain(f32, &'a [(f32, f32)]),
    Generated(&'a [(f32, f32)]),
    MeltRates(&'a [f64; N]),
}

pub(super) struct Timed {
    pub history: History,
    pub closing: Wave,
    pub partition: Partition,
    pub departures: Vec<Arrival>,
    pub accepted_m3: f64,
    pub transit: Arrival,
    pub reinfiltration: f64,
    pub capture: f64,
}

mod connected;
use std::cell::RefCell;
use std::collections::VecDeque;
use std::task::{Context, Poll, Waker};

/// Only distributed routing suspends. Standard and isolated wave solves
/// must finish in one poll, as must day close after the final soil exchange.
pub(super) fn complete<F: Future>(future: F) -> F::Output {
    let Poll::Ready(result) = std::pin::pin!(future).poll(&mut Context::from_waker(Waker::noop()))
    else {
        unreachable!("unexpected soil exchange")
    };
    result
}

pub(super) type Arrivals = RefCell<VecDeque<Arrival>>;
pub(super) struct SurfaceLink<'a> {
    pub refinement: Option<&'a super::d6::Refinement>,
    pub inbox: &'a Arrivals,
    pub outlet: Option<&'a Arrivals>,
}

impl Timed {
    #[cfg(test)]
    #[allow(clippy::too_many_arguments)]
    pub fn solve(
        surface: Wave,
        plane: Plane,
        storage: f32,
        start: f32,
        shape: &[(f32, f32)],
        throughfall: f32,
        area: f64,
        opening: Arrival,
        arrivals: &[Arrival],
    ) -> (Self, Vec<Row>, f32, f32) {
        Self::coupled(
            surface,
            plane,
            storage.into(),
            Forcing::Rain(start, shape),
            throughfall.into(),
            area,
            opening,
            arrivals,
            Recording::Full,
            None,
        )
        .unwrap()
    }

    #[allow(clippy::too_many_arguments)]
    pub fn coupled(
        surface: Wave,
        plane: Plane,
        storage: f64,
        forcing: Forcing<'_>,
        throughfall: f64,
        area: f64,
        opening: Arrival,
        arrivals: &[Arrival],
        recording: Recording,
        mut update: Option<&mut dyn FnMut(usize, f64) -> Result<f64, String>>,
    ) -> Result<(Self, Vec<Row>, f32, f32), String> {
        complete(Self::advance(
            surface,
            plane,
            storage,
            forcing,
            throughfall,
            area,
            opening,
            arrivals,
            recording,
            None,
            update.is_some(),
            1.,
            async |h, supply| update.as_mut().map(|f| f(h, supply)).transpose(),
        ))
    }

    // Connected D6 elements share an interval clock. The standard and
    // isolated paths retain detailed forcing and the explicit wave.
    #[allow(clippy::too_many_arguments)]
    pub async fn advance(
        mut surface: Wave,
        plane: Plane,
        storage: f64,
        forcing: Forcing<'_>,
        throughfall: f64,
        area: f64,
        opening: Arrival,
        arrivals: &[Arrival],
        recording: Recording,
        link: Option<SurfaceLink<'_>>,
        hourly_room: bool,
        mineral: f64,
        mut post: impl AsyncFnMut(usize, f64) -> Result<Option<f64>, String>,
    ) -> Result<(Self, Vec<Row>, f32, f32), String> {
        // Same source grid before and after a report. Face crossings can
        // further subdivide a minute, but never change its IDAT allocation.
        const MINUTE: f64 = 60.;
        const DAY: f64 = HOUR * N as f64;
        let origin = match forcing {
            Forcing::Rain(start, _) => f64::from(start),
            Forcing::Generated(_) | Forcing::MeltRates(_) => 0.,
        };
        let count = match forcing {
            Forcing::Rain(_, s) | Forcing::Generated(s) => s.len(),
            Forcing::MeltRates(_) => N,
        };
        let intervals = (0..count).map(|i| match forcing {
            Forcing::Rain(_, s) | Forcing::Generated(s) => {
                ((origin + f64::from(s[i].0)).min(DAY), f64::from(s[i].1))
            }
            Forcing::MeltRates(slots) => ((i + 1) as f64 * HOUR, slots[i]),
        });
        let mut last = origin;
        let mut gross = 0.;
        let mut last_wet = 0.;
        for (stop, rate) in intervals.clone() {
            gross += (stop - last) * rate;
            if rate > 0. {
                last_wet = stop;
            }
            last = stop;
        }
        let mut net = f64::from(throughfall.max(0.));
        let mut loss = (gross - net).max(0.);
        // Unclocked canopy release bypasses the storm, as in the control.
        let bypass = if gross == 0. { net / N as f64 } else { 0. };
        if let Some(l) = link.as_ref() {
            return connected::route(
                surface,
                plane,
                storage,
                connected::supply(
                    origin,
                    intervals,
                    loss,
                    net,
                    last_wet,
                    matches!(forcing, Forcing::Rain(..)),
                ),
                bypass,
                area,
                opening,
                l,
                mineral,
                post,
            )
            .await;
        }
        let mut work = Workspace::new(vec![f64::from(storage); surface.len()]);
        let mut rows = vec![Row::default()];
        let mut t = 0.;
        let mut partition = Partition::default();
        let mut soil = [0.; N];
        let (mut rain, mut entry, mut excess, mut runoff) = (0., 0., 0., 0.);
        let mut periods = usize::from(surface.mean().ponded);
        let mut accepted_m3 = opening.volume();
        surface.accept(opening.direct_m3, area);
        work.set_return(plane, opening.return_m3 / area, HOUR);
        let mut incoming = VecDeque::from(arrivals.to_vec());
        let mut departures = Vec::new();
        let mut local = 0.;
        let mut history = History {
            minute: if matches!(recording, Recording::Sparse) {
                vec![Minute::default(); N * 60]
            } else {
                Vec::new()
            },
            area_m2: area,
            ..Default::default()
        };
        if opening.volume() > 0. {
            history.intake.push(opening);
        }
        let mut settling = true;
        let mut reinfiltration = 0.;
        let mut capture = 0.;

        for (stop, rate) in std::iter::once((origin, 0.))
            .chain(intervals)
            .chain([(DAY, 0.)])
        {
            while t < stop {
                let h = (t / HOUR) as usize;
                let boundary = (h + 1) as f64 * HOUR;
                let end = if hourly_room && rate == 0. && work.clean_rate == 0. && !surface.active()
                {
                    stop.min(
                        incoming
                            .front()
                            .map_or(boundary, |a| boundary.min(a.at_s.max(t))),
                    )
                } else {
                    t
                };
                let end = if end > t {
                    end
                } else {
                    stop.min(((t / MINUTE).floor() + 1.) * MINUTE)
                };
                let dt = end - t;
                let raw = rate * dt;
                let take = raw.min(loss);
                loss -= take;
                let water = if end == last_wet {
                    net
                } else {
                    (raw - take).min(net)
                };
                net -= water;
                // Split only post-interception local supply. Incoming water
                // already belongs to the routed surface.
                local += water;
                if mineral < 1. && water > 0. && matches!(forcing, Forcing::Rain(..)) {
                    // An isolated outcrop still retains the supplied rain
                    // clock in the pass. Coalesce within each reporting bin.
                    let step = crate::pass_day::STEP_SECONDS as f64;
                    let at_s = (t / step).floor() * step;
                    let volume = water * (1. - mineral) * area;
                    if let Some(a) = history.rock_intervals.last_mut().filter(|a| a.at_s == at_s) {
                        a.direct_m3 += volume;
                    } else {
                        history.rock_intervals.push(Arrival {
                            at_s,
                            direct_m3: volume,
                            return_m3: 0.,
                        });
                    }
                }
                let water = water * mineral;
                let ponded = surface.mean().ponded;
                let active = work.clean_rate > 0.
                    || surface.active()
                    || rate > 0.
                    || incoming.front().is_some_and(|x| x.at_s < end);
                let mut now = t;
                while now < end {
                    while incoming.front().is_some_and(|a| a.at_s <= now) {
                        let a = incoming.pop_front().unwrap();
                        if a.return_m3 > 0. {
                            work.set_return(plane, a.return_m3 / area, boundary - now);
                        }
                        surface.accept(a.direct_m3, area);
                        accepted_m3 += a.volume();
                        history.intake.push(a);
                    }
                    let next = incoming.front().map_or(end, |a| end.min(a.at_s));
                    let seconds = next - now;
                    // Gross rain may be fully intercepted. Preserve the minute
                    // row and soil clock, but an empty plane with fixed room
                    // needs no advance after opening and settlement. Check
                    // again after accepting each arrival, even within a minute.
                    let intercepted = rate > 0.
                        && water == 0.
                        && plane.percolation == 0.
                        && matches!(recording, Recording::Sparse)
                        && !settling
                        && !history.intake.last().is_some_and(|a| a.at_s == now);
                    if work.clean_rate > 0. || surface.active() || (rate > 0. && !intercepted) {
                        let flux = surface.advance_observed(
                            plane,
                            seconds,
                            water * (seconds / dt),
                            rate == 0.,
                            &mut work,
                            |offset, s, step, strips, mixing, depth| {
                                let at_s = if s == seconds { next } else { now + s };
                                if depth > 0. {
                                    departures.push(Arrival {
                                        at_s,
                                        direct_m3: depth * area,
                                        return_m3: 0.,
                                    });
                                }
                                if !history.record(
                                    recording,
                                    &mut settling,
                                    now + offset,
                                    strips,
                                    mixing,
                                ) {
                                    return;
                                }
                                history.steps.push(Step {
                                    start: now + offset,
                                    end: at_s,
                                    dt: step,
                                    rain_rate: water / dt,
                                    strips,
                                    mixing,
                                });
                            },
                        );
                        soil[h] += flux.entry;
                        if !history.minute.is_empty() {
                            let k = (now / MINUTE) as usize;
                            debug_assert!(next <= (k + 1) as f64 * MINUTE);
                            history.minute[k].direct += flux.runoff;
                            history.minute[k].excess += flux.excess;
                        }
                        partition.direct[h] += flux.runoff;
                        partition.excess[h] += flux.excess;
                        entry += flux.entry;
                        excess += flux.excess;
                        runoff += flux.runoff;
                        reinfiltration += flux.reinfiltration;
                        capture += flux.capture;
                    } else if plane.percolation != 0. {
                        for r in &mut work.room {
                            if *r < f64::from(storage) {
                                *r = (*r + plane.percolation * seconds).min(f64::from(storage));
                            }
                        }
                    }
                    now = next;
                }
                if water > 0. && !history.minute.is_empty() {
                    let k = (t / MINUTE) as usize;
                    debug_assert!(end <= (k + 1) as f64 * MINUTE);
                    history.minute[k].rain += water;
                }
                partition.rain[h] += water;
                rain += water;
                if active {
                    periods += usize::from(!ponded && surface.mean().ponded);
                    if rows.last().unwrap().time < t as f32 {
                        rows.push(Row {
                            time: t as f32,
                            ..*rows.last().unwrap()
                        });
                    }
                    rows.last_mut().unwrap().rainfall_rate = (water / dt) as f32;
                    rows.push(Row {
                        time: end as f32,
                        liquid: rain as f32,
                        infiltration: entry as f32,
                        excess: excess as f32,
                        ponding_periods: periods,
                        ..Default::default()
                    });
                }
                if end == boundary {
                    work.set_return(plane, 0., HOUR);
                    history.rock_m[h] = (local + bypass) * (1. - mineral);
                    local = 0.;
                    if let Some(room) = post(h, soil[h] + bypass * mineral).await? {
                        work.room.fill(room);
                    }
                }
                t = end;
            }
        }
        // Endpoints at 24:00 belong to the next receiving interval.
        let mut transit = Arrival::default();
        for a in incoming {
            debug_assert_eq!(a.at_s, DAY);
            transit.direct_m3 += a.direct_m3;
            transit.return_m3 += a.return_m3;
        }
        // Canopy carry on a rainless date has no storm clock.
        for (h, supply) in soil.iter().enumerate() {
            if net > 0. && !history.minute.is_empty() {
                for m in &mut history.minute[h * 60..(h + 1) * 60] {
                    m.rain += net / N as f64 / 60.;
                }
            }
            partition.rain[h] += net / N as f64;
            partition.soil[h] = (*supply + net / N as f64 * mineral) as f32;
        }
        Ok((
            Self {
                history,
                closing: surface,
                partition,
                departures,
                accepted_m3,
                transit,
                reinfiltration,
                capture,
            },
            rows,
            excess as f32,
            runoff as f32,
        ))
    }
}

// Rain uses seconds from storm start, melt uses the compressed DISAG
// clock and is mapped back to the wet hours after partitioning.
#[derive(Clone, Copy)]
pub(super) enum Clock<'a> {
    Elapsed(f32),
    Melt(&'a [f32; N]),
}

impl Clock<'_> {
    fn offset(self) -> f32 {
        match self {
            Self::Elapsed(start) => start,
            Self::Melt(_) => 0.,
        }
    }

    fn deposit<const M: usize>(self, bins: &mut [f64; M], start: f32, end: f32, depth: f64) {
        let offset = f64::from(self.offset());
        let (a, b) = (offset + f64::from(start), offset + f64::from(end));
        if depth <= 0. || b <= a {
            return;
        }
        let step = HOUR * N as f64 / M as f64;
        for (i, x) in bins.iter_mut().enumerate().skip((a / step) as usize) {
            let left = i as f64 * step;
            if left >= b {
                break;
            }
            *x += depth * ((left + step).min(b) - a.max(left)) / (b - a);
        }
    }
}

fn rescale(weights: Bins, depth: f64) -> Result<Bins, &'static str> {
    if !depth.is_finite() || depth < 0. {
        return Err("invalid daily source");
    }
    if depth == 0. {
        return Ok([0.; N]);
    }
    let sum: f64 = weights.iter().sum();
    if sum <= 0. || !sum.is_finite() {
        return Err("positive depth lacks interval support");
    }
    Ok(weights.map(|x| x * depth / sum))
}

impl Partition {
    pub fn new(
        rows: &[Row],
        shape: &[(f32, f32)],
        duration: f32,
        interception: f32,
        fin: f32,
        runoff: f32,
        clock: Clock,
    ) -> Result<Self, &'static str> {
        let mut liquid = [0.; N];
        let mut excess = [0.; N];
        let end = duration;
        if (clock.offset() + end) as f64 > N as f64 * HOUR {
            return Err("storm extends beyond day");
        }
        // A dry-day release of canopy carry has no storm clock.
        // Retain WATBAL's uniform schedule for just that water.
        if end == 0. && interception < 0. && fin > 0. && runoff == 0. {
            let soil = [fin / N as f32; N];
            check_total(soil.map(f64::from), fin)?;
            return Ok(Self {
                soil,
                direct: [0.; N],
                rain: soil.map(f64::from),
                excess: [0.; N],
            });
        }
        if rows.len() > 1 {
            // GRNA cumulative liquid already excludes IDAT. The excess
            // column is cumulative after depression storage.
            for pair in rows.windows(2) {
                let (a, b) = (pair[0], pair[1]);
                clock.deposit(
                    &mut liquid,
                    a.time,
                    b.time.min(end),
                    f64::from(b.liquid - a.liquid),
                );
                clock.deposit(
                    &mut excess,
                    a.time,
                    b.time.min(end),
                    f64::from(b.excess - a.excess),
                );
            }
        } else {
            // Below the conductivity gate GRNA did not run. Remove
            // interception from the leading rain before allocating FIN.
            let mut loss = f64::from(interception.max(0.));
            let mut t = 0.;
            for &(stop, rate) in shape {
                let rain = f64::from(rate) * f64::from(stop - t);
                let take = loss.min(rain);
                loss -= take;
                if rain > take {
                    clock.deposit(
                        &mut liquid,
                        t + (take / f64::from(rate)) as f32,
                        stop.min(end),
                        rain - take,
                    );
                }
                t = stop;
            }
        }
        // IDAT's rounded interception can equal the supply even when
        // the compensated throughfall is positive. Interception takes
        // the first water, so this remainder belongs to the last wet
        // interval. Bound it by REAL accumulation error in the input.
        if fin > 0. && runoff == 0. && liquid.iter().all(|&x| x == 0.) {
            let steps = (shape.len() + rows.len()) as f32;
            if fin <= steps * f32::EPSILON * interception && end > 0. {
                liquid[(f64::from(clock.offset() + end) / HOUR).ceil() as usize - 1] =
                    f64::from(fin);
            }
        }
        // The daily QINF solution lacks a recession clock. Allocate its
        // reduction in proportion to post-DEPSTO excess. Credit the
        // retained water to the soil within those same hours.
        let direct = rescale(excess, runoff.into()).map_err(|_| "missing direct excess")?;
        let net = rescale(liquid, f64::from(fin) + f64::from(runoff))
            .map_err(|_| "missing liquid timing")?;
        let residual = std::array::from_fn(|i| (net[i] - direct[i]).max(0.));
        let soil = rescale(residual, fin.into()).map_err(|_| "missing soil timing")?;
        // Compare each bin independently to the local net supply.
        for h in 0..N {
            let difference = (net[h] - soil[h] - direct[h]).abs();
            let ops = rows.len() + shape.len() + N;
            if difference > ops as f64 * f64::from(f32::EPSILON) * f64::from(fin + runoff) {
                return Err("hourly sources incompatible with supply");
            }
        }
        let mut result = Self {
            soil: [0.; N],
            direct: [0.; N],
            rain: [0.; N],
            excess: [0.; N],
        };
        // DISAG fits only wet hours. Restore their actual slots, retaining
        // the fitted amounts. Rain is already in the receiving hours.
        let melt = match clock {
            Clock::Melt(hours) => Some(hours),
            Clock::Elapsed(_) => None,
        };
        let mut wet = (0..N).filter(|&h| melt.is_some_and(|m| m[h] > 0.));
        for i in 0..N {
            let h = if melt.is_some() { wet.next() } else { Some(i) };
            if let Some(h) = h {
                result.soil[h] = soil[i] as f32;
                result.direct[h] = direct[i];
                result.excess[h] = direct[i];
                result.rain[h] = direct[i] + f64::from(result.soil[h]);
            } else if soil[i] + direct[i] > 0. {
                return Err("water outside event support");
            }
        }
        check_total(result.soil.map(f64::from), fin)?;
        check_total(result.direct, runoff)?;
        Ok(result)
    }
}

// Daily totals include up to 24 REAL additions, length conversion
// and the final division. Bound roundoff by their operation count.
fn check_total(depths: Bins, total: f32) -> Result<(), &'static str> {
    let sum: f64 = depths.iter().sum();
    // A dry-front flux can be subnormal in the REAL report (P225
    // 2020/014). Rounding to nearest then costs half a fixed spacing,
    // even for zero. Keep the full f64 volume in the carrier history.
    let tolerance =
        (N + 3) as f64 * f64::from(f32::EPSILON) * sum + f64::from(f32::from_bits(1)) / 2.;
    if !total.is_finite()
        || depths.iter().any(|x| !x.is_finite() || *x < 0.)
        || (sum - f64::from(total)).abs() > tolerance
    {
        return Err("hourly depths fail closure");
    }
    Ok(())
}

/// All water here is depth over this OFE, including runon from above.
/// Multiplication by the local length gives m² per metre of field width.
pub(super) struct Flow {
    direct: Bins,
    pub water: Bins,
    pub rain: Bins,
    pub excess: Bins,
}

impl Partition {
    pub fn melt(hours: &[f32; N], net: f32) -> Result<Self, &'static str> {
        let rain = if hours.iter().all(|&x| x == 0.) {
            [f64::from(net) / N as f64; N]
        } else {
            rescale(hours.map(f64::from), net.into())?
        };
        Ok(Self {
            rain,
            direct: [0.; N],
            excess: [0.; N],
            soil: rain.map(|x| x as f32),
        })
    }

    pub fn furrow(
        start: f32,
        seconds: f32,
        fin: f32,
        steps: &[super::furrow::Interval],
    ) -> Result<Self, &'static str> {
        let mut weights = [0.; N];
        Clock::Elapsed(0.).deposit(&mut weights, start, start + seconds, 1.);
        let mut soil = [0.; N];
        let mut direct = [0.; N];
        for step in steps {
            let h = (step.end / HOUR).ceil() as usize - 1;
            soil[h] += step.entry;
            direct[h] += step.outlet;
        }
        // Fully infiltrating applications have no mobile history. Include
        // any small natural throughfall separately from the tail budget.
        if soil.iter().sum::<f64>() == 0. {
            soil = weights;
        }
        Ok(Self {
            soil: rescale(soil, fin.into())?.map(|x| x as f32),
            direct,
            ..Default::default()
        })
    }

    /// ROCHEK and GRNA give a daily outflow for the connected plane.
    /// Allocate it from actual local liquid and entering direct water.
    /// Upstream SURDRA already enters WATBAL separately. Debit only the
    /// portion funding negative FIN and retain its original arrival hours.
    #[allow(clippy::too_many_arguments)]
    pub fn connected(
        self,
        rows: &[Row],
        duration: f32,
        clock: Clock,
        entering: Bins,
        funded: Bins,
        funded_depth: f64,
        fin: f32,
        runoff: f32,
    ) -> Result<Self, &'static str> {
        let local = self.rain;
        let supply: Bins = std::array::from_fn(|i| local[i] + entering[i]);
        let mut excess = [0.; N];
        for pair in rows.windows(2) {
            clock.deposit(
                &mut excess,
                pair[0].time,
                pair[1].time.min(duration),
                f64::from(pair[1].excess - pair[0].excess),
            );
        }
        if let Clock::Melt(clock) = clock {
            let mut wet = excess.into_iter();
            excess = clock.map(|x| if x > 0. { wet.next().unwrap() } else { 0. });
        }
        let total = supply.iter().sum::<f64>();
        let mut direct = [0.; N];
        // Prefer the surviving runon and local excess. Any additional
        // equivalent-plane excess draws from remaining wet-hour supply.
        let desired = f64::from(runoff) - funded_depth;
        let preferred: Bins = std::array::from_fn(|i| entering[i] + excess[i].min(local[i]));
        let first = preferred.iter().sum::<f64>();
        if first > 0. {
            direct = rescale(preferred, desired.max(0.).min(first))?;
        }
        if desired > first && total > first {
            let fraction = ((desired - first) / (total - first)).min(1.);
            for i in 0..N {
                direct[i] += fraction * (supply[i] - preferred[i]).max(0.);
            }
        }
        let mut residual: Bins = std::array::from_fn(|i| (supply[i] - direct[i]).max(0.));
        if fin > 0. && residual.iter().sum::<f64>() == 0. {
            // REAL subtraction may leave a final ulp of retained water.
            residual = supply;
        }
        let retained = rescale(residual, f64::from(fin.max(0.)))?;
        let excess = std::array::from_fn(|i| (direct[i] - entering[i]).max(0.).min(self.rain[i]));
        for i in 0..N {
            direct[i] += funded[i];
        }
        // If outflow also draws from stored soil, the residual debit
        // follows the existing WATBAL_HOURLY schedule.
        let deficit = (f64::from(fin) + funded_depth).min(0.);
        if deficit < 0. {
            for x in &mut direct {
                *x -= deficit / N as f64;
            }
        }
        let direct = rescale(direct, runoff.into())?;
        let soil = retained.map(|x| x as f32);
        check_total(soil.map(f64::from), fin.max(0.))?;
        Ok(Self {
            soil,
            direct,
            rain: self.rain,
            excess,
        })
    }

    pub fn finish(
        self,
        returns: [impl Into<f64> + Copy; N],
        depth: f32,
    ) -> Result<Flow, &'static str> {
        let water = std::array::from_fn(|i| self.direct[i] + returns[i].into());
        check_total(water, depth)?;
        Ok(Flow {
            direct: self.direct,
            water,
            rain: self.rain,
            excess: self.excess,
        })
    }
}

// HBP 2.2 intervals per clock hour. Only the untimed solver needs this
// reconstruction. Timed and furrow solves already own a departure history.
pub(super) use crate::pass_day::PER_HOUR;
type Delivery = [f64; N * PER_HOUR];

/// Reconstruct direct export in m² per metre of field width. Partition::connected
/// counts surviving runon first, then net local excess. Keep the incoming
/// shape through partial absorption. QINF supplies a reduction, no travel clock.
fn direct_delivery(
    incoming: &mut Delivery,
    flow: &Flow,
    length: f64,
    rows: &[Row],
    duration: f32,
    connected: bool,
) {
    let mut weights = [0.; N * PER_HOUR];
    for pair in rows.windows(2) {
        Clock::Elapsed(0.).deposit(
            &mut weights,
            pair[0].time,
            pair[1].time.min(duration),
            f64::from(pair[1].excess - pair[0].excess),
        );
    }
    for (h, bins) in incoming.chunks_exact_mut(PER_HOUR).enumerate() {
        let local = &weights[h * PER_HOUR..(h + 1) * PER_HOUR];
        let generated = local.iter().sum::<f64>();
        let entering = bins.iter().sum::<f64>();
        let total = flow.direct[h] * length;
        // Partition::connected may draw extra water from the rest of
        // the wet hour. Only the preferred local contribution has the
        // GRNA clock. An isolated plane already scaled its excess by QINF.
        let resolved = if connected {
            flow.excess[h].min(generated)
        } else if generated > 0. {
            flow.excess[h]
        } else {
            0.
        } * length;
        let resolved = resolved.min(total);
        let surviving = entering.min(total - resolved);
        // Melt, soil debits and equivalent-plane surplus without GRNA
        // support are known only by hour. Do not borrow the rain clock.
        let uniform = (total - resolved - surviving) / PER_HOUR as f64;
        for (v, &source) in bins.iter_mut().zip(local) {
            let runon = if entering > 0. {
                *v / entering * surviving
            } else {
                0.
            };
            let excess = if generated > 0. {
                source / generated * resolved
            } else {
                0.
            };
            *v = runon + excess + uniform;
        }
    }
}

/// Each wet hour sums to one. Upstream saturation return was already
/// accepted by the receiver's soil balance. Only add terminal toe return.
pub(super) fn outlet_shares(days: &[super::Daily], planes: &[SlopeOfe]) -> Delivery {
    let mut values = [0.; N * PER_HOUR];
    for (day, plane) in days.iter().zip(planes) {
        // DISAG compresses melt hours. Its fitted times are not local times.
        let rows = if day.melt || day.irrigation > 0. {
            &[][..]
        } else {
            &day.rows
        };
        direct_delivery(
            &mut values,
            day.flow.as_ref().unwrap(),
            f64::from(plane.slplen as f32),
            rows,
            day.storm_duration,
            day.upstream > 0.,
        );
    }
    let flow = days.last().unwrap().flow.as_ref().unwrap();
    let length = f64::from(planes.last().unwrap().slplen as f32);
    terminal_shares(values, flow, length)
}

fn terminal_shares(mut values: Delivery, flow: &Flow, length: f64) -> Delivery {
    for (h, bins) in values.chunks_exact_mut(PER_HOUR).enumerate() {
        if flow.water[h] > 0. {
            let returned = (flow.water[h] - flow.direct[h]) / PER_HOUR as f64;
            for v in bins {
                *v = (*v / length + returned) / flow.water[h];
            }
        }
    }
    values
}

impl Flow {
    pub fn interval(&self, h: usize) -> Minute {
        Minute {
            direct: self.direct[h],
            rain: self.rain[h],
            excess: self.excess[h],
        }
    }
    pub fn peak(&self) -> f32 {
        (self.water.iter().copied().fold(0., f64::max) / HOUR) as f32
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn subnormal_front_survives_real_output_rounding() {
        let half = f64::from(f32::from_bits(1)) / 2.;
        for x in [
            half.next_down(),
            half,
            half.next_up(),
            7.492380378515803e-46,
        ] {
            let mut p = Partition::default();
            p.direct[0] = x;
            let flow = p.finish([0.; 24], x as f32).unwrap();
            assert_eq!(flow.water[0], x);
        }
        assert!(check_total([0.; 24], f32::from_bits(1)).is_err());
    }

    // openWEPP ce22bcd cascade.rs and D10B partial-bin, dry-front and
    // nineteen-OFE fixtures. Shift the pulse to start 30 s into a
    // reporting minute. Include toe return independently of direct input.
    #[test]
    fn nineteen_width_changes_and_partial_minute() {
        for cells in [1, CELLS] {
            unequal_widths(cells, false);
            unequal_widths(cells, true);
        }
    }

    fn unequal_widths(cells: usize, steep: bool) {
        let mut arrivals = vec![Arrival {
            at_s: 85770.,
            direct_m3: 0.75,
            return_m3: 0.25,
        }];
        let mut stored = 0.;
        let mut steps = 0;
        for i in 0..19 {
            let area = if i % 2 == 0 { 10. } else { 4. };
            let before = arrivals.iter().map(|x| x.volume()).sum::<f64>();
            let (day, _, _, _) = Timed::solve(
                Wave::new(cells),
                Plane {
                    length: 1.,
                    // At fixed friction, quadrupling slope doubles alpha.
                    alpha: if steep && i % 2 == 1 { 2. } else { 1. },
                    ..impermeable()
                },
                0.,
                0.,
                &[],
                0.,
                area,
                Arrival::default(),
                &arrivals,
            );
            steps += day.history.steps.len();
            assert_eq!(
                day.history.intake,
                arrivals
                    .iter()
                    .copied()
                    .filter(|a| a.at_s < 86400.)
                    .collect::<Vec<_>>()
            );
            assert!(day.history.steps.iter().all(|s| s.start >= 85770.));
            assert_eq!(day.accepted_m3 + day.transit.volume(), before);
            stored += day.closing.mean().mobile_m * area + day.transit.volume();
            arrivals = day.departures;
            let leaving = arrivals.iter().map(|x| x.volume()).sum::<f64>();
            assert!(
                (1. - stored - leaving).abs() <= ((1 + steps) * cells * 16) as f64 * f64::EPSILON
            );
        }
        assert!(!arrivals.is_empty());
    }
    #[test]
    fn disjoint_bursts_survive_partial_runon_and_mix_with_hourly_return_once() {
        // Constant 120 s excess straddling a bin, then a separate 60 s
        // excess in the last bin. QINF leaves half the generated depth.
        let rows =
            [(540., 0.), (660., 0.002), (3480., 0.002), (3540., 0.004)].map(|(time, excess)| Row {
                time,
                excess,
                ..Row::default()
            });
        let mut donor = Partition::default();
        donor.direct[0] = 0.002;
        donor.excess = donor.direct;
        let mut bins = [0.; N * PER_HOUR];
        direct_delivery(
            &mut bins,
            &donor.finish([0.; N], 0.002).unwrap(),
            20.,
            &rows,
            3540.,
            false,
        );
        // A 10 m dry receiver absorbs half the 0.04 m² per metre.
        let mut receiver = Partition::default();
        receiver.direct[0] = 0.002;
        let mut returns = [0.; N];
        returns[..2].fill(0.001);
        let flow = receiver.finish(returns, 0.004).unwrap();
        direct_delivery(&mut bins, &flow, 10., &[], 0., true);
        let shares = terminal_shares(bins, &flow, 10.);
        for (i, direct) in [0.005, 0.005, 0., 0., 0., 0.010].into_iter().enumerate() {
            assert!((bins[i] - direct).abs() <= f64::EPSILON);
            let expected = (direct + 0.010 / 6.) / 0.030;
            assert!((shares[i] - expected).abs() <= f64::from(f32::EPSILON));
            assert_eq!(shares[6 + i], 1. / 6.);
        }
        assert!(shares[12..].iter().all(|&v| v == 0.));
    }

    #[test]
    fn connected_export_with_subhourly_timing_is_bounded_by_excess() {
        // A 1 m receiver gets 1/256 m of runon in the last bin and 1/64 m
        // of net local water. The connected solve exports 3/256 m and
        // retains 1/128 m. Only the resolved part of the 1/128 m local export
        // has subhourly timing. Keep the rest on hourly support.
        let runon = 1. / 256.;
        let local = 1. / 128.;
        let mut incoming = [0.; N];
        incoming[0] = runon;
        let bound = local as f32;
        for observed in [0., f32::EPSILON, bound.next_down(), bound, bound.next_up()] {
            let mut receiver = Partition::default();
            receiver.rain[0] = 2. * local;
            let rows = [
                Row::default(),
                Row {
                    time: 600.,
                    excess: observed,
                    ..Row::default()
                },
                Row {
                    time: 3600.,
                    excess: observed,
                    ..Row::default()
                },
            ];
            let flow = receiver
                .connected(
                    &rows,
                    3600.,
                    Clock::Elapsed(0.),
                    incoming,
                    [0.; N],
                    0.,
                    bound,
                    (local + runon) as f32,
                )
                .unwrap()
                .finish([0.; N], (local + runon) as f32)
                .unwrap();
            let mut bins = [0.; N * PER_HOUR];
            bins[5] = runon;
            direct_delivery(&mut bins, &flow, 1., &rows, 3600., true);
            // Subtract the uniform background to isolate each timed source.
            let error = PER_HOUR as f64 * f64::EPSILON * (local + runon);
            assert!((bins[0] - bins[1] - f64::from(observed).min(local)).abs() <= error);
            assert!((bins[5] - bins[1] - runon).abs() <= error);
            assert!((bins.iter().sum::<f64>() - local - runon).abs() <= error);
        }
    }

    #[test]
    fn delivery_at_a_clock_edge_never_repeats_the_previous_interval() {
        for edge in [600_f32, 3600.] {
            for end in [edge.next_down(), edge, edge.next_up()] {
                let mut bins = [0.; N * PER_HOUR];
                let start = edge - 60.;
                Clock::Elapsed(0.).deposit(&mut bins, start, end, f64::from(end - start));
                let after = (edge / 600.) as usize;
                assert_eq!(bins[after], f64::from((end - edge).max(0.)));
                assert_eq!(bins.iter().sum::<f64>(), f64::from(end - start));
            }
        }
    }

    #[test]
    fn timed_daily_buffers_can_be_dropped_during_ponding() {
        // Same minute endpoints, including 30 dry minutes. Compare to one
        // solve without a day boundary, with fixed soil and no interception.
        for (suction, depression) in [(0.01, 0.), (0., 0.), (0., 0.001), (0.01, 0.001)] {
            let p = Plane {
                percolation: 0.,
                ks: 1e-6,
                suction,
                depression,
                length: 1.,
                alpha: 1.,
            };
            let solve = |state, start, n| {
                let shape: Vec<_> = (1..=n).map(|i| (i as f32 * 60., 0.08 / 3600.)).collect();
                Timed::solve(
                    state,
                    p,
                    2.,
                    start,
                    &shape,
                    0.08 * (n as f32 / 60.),
                    1.,
                    Arrival::default(),
                    &[],
                )
            };
            let (whole, rows, storm, q) = solve(Wave::default(), 0., 60);
            let (first, left, a, qa) = solve(Wave::default(), 84600., 30);
            let (second, right, b, qb) = solve(first.closing, 0., 30);
            assert_eq!(second.closing, whole.closing);
            assert_eq!(whole.closing, Wave::default());
            // Allow four REAL roundings for each cumulative comparison.
            let check =
                |x: f32, y: f32| assert!((x - y).abs() <= 4. * f32::EPSILON * 0.08, "{x} vs {y}");
            check(a + b, storm);
            check(qa + qb, q);
            let midnight = left.last().unwrap();
            assert_eq!(midnight.time, 86400.);
            assert_eq!(right[1].time, 60.);
            assert_eq!(rows.len(), 30 + right.len());
            for (full, split) in rows[30..].iter().zip(right.iter()) {
                assert_eq!(full.time, 1800. + split.time);
                check(full.excess, midnight.excess + split.excess);
                check(
                    full.infiltration,
                    midnight.infiltration + split.infiltration,
                );
                check(full.liquid, midnight.liquid + split.liquid);
            }
            check(
                whole.partition.soil.iter().sum(),
                first.partition.soil[23] + second.partition.soil[0],
            );
        }
    }

    fn impermeable() -> Plane {
        Plane {
            ks: 0.,
            percolation: 0.,
            suction: 0.,
            depression: 0.,
            length: 20.,
            alpha: 1.,
        }
    }

    #[test]
    fn sparse_history_keeps_absorbed_arrivals_and_solute_withdrawals() {
        let incoming = Arrival {
            at_s: 180.,
            direct_m3: 0.01,
            return_m3: 0.02,
        };
        let plane = Plane {
            ks: 1.,
            ..impermeable()
        };
        let mut hours = 0;
        for track in [false, true] {
            let mut surface = Wave::new(1);
            surface.track_runon = track;
            let (day, _, _, _) = Timed::coupled(
                surface,
                plane,
                1.,
                Forcing::Rain(0., &[(600., 1e-5)]),
                0.006,
                10.,
                Arrival::default(),
                &[incoming],
                Recording::Sparse,
                Some(&mut |_, _| {
                    hours += 1;
                    Ok(1.)
                }),
            )
            .unwrap();
            assert!(day.history.water_steps > 2);
            assert_eq!(day.history.intake, [incoming]);
            assert!(day.history.steps.iter().any(|s| s.start == incoming.at_s));
            // The remaining clean supply wets the first strip until the
            // hour ends. Only the dissolved replay needs every withdrawal.
            assert_eq!(day.history.steps.len(), if track { 60 } else { 2 });
            assert_eq!(day.partition.direct, [0.; 24]);
            assert!((day.partition.soil[0] - 0.009).abs() <= 0.009 * f32::EPSILON);
        }
        assert_eq!(hours, 48);
    }

    #[test]
    fn recording_cannot_change_coupled_water_or_drop_settling() {
        // One cell fills then drains as room opens in the second hour.
        // Further rain infiltrates without movement.
        let run = |recording, track| {
            let mut surface = Wave::new(1);
            surface.track_runon = track;
            let mut supply = vec![];
            let day = Timed::coupled(
                surface,
                Plane {
                    ks: 1.,
                    depression: 0.001,
                    ..impermeable()
                },
                0.,
                Forcing::Rain(0., &[(120., 0.), (240., 1e-4), (4200., 0.), (4800., 1e-5)]),
                0.018,
                10.,
                Arrival::default(),
                &[Arrival {
                    at_s: 4500.,
                    return_m3: 0.01,
                    direct_m3: 0.02,
                }],
                recording,
                Some(&mut |_, entry| {
                    supply.push(entry);
                    Ok(1.)
                }),
            )
            .unwrap()
            .0;
            (day, supply)
        };
        for track in [false, true] {
            let (a, supply) = run(Recording::Full, track);
            let (b, other) = run(Recording::Sparse, track);
            assert_eq!(supply, other);
            assert_eq!(supply.len(), 24);
            assert_eq!(a.closing, b.closing);
            assert_eq!(a.history.intake, b.history.intake);
            assert_eq!(a.partition.direct, b.partition.direct);
            assert!(!a.departures.is_empty());
            assert_eq!(a.departures, b.departures);
            assert_eq!(a.history.water_steps, b.history.water_steps);
            let full = &a.history.steps;
            let sparse = &b.history.steps;
            assert_eq!(full.len(), a.history.water_steps);
            assert_eq!(
                full.iter().next().unwrap().start,
                sparse.iter().next().unwrap().start
            );
            assert!(
                sparse
                    .iter()
                    .any(|s| s.start == HOUR && s.strips[0].mobile == 0.)
            );
            assert!(sparse.iter().any(|s| s.start == 4500.));
            for s in full.iter() {
                if s.strips[0].mobile > 0.
                    || s.mixing
                        .as_ref()
                        .is_some_and(|m| m[0] != Default::default())
                {
                    assert!(sparse.iter().any(|r| r.start == s.start && r.end == s.end));
                }
            }
            if !track {
                assert!(sparse.len() < full.len());
            }
        }
    }

    #[test]
    fn intercepted_minutes_keep_reports_arrivals_and_hourly_room() {
        let run = |recording| {
            let mut hours = Vec::new();
            let (day, rows, _, _) = Timed::coupled(
                Wave::new(2),
                Plane {
                    ks: 1.,
                    ..impermeable()
                },
                0.,
                Forcing::Rain(0., &[(7200., 1e-5)]),
                0.,
                10.,
                Arrival::default(),
                &[Arrival {
                    at_s: 3599.,
                    return_m3: 0.01,
                    direct_m3: 0.,
                }],
                recording,
                Some(&mut |hour, entry| {
                    hours.push((hour, entry));
                    Ok(1.)
                }),
            )
            .unwrap();
            (day, hours, rows)
        };
        let (a, hours, rows) = run(Recording::Full);
        let (b, other, reports) = run(Recording::Sparse);
        assert!(a.history.water_steps > b.history.water_steps);
        assert_eq!(b.history.steps.iter().next().unwrap().start, 0.);
        assert_eq!(a.history.intake, b.history.intake);
        assert_eq!(a.departures, b.departures);
        assert_eq!(a.closing, b.closing);
        assert_eq!(hours, other);
        assert_eq!(hours.len(), 24);
        assert_eq!(hours[0].1, 0.);
        assert!(hours[1].1 > 0.);
        assert_eq!(rows.len(), reports.len());
        for (x, y) in rows.iter().zip(&reports) {
            assert_eq!(
                (x.time, x.liquid, x.infiltration, x.ponding_periods),
                (y.time, y.liquid, y.infiltration, y.ponding_periods)
            );
        }
    }

    #[test]
    fn mr08_impermeable_plane() {
        let depth = 0.080_f32 / 60.;
        let wet = Timed::solve(
            Wave::default(),
            impermeable(),
            0.,
            86340.,
            &[(60., depth / 60.)],
            depth,
            1.,
            Arrival::default(),
            &[],
        )
        .0;
        let h = f64::from(depth);
        let dry_minute = h.powf(1.5) * 60. / 20.;
        let tol = 24. * CELLS as f64 * f64::EPSILON * h;
        assert!((wet.partition.direct[23] - dry_minute / 2.5).abs() < tol);
        assert!((wet.closing.mean().mobile_m - h + dry_minute / 2.5).abs() < tol);
        let dry = Timed::solve(
            wet.closing,
            impermeable(),
            0.,
            0.,
            &[],
            0.,
            1.,
            Arrival::default(),
            &[],
        )
        .0;
        let first: f64 = dry
            .departures
            .iter()
            .take_while(|x| x.at_s <= 60.)
            .map(|x| x.direct_m3)
            .sum();
        assert!((first - dry_minute).abs() < tol);
        assert!(dry.partition.direct[0] > first);
        assert!(dry.closing.mean().mobile_m > 0.); // asymptotic impermeable tail
    }

    #[test]
    fn mr08_releases_across_reports_and_overlapping_recession() {
        // Use binary-exact source depths so both schedules get identical
        // inputs. Start 60 s before the report and add a second burst 60 s after.
        let rate = 2_f32.powi(-15);
        for end in [59_f32, 60., 61.] {
            let solve = |opening, start, shape: &[(f32, f32)], wet| {
                Timed::solve(
                    opening,
                    impermeable(),
                    0.,
                    start,
                    shape,
                    wet * rate,
                    1.,
                    Arrival::default(),
                    &[],
                )
                .0
            };
            let full = solve(
                Wave::default(),
                0.,
                &[(end, rate), (120., 0.), (180., rate)],
                end + 60.,
            );
            let left = solve(
                Wave::default(),
                86340.,
                &[(end.min(60.), rate)],
                end.min(60.),
            );
            let mut after = vec![];
            if end > 60. {
                after.push((end - 60., rate));
            }
            after.extend([(60., 0.), (120., rate)]);
            let right = solve(left.closing, 0., &after, end.max(60.));
            // Compare to the same elapsed time in the full run (one
            // extra minute at the end of the split calendar).
            let mut first = full.departures.iter();
            for a in &left.departures {
                let b = first.next().unwrap();
                assert_eq!(a.direct_m3, b.direct_m3);
                assert_eq!(a.at_s, 86340. + b.at_s);
            }
            for a in right.departures.iter().take_while(|a| a.at_s <= 86340.) {
                let b = first.next().unwrap();
                assert_eq!(a.direct_m3, b.direct_m3);
                assert!((a.at_s + 60. - b.at_s).abs() <= 2. * f64::EPSILON * b.at_s);
            }
            assert!(first.next().is_none());
        }
    }

    #[test]
    fn mr08_receiver_matches_uninterrupted_drainage() {
        use super::super::precipitation::EventState;
        // Direct runon arrives one second before, at and after the
        // report. Saturation return crosses the same face at midnight.
        let area = 40.;
        let plane = Plane {
            length: 10.,
            ks: 1e-6,
            depression: 0.001,
            ..impermeable()
        };
        let solve = |state: EventState, arrivals: &[Arrival]| {
            Timed::solve(
                state.surface,
                plane,
                2.,
                0.,
                &[],
                0.,
                area,
                state.transit,
                arrivals,
            )
            .0
        };
        let arrivals = [HOUR - 1., HOUR, HOUR + 1.].map(|at_s| Arrival {
            at_s,
            direct_m3: 0.1,
            return_m3: if at_s == HOUR { 0.1 } else { 0. },
        });
        let whole = solve(EventState::new(2), &arrivals);
        let mut state = EventState::new(2);
        let shifted = arrivals.map(|a| Arrival {
            at_s: a.at_s + 24. * HOUR - HOUR,
            ..a
        });
        let left = solve(state.clone(), &shifted[..2]);
        state.surface = left.closing;
        state.transit = left.transit;
        assert_eq!(state.transit.volume(), 0.2);
        assert!(state.surface.mean().mobile_m > 0.);
        let snapshot = state.clone();
        state.report(1, &mut std::io::sink()).unwrap();
        assert_eq!(snapshot, state);
        let right = solve(
            state,
            &[Arrival {
                at_s: 1.,
                ..arrivals[2]
            }],
        );
        assert_eq!(whole.accepted_m3, left.accepted_m3 + right.accepted_m3);
        assert_eq!(whole.closing, right.closing);
        assert!(!right.closing.active() && right.transit.volume() == 0.);
        assert!(left.departures.is_empty());
        assert!(!right.departures.is_empty());
        assert_eq!(whole.departures.len(), right.departures.len());
        for (a, b) in whole.departures.iter().zip(&right.departures) {
            assert_eq!(a.direct_m3, b.direct_m3);
            assert!((a.at_s - (HOUR + b.at_s)).abs() <= 2. * f64::EPSILON * a.at_s);
        }
        // Each hourly soil bin is independently rounded to REAL.
        let soil = |day: &Timed| {
            day.partition
                .soil
                .iter()
                .copied()
                .map(f64::from)
                .sum::<f64>()
        };
        let split = f64::from(left.partition.soil[23]) + soil(&right);
        assert!((split - soil(&whole)).abs() <= 2. * f64::from(f32::EPSILON) * split);
        let q = right.partition.direct.iter().sum::<f64>();
        assert!(
            ((split + q) * area - whole.accepted_m3).abs()
                <= 2. * f64::from(f32::EPSILON) * whole.accepted_m3
        );
    }

    #[test]
    fn mr08_runon_shares_capacity_only_after_arrival() {
        // A 2 mm departure over 20 x 10 m enters a dry 10 x 4 m plane.
        // Both components cross at 24:00. No hydraulic length between
        // adjacent faces, and neither may enter the last hour backwards.
        let volume = 0.002 * 20. * 10.;
        let area = 10. * 4.;
        let arrival = Arrival {
            at_s: 86400.,
            direct_m3: volume * 0.75,
            return_m3: volume * 0.25,
        };
        for ks in [0., 1e-6, 1.] {
            let p = Plane {
                length: 10.,
                ks,
                ..impermeable()
            };
            let solve = |transit, arrivals: &[Arrival]| {
                Timed::solve(Wave::default(), p, 2., 0., &[], 0., area, transit, arrivals).0
            };
            let wet = solve(Arrival::default(), &[arrival]);
            assert_eq!(wet.accepted_m3, 0.);
            assert_eq!(wet.transit.volume(), volume);
            assert_eq!(wet.partition.direct, [0.; 24]);
            let dry = solve(wet.transit, &[]);
            assert_eq!(dry.accepted_m3, volume);
            assert_eq!(dry.transit.volume(), 0.);
            assert_eq!(dry.partition.rain, [0.; 24]);
            let entry = dry
                .partition
                .soil
                .iter()
                .copied()
                .map(f64::from)
                .sum::<f64>();
            let export = dry.partition.direct.iter().sum::<f64>();
            let after = dry.closing.mean().mobile_m;
            assert!(
                ((entry + export + after) * area - volume).abs()
                    <= 24. * f64::from(f32::EPSILON) * volume
            );
            if ks == 0. {
                assert_eq!(entry, 0.);
                assert!(export > 0.);
            } else if ks == 1. {
                assert_eq!(export + after, 0.);
            } else {
                assert!(entry > 0. && export > 0.);
            }
            let late = solve(
                Arrival::default(),
                &[Arrival {
                    at_s: 23. * HOUR,
                    ..arrival
                }],
            );
            assert_eq!(late.partition.direct[..23], [0.; 23]);
            assert_eq!(late.partition.soil[..23], [0.; 23]);
        }
    }

    fn dry() -> Partition {
        Partition::new(&[], &[], 0., 0., 0., 0., Clock::Elapsed(0.)).unwrap()
    }

    #[test]
    fn runon_retained_in_its_arrival_hours_is_not_local_rain() {
        let mut incoming = [0.; N];
        incoming[4] = 0.015625;
        incoming[19] = 0.046875;
        for runoff in [0., 0.03125, 0.0625] {
            let p = dry()
                .connected(
                    &[],
                    0.,
                    Clock::Elapsed(0.),
                    incoming,
                    [0.; N],
                    0.,
                    0.0625 - runoff,
                    runoff,
                )
                .unwrap();
            for (i, amount) in incoming.into_iter().enumerate() {
                assert_eq!(p.direct[i], amount * f64::from(runoff) / 0.0625);
                assert_eq!(p.direct[i] + f64::from(p.soil[i]), amount);
            }
            let flow = p.finish([0.; N], runoff).unwrap();
            assert_eq!(flow.excess, [0.; N]);
            assert_eq!(flow.rain, [0.; N]);
        }
        assert_eq!(dry().finish([0.; N], 0.).unwrap().peak(), 0.);
    }

    #[test]
    fn negative_fin_uses_the_funding_hours_only_once() {
        let mut returns = [0.; N];
        returns[20] = 0.03125;
        let p = dry()
            .connected(
                &[],
                0.,
                Clock::Elapsed(0.),
                [0.; N],
                returns,
                0.03125,
                -0.03125,
                0.03125,
            )
            .unwrap();
        assert_eq!(p.soil, [0.; N]);
        let flow = p.finish([0.; N], 0.03125).unwrap();
        assert_eq!(flow.water, returns);
        assert_eq!(flow.excess, [0.; N]);
    }

    #[test]
    fn concurrent_sources() {
        let mut a = [0.; N];
        let mut b = [0.; N];
        a[4] = 0.015625;
        b[6] = 0.015625;
        let make = || Partition {
            direct: a,
            excess: a,
            soil: [0.; N],
            rain: a,
        };
        assert_eq!(make().finish(b, 0.03125).unwrap().peak(), 0.015625 / 3600.);
        b.swap(4, 6);
        assert_eq!(make().finish(b, 0.03125).unwrap().peak(), 0.03125 / 3600.);
        assert!(make().finish(b, 0.015625).is_err());
    }

    #[test]
    fn uniform_return_preserves_a_day() {
        let returns = [0.001; N];
        let rate = Partition {
            direct: [0.; N],
            excess: [0.; N],
            soil: [0.; N],
            rain: [0.; N],
        }
        .finish(returns, 0.024)
        .unwrap()
        .peak();
        assert!((0.024 / rate - 86400.).abs() <= 86400. * f32::EPSILON);
    }

    #[test]
    fn support_around_hour_boundary() {
        let h = 3600_f32;
        for t in [h.next_down(), h, h.next_up()] {
            let mut bins = [0.; N];
            Clock::Elapsed(0.).deposit(&mut bins, 0., t, t.into());
            assert_eq!(bins[0], f64::from(t.min(h)));
            assert_eq!(bins[1], f64::from((t - h).max(0.)));
        }
    }
    #[test]
    fn timed_storm_straddles_an_hour_and_leaves_a_dry_gap() {
        // 3,600 s at 2 mm/h from 19:30, then a dry hour and 1 mm by 22:00.
        let rate = 0.002 / HOUR as f32;
        let shape = [(3600., rate), (7200., 0.), (9000., rate)];
        let rain =
            Partition::new(&[], &shape, 9000., 0., 0.003, 0., Clock::Elapsed(70200.)).unwrap();
        for (hour, depth) in rain.soil.into_iter().enumerate() {
            let expected = if (19..=21).contains(&hour) { 0.001 } else { 0. };
            assert!((depth - expected).abs() <= f32::EPSILON * expected);
        }
    }

    #[test]
    fn grna_recession_credits_soil_and_retains_both_sources() {
        let rows = [
            Row::default(),
            Row {
                time: 3600.,
                liquid: 0.01,
                excess: 0.,
                ..Row::default()
            },
            Row {
                time: 5400.,
                liquid: 0.03,
                excess: 0.02,
                ..Row::default()
            },
        ];
        let p = Partition::new(&rows, &[], 5400., 0., 0.02, 0.01, Clock::Elapsed(0.)).unwrap();
        assert_eq!(p.direct[1], 0.01_f32 as f64);
        assert_eq!(p.direct[0], 0.);
        for i in 0..2 {
            assert!((p.soil[i] - 0.01).abs() <= 0.01 * f32::EPSILON);
        }
        assert_eq!(p.soil[2..].iter().sum::<f32>(), 0.);
    }

    #[test]
    fn melt_clock_preserves_gaps_and_const_endpoint_roundoff() {
        let mut melt = [0.; N];
        melt[17] = 0.006;
        melt[19] = 0.006;
        let shape = [(7200_f32.next_up(), 0.012 / 7200.)];
        let p = Partition::new(&[], &shape, 7200., 0.002, 0.01, 0., Clock::Melt(&melt)).unwrap();
        assert_eq!(p.soil[18], 0.);
        assert!((p.soil[17] - 0.004).abs() < 0.01 * f32::EPSILON);
        assert!((p.soil[19] - 0.006).abs() < 0.01 * f32::EPSILON);
    }

    #[test]
    fn carry_without_a_storm_keeps_its_existing_schedule() {
        let depth = 8.731149e-10;
        let p = Partition::new(&[], &[], 0., -depth, depth, 0., Clock::Elapsed(0.)).unwrap();
        assert_eq!(p.soil, [depth / 24.; N]);
        assert!(Partition::new(&[], &[], 0., 0., depth, 0., Clock::Elapsed(0.)).is_err());
    }
}

#[test]
fn furrow_overlaps_midnight() {
    use super::furrow::{Event, Recession};
    for arrival in [82799., 82800., 82801., 84600., 86400., 86401.] {
        let event = Event {
            applied: 0.010,
            arrival,
            supply_seconds: 7200.,
            runoff: 0.006,
            duration: 3600.,
            ..Default::default()
        };
        let mut state = Recession::default();
        let today = state.advance(1, 79200., event).unwrap();
        let p = Partition::furrow(79200., 7200., 0.004, &today).unwrap();
        let expected =
            f64::from(event.runoff) * f64::from((86400. - arrival).clamp(0., 3600.)) / 3600.;
        let tol = (today.len() + 8) as f64 * f64::EPSILON * f64::from(event.applied);
        assert!((p.direct.iter().sum::<f64>() - expected).abs() <= tol);
        assert!((state.depth() + expected - f64::from(event.runoff)).abs() <= tol);
        let tomorrow = state.advance(2, 0., Event::default()).unwrap();
        let q = Partition::furrow(0., 0., 0., &tomorrow).unwrap();
        assert_eq!(q.soil, [0.; 24]);
        assert!((q.direct.iter().sum::<f64>() + expected - f64::from(event.runoff)).abs() <= tol);
        if arrival == 84600. {
            assert_eq!(tomorrow[0].outlet, f64::from(event.runoff) / 60.);
            assert_eq!(tomorrow.last().unwrap().end, 1800.);
        }
        assert_eq!(state.depth(), 0.);
        assert!(state.advance(3, 0., Event::default()).unwrap().is_empty());
    }
}
