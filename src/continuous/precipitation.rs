//! Timed rain on hillslopes. Forest src/brkpt.for keeps the
//! hyetograph relative to STMSTR. Keep that origin for hourly placement.
//! The immutable series uses elapsed simulation seconds and metres.
use super::hourly::HOUR;
use crate::runfile::RainEvent;
use openwepp_climate_runtime_adapter::{
    SharedClimateDailyForcing, SharedNoBreakpointForcing as Day,
};
use openwepp_input_contract::parsers::climate::{ClimateDailyRecord, ClimateFile};

const DAY: f64 = 24. * HOUR;

#[derive(Debug, Clone, Copy, PartialEq)]
struct Pulse {
    source_day: usize,
    // Breakpoints are portions of one dated cumulative observation.
    source_depth_m: f64,
    start_s: f64,
    end_s: f64,
    depth_m: f64,
}

pub(super) struct Series(Vec<Pulse>);

#[derive(Debug, Clone, PartialEq)]
struct Pending {
    source: usize,
    source_day: usize,
    end_s: f64,
    remaining_m: f64,
    winter: bool,
    omitted: bool,
}

/// The remaining interval of every active source starts at clock_s.
/// next indexes the first input not yet admitted by this receiver.
#[derive(Debug, Clone, PartialEq)]
pub(super) struct EventState {
    receiver: usize,
    clock_s: f64,
    next: usize,
    pending: Vec<Pending>,
    pub sprinklers: super::irrigation::Sprinklers,
    pub furrow: super::furrow::Recession,
    pub surface: super::wave::Wave,
    pub transit: super::wave::Arrival,
    pub sediment: super::erosion::timed::State,
}

#[derive(Debug, PartialEq)]
struct Interval {
    omitted_m: f64,
    scheduled: bool,
    start_s: f64,
    end_s: f64,
    depth_m: f64,
}

#[derive(Debug, PartialEq)]
pub(super) struct TimedRain {
    pub hourly_m: [f64; 24],
    pub omitted_m: f64,
    pub winter: bool,
    pub start_s: f32,
    pub shape: Vec<(f32, f32)>,
    depth_m: f64,
}

impl EventState {
    pub fn pending_m(&self) -> f64 {
        self.pending.iter().map(|x| x.remaining_m).sum()
    }

    pub fn new(receiver: usize) -> Self {
        Self::with_cells(receiver, super::wave::CELLS)
    }

    pub fn with_cells(receiver: usize, cells: usize) -> Self {
        Self {
            receiver,
            clock_s: 0.,
            next: 0,
            pending: Vec::new(),
            sprinklers: Default::default(),
            furrow: Default::default(),
            surface: super::wave::Wave::new(cells),
            transit: Default::default(),
            sediment: super::erosion::timed::State::new(cells),
        }
    }

    // Stop at the next change of rate or the caller's calculation boundary.
    // Use the original depth and remaining fraction, avoiding repeated
    // subtraction from a shrinking balance. The last step empties the source.
    #[cfg(test)]
    fn step(&mut self, series: &Series, until_s: f64) -> Interval {
        self.step_in(series, until_s, false)
    }

    fn step_in(&mut self, series: &Series, until_s: f64, winter: bool) -> Interval {
        let start_s = self.clock_s;
        assert!(until_s > start_s);
        let mut end_s = until_s;
        while let Some(input) = series.0.get(self.next) {
            if input.start_s > start_s {
                end_s = end_s.min(input.start_s);
                break;
            }
            self.pending.push(Pending {
                source: self.next,
                source_day: input.source_day,
                end_s: input.end_s,
                remaining_m: input.depth_m,
                winter,
                omitted: winter && input.source_depth_m as f32 <= super::winter::TRACE_LIMIT,
            });
            self.next += 1;
        }
        for p in &self.pending {
            end_s = end_s.min(p.end_s);
        }
        let scheduled = !self.pending.is_empty();
        let mut depth_m = 0.;
        let mut omitted_m = 0.;
        self.pending.retain_mut(|p| {
            let input = series.0[p.source];
            let duration = p.end_s - input.start_s;
            let arrival = if end_s == p.end_s {
                p.remaining_m
            } else {
                input.depth_m * ((end_s - start_s) / duration)
            };
            depth_m += arrival;
            if p.omitted {
                omitted_m += arrival;
            }
            p.remaining_m = input.depth_m * ((p.end_s - end_s) / duration);
            end_s < p.end_s
        });
        self.clock_s = end_s;
        Interval {
            omitted_m,
            scheduled,
            start_s,
            end_s,
            depth_m,
        }
    }

