//! Forest INFILE, IRINPT, IRRIG and DEPLET. Dates are simulation years.
use super::{furrow::Supply, soil::Layer};
use openwepp_input_contract::parsers::{irrigation_depletion as dep, irrigation_fixeddate as fix};
use std::{collections::BTreeMap, error::Error, path::Path};

#[derive(Clone, Copy, Default)]
pub(super) struct Application {
    pub depth: f32,
    pub rate: f32,
    nozzle: f32,
    pub furrow: Option<Supply>,
}

impl Application {
    pub fn energy(self, rain: f32) -> f32 {
        if rain < self.depth { self.nozzle } else { 1. }
    }

    fn checked(depth: f32, rate: f32, nozzle: f32) -> Result<Self, Box<dyn Error>> {
        if !depth.is_finite()
            || !rate.is_finite()
            || !nozzle.is_finite()
            || depth < 0.
            || (depth > 0. && rate < 1e-8)
            || nozzle < 0.
        {
            return Err("invalid sprinkler depth, application rate or nozzle energy".into());
        }
        Ok(Self {
            depth,
            rate,
            nozzle,
            furrow: None,
        })
    }
}

// Pending water is a management commitment. It has no soil or surface
// volume until delivered. An operation starts or resumes at midnight.
#[derive(Debug, Clone, PartialEq)]
struct Dose {
    date: (usize, i32),
    fixed: bool,
    rate_m_s: f32,
    nozzle: f32,
    requested_m: f32,
    remaining_m: f64,
}

#[derive(Default, Debug, Clone, PartialEq)]
pub(super) struct Sprinklers(Vec<Dose>);

impl Sprinklers {
    pub fn pending(&self) -> f64 {
        self.0.iter().map(|d| d.remaining_m).sum()
    }

    pub fn deliver(
        &mut self,
        date: (usize, i32),
        fixed: bool,
        request: Application,
        ofe: usize,
        trace: bool,
    ) -> Application {
        if request.furrow.is_some() {
            return request;
        }
        if request.depth > 0. {
            // A new fixed operation owns its date. Suspend the earlier
            // operation without merging rates, nozzle energy or provenance.
            debug_assert!(fixed || self.0.is_empty());
            self.0.push(Dose {
                date,
                fixed,
                requested_m: request.depth,
                rate_m_s: request.rate,
                nozzle: request.nozzle,
                remaining_m: request.depth.into(),
            });
        }
        let Some(dose) = self.0.last_mut() else {
            return Application::default();
        };
        // Match IRRIG's REAL daily capacity. Carry the difference in
        // double precision so a small final portion cannot be retriggered.
        let capacity = 86400. * dose.rate_m_s;
        let actual = dose.remaining_m.min(f64::from(capacity));
        let applied = Application {
            depth: actual as f32,
            rate: dose.rate_m_s,
            nozzle: dose.nozzle,
            furrow: None,
        };
        dose.remaining_m -= actual;
        if trace {
            eprintln!(
                "sprinkler ofe={ofe} source={:?} fixed={} requested_m={} applied_m={} remaining_m={} remaining_s={}",
                dose.date,
                dose.fixed,
                dose.requested_m,
                applied.depth,
                dose.remaining_m,
                dose.remaining_m / f64::from(dose.rate_m_s)
            );
        }
        if dose.remaining_m == 0. {
            self.0.pop();
        }
        applied
    }
}

#[derive(Default)]
pub(super) struct Schedule {
    fixed: BTreeMap<(usize, i32), BTreeMap<usize, Application>>,
    depletion: Option<dep::IrrigationDepletionFile>,
}

impl Schedule {
    pub fn fixed_on(&self, date: (usize, i32)) -> bool {
        self.fixed.contains_key(&date)
    }

    pub fn check_dates(&self, first_year: i32, years: usize) -> Result<(), String> {
        for &(year, day) in self.fixed.keys() {
            if year <= years && day == 366 {
                let y = first_year + (year - 1) as i32;
                if y % 4 != 0 || (y % 100 == 0 && y % 400 != 0) {
                    return Err(format!("fixed irrigation day 366 in common year {y}"));
                }
            }
        }
        Ok(())
    }

