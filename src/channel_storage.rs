//! Mixed reach on the accepted 600 s water grid. All stocks and
//! transfers are dry kg. Geometry and DCAP use Forest's US customary units.
use super::*;

use wepp_forest_rs::runfile::ExchangeParameters;

// Provenance slots distinguish first passage from any number of bed visits.
// The 99.1 cold start has no pre-existing material.
#[derive(Clone, Copy, Default, Debug, PartialEq)]
pub(in crate::channel) struct Load {
    hill: f64,
    channel: f64,
    stored_hill: f64,
    stored_channel: f64,
}
impl Load {
    fn total(self) -> f64 {
        self.hill + self.channel + self.stored_hill + self.stored_channel
    }
    fn add(&mut self, b: Self) {
        self.hill += b.hill;
        self.channel += b.channel;
        self.stored_hill += b.stored_hill;
        self.stored_channel += b.stored_channel;
    }
    fn split(self, fraction: f64) -> (Self, Self) {
        let part = Self {
            hill: self.hill * fraction,
            channel: self.channel * fraction,
            stored_hill: self.stored_hill * fraction,
            stored_channel: self.stored_channel * fraction,
        };
        (
            part,
            Self {
                hill: self.hill - part.hill,
                channel: self.channel - part.channel,
                stored_hill: self.stored_hill - part.stored_hill,
                stored_channel: self.stored_channel - part.stored_channel,
            },
        )
    }
    fn stored(self) -> Self {
        Self {
            stored_hill: self.hill + self.stored_hill,
            stored_channel: self.channel + self.stored_channel,
            ..Self::default()
        }
    }
    fn valid(self) -> bool {
        [
            self.hill,
            self.channel,
            self.stored_hill,
            self.stored_channel,
        ]
        .iter()
        .all(|&x| x >= 0. && x.is_finite())
    }
}

#[derive(Default, Clone, Copy)]
struct Ledger {
    opening: Load,
    suspended_start: Load,
    suspended_end: Load,
    local: f64,
    incoming: Load,
    fresh: f64,
    released: Load,
    deposited: Load,
    outgoing: Load,
    closing: Load,
}
#[derive(Clone, Default)]
pub(in crate::channel) struct Inventory<const C: usize = 5>
where
    [Load; C]: Default,
{
    loose: [Load; C],
    suspended: [Load; C],
    parameters: ExchangeParameters,
}
pub(in crate::channel) struct History {
    loads: Box<[[Load; 5]; N]>,
    day: [Ledger; 5],
}
impl History {
    pub(super) fn new(stock: &Inventory) -> Box<Self> {
        Box::new(Self {
            loads: Box::new([[Load::default(); 5]; N]),
            day: stock.loose.map(|opening| Ledger {
                opening,
                ..Ledger::default()
            }),
        })
    }
}

// Well-mixed throughflow. A = wetted plan area (ft²), q in ft³/s.
// The mobility factor interpolates between still-water settling and
// turbulent suspension using the Rouse number P = ws / (kappa u*).
// P/(1+P) is a hypothesis for testing, not a calibrated fall velocity.
fn transmission(fall: f64, area: f64, q: f64, shear: f64) -> f64 {
    const KAPPA: f64 = 0.4;
    // Use the same water mass density as the Yalin calculation.
    use crate::channel_capacity::WS18_MSDH2O as WATER_DENSITY_SLUG_FT3;
    if fall == 0. {
        return 1.;
    }
    let mixing = KAPPA * (shear / WATER_DENSITY_SLUG_FT3).sqrt();
    let settling = fall * (fall / (fall + mixing));
    q / (q + settling * area)
}