    pub fn today(&self) -> usize {
        (self.clock_s / DAY) as usize
    }

    pub fn report(&self, hill: i32, out: &mut impl std::io::Write) -> std::io::Result<()> {
        let pending_m: f64 = self.pending.iter().fold(0., |sum, p| sum + p.remaining_m);
        if self.sprinklers.pending() > 0. {
            writeln!(
                out,
                "hill={hill} ofe={} pending_sprinkler_m={} operations={:?}",
                self.receiver,
                self.sprinklers.pending(),
                self.sprinklers
            )?;
        }
        if self.furrow.depth() > 0. {
            writeln!(
                out,
                "hill={hill} ofe={} furrow_mobile_m={} tails={:?}",
                self.receiver,
                self.furrow.depth(),
                self.furrow
            )?;
        }
        let surface = self.surface.mean();
        let (mobile, transit, bed) = self.sediment.stocks();
        writeln!(
            out,
            "hill={hill} ofe={} event_clock_s={} next_input={} pending_rain_m={} sources={:?} front_m={} ponded={} retained_m={} mobile_m={} transit_direct_m3={} transit_return_m3={} mobile_kg={mobile:?} transit_kg={transit:?} bed_kg={bed:?}",
            self.receiver,
            self.clock_s,
            self.next,
            pending_m,
            self.pending,
            surface.front_m,
            surface.ponded,
            surface.retained_m,
            surface.mobile_m,
            self.transit.direct_m3,
            self.transit.return_m3
        )
    }

    pub fn unfinished(&self) -> bool {
        !self.pending.is_empty()
            || self.sprinklers.pending() > 0.
            || self.furrow.depth() > 0.
            || self.surface.active()
            || self.transit.volume() > 0.
            || self.sediment.unfinished()
    }

    pub fn day(&mut self, series: &Series, index: usize) -> Result<Option<TimedRain>, String> {
        self.receive(series, index, false)
    }

    pub fn receive(
        &mut self,
        series: &Series,
        index: usize,
        winter: bool,
    ) -> Result<Option<TimedRain>, String> {
        let winter = winter || self.pending.iter().any(|p| p.winter);
        let origin = index as f64 * DAY;
        let midnight = origin + DAY;
        assert_eq!(self.clock_s, origin);
        let mut rain = TimedRain {
            hourly_m: [0.; 24],
            omitted_m: 0.,
            winter,
            start_s: 0.,
            shape: Vec::new(),
            depth_m: 0.,
        };
        while self.clock_s < midnight {
            let flux = self.step_in(series, midnight, winter);
            // Integrate before rounding the separate storm solver's endpoints.
            if winter && flux.scheduled {
                rain.omitted_m += flux.omitted_m;
                for (index, slot) in rain.hourly_m.iter_mut().enumerate() {
                    let hour = origin + index as f64 * HOUR;
                    let overlap = flux.end_s.min(hour + HOUR) - flux.start_s.max(hour);
                    if overlap > 0. {
                        *slot += (flux.depth_m - flux.omitted_m)
                            * (overlap / (flux.end_s - flux.start_s));
                    }
                }
            }
            if rain.shape.is_empty() {
                if !flux.scheduled {
                    continue;
                }
                rain.start_s = (flux.start_s - origin) as f32;
            }
            if !flux.scheduled && flux.end_s == midnight {
                break;
            }
            let stop = (flux.end_s - origin) as f32 - rain.start_s;
            let dt = stop - rain.shape.last().map_or(0., |p| p.0);
            let rate = (flux.depth_m / f64::from(dt)) as f32;
            if dt <= 0. || !rate.is_finite() || (rate == 0. && flux.depth_m > 0.) {
                return Err(format!(
                    "unrepresentable rain interval on simulation day {} at {}..{} s",
                    index + 1,
                    flux.start_s,
                    flux.end_s
                ));
            }
            rain.shape.push((stop, rate));
            rain.depth_m += flux.depth_m;
        }
        // The continuous balance converts daily mm to REAL, then to metres.
        let stored_mm = (rain.depth_m * 1000.) as f32;
        if !stored_mm.is_finite() || (rain.depth_m > 0. && stored_mm * 0.001 == 0.) {
            return Err(format!(
                "unrepresentable rain depth on simulation day {}",
                index + 1
            ));
        }
        Ok((rain.depth_m > 0.).then_some(rain))
    }
}