    pub fn read(
        dir: &Path,
        fixed: Option<&str>,
        depletion: Option<&str>,
        ofes: usize,
        furrow: bool,
    ) -> Result<Self, Box<dyn Error>> {
        if furrow && ofes != 1 {
            return Err("furrow irrigation requires one OFE".into());
        }
        let mut schedule = Self::default();
        if let Some(name) = fixed {
            let file = fix::parse_fixeddate_file(dir.join(name), fix::ParseMode::Compatibility)?;
            schedule.load_fixed(file, ofes, furrow)?;
        }
        if let Some(name) = depletion {
            let options = dep::IrrigationDepletionParserOptions {
                expected_element_count: Some(ofes),
                // IRRIG consumes a successor at the previous period's end.
                // Its own end can be zero (termination) or later than the
                // next OFE's end, so it is not the stream ordering key.
                enforce_continuation_order: false,
                expected_system_type: Some(if furrow {
                    dep::IrrigationSystemType::Furrow
                } else {
                    dep::IrrigationSystemType::Sprinkler
                }),
                ..dep::IrrigationDepletionParserOptions::compatibility()
            };
            let file = dep::parse_irrigation_depletion_from_path(
                dir.join(name),
                options,
                &Default::default(),
            )?;
            if !file.initialization_complete
                || (!furrow && file.max_depth_m.is_none())
                || file.periods.iter().any(|r| {
                    r.element_id > ofes || (r.start_doy > 0 && r.depletion_trigger_ratio <= 0.)
                })
            {
                return Err("invalid irrigation depletion schedule".into());
            }
            let mut ends = vec![None; ofes];
            for period in &file.periods {
                if let dep::IrrigationPeriodData::Furrow(data) = &period.data
                    && period.start_doy > 0
                    && (data.surge_code != 1
                        || data.end_element_id != 1
                        || data.fill_ratio <= 0.
                        || data.supply_duration_s <= 0.
                        || data.supply_rate_m3_per_s <= 0.)
                {
                    return Err("expected a steady single-OFE furrow depletion supply".into());
                }
                let last = &mut ends[period.element_id - 1];
                if let Some(end) = *last
                    && (end == (0, 0)
                        || (period.start_doy != 0 && (period.start_year, period.start_doy) <= end))
                {
                    return Err("overlapping or terminated irrigation depletion period".into());
                }
                *last = Some((period.end_year, period.end_doy));
            }
            schedule.depletion = Some(file);
        }
        Ok(schedule)
    }

    fn load_fixed(
        &mut self,
        file: fix::FixedDateIrrigationFile,
        ofes: usize,
        furrow: bool,
    ) -> Result<(), Box<dyn Error>> {
        if file.itemp != ofes
            || file.jtemp != if furrow { 2 } else { 1 }
            || !file.initial_dates_complete
            || !file.event_stream_complete
        {
            return Err("expected a complete fixed irrigation schedule for this hillslope".into());
        }
        // Unit 14 contains one pending date per OFE, then a single stream
        // of applications and replacement dates in simulation order.
        let mut pending = file.initial_records;
        for (i, row) in pending.iter().enumerate() {
            if row.ofeflg != i + 1 {
                return Err("fixed irrigation OFE order mismatch".into());
            }
        }
        for event in file.events {
            let (next, application) = match event {
                fix::FixedDateEvent::Sprinkler(e) if !furrow => (
                    e.next_record,
                    Application::checked(e.irdept as f32, e.irint as f32, e.nozzle as f32)?,
                ),
                fix::FixedDateEvent::Furrow(e) if furrow => {
                    let [row] = e.rows.as_slice() else {
                        return Err("only one steady furrow supply is supported".into());
                    };
                    if !(row.tstart >= 0.
                        && row.tend > row.tstart
                        && row.tend <= 86400.
                        && row.qspply > 0.)
                    {
                        return Err(
                            "expected positive steady furrow supply within [0, 86400] s".into()
                        );
                    }
                    (
                        e.next_record,
                        Application {
                            furrow: Some(Supply {
                                flow: row.qspply as f32,
                                start: row.tstart as f32,
                                duration: row.tend as f32 - row.tstart as f32,
                                deficit: None,
                            }),
                            ..Default::default()
                        },
                    )
                }
                _ => return Err("application does not match irrigation system".into()),
            };
            let date = pending
                .iter_mut()
                .filter(|r| r.irday != 0)
                .min_by_key(|r| (r.iryr, r.irday, r.ofeflg))
                .ok_or("application after fixed irrigation termination")?;

            if next.ofeflg != date.ofeflg
                || date.iryr == 0
                || date.irday > 366
                || (next.irday != 0 && (next.iryr, next.irday) <= (date.iryr, date.irday))
            {
                return Err("invalid fixed irrigation continuation".into());
            }

            self.fixed
                .entry((date.iryr, date.irday as i32))
                .or_default()
                .insert(date.ofeflg, application);
            *date = next;
        }
        if pending.iter().any(|date| date.irday != 0) {
            return Err("missing fixed irrigation application".into());
        }
        Ok(())
    }

