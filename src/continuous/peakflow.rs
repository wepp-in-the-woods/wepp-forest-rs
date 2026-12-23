//! Reporting-only P6b from peakflow-adaptive-32 (7ac2966). One rainfed
//! OFE, one calendar day, empty initial routing storage. The existing
//! soil balance has already determined supply. Exclude hourly toe return.
//! See docs/work-packages/20261217_peakflow_suite/methods.md.
use super::{Daily, erosion, hourly::HOUR, wave::CELLS};
use crate::event::{self, Row};
use openwepp_input_contract::parsers::soil::SoilOfe;

const MINUTE: f64 = 60.;
const HOUR_MIN: usize = 60;
const DAY_MIN: usize = 24 * HOUR_MIN;
const DAY: f64 = 24. * HOUR;
const WINDOW_MIN: usize = 5;
const WINDOW: f64 = WINDOW_MIN as f64 * MINUTE;
const WATER_WEIGHT: f64 = 9810.; // N/m³, same convention as erosion::solve
// openWEPP ce22bcd, ofe_routing/kinematic_wave.rs, CFL_TARGET.
const COURANT: f64 = 0.9;
type Depths = [f64; CELLS];

#[derive(Clone, Copy, Default, Debug)]
pub(super) struct Peak {
    depth_m: f64,
    start_s: f64,
}

impl Peak {
    pub fn mm_h(self) -> f64 {
        self.depth_m * (1000. * HOUR / WINDOW)
    }

    pub fn discharge(self, area_m2: f64) -> f64 {
        self.depth_m * area_m2 / WINDOW
    }

    pub fn start(self) -> Option<f64> {
        (self.depth_m > 0.).then_some(self.start_s)
    }
}

/// Reconstruct the within-hour shape only. The final hourly allocation
/// after QINF is authoritative, including hours with no remaining excess.
/// Mirrors tools/subhourly/clock.rs::intervals at one minute.
fn reconstruct(rows: &[Row], duration_s: f32, totals: &[f64; 24]) -> Option<[f64; DAY_MIN]> {
    let mut excess = [0.; DAY_MIN];
    for pair in rows.windows(2) {
        let (a, b) = (pair[0], pair[1]);
        let start = f64::from(a.time);
        let end = f64::from(b.time.min(duration_s));
        if end <= start {
            continue;
        }
        for (i, value) in excess
            .iter_mut()
            .enumerate()
            .skip((start / MINUTE) as usize)
        {
            let left = i as f64 * MINUTE;
            if left >= end {
                break;
            }
            let share = (end.min(left + MINUTE) - start.max(left)) / (end - start);
            *value += share * f64::from((b.excess - a.excess).max(0.));
        }
    }
    for (minutes, &target) in excess.chunks_exact_mut(HOUR_MIN).zip(totals) {
        let sum = minutes.iter().sum::<f64>();
        if sum > 0. {
            for depth in minutes {
                *depth *= target / sum;
            }
        } else if target > 0. {
            return None;
        }
    }
    Some(excess)
}

pub(super) fn estimate(day: &Daily, length_m: f64, soil: &SoilOfe, active: bool) -> Option<Peak> {
    let flow = day.flow.as_ref()?;
    if day.contour.is_some() {
        return None;
    }
    if flow.excess.iter().all(|&v| v == 0.) {
        // No local source. A receding native wave from another day isn't
        // representable by the empty initial state.
        return if day.melt && day.q > 0.
            || day
                .history
                .as_ref()
                .is_some_and(|h| h.steps.iter().any(|s| s.strips.last().unwrap().out > 0.))
        {
            None
        } else {
            Some(Peak::default())
        };
    }
    let excess = if let Some(history) = &day.history {
        // Timed::solve splits at minute boundaries. Preserve local spill
        // before routing. Feeding the outlet back would route it twice.
        let mut depths = [0.; DAY_MIN];
        for step in history.steps.iter() {
            let i = (step.start / MINUTE) as usize;
            *depths.get_mut(i)? +=
                step.strips.iter().map(|s| s.spill).sum::<f64>() / step.strips.len() as f64;
        }
        depths
    } else {
        if !active || day.melt {
            return None;
        }
        reconstruct(&day.rows, day.storm_duration, &flow.excess)?
    };
    let plane = Plane {
        alpha: event::alpha(&day.surface).into(),
        length_m,
        slope: day.surface.slope.into(),
        critical_pa: soil.shcrit * erosion::factors(day, soil).ok()?.tcadjf,
    };
    let (fluxes, _) = plane.route(&excess, &flow.rain)?;
    Some(rolling(&fluxes))
}