impl Series {
    /// Use positive depth over the occupied half-open intervals, including
    /// rain after midnight. Irrigation does not select a weather profile.
    pub(super) fn wet_days(&self, count: usize) -> Vec<bool> {
        if self.0.is_empty() {
            return Vec::new();
        }
        let mut wet = vec![false; count];
        for pulse in &self.0 {
            if pulse.depth_m > 0. {
                let first = (pulse.start_s / DAY) as usize;
                let end = ((pulse.end_s / DAY).ceil() as usize).min(count);
                wet[first..end].fill(true);
            }
        }
        wet
    }

    pub fn supplied(&self, day: usize) -> f64 {
        let i = self.0.partition_point(|x| x.source_day < day);
        self.0[i..]
            .iter()
            .take_while(|x| x.source_day == day)
            .map(|x| x.depth_m)
            .sum()
    }

    pub fn new(
        climate: &ClimateFile,
        events: &[RainEvent],
        schedule: &super::irrigation::Schedule,
    ) -> Result<Self, String> {
        let mut inputs = vec![];
        if climate.mode.breakpoint_enabled {
            if !events.is_empty() {
                return Err(
                    "rain_events cannot be combined with daily breakpoint observations".into(),
                );
            }
            for (i, record) in climate.daily_records.iter().enumerate() {
                let ClimateDailyRecord::Breakpoint(d) = record else {
                    unreachable!()
                };
                let origin = i as f64 * DAY;
                let Some(last) = d.breakpoints.last() else {
                    continue;
                };
                for pair in d.breakpoints.windows(2) {
                    inputs.push(Pulse {
                        source_day: i + 1,
                        source_depth_m: last.pptcum / 1000.,
                        start_s: origin + pair[0].timem * HOUR,
                        end_s: origin + pair[1].timem * HOUR,
                        depth_m: (pair[1].pptcum - pair[0].pptcum) / 1000.,
                    });
                }
            }
        } else {
            for (index, e) in events.iter().enumerate() {
                if !(1..=climate.daily_records.len()).contains(&e.start_day)
                    || !(0.0..DAY).contains(&e.start_s)
                    || !e.depth_mm.is_finite()
                    || e.depth_mm <= 0.
                    || !e.duration_s.is_finite()
                    || e.duration_s <= 0.
                {
                    return Err(format!("invalid rain_events entry {}", index + 1));
                }
                let start_s = (e.start_day - 1) as f64 * DAY + e.start_s;
                inputs.push(Pulse {
                    source_day: e.start_day,
                    source_depth_m: e.depth_mm / 1000.,
                    start_s,
                    end_s: start_s + e.duration_s,
                    depth_m: e.depth_mm / 1000.,
                });
            }
        }
        for (index, p) in inputs.iter().enumerate() {
            if p.start_s >= p.source_day as f64 * DAY
                || p.end_s <= p.start_s
                || !p.end_s.is_finite()
                || (index > 0 && p.start_s < inputs[index - 1].start_s)
            {
                return Err(format!(
                    "invalid or reversed rain interval {} on simulation day {}",
                    index + 1,
                    p.source_day
                ));
            }
        }
        let series = Self(inputs);
        // Validate all combined intervals at solver precision before opening
        // any OFE or writing a report. No simulation cursor is advanced here.
        if !series.0.is_empty() {
            let mut check = EventState::new(1);
            let mut date = (0, 0);
            for (index, record) in climate.daily_records.iter().enumerate() {
                let jan1 = match record {
                    ClimateDailyRecord::Breakpoint(d) => (d.mon, d.day) == (1, 1),
                    ClimateDailyRecord::NoBreakpoint(d) => (d.mon, d.day) == (1, 1),
                };
                if jan1 {
                    date = (date.0 + 1, 0);
                }
                date.1 += 1;
                if check.day(&series, index)?.is_none() {
                    continue;
                }
                if schedule.fixed_on(date) {
                    return Err(format!(
                        "simultaneous timed rain and fixed irrigation on simulation day {}",
                        index + 1
                    ));
                }
                if let ClimateDailyRecord::NoBreakpoint(d) = record
                    && d.prcp > 0.
                {
                    return Err(format!(
                        "rain_events overlap untimed precipitation on simulation day {}",
                        index + 1
                    ));
                }
            }
        }
        Ok(series)
    }
}