    pub fn application(
        &self,
        date: (usize, i32),
        ofe: usize,
        layers: &[Layer],
        root: f32,
        incoming: f32,
        already_applied: &mut bool,
    ) -> Result<Application, Box<dyn Error>> {
        if let Some(events) = self.fixed.get(&date) {
            // Fixed scheduling on any OFE suppresses depletion everywhere today.
            return Ok(events.get(&ofe).copied().unwrap_or_default());
        }
        let Some(file) = &self.depletion else {
            return Ok(Application::default());
        };
        if *already_applied {
            return Ok(Application::default());
        }
        let Some(period) = file.periods.iter().find(|p| {
            p.element_id == ofe
                && p.start_doy > 0
                && (p.start_year..=p.end_year).contains(&(date.0 as i32))
                && (p.start_doy..=p.end_doy).contains(&date.1)
        }) else {
            return Ok(Application::default());
        };
        let ratio = match &period.data {
            dep::IrrigationPeriodData::Sprinkler(data) => data.depth_ratio,
            dep::IrrigationPeriodData::Furrow(data) => {
                if incoming > 0. {
                    return Ok(Application::default());
                }
                data.fill_ratio
            }
        };
        let (fraction, deficit) = depletion(layers, root, incoming);
        let depth = deficit * ratio as f32;
        let min = if file.min_depth_m < 0.001 {
            0.025
        } else {
            file.min_depth_m as f32
        };
        if fraction <= period.depletion_trigger_ratio as f32 || depth < min {
            return Ok(Application::default());
        }
        *already_applied = true;
        match &period.data {
            dep::IrrigationPeriodData::Furrow(data) => Ok(Application {
                furrow: Some(Supply {
                    flow: data.supply_rate_m3_per_s as f32,
                    start: 0.,
                    duration: data.supply_duration_s as f32,
                    deficit: Some(depth),
                }),
                ..Default::default()
            }),
            dep::IrrigationPeriodData::Sprinkler(data) => Application::checked(
                depth.min(file.max_depth_m.unwrap() as f32),
                data.rate_m_per_s as f32,
                data.nozzle_factor as f32,
            ),
        }
    }
}

// Each zone includes today's natural supply once. The largest relative
// depletion triggers IRRIG and the largest absolute deficit sets depth.
fn depletion(layers: &[Layer], root: f32, incoming: f32) -> (f32, f32) {
    let (mut water, mut capacity) = (incoming, 0.);
    let (mut rooted, mut available) = (incoming, 0.);
    let mut top = 0.;
    for l in layers {
        water += l.st;
        capacity += (l.theta_fc - l.wp) * l.dz;
        if root >= top + l.dz {
            rooted = water;
            available = capacity;
        } else if root > top {
            rooted += l.st * (root - top) / l.dz;
            available += (l.theta_fc - l.wp) * (root - top);
        }
        top += l.dz;
    }
    let ratio = |stock: f32, limit: f32| {
        if limit > 0. {
            (1. - stock / limit).max(0.)
        } else {
            0.
        }
    };
    let root_fraction = if root > 0.0001 {
        ratio(rooted, available)
    } else {
        0.
    };
    (
        root_fraction.max(ratio(water, capacity)),
        (available - rooted).max(capacity - water),
    )
}