impl<const C: usize> Inventory<C>
where
    [Load; C]: Default,
{
    pub(in crate::channel) fn new(parameters: ExchangeParameters) -> Self {
        Self {
            parameters,
            ..Self::default()
        }
    }

    // Read the persistent inventory directly. History is optional and
    // contains transfers as well as stocks, including repeat bed visits.
    pub(in crate::channel) fn report_terminal(
        &self,
        element: i32,
        out: &mut impl Write,
    ) -> std::io::Result<()> {
        for (k, (&bed, &suspended)) in self.loose.iter().zip(&self.suspended).enumerate() {
            if bed.total() > 0. || suspended.total() > 0. {
                let held = suspended.stored();
                writeln!(
                    out,
                    "channel_element={element} class={} bed_hill_kg={} bed_channel_kg={} suspended_hill_kg={} suspended_channel_kg={}",
                    k + 1,
                    bed.stored_hill,
                    bed.stored_channel,
                    held.stored_hill,
                    held.stored_channel
                )?;
            }
        }
        Ok(())
    }

    fn advance(
        &mut self,
        incoming: [Load; C],
        fresh: f64,
        release: f64,
        fractions: [f64; C],
        pass: [f64; C],
        limit: [f64; C],
    ) -> Result<[Ledger; C], Box<dyn Error>> {
        let mut result = [Ledger::default(); C];
        for k in 0..C {
            let opening = self.loose[k];
            let (released, mut closing) = opening.split(release);
            let fresh = fresh * fractions[k];
            let mut available = incoming[k];
            available.add(released);
            available.channel += fresh;
            let amount = available.total();
            let fraction = if amount > 0. {
                pass[k].min(limit[k] / amount)
            } else {
                0.
            };
            let (outgoing, deposit) = available.split(fraction);
            let deposited = deposit.stored();
            closing.add(deposited);
            if !([incoming[k], released, closing, outgoing, deposited]
                .iter()
                .all(|v| v.valid())
                && fresh >= 0.
                && fresh.is_finite()
                && limit[k] >= 0.
                && limit[k].is_finite()
                && (0.0..=1.).contains(&pass[k])
                && (0.0..=1.).contains(&release))
            {
                return Err(format!("invalid storage exchange in class {}", k + 1).into());
            }
            // Bound roundoff in splitting, mixing and summing the two pathways per origin.
            let left = opening.total() + incoming[k].total() + fresh;
            for (a, b) in [
                (
                    opening.stored_hill + incoming[k].hill + incoming[k].stored_hill,
                    closing.stored_hill + outgoing.hill + outgoing.stored_hill,
                ),
                (
                    opening.stored_channel
                        + incoming[k].channel
                        + incoming[k].stored_channel
                        + fresh,
                    closing.stored_channel + outgoing.channel + outgoing.stored_channel,
                ),
                (left, closing.total() + outgoing.total()),
            ] {
                if !a.is_finite() || !b.is_finite() || (a - b).abs() > 16. * f64::EPSILON * a.max(b)
                {
                    return Err(format!("class {} storage imbalance {a} vs {b} kg", k + 1).into());
                }
            }
            result[k] = Ledger {
                opening,
                incoming: incoming[k],
                fresh,
                released,
                deposited,
                outgoing,
                closing,
                ..Default::default()
            };
        }
        self.loose = result.map(|v| v.closing);
        Ok(result)
    }

    // One uniform section per reach. Slot 1 is the representative DCAP
    // geometry for this mode. Never run the ten-segment solver on this bed.
    fn step(
        &mut self,
        bed: &mut Bed,
        incoming: [Load; C],
        g: &Geometry,
        q_m3_s: f32,
        critical: f64,
        bare: f64,
        particles: &[(f64, f64, f64, f64); C],
        dt: f64,
    ) -> Result<[Ledger; C], Box<dyn Error>> {
        if q_m3_s <= 0. {
            return self.advance(incoming, 0., 0., [0.; C], [0.; C], [0.; C]);
        }
        let q = f64::from(q_m3_s * CHANNEL_FT3_PER_M3);
        let length = f64::from(g.length) * 3.281;
        let sf = f64::from(g.slope).atan().sin();
        let (w, shear) = sediment_section(
            q,
            sf,
            critical,
            bare,
            f64::from(g.rough),
            bed.bottom[1],
            bed.depth_ft[1] <= 1e-4,
        );
        // The well-mixed reach exposes the mobile load to the entire wetted
        // footprint. Both area and the mass budget use the same width.
        let area = length * w;
        let budget = bed.erodibility * (shear - critical).max(0.) * area * dt * KG_PER_LB;
        if !(budget.is_finite() && budget >= 0. && area.is_finite() && area > 0.) {
            return Err("invalid entrainment budget or reach area".into());
        }
        // Shares come from opening stocks only. A released grain can
        // settle again here but cannot be released twice in one step.
        let stock = self.loose.iter().map(|m| m.total()).sum::<f64>();
        // Reserve at most this share of the shear budget for the opening
        // deposit. Any unused allowance remains available for fresh erosion.
        let mobilized = (self.parameters.release_share * budget).min(stock);
        let release = if stock > 0. { mobilized / stock } else { 0. };
        let mut trial = bed.clone();
        let fresh = if budget > mobilized {
            let rate = trial.rate(
                1,
                shear,
                critical,
                w,
                Clock::Interval(dt),
                (budget - mobilized) / budget,
                (budget - mobilized) / (area * dt * KG_PER_LB),
                q,
                sf,
                bare,
            )?;
            rate * length * dt * KG_PER_LB
        } else {
            0.
        };
        // DCAP reports the realized rate in lb/(ft s). Check both gross
        // removals against the original budget before accepting the state.
        let removed = release * stock + fresh;
        if !removed.is_finite() || removed - budget > 16. * f64::EPSILON * budget {
            return Err(
                format!("removed {removed} kg exceeds entrainment budget {budget} kg").into(),
            );
        }
        // Normalize the rounded PRTCMP fractions to partition fresh mass once.
        let sum = particles.iter().map(|p| p.2).sum::<f64>();
        let fractions = particles.map(|p| p.2 / sum);
        // Yalin accepts lb/(ft s). Its capacity caps export only.
        let scale = w * dt * KG_PER_LB;
        let supply: [f64; C] = std::array::from_fn(|k| {
            (incoming[k].total() + release * self.loose[k].total() + fresh * fractions[k]) / scale
        });
        let cap = crate::channel_capacity::ws18_trncap(
            shear,
            &supply,
            &particles.map(|p| p.0),
            &particles.map(|p| p.1),
        );
        let pass = particles.map(|p| transmission(p.3, self.parameters.settling * area, q, shear));
        let transfer = self.advance(
            incoming,
            fresh,
            release,
            fractions,
            pass,
            cap.map(|c| c * scale),
        )?;
        *bed = trial;
        Ok(transfer)
    }
}