struct Plane {
    alpha: f64,
    length_m: f64,
    slope: f64,
    critical_pa: f64,
}

struct Flux {
    start_s: f64,
    end_s: f64,
    depth_m: f64,
}

impl Plane {
    fn speed(&self, depth: f64) -> f64 {
        // Characteristic celerity dq/dh for q = alpha h^(3/2).
        1.5 * self.alpha * depth.sqrt()
    }

    fn critical(&self, depth: f64) -> bool {
        depth > 0. && WATER_WEIGHT * depth * self.slope >= self.critical_pa
    }

    fn width(&self, peak: f64, supply: &[f64]) -> usize {
        // Refine mixed wet/dry windows, possible critical sheet shear
        // and waves that can traverse the plane in the reporting window.
        let bound = peak + supply.iter().sum::<f64>();
        let pulse = supply.iter().any(|&x| x > 0.) && supply.contains(&0.);
        if pulse || self.critical(bound) || self.speed(bound) * WINDOW >= self.length_m {
            1
        } else {
            WINDOW_MIN
        }
    }

    // Positive upwind face transfers, same volume for donor and receiver.
    fn euler(&self, mut h: Depths, rate: f64, dt: f64) -> (Depths, f64) {
        let dx = self.length_m / CELLS as f64;
        let mut incoming = 0.;
        for depth in &mut h {
            let outgoing = self.alpha * *depth * depth.sqrt();
            *depth += dt * ((incoming - outgoing) / dx + rate);
            incoming = outgoing;
        }
        (h, incoming * dt / self.length_m)
    }

