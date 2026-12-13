//! Forest INFILE, IRINPT, IRRIG and DEPLET. Dates are simulation years.
use super::soil::Layer;
use openwepp_input_contract::parsers::{irrigation_depletion as dep, irrigation_fixeddate as fix};
use std::{collections::BTreeMap, error::Error, path::Path};

#[derive(Clone, Copy, Default)]
pub(super) struct Application {
    pub depth: f32,
    pub rate: f32,
    nozzle: f32,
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
            depth: depth.min(86400. * rate),
            rate,
            nozzle,
        })
    }
}

#[derive(Default)]
pub(super) struct Schedule {
    fixed: BTreeMap<(usize, i32), BTreeMap<usize, Application>>,
    depletion: Option<dep::IrrigationDepletionFile>,
}

impl Schedule {
    pub fn read(
        dir: &Path,
        fixed: Option<&str>,
        depletion: Option<&str>,
        ofes: usize,
    ) -> Result<Self, Box<dyn Error>> {
        let mut schedule = Self::default();
        if let Some(name) = fixed {
            let file = fix::parse_fixeddate_file(dir.join(name), fix::ParseMode::Compatibility)?;
            schedule.load_fixed(file, ofes)?;
        }
        if let Some(name) = depletion {
            let options = dep::IrrigationDepletionParserOptions {
                expected_element_count: Some(ofes),
                // IRRIG consumes a successor at the previous period's end.
                // Its own end can be zero (termination) or later than the
                // next OFE's end, so it is not the stream ordering key.
                enforce_continuation_order: false,
                expected_system_type: Some(dep::IrrigationSystemType::Sprinkler),
                ..dep::IrrigationDepletionParserOptions::compatibility()
            };
            let file = dep::parse_irrigation_depletion_from_path(
                dir.join(name),
                options,
                &Default::default(),
            )?;
            if !file.initialization_complete
                || file.max_depth_m.is_none()
                || file.periods.iter().any(|r| {
                    r.element_id > ofes || (r.start_doy > 0 && r.depletion_trigger_ratio <= 0.)
                })
            {
                return Err("invalid sprinkler depletion schedule".into());
            }
            let mut ends = vec![None; ofes];
            for period in &file.periods {
                let last = &mut ends[period.element_id - 1];
                if let Some(end) = *last {
                    if end == (0, 0)
                        || (period.start_doy != 0 && (period.start_year, period.start_doy) <= end)
                    {
                        return Err("overlapping or terminated sprinkler depletion period".into());
                    }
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
    ) -> Result<(), Box<dyn Error>> {
        if file.itemp != ofes
            || file.jtemp != 1
            || !file.initial_dates_complete
            || !file.event_stream_complete
        {
            return Err("expected a complete fixed sprinkler schedule for this hillslope".into());
        }
        // Unit 14 contains one pending date per OFE, then a single stream
        // of applications and replacement dates in simulation order.
        let mut pending = file.initial_records;
        for (i, row) in pending.iter().enumerate() {
            if row.ofeflg != i + 1 {
                return Err("fixed sprinkler OFE order mismatch".into());
            }
        }
        for event in file.events {
            let fix::FixedDateEvent::Sprinkler(event) = event else {
                return Err("expected sprinkler application".into());
            };
            let date = pending
                .iter_mut()
                .filter(|r| r.irday != 0)
                .min_by_key(|r| (r.iryr, r.irday, r.ofeflg))
                .ok_or("application after fixed sprinkler termination")?;
            let next = event.next_record;
            if next.ofeflg != date.ofeflg
                || date.iryr == 0
                || date.irday > 366
                || (next.irday != 0 && (next.iryr, next.irday) <= (date.iryr, date.irday))
            {
                return Err("invalid fixed sprinkler continuation".into());
            }
            let application =
                Application::checked(event.irdept as f32, event.irint as f32, event.nozzle as f32)?;
            self.fixed
                .entry((date.iryr, date.irday as i32))
                .or_default()
                .insert(date.ofeflg, application);
            *date = next;
        }
        if pending.iter().any(|date| date.irday != 0) {
            return Err("missing fixed sprinkler application".into());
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
        let dep::IrrigationPeriodData::Sprinkler(data) = &period.data else {
            return Err("expected sprinkler depletion period".into());
        };
        let (fraction, deficit) = depletion(layers, root, incoming);
        let depth = deficit * data.depth_ratio as f32;
        let min = if file.min_depth_m < 0.001 {
            0.025
        } else {
            file.min_depth_m as f32
        };
        if fraction <= period.depletion_trigger_ratio as f32 || depth < min {
            return Ok(Application::default());
        }
        *already_applied = true;
        Application::checked(
            depth.min(file.max_depth_m.unwrap() as f32),
            data.rate_m_per_s as f32,
            data.nozzle_factor as f32,
        )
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sprinkler_checks_rate_and_limits_operation_to_one_day() {
        assert_eq!(Application::checked(0., 0., 1.).unwrap().depth, 0.);
        assert!(Application::checked(0.01, 0., 1.).is_err());
        assert_eq!(
            Application::checked(0.02, 1e-7, 1.).unwrap().depth,
            86400. * 1e-7
        );
    }

    #[test]
    fn fixed_schedule_orders_ofes_and_carries_dates_across_new_year() {
        let input = "95.7\n2 1 2\n1 365 1\n2 365 1\n0.000005 0.025 0.5\n1 1 2\n0.000005 0.01 1\n2 0 0\n0.000005 0.02 1\n1 0 0\n";
        let file = fix::parse_fixeddate_str(input, fix::ParseMode::Compatibility).unwrap();
        let mut schedule = Schedule::default();
        schedule.load_fixed(file, 2).unwrap();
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