// CONTIN resets IRRUND with RUNOFF. SEDOUT subtracts only today's
// irrigation before classifying the remainder.
pub(super) fn partition(q: f32, tailwater: f32, returned: f32, melt: bool) -> [f32; 3] {
    let rest = (q - (tailwater + returned)).max(0.);
    if melt && tailwater == 0. {
        [0., rest, 0.]
    } else {
        [rest, 0., tailwater]
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn irrigation_is_local_to_the_runoff_day() {
        for (q, irrigation, melt, expected) in [
            (1.509154, 1.509154, false, [0., 0., 1.509154]),
            (0., 0., false, [0.; 3]),
            (3.819422, 3.819422, false, [0., 0., 3.819422]),
            (0.9565762, 0., true, [0., 0.9565762, 0.]),
            (6.023517, 0., true, [0., 6.023517, 0.]),
            (3., 2., false, [1., 0., 2.]),
        ] {
            let actual = partition(q, irrigation, 0., melt);
            assert_eq!(actual, expected);
            assert_eq!(actual.iter().sum::<f32>(), q);
        }
    }

    #[test]
    fn furrow_rejects_multiple_supplies_and_keeps_the_single_interval() {
        let parse = |rows: &str| {
            let text = format!("95.7\n1 2 2\n1 180 1\n{rows}\n1 0 0\n");
            let file = fix::parse_fixeddate_str(&text, fix::ParseMode::Compatibility).unwrap();
            let mut schedule = Schedule::default();
            schedule.load_fixed(file, 1, true)?;
            schedule.application((1, 180), 1, &[], 0., 0., &mut false)
        };
        let s = parse("1\n0.001 1200 4800").unwrap().furrow.unwrap();
        assert_eq!((s.start, s.duration, s.flow), (1200., 3600., 0.001));
        assert!(parse("1\n0.001 82800 86401").is_err());
        assert!(parse("2\n0.001 0 3600\n0.001 7200 10800").is_err());
    }

    #[test]
    fn irrigation_sprinkler_continues_without_retriggering() {
        assert_eq!(Application::checked(0., 0., 1.).unwrap().depth, 0.);
        assert!(Application::checked(0.01, 0., 1.).is_err());
        let rate = 1e-7_f32;
        let limit = 86400. * rate;
        for depth in [limit.next_down(), limit, limit.next_up(), 0.02] {
            let mut pending = Sprinklers::default();
            let request = Application::checked(depth, rate, 0.6).unwrap();
            let first = pending.deliver((1, 366), false, request, 1, false);
            assert_eq!(first.depth, depth.min(limit));
            assert_eq!(pending.pending(), f64::from(depth) - f64::from(first.depth));
            let mut delivered = f64::from(first.depth);
            for day in 1..=3 {
                let supply = pending.deliver((2, day), false, Application::default(), 1, false);
                if supply.depth > 0. {
                    assert_eq!(supply.energy(0.), 0.6);
                }
                delivered += f64::from(supply.depth);
            }
            assert_eq!(pending.pending(), 0.);
            assert!((delivered - f64::from(depth)).abs() <= f64::from(f32::EPSILON * depth));
        }
    }

    #[test]
    fn irrigation_fixed_interrupts_pending_without_losing_the_balance() {
        let mut pending = Sprinklers::default();
        let request = Application::checked(0.02, 1e-7, 0.4).unwrap();
        let first = pending.deliver((1, 365), false, request, 1, false);
        let left = pending.pending();
        let fixed = Application::checked(0.003, 1e-6, 0.9).unwrap();
        let today = pending.deliver((2, 1), true, fixed, 1, false);
        assert_eq!((today.depth, today.nozzle), (0.003, 0.9));
        assert_eq!(pending.pending(), left);
        let resumed = pending.deliver((2, 2), false, Application::default(), 1, false);
        assert_eq!((resumed.depth, resumed.nozzle), (first.depth, 0.4));
        assert_eq!(
            pending.pending() + 2. * f64::from(first.depth),
            f64::from(request.depth)
        );
    }

    #[test]
    fn fixed_schedule_orders_ofes_and_carries_dates_across_new_year() {
        let input = "95.7\n2 1 2\n1 365 1\n2 365 1\n0.000005 0.025 0.5\n1 1 2\n0.000005 0.01 1\n2 0 0\n0.000005 0.02 1\n1 0 0\n";
        let file = fix::parse_fixeddate_str(input, fix::ParseMode::Compatibility).unwrap();
        let mut schedule = Schedule::default();
        schedule.load_fixed(file, 2, false).unwrap();
        let get = |date, ofe| {
            schedule
                .application(date, ofe, &[], 0., 0., &mut false)
                .unwrap()
        };
        assert_eq!(get((1, 364), 1).depth, 0.);
        let first = get((1, 365), 1);
        assert_eq!(first.depth, 0.025);
        assert_eq!(first.energy(0.0003), 0.5);
        assert_eq!(first.energy(0.025), 1.);
        assert_eq!(get((1, 365), 2).depth, 0.01);
        assert_eq!(get((2, 1), 1).depth, 0.02);
        assert_eq!(get((2, 1), 2).depth, 0.);
        assert_eq!(get((2, 2), 1).depth, 0.);
    }

    #[test]
    fn depletion_accounts_for_partial_roots_and_same_day_rain() {
        let profile = openwepp_input_contract::parsers::soil::parse_soil(
            "2006.2\nprobe\n1 1\n'Soil' 'sandy loam' 1 .1 .75 400000 .00014 2 15\n400 65 10 5 15 25\n1 3 .01\n",
            Default::default()).unwrap();
        let mut layers = super::super::soil::Column::new(&profile, 0, false)
            .unwrap()
            .layers;
        layers.truncate(2);
        for l in &mut layers {
            l.dz = 0.1;
            l.theta_fc = 0.3;
            l.wp = 0.1;
            l.st = 0.02;
        }
        layers[0].st = 0.;
        let (ratio, depth) = depletion(&layers, 0.15, 0.005);
        assert!((ratio - 0.5).abs() < 1e-6);
        assert!((depth - 0.015).abs() < 1e-7);
        assert_eq!(depletion(&layers, 0., 0.03).0, 0.);
        let input = "95.7\n1 1 1\n0.01 0.03\n1 0.000005 1 0.3 1 150 1 210 1\n1 0 0 0 0 0 0 0 0\n";
        let parse = |s: &str| {
            dep::parse_irrigation_depletion_from_str(
                s,
                dep::IrrigationDepletionParserOptions::compatibility(),
                &Default::default(),
            )
        };
        assert!(parse(&input.replace("0.3 1", "0.3 0")).is_err());
        let mut schedule = Schedule {
            depletion: Some(parse(input).unwrap()),
            ..Default::default()
        };
        let mut applied = false;
        for day in [149, 211] {
            assert_eq!(
                schedule
                    .application((1, day), 1, &layers, 0.15, 0.005, &mut applied)
                    .unwrap()
                    .depth,
                0.
            );
        }
        schedule
            .fixed
            .entry((1, 150))
            .or_default()
            .insert(2, Application::default());
        assert_eq!(
            schedule
                .application((1, 150), 1, &layers, 0.15, 0.005, &mut applied)
                .unwrap()
                .depth,
            0.
        );
        let event = schedule
            .application((1, 210), 1, &layers, 0.15, 0.005, &mut applied)
            .unwrap();
        assert!((event.depth - 0.015).abs() < 1e-7);
        assert!(applied);
    }
}
