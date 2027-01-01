//! Replay the accepted water steps for a single dissolved species. Units
//! are kg and m³ across a face, including the last face of the day.
#[cfg(test)]
use super::super::wave::CELLS;
use super::super::{
    hourly::{HOUR, History},
    wave::{Arrival, Step},
};
use super::Result;
const DAY: f64 = 24. * HOUR;

#[derive(Debug, Default, Clone, PartialEq)]
pub(super) struct Packet {
    water: Arrival,
    kg: f64,
}

/// The receiving OFE owns one of these per species. Adjacent OFEs share
/// one face. Its midnight packets are due at the next day's first step.
#[derive(Debug, Clone, PartialEq)]
pub(super) struct Runon {
    pending: Vec<Packet>,
    returning: f64,
    mobile: Vec<f64>,
    retained: Vec<f64>,
}

#[derive(Default)]
pub(super) struct Delivery {
    pub accepted: f64,
    pub infiltrated: f64,
    pub outgoing: Vec<Packet>,
}

impl Runon {
    pub fn new(cells: usize) -> Self {
        Self {
            pending: Vec::new(),
            returning: 0.,
            mobile: vec![0.; cells],
            retained: vec![0.; cells],
        }
    }

    pub fn pending(&self) -> f64 {
        self.pending.iter().map(|p| p.kg).sum()
    }

    pub fn stock(&self) -> f64 {
        self.returning + self.mobile.iter().chain(&self.retained).sum::<f64>()
    }

    // Follow Ponding::step's local-first intake, then capture, spill
    // and upwind flux. Implicit transfers use a shared interval.
    fn step(&mut self, step: &Step, soil: &mut f64, connected: bool) -> f64 {
        let Some(mixing) = &step.mixing else {
            debug_assert_eq!(self.stock(), 0.);
            return 0.;
        };
        let withdraw = |mass: &mut f64, fraction: f64| {
            let kg = *mass * fraction;
            *mass -= kg;
            kg
        };
        let mut upstream = 0.;
        for (i, (m, w)) in mixing.iter().zip(step.strips).enumerate() {
            let local = &mut self.retained[i];
            let moving = &mut self.mobile[i];
            if connected {
                *moving += upstream;
            }
            *soil += withdraw(local, m.local_entry) + withdraw(moving, m.reinfiltration);
            let spill = withdraw(local, m.spill);
            *local += withdraw(moving, m.capture);
            *moving += spill;
            let out = if w.out > 0. {
                withdraw(moving, w.out / w.mobile)
            } else {
                0.
            };
            if !connected {
                *moving += upstream;
            }
            upstream = out;
        }
        upstream
    }

    pub fn advance(&mut self, history: &History, incoming: Vec<Packet>) -> Result<Delivery> {
        let mut due = std::mem::take(&mut self.pending);
        for mut p in incoming {
            if p.water.at_s == DAY {
                p.water.at_s = 0.;
                self.pending.push(p);
            } else {
                due.push(p);
            }
        }
        let mut due = due.into_iter().peekable();
        let mut intake = history.intake.iter().peekable();
        let mut d = Delivery::default();
        let mut rate = 0.;
        for step in history.steps.iter() {
            while let Some(water) = intake.next_if(|w| w.at_s == step.start) {
                let mut accepted = Arrival {
                    at_s: step.start,
                    ..Default::default()
                };
                while let Some(p) = due.next_if(|p| p.water.at_s == step.start) {
                    accepted.direct_m3 += p.water.direct_m3;
                    accepted.return_m3 += p.water.return_m3;
                    d.accepted += p.kg;
                    if p.water.return_m3 > 0. {
                        self.returning += p.kg;
                        rate = p.kg / HOUR;
                    } else {
                        self.mobile[0] += p.kg;
                    }
                    // Only opening arrivals are combined in Timed::solve.
                    if history.connected || step.start != 0. {
                        break;
                    }
                }
                if accepted != *water {
                    return Err(format!(
                        "dissolved carrier {accepted:?} differs from intake {water:?}"
                    )
                    .into());
                }
            }
            if self.returning > 0. {
                // Supply dissolved mass in proportion to the remaining water.
                let end = ((step.start / HOUR).floor() + 1.) * HOUR;
                let amount = if step.end == end {
                    self.returning
                } else {
                    (rate * step.dt).min(self.returning)
                };
                self.returning -= amount;
                self.mobile[0] += amount;
            }
            let kg = self.step(&step, &mut d.infiltrated, history.connected);
            let direct_m3 = step.outlet_depth() * history.area_m2;
            if direct_m3 > 0. {
                d.outgoing.push(Packet {
                    water: Arrival {
                        at_s: if history.connected {
                            step.start
                        } else {
                            step.end
                        },
                        direct_m3,
                        return_m3: 0.,
                    },
                    kg,
                });
            }
        }
        if due.next().is_some() || intake.next().is_some() {
            return Err("unmatched water or dissolved crossing".into());
        }
        // Furrow tails and saturation return enter at the toe, outside
        // the direct wave. Explicit steps finish before soil closure.
        // Connected steps start after the previous hour's closure.
        for t in &history.furrow {
            if t.outlet > 0. {
                d.outgoing.push(Packet {
                    water: Arrival {
                        at_s: t.end,
                        direct_m3: t.outlet * history.area_m2,
                        return_m3: 0.,
                    },
                    kg: 0.,
                });
            }
        }
        for (h, &return_m3) in history.returns_m3.iter().enumerate() {
            if return_m3 > 0. {
                d.outgoing.push(Packet {
                    water: Arrival {
                        at_s: (h + 1) as f64 * HOUR,
                        direct_m3: 0.,
                        return_m3,
                    },
                    kg: 0.,
                });
            }
        }
        d.outgoing.sort_by(|a, b| {
            a.water.at_s.total_cmp(&b.water.at_s).then_with(|| {
                let later = |p: &Packet| (p.water.direct_m3 > 0.) == history.connected;
                later(a).cmp(&later(b))
            })
        });
        Ok(d)
    }
}