impl History {
    pub(super) fn route(
        &mut self,
        stock: &mut Inventory,
        bed: &mut Bed,
        index: usize,
        local: Mass,
        water_store: f64,
        parents: &[&Transport],
        g: &Geometry,
        q: f32,
        critical: f64,
        bare: f64,
        particles: &[(f64, f64, f64, f64); 5],
    ) -> Result<ReachSediment, Box<dyn Error>> {
        let mut input = local.map(|hill| Load {
            hill,
            ..Load::default()
        });
        for parent in parents {
            let src = &parent.history.as_ref().expect("storage parent").loads[index];
            for (x, y) in input.iter_mut().zip(src) {
                x.add(*y);
            }
        }
        // Conservative mixing before bed exchange. Water still in the
        // reach retains its share, including across a zero-outlet front.
        // Without residual water, stranded grains settle on the dry bed.
        let opening = stock.suspended;
        let out = f64::from(q) * f64::from(DT);
        let mut closing = [Load::default(); 5];
        let through = std::array::from_fn(|k| {
            let mut supply = opening[k];
            supply.add(input[k]);
            let (moving, held) = supply.split(if water_store > 0. {
                out / (out + water_store)
            } else {
                1.
            });
            closing[k] = held;
            moving
        });
        let rows = stock.step(bed, through, g, q, critical, bare, particles, f64::from(DT))?;
        stock.suspended = closing;
        let mut step = ReachSediment::default();
        for (k, r) in rows.iter().enumerate() {
            let d = &mut self.day[k];
            d.local += local[k];
            d.incoming.add(input[k]);
            if index == 0 {
                d.suspended_start = opening[k];
            }
            d.suspended_end = closing[k];
            step.exchange.opening[k] = opening[k].total();
            step.exchange.closing[k] = closing[k].total();
            d.fresh += r.fresh;
            d.released.add(r.released);
            d.deposited.add(r.deposited);
            d.outgoing.add(r.outgoing);
            d.closing = r.closing;
            self.loads[index][k] = r.outgoing;
            step.export_by_class_kg[k] = r.outgoing.total();
            step.exchange.det[k] = r.fresh;
            step.exchange.release[k] = r.released.total();
            step.exchange.dep[k] = r.deposited.total();
        }
        Ok(step)
    }
}