// Reuse the daily meteorology interface for ET, plant growth and reports.
// Timed rain bypasses CLIGEN shape reconstruction entirely.
pub(super) fn weather(input: SharedClimateDailyForcing, rain: Option<&TimedRain>) -> Day {
    let mut day = match input {
        SharedClimateDailyForcing::NoBreakpoint(d) => d,
        SharedClimateDailyForcing::Breakpoint(d) => Day {
            year: d.year,
            mon: d.mon,
            day: d.day,
            tmax: d.tmax,
            tmin: d.tmin,
            rad: d.rad,
            vwind: d.vwind,
            wind: d.wind,
            tdpt: d.tdpt,
            prcp: 0.,
            stmdur: 0.,
            ip: 0.,
            timep: 0.,
            ninten: 0,
            avrint: 0.,
            mxint: 0.,
            stmget_peak_m_s: 0.,
            timem: vec![],
            intsty: vec![],
        },
    };
    if let Some(rain) = rain {
        day.prcp = rain.depth_m;
        day.stmdur = f64::from(rain.shape.last().unwrap().0);
        day.stmget_peak_m_s = rain.shape.iter().map(|p| p.1).fold(0., f32::max);
    }
    day
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::continuous::wave::CELLS;
    #[test]
    fn temperature_profile_uses_actual_timed_rain_dates() {
        for (end, next) in [(DAY - 1., false), (DAY, false), (DAY + 1., true)] {
            let s = Series(vec![pulse(DAY - 60., end, 2.)]);
            assert_eq!(s.wet_days(3), [true, next, false]);
            assert_eq!(s.wet_days(1), [true]);
        }
        let dry = Series(vec![pulse(0., DAY, 0.)]);
        assert_eq!(dry.wet_days(1), [false]);
    }

    #[test]
    fn reports_bracket_onset_and_filling() {
        use crate::event::ponding::Plane;
        let k = 2f64.powi(-20);
        for (suction, depression, threshold) in [(64. * k, 0., 32.), (0., 64. * k, 64.)] {
            let plane = Plane {
                percolation: 0.,
                ks: k,
                suction,
                depression,
                length: 1.,
                alpha: 1.,
            };
            for stop in [threshold - 1., threshold, threshold + 1.] {
                let mut state = EventState::new(1);
                let mut whole = state.surface.clone();
                let start = DAY - stop;
                let series = Series(vec![pulse(start, start + 120., 2. * k * 120. * 1000.)]);
                state.step(&series, start);
                let water = state.step(&series, DAY).depth_m;
                state
                    .surface
                    .advance(plane, stop, water, false, &mut [2.; CELLS], |_, _| {});
                whole.advance(plane, stop, water, false, &mut [2.; CELLS], |_, _| {});
                let snapshot = state.clone();
                state.report(1, &mut std::io::sink()).unwrap();
                assert_eq!(state, snapshot);
                assert_eq!(state.surface, whole);
                let end = start + 120.;
                let water = state.step(&series, end).depth_m;
                assert_eq!(
                    state.surface.advance(
                        plane,
                        end - DAY,
                        water,
                        false,
                        &mut [2.; CELLS],
                        |_, _| {}
                    ),
                    whole.advance(plane, end - DAY, water, false, &mut [2.; CELLS], |_, _| {})
                );
                assert_eq!(state.surface, whole);
            }
        }
    }

    #[test]
    fn mr07_reports_during_ponding_drainage_and_recovery() {
        use crate::event::ponding::Plane;
        // Two dry minutes with retained water, a new burst, a gap long
        // enough to empty the store and finally a fully recovered burst.
        let series = Series(vec![
            pulse(84600., 88200., 80.),
            pulse(88320., 88380., 2.),
            pulse(90000., 90060., 2.),
        ]);
        for (suction, depression) in [(0.01, 0.), (0., 0.), (0., 0.001), (0.01, 0.001)] {
            let p = Plane {
                percolation: 0.,
                ks: 1e-6,
                suction,
                depression,
                length: 1.,
                alpha: 1.,
            };
            let run = |report| {
                let mut state = EventState::new(1);
                state.step(&series, 84600.);
                let mut history = vec![];
                for end in (84660..=91800).step_by(60) {
                    let rain = state.step(&series, f64::from(end)).depth_m;
                    let opening = state.surface.mean();
                    let flux = state.surface.advance(
                        p,
                        60.,
                        rain,
                        rain == 0.,
                        &mut [2.; CELLS],
                        |_, _| {},
                    );
                    let supply = opening.retained_m + opening.mobile_m + rain;
                    let closing = state.surface.mean();
                    // Include one strip sum for each source and sink, with
                    // a CFL step count bounded by travel at supply depth.
                    let steps = 1. + 60. * 1.5 * supply.sqrt() * CELLS as f64;
                    let tol = 8. * CELLS as f64 * steps * f64::EPSILON * supply;
                    assert!(
                        (supply - closing.retained_m - closing.mobile_m - flux.entry - flux.runoff)
                            .abs()
                            <= tol
                    );
                    assert!(
                        (opening.mobile_m + flux.excess
                            - flux.reinfiltration
                            - flux.capture
                            - flux.runoff
                            - closing.mobile_m)
                            .abs()
                            <= tol
                    );
                    if report {
                        let before = state.clone();
                        state.report(1, &mut std::io::sink()).unwrap();
                        assert_eq!(state, before);
                    }
                    if end == 86400 {
                        assert!(closing.ponded);
                        assert!(
                            (closing.retained_m - depression).abs()
                                <= CELLS as f64 * f64::EPSILON * depression
                        );
                    }
                    if end == 88500 && depression > 0. {
                        assert!(closing.retained_m > 0. && closing.retained_m < depression);
                    }
                    if end == 90000 || end == 91800 {
                        assert!(!state.unfinished());
                    }
                    history.push((flux, state.clone()));
                }
                history
            };
            let whole = run(false);
            let split = run(true);
            assert_eq!(whole[30], split[30]);
            assert_eq!(whole, split);
        }
    }

    fn pulse(start_s: f64, end_s: f64, mm: f64) -> Pulse {
        Pulse {
            source_depth_m: mm / 1000.,
            source_day: (start_s / DAY) as usize + 1,
            start_s,
            end_s,
            depth_m: mm / 1000.,
        }
    }

    fn check_m(actual: f64, mm: f64) {
        // mm conversion, fraction, product, subtraction and up to two additions.
        assert!(
            (actual * 1000. - mm).abs() <= 6. * f64::EPSILON * 9.2,
            "{actual} m vs {mm} mm"
        );
    }

    #[test]
    fn mr01_first_receiving_interval_survives_reporting() {
        let series = Series(vec![pulse(84600., 88200., 7.2), pulse(89100., 90000., 2.)]);
        let run = |report| {
            let mut state = EventState::new(1);
            let mut observations = vec![];
            for stop in [84600., DAY, 88200., 89100., 90000.] {
                let interval = state.step(&series, stop);
                assert_eq!(interval.end_s, stop);
                let seconds = (stop.min(88200.) - interval.start_s.max(84600.)).max(0.);
                check_m(
                    interval.depth_m,
                    if stop == 90000. {
                        2.
                    } else {
                        7.2 * seconds / 3600.
                    },
                );
                if stop == DAY {
                    assert_eq!(state.next, 1);
                    assert_eq!(state.pending[0].end_s, 88200.);
                    check_m(state.pending[0].remaining_m, 3.6);
                    if report {
                        let before = state.clone();
                        let mut out = Vec::new();
                        state.report(1, &mut out).unwrap();
                        assert!(
                            String::from_utf8(out)
                                .unwrap()
                                .contains("pending_rain_m=0.0036")
                        );
                        assert_eq!(state, before);
                    }
                } else {
                    assert!(!state.unfinished());
                }
                observations.push((interval, state.clone()));
            }
            check_m(observations[..3].iter().map(|o| o.0.depth_m).sum(), 7.2);
            check_m(observations[2..].iter().map(|o| o.0.depth_m).sum(), 5.6);
            observations
        };
        assert_eq!(run(true), run(false));
    }

    #[test]
    fn ends_around_midnight_then_dry() {
        for end in [DAY - 1., DAY, DAY + 1.] {
            let series = Series(vec![pulse(end - 3600., end, 7.2)]);
            let mut state = EventState::new(1);
            let day = state.day(&series, 0).unwrap().unwrap();
            let remaining = 7.2 * (end - DAY).max(0.) / 3600.;
            check_m(day.depth_m, 7.2 - remaining);
            assert_eq!(state.unfinished(), end > DAY);
            let next = state.day(&series, 1).unwrap();
            check_m(next.map_or(0., |r| r.depth_m), remaining);
            assert!(!state.unfinished());
            assert_eq!(state.day(&series, 2).unwrap(), None);
        }
    }

    #[test]
    fn leap_year_pending_supply_crosses_into_hour_one_once() {
        let end = DAY * 366.;
        let series = Series(vec![pulse(end - HOUR, end + HOUR, 7.2)]);
        let mut state = EventState::new(2);
        for i in 0..365 {
            assert!(state.day(&series, i).unwrap().is_none());
        }
        let last = state.receive(&series, 365, true).unwrap().unwrap();
        check_m(last.hourly_m[23], 3.6);
        assert_eq!(state.pending[0].source_day, 366);
        assert_eq!(last.depth_m + state.pending_m(), series.supplied(366));
        let first = state.receive(&series, 366, false).unwrap().unwrap();
        check_m(first.hourly_m[0], 3.6);
        assert_eq!(series.supplied(367), 0.);
        assert_eq!(last.depth_m + first.depth_m, series.supplied(366));
        assert_eq!(state.pending_m(), 0.);
    }

    #[test]
    fn one_source_can_survive_more_than_one_report() {
        let series = Series(vec![pulse(DAY / 2., 2.5 * DAY, 8.)]);
        let mut state = EventState::new(2);
        for (i, (delivered, pending)) in [(2., 6.), (4., 2.), (2., 0.)].into_iter().enumerate() {
            let rain = state.day(&series, i).unwrap().unwrap();
            check_m(rain.depth_m, delivered);
            if pending > 0. {
                assert_eq!(state.pending[0].source_day, 1);
                check_m(state.pending[0].remaining_m, pending);
            } else {
                assert!(!state.unfinished());
            }
        }
    }

    #[test]
    fn winter_trace_is_screened_per_source_before_overlap() {
        let series = Series(vec![
            pulse(DAY - 900., DAY + 2700., 0.16),
            pulse(DAY - 600., DAY + 600., 0.08),
        ]);
        let mut state = EventState::new(1);
        for (day, slot, mm) in [(0, 23, 0.04), (1, 0, 0.12)] {
            let rain = state.receive(&series, day, day == 0).unwrap().unwrap();
            assert!(rain.winter);
            check_m(rain.hourly_m[slot], mm);
            check_m(rain.hourly_m.iter().sum(), mm);
            check_m(rain.omitted_m, 0.04);
            check_m(rain.depth_m, mm + 0.04);
        }
        assert!(!state.unfinished());
    }

    #[test]
    fn simultaneous_sources_have_independent_completion_times() {
        let series = Series(vec![pulse(84600., 88200., 7.2), pulse(DAY, 87300., 2.)]);
        let mut state = EventState::new(1);
        state.day(&series, 0).unwrap();
        assert_eq!(state.next, 1);
        let first = state.step(&series, DAY + HOUR);
        assert_eq!(first.end_s, 87300.);
        check_m(first.depth_m, 3.8);
        assert_eq!(state.pending.len(), 1);
        let second = state.step(&series, DAY + HOUR);
        assert_eq!(second.end_s, 88200.);
        check_m(second.depth_m, 1.8);
        assert!(!state.unfinished());
    }
}