impl Delivery {
    pub fn volume(&self) -> f64 {
        self.outgoing.iter().map(|p| p.water.volume()).sum()
    }

    // Local mobilization uses WEPP-WQ's daily mixed donor. Already
    // dissolved runon has first claim on each packet's solubility.
    pub fn enrich(&mut self, stock: &mut f64, area_ha: f64, request: f64, limit_kg_m3: f64) -> f64 {
        let volume = self.volume();
        if volume == 0. {
            return 0.;
        }
        let concentration = request.min(*stock) * area_ha / volume;
        let mut export = 0.;
        let mut local = 0.;
        for p in &mut self.outgoing {
            let v = p.water.volume();
            let capacity = (limit_kg_m3 * v - p.kg).max(0.);
            let extra = (concentration * v)
                .min(capacity)
                .min((*stock * area_ha - local).max(0.));
            p.kg += extra;
            local += extra;
            export += p.kg;
        }
        // Debit once so many tiny packets cannot round away against a
        // large soil inventory.
        *stock -= (local / area_ha).min(*stock);
        export / area_ha
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::continuous::{hourly::Timed, wave::Wave};
    use crate::event::ponding::Plane;

    fn packet(at_s: f64, direct_m3: f64, return_m3: f64, kg: f64) -> Packet {
        Packet {
            water: Arrival {
                at_s,
                direct_m3,
                return_m3,
            },
            kg,
        }
    }

    #[test]
    fn connected_return_precedes_new_direct_water_at_the_same_hour() {
        use crate::continuous::wave::{Mixing, Strip};
        let mut history = History {
            connected: true,
            area_m2: 1.,
            ..Default::default()
        };
        history.returns_m3[0] = 0.06;
        let dt = HOUR / crate::pass_day::PER_HOUR as f64;
        let step = |history: &mut History, depth| {
            history.steps.push(Step {
                start: HOUR,
                end: HOUR + dt,
                dt,
                rain_rate: 0.,
                strips: &[Strip {
                    spill: 0.,
                    mobile: depth,
                    out: depth,
                }],
                mixing: Some(&[Mixing::default()]),
            })
        };
        step(&mut history, 0.01);
        let mut packets = Runon::new(1).advance(&history, vec![]).unwrap().outgoing;
        // D6 sends completed soil return before it routes the next interval.
        history.intake = vec![
            packet(HOUR, 0., 0.06, 0.).water,
            packet(HOUR, 0.01, 0., 0.).water,
        ];
        history.returns_m3[0] = 0.;
        history.steps = Default::default();
        step(&mut history, 0.02);
        for p in &mut packets {
            p.kg = p.water.volume();
        }
        let mut receiver = Runon::new(1);
        let delivery = receiver.advance(&history, packets).unwrap();
        assert!((delivery.outgoing[0].kg - 0.02).abs() < f64::EPSILON);
        assert!((receiver.stock() - 0.05).abs() < f64::EPSILON);
    }

    #[test]
    fn mr13_midnight_uses_the_same_first_step_and_drains_as_one_wave() {
        let solve = |mut surface: Wave, opening, packets: &[Packet]| {
            surface.track_runon = true;
            let water = packets.iter().map(|p| p.water).collect::<Vec<_>>();
            let plane = Plane {
                length: 10.,
                alpha: 1.,
                ks: 1e-6,
                depression: 0.001,
                suction: 0.,
                percolation: 0.,
            };
            Timed::solve(surface, plane, 2., 0., &[], 0., 40., opening, &water).0
        };
        // Distinct concentrations in direct and return water. The new
        // shower arrives one second after the report.
        let input = |t| {
            vec![
                packet(t - 1., 0.1, 0., 0.0001),
                packet(t, 0.1, 0., 0.00002),
                packet(t, 0., 0.1, 0.00003),
                packet(t + 1., 0.1, 0., 0.00004),
            ]
        };
        let mut whole = solve(Wave::default(), Arrival::default(), &input(HOUR));
        let mut full = Runon::new(CELLS);
        let reference = full.advance(&whole.history, input(HOUR)).unwrap();
        let mut left = input(DAY);
        let mut right = left.split_off(3);
        right[0].water.at_s = 1.;
        let a = solve(Wave::default(), Arrival::default(), &left);
        let mut split = Runon::new(CELLS);
        let first = split.advance(&a.history, left).unwrap();
        assert_eq!(first.accepted, 0.0001);
        assert!(first.outgoing.is_empty());
        let terminal = split.clone();
        assert_eq!(split.pending(), 0.00005);
        assert!((first.infiltrated + split.stock() - first.accepted).abs() < f64::EPSILON);
        assert_eq!(split, terminal);
        let b = solve(a.closing, a.transit, &right);
        let step = b.history.steps.iter().next().unwrap();
        assert_eq!(step.start, 0.);
        assert!(step.end <= 1.);
        // Compare the first interval separately, before any new water.
        let mut short = b.history;
        let first_step = short.steps.prefix(1);
        let all_steps = std::mem::replace(&mut short.steps, first_step);
        let later_water = short.intake.split_off(1);
        let mut snapshot = terminal;
        let opening = snapshot.advance(&short, vec![]).unwrap();
        assert_eq!(opening.accepted, 0.00005);
        assert_eq!(snapshot.pending(), 0.);
        assert!(
            (snapshot.stock() + opening.infiltrated - split.stock() - opening.accepted).abs()
                < f64::EPSILON
        );
        let end = |h: &History| h.steps.iter().next_back().unwrap().end;
        let completion = end(&whole.history);
        let cut = whole
            .history
            .steps
            .iter()
            .position(|s| s.start == HOUR)
            .unwrap();
        whole.history.steps = whole.history.steps.prefix(cut + 1);
        whole.history.intake.truncate(3);
        let mut uninterrupted = Runon::new(CELLS);
        let early = uninterrupted
            .advance(&whole.history, input(HOUR)[..3].to_vec())
            .unwrap();
        assert_eq!(snapshot, uninterrupted);
        assert_eq!(end(&whole.history), end(&short) + HOUR);
        assert!((early.infiltrated - first.infiltrated - opening.infiltrated).abs() < f64::EPSILON);
        short.steps = all_steps;
        short.intake.extend(later_water);
        let last = split.advance(&short, right).unwrap();
        assert_eq!(full, split);
        assert_eq!(split, Runon::new(CELLS));
        assert_eq!(whole.closing, b.closing);
        assert!(!b.closing.active());
        assert_eq!(completion, end(&short) + HOUR);
        assert_eq!(last.outgoing.len(), reference.outgoing.len());
        assert!(!last.outgoing.is_empty());
        for (x, y) in reference.outgoing.iter().zip(&last.outgoing) {
            assert_eq!(x.kg, y.kg);
            assert!(
                (x.water.at_s - (HOUR + y.water.at_s)).abs() <= 2. * f64::EPSILON * x.water.at_s
            );
            assert!(x.kg <= x.water.volume() * 0.001 * (1. + CELLS as f64 * f64::EPSILON));
        }
        let out = last.outgoing.iter().map(|p| p.kg).sum::<f64>();
        assert!(out > 0. && last.infiltrated > 0.);
        assert!((out + last.infiltrated + first.infiltrated - 0.00019).abs() < f64::EPSILON);
    }

    #[test]
    fn mr13_no_dry_credit_and_only_available_dissolving_capacity() {
        let mut dry = Runon::new(CELLS);
        assert!(
            dry.advance(&History::default(), vec![packet(1., 1., 0., 0.001)])
                .is_err()
        );
        for amount in [0.0005_f64.next_down(), 0.0005, 0.0005_f64.next_up(), 1.] {
            let mut d = Delivery {
                outgoing: vec![packet(1., 1., 0., 0.0005), packet(2., 0., 1., 0.)],
                ..Default::default()
            };
            let mut stock = 0.002;
            let exported = d.enrich(&mut stock, 2., amount, 0.001);
            assert_eq!(d.outgoing[0].kg, (amount + 0.0005).min(0.001));
            assert_eq!(d.outgoing[1].kg, amount.min(0.001));
            assert!((exported * 2. + stock * 2. - 0.0045).abs() <= f64::EPSILON);
        }
    }
}