pub(in crate::channel) struct Report {
    file: BufWriter<fs::File>,
    network: [Ledger; 5],
}
impl Report {
    pub(super) fn new(path: &Path) -> std::io::Result<Self> {
        let mut file = BufWriter::new(fs::File::create_new(path)?);
        writeln!(
            file,
            "year,day,element,class,opening_hill_kg,opening_channel_kg,local_hill_kg,in_hill_kg,in_channel_kg,fresh_kg,released_hill_kg,released_channel_kg,deposited_hill_kg,deposited_channel_kg,out_hill_kg,out_channel_kg,out_stored_hill_kg,out_stored_channel_kg,closing_hill_kg,closing_channel_kg,opening_suspended_hill_kg,opening_suspended_channel_kg,closing_suspended_hill_kg,closing_suspended_channel_kg"
        )?;
        Ok(Self {
            file,
            network: [Ledger::default(); 5],
        })
    }
    pub(in crate::channel) fn record(
        &mut self,
        year: i32,
        j: i32,
        element: i32,
        history: &History,
        selected: bool,
        outlet: bool,
    ) -> std::io::Result<()> {
        for (k, r) in history.day.iter().enumerate() {
            if selected {
                self.row(year, j, element, k, *r)?;
            }
            let d = &mut self.network[k];
            d.opening.add(r.opening);
            d.suspended_start.add(r.suspended_start);
            d.suspended_end.add(r.suspended_end);
            d.local += r.local;
            d.incoming.hill += r.local;
            d.fresh += r.fresh;
            d.released.add(r.released);
            d.deposited.add(r.deposited);
            d.closing.add(r.closing);
            if outlet {
                d.outgoing = r.outgoing;
                let row = std::mem::take(d);
                self.row(year, j, 0, k, row)?;
            }
        }
        Ok(())
    }
    fn row(&mut self, year: i32, j: i32, element: i32, k: usize, r: Ledger) -> std::io::Result<()> {
        let i = r.incoming.stored();
        let o = r.outgoing.stored();
        write!(self.file, "{year},{j},{element},{}", k + 1)?;
        for x in [
            r.opening.stored_hill,
            r.opening.stored_channel,
            r.local,
            i.stored_hill,
            i.stored_channel,
            r.fresh,
            r.released.stored_hill,
            r.released.stored_channel,
            r.deposited.stored_hill,
            r.deposited.stored_channel,
            o.stored_hill,
            o.stored_channel,
            r.outgoing.stored_hill,
            r.outgoing.stored_channel,
            r.closing.stored_hill,
            r.closing.stored_channel,
            r.suspended_start.stored().stored_hill,
            r.suspended_start.stored().stored_channel,
            r.suspended_end.stored().stored_hill,
            r.suspended_end.stored().stored_channel,
        ] {
            write!(self.file, ",{x}")?;
        }
        writeln!(self.file)
    }
    pub(super) fn flush(mut self) -> std::io::Result<()> {
        self.file.flush()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn mr14_terminal_snapshot_preserves_origins_and_excludes_empty_classes() {
        let mut stock = Inventory::<5>::default();
        stock.loose[1].stored_hill = 5.;
        stock.loose[1].stored_channel = 7.;
        stock.suspended[1] = Load {
            hill: 1.,
            stored_hill: 2.,
            channel: 4.,
            stored_channel: 8.,
        };
        let mut log = Vec::new();
        stock.report_terminal(2, &mut log).unwrap();
        assert_eq!(log, b"channel_element=2 class=2 bed_hill_kg=5 bed_channel_kg=7 suspended_hill_kg=3 suspended_channel_kg=12\n");
    }

    #[test]
    fn partial_mobility_allocates_the_balance_to_incision() {
        let (g, particles) = super::super::super::tests::matched_water_fixture();
        let pulse = |share, settling, loose| {
            let mut bed = Bed::new(900., 0.0001, 1e-6, 2.3);
            let mut stock = Inventory::<5>::new(ExchangeParameters {
                release_share: share,
                settling,
            });
            stock.loose[4].stored_hill = loose;
            let ledger = stock
                .step(
                    &mut bed,
                    [Load::default(); 5],
                    &g,
                    1.,
                    0.0105,
                    0.03,
                    &particles,
                    600.,
                )
                .unwrap();
            let fresh = ledger.iter().map(|r| r.fresh).sum::<f64>();
            (
                fresh,
                ledger[4].released.stored_hill,
                ledger[4].outgoing.stored_hill,
            )
        };
        let budget = pulse(1., 1., 0.).0;
        assert!(budget > 0.);
        for share in [0., 0.25, 0.5, 1.] {
            let (fresh, release, export) = pulse(share, 1., 2. * budget);
            assert!((release - budget * share).abs() < 16. * f64::EPSILON * budget);
            assert!((fresh + release - budget).abs() < 16. * f64::EPSILON * budget);
            assert!(export <= release);
        }
        let (a, b, c) = pulse(0.5, 0., 2. * budget);
        let (x, y, z) = pulse(0.5, 1., 2. * budget);
        assert_eq!((a, b), (x, y));
        assert!(c > z && z > 0.);
    }

    #[test]
    fn a_pulse_survives_drought_and_repeated_storage_without_losing_its_origin() {
        let mut stock = Inventory::<10>::default();
        let empty = [Load::default(); 10];
        let mut input = empty;
        input[9].hill = 8.;
        let mut fractions = [0.; 10];
        fractions[9] = 1.;
        let first = stock
            .advance(input, 2., 0., fractions, [0.5; 10], [100.; 10])
            .unwrap();
        assert_eq!(first[9].outgoing.hill, 4.);
        assert_eq!(first[9].outgoing.channel, 1.);
        assert_eq!(first[9].closing.total(), 5.);
        let saved = stock.clone();
        let mut restarted = saved.clone();
        let (g, particles) = super::super::super::tests::matched_water_fixture();
        let dry = stock
            .step(
                &mut Bed::new(900., 0.0001, 1e-6, 2.3),
                empty,
                &g,
                0.,
                0.01,
                0.03,
                &[particles[0]; 10],
                600.,
            )
            .unwrap();
        assert_eq!(dry[9].released.total(), 0.);
        assert_eq!(stock.loose, saved.loose);
        for bed in [&mut stock, &mut restarted] {
            let event = bed
                .advance(empty, 0., 1., fractions, [1.; 10], [2.5; 10])
                .unwrap();
            assert_eq!(event[9].released.total(), 5.);
            assert_eq!(event[9].outgoing.stored_hill, 2.);
            assert_eq!(event[9].outgoing.stored_channel, 0.5);
            assert_eq!(event[9].deposited.total(), 2.5);
            let flush = bed
                .advance(empty, 0., 1., fractions, [1.; 10], [100.; 10])
                .unwrap();
            assert_eq!(event[9].outgoing, flush[9].outgoing);
            assert_eq!(bed.loose, empty);
            let exhausted = bed
                .advance(empty, 0., 1., fractions, [1.; 10], [100.; 10])
                .unwrap();
            assert!(exhausted.iter().all(|e| e.outgoing.total() == 0.));
        }
        assert_eq!(restarted.loose, stock.loose);
    }

    #[test]
    fn release_uses_the_same_budget_as_fresh_incision() {
        let (g, particles) = super::super::super::tests::matched_water_fixture();
        let mut bed = Bed::new(900., 0.0001, 1e-6, 2.3);
        let mut control = bed.clone();
        let empty = [Load::default(); 5];
        let mut stock = Inventory::<5>::default();
        let base = Inventory::<5>::default()
            .step(&mut control, empty, &g, 1., 0.0105, 0.03, &particles, 600.)
            .unwrap();
        let gross = base.iter().map(|v| v.fresh).sum::<f64>();
        assert!(gross > 0.);
        let mut pulse = empty;
        pulse[4].hill = 1.5 * gross;
        let arrival = stock
            .step(&mut bed, pulse, &g, 0., 0.0105, 0.03, &particles, 600.)
            .unwrap();
        assert_eq!(arrival[4].closing, pulse[4].stored());
        let start = bed.depth_ft;
        let first = stock
            .step(&mut bed, empty, &g, 1., 0.0105, 0.03, &particles, 600.)
            .unwrap();
        assert_eq!(bed.depth_ft, start);
        assert_eq!(first.iter().map(|v| v.fresh).sum::<f64>(), 0.);
        assert!((first[4].released.stored_hill - gross).abs() <= 8. * f64::EPSILON * gross);
        assert!(first[4].outgoing.stored_hill > 0.);
        // Start with half the budget in loose mass. Only half the control
        // incision can be charged to fresh substrate.
        stock.loose[4].stored_hill = gross / 2.;
        let second = stock
            .step(&mut bed, empty, &g, 1., 0.0105, 0.03, &particles, 600.)
            .unwrap();
        assert_eq!(second[4].released.stored_hill, gross / 2.);
        let fresh = second.iter().map(|v| v.fresh).sum::<f64>();
        assert!((fresh - gross / 2.).abs() <= 8. * f64::EPSILON * gross);
        assert!(
            (2. * (start[1] - bed.depth_ft[1]) - (start[1] - control.depth_ft[1])).abs()
                <= 2. * f64::EPSILON * start[1]
        );
    }

    #[test]
    fn settling_responds_to_exposure_and_mixing_below_capacity() {
        assert_eq!(transmission(0., 1., 1., 0.), 1.);
        assert_eq!(transmission(0.01, 100., 1., 0.), 0.5);
        let p = transmission(0.01, 100., 1., 0.2);
        assert!(p > 0.5 && p < 1.);
        assert!(transmission(0.01, 200., 1., 0.2) < p);
        assert!(transmission(0.01, 100., 2., 0.2) > p);
        assert!(transmission(0.02, 100., 1., 0.2) < p);
    }

    #[test]
    fn midnight_confluence_carries_both_origins_through_a_dry_day() {
        let (g, particles) = super::super::super::tests::matched_water_fixture();
        let grid = WaterGrid::default();
        let source = |k, load: Load| {
            let mut h = History::new(&Inventory::default());
            let mut masses = [[0.; 5]; N];
            h.loads[N - 1][k] = load;
            masses[N - 1][k] = load.total();
            Transport {
                history: Some(h),
                load: masses,
                dry: 0.,
                residual: 0.,
                local: 0.,
            }
        };
        let left = source(
            4,
            Load {
                hill: 6.,
                ..Default::default()
            },
        );
        let right = source(
            4,
            Load {
                stored_channel: 3.,
                ..Default::default()
            },
        );
        let mut bed = Bed::new(900., 0.0001, 1e-6, 2.3);
        let mut stock = Inventory::default();
        let route_day =
            |out: &Rates, parents: &[&Transport], bed: &mut Bed, stock: &mut Inventory| {
                super::super::route(
                    &grid,
                    out,
                    &Default::default(),
                    [None; 3],
                    parents,
                    &g,
                    0.0105,
                    0.03,
                    &particles,
                    bed,
                    Some(stock),
                )
                .unwrap()
                .1
            };
        let dry = [0.; N + 1];
        let first = route_day(&dry, &[&left, &right], &mut bed, &mut stock);
        assert_eq!(first.dry, 9.);
        assert_eq!(stock.loose[4].stored_hill, 6.);
        assert_eq!(stock.loose[4].stored_channel, 3.);
        let before = stock.clone();
        route_day(&dry, &[], &mut bed, &mut stock);
        assert_eq!(stock.loose, before.loose);
        let mut surge = dry;
        surge[0] = 2.;
        let pulse = route_day(&surge, &[], &mut bed, &mut stock);
        let delivered = pulse.history.unwrap().loads[0][4];
        assert!(delivered.stored_channel > 0.);
        assert_eq!(delivered.stored_hill, 2. * delivered.stored_channel);
        assert_eq!(delivered.hill + delivered.channel, 0.);
        let balance = stock.loose[4].total() + delivered.total() - first.dry;
        assert!(balance.abs() <= 4. * f64::EPSILON * first.dry);
        assert!(pulse.load[1..].iter().all(|m| *m == [0.; 5]));
    }

    #[test]
    fn failed_trial_cannot_change_geometry_or_stock() {
        let (g, mut particles) = super::super::super::tests::matched_water_fixture();
        let mut bed = Bed::new(900., 0.0001, 1e-6, 2.3);
        let start = bed.depth_ft;
        let mut stock = Inventory::<5>::default();
        particles[4].3 = f64::NAN;
        assert!(
            stock
                .step(
                    &mut bed,
                    [Load::default(); 5],
                    &g,
                    1.,
                    0.0105,
                    0.03,
                    &particles,
                    600.
                )
                .is_err()
        );
        assert_eq!(bed.depth_ft, start);
        assert_eq!(stock.loose, [Load::default(); 5]);
    }
    #[test]
    fn conservative_front_retains_classes_until_the_water_leaves() {
        let (g, particles) = super::super::super::tests::matched_water_fixture();
        let mut bed = Bed::new(900., 0.0001, 0., 2.3);
        let mut stock = Inventory::new(ExchangeParameters {
            settling: 0.,
            release_share: 0.,
        });
        let mut day = History::new(&stock);
        let pulse = [0.001, 0.002, 0.003, 0.004, 0.005];
        for (i, water, q, held, export) in [
            (N - 1, 1200., 0., 1., 0.),
            (0, 600., 1., 0.5, 0.5),
            (1, 0., 1., 0., 0.5),
        ] {
            if i == 0 {
                day = History::new(&stock);
            }
            let local = if i == N - 1 { pulse } else { [0.; 5] };
            let step = day
                .route(
                    &mut stock,
                    &mut bed,
                    i,
                    local,
                    water,
                    &[],
                    &g,
                    q,
                    0.0105,
                    0.03,
                    &particles,
                )
                .unwrap();
            for (k, kg) in pulse.into_iter().enumerate() {
                assert_eq!(stock.loose[k].total(), 0.);
                assert_eq!(stock.suspended[k].hill, held * kg);
                assert_eq!(step.export_by_class_kg[k], export * kg);
                step.exchange.check(k, local[k], export * kg, 1).unwrap();
            }
        }
    }
}