    fn route(&self, excess: &[f64; DAY_MIN], rain: &[f64; 24]) -> Option<(Vec<Flux>, f64)> {
        if !(self.alpha > 0. && self.alpha.is_finite() && self.length_m > 0.) {
            return None;
        }
        let dx = self.length_m / CELLS as f64;
        let mut h = [0.; CELLS];
        let mut fluxes = Vec::new();
        let mut minute = 0;
        while minute < DAY_MIN {
            let peak = h.iter().copied().fold(0., f64::max);
            let dry_hour = minute.is_multiple_of(HOUR_MIN)
                && rain[minute / HOUR_MIN] == 0.
                && excess[minute..minute + HOUR_MIN].iter().all(|&x| x == 0.);
            // A subcritical dry recession can take longer steps when
            // characteristics travel less than a cell in five minutes.
            let (span, width) =
                if dry_hour && !self.critical(peak) && self.speed(peak) * WINDOW < dx {
                    (HOUR_MIN, HOUR_MIN)
                } else {
                    (
                        WINDOW_MIN,
                        self.width(peak, &excess[minute..minute + WINDOW_MIN]),
                    )
                };
            for i in (minute..minute + span).step_by(width) {
                let mut start_s = i as f64 * MINUTE;
                let end = (i + width) as f64 * MINUTE;
                let rate = excess[i..i + width].iter().sum::<f64>() / (end - start_s);
                while start_s < end {
                    let depth = h.iter().copied().fold(0., f64::max);
                    if depth == 0. && rate == 0. {
                        break;
                    }
                    let left = end - start_s;
                    // Even a dry start can accelerate during this interval.
                    let limit = COURANT * dx / self.speed(depth + rate * left);
                    let parts = (left / limit).ceil().max(1.);
                    let end_s = if parts == 1. {
                        end
                    } else {
                        start_s + left / parts
                    };
                    let dt = end_s - start_s;
                    if dt <= 0. {
                        return None;
                    }
                    // Heun integration of storage and outlet face flux.
                    let (predict, first) = self.euler(h, rate, dt);
                    let (next, last) = self.euler(predict, rate, dt);
                    for (depth, value) in h.iter_mut().zip(next) {
                        *depth = (value + *depth) / 2.;
                        if !depth.is_finite() || *depth < 0. {
                            return None;
                        }
                    }
                    let depth_m = (first + last) / 2.;
                    if depth_m > 0. {
                        fluxes.push(Flux {
                            start_s,
                            end_s,
                            depth_m,
                        });
                    }
                    start_s = end_s;
                }
            }
            minute += span;
        }
        Some((fluxes, h.iter().sum::<f64>() / CELLS as f64))
    }
}
/// A box integral is linear until one edge reaches a flux boundary.
/// Sweep both sets of knots in order. Each cursor visits each flux once.
fn rolling(fluxes: &[Flux]) -> Peak {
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

pub(super) fn write_cell(out: &mut impl std::io::Write, value: Option<f64>) -> std::io::Result<()> {
    write!(out, ",")?;
    if let Some(v) = value {
        write!(out, "{v}")?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn plane() -> Plane {
        Plane {
            alpha: 2.,
            length_m: 90.,
            slope: 0.2,
            critical_pa: 2.,
        }
    }

    #[test]
    fn shear_switch_and_onset() {
        let mut p = plane();
        let h = 0.001_f64;
        p.critical_pa = WATER_WEIGHT * h * p.slope;
        for (depth, width) in [(h.next_down(), WINDOW_MIN), (h, 1), (h.next_up(), 1)] {
            assert_eq!(p.width(depth, &[0.; WINDOW_MIN]), width);
        }
        assert_eq!(p.width(0., &[0., 0., 1e-6, 0., 0.]), 1);
    }

    #[test]
    fn reconstruct_respects_each_hour() {
        let rows = [
            Row {
                time: 3570.,
                ..Default::default()
            },
            Row {
                time: 3690.,
                excess: 0.004,
                ..Default::default()
            },
        ];
        let mut target = [0.; 24];
        target[..2].copy_from_slice(&[0.002, 0.003]);
        let minutes = reconstruct(&rows, 3690., &target).unwrap();
        assert_eq!(minutes[59], target[0]);
        assert!((minutes[60] + minutes[61] - target[1]).abs() <= target[1] * f64::EPSILON);
        assert_eq!(minutes[60], 2. * minutes[61]);
        assert!(reconstruct(&rows, 3600., &target).is_none());
    }

    #[test]
    fn rolling_crosses_clock_edges_and_keeps_first_tie() {
        let f = |start_s, end_s, depth_m| Flux {
            start_s,
            end_s,
            depth_m,
        };
        let peak = rolling(&[f(240., 360., 0.001), f(86399., 86400., 0.001)]);
        assert_eq!(peak.start(), Some(60.));
        assert_eq!(peak.mm_h(), 12.);
        assert_eq!(peak.discharge(300.), 0.001);
        assert_eq!(rolling(&[f(0., 3600., 1. / 128.)]).start(), Some(0.));
        assert_eq!(rolling(&[]).start(), None);
        assert_eq!(
            rolling(&[f(86399., DAY, 0.001)]).start(),
            Some(DAY - WINDOW)
        );
    }

    #[test]
    fn steady_plane_and_recession_conserve_water() {
        let p = plane();
        let mut input = [0.0006; DAY_MIN];
        let (steady, storage) = p.route(&input, &[0.036; 24]).unwrap();
        let rate = input[0] / MINUTE;
        let exact = (1..=CELLS)
            .map(|j| (rate * p.length_m * j as f64 / (CELLS as f64 * p.alpha)).powf(2. / 3.))
            .sum::<f64>()
            / CELLS as f64;
        let roundoff = steady.len() as f64 * f64::EPSILON;
        assert!((storage - exact).abs() <= roundoff * exact);
        assert!((rolling(&steady).depth_m - rate * WINDOW).abs() <= roundoff * rate * DAY);
        input[5..].fill(0.);
        let mut rain = [0.; 24];
        rain[0] = 0.003;
        let (flux, tail) = p.route(&input, &rain).unwrap();
        assert!(tail > 0. && flux.iter().any(|f| f.start_s > HOUR));
        let delivered = flux.iter().map(|f| f.depth_m).sum::<f64>();
        assert!((delivered + tail - rain[0]).abs() < flux.len() as f64 * f64::EPSILON * rain[0]);
    }
}
