//! Mixed reach on the accepted 600 s water grid. All stocks and
//! transfers are dry kg. Section hydraulics use Forest's US customary units.
use super::*;

use wepp_forest_rs::runfile::{ExchangeParameters, R3Response};

#[path = "channel_r3.rs"]
mod r3;
pub(super) use r3::WetStep;
// Two sediment exchanges per accepted 600 s MC4 water interval.
pub(in crate::channel) const UPDATES: usize = 2;

// Provenance slots distinguish first passage from any number of bed visits.
// The 99.1 cold start has no pre-existing material.
#[derive(Clone, Copy, Default, Debug, PartialEq)]
pub(in crate::channel) struct Load {
    // Subset of first-pass hillslope mass entering along the reach.
    // Keep it with suspended water until it enters the exchange calculation.
    side: f64,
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
        self.side += b.side;
        self.hill += b.hill;
        self.channel += b.channel;
        self.stored_hill += b.stored_hill;
        self.stored_channel += b.stored_channel;
    }
    fn scale(self, fraction: f64) -> Self {
        Self {
            side: self.side * fraction,
            hill: self.hill * fraction,
            channel: self.channel * fraction,
            stored_hill: self.stored_hill * fraction,
            stored_channel: self.stored_channel * fraction,
        }
    }
    fn split(self, fraction: f64) -> (Self, Self) {
        let part = self.scale(fraction);
        (
            part,
            Self {
                side: self.side - part.side,
                hill: self.hill - part.hill,
                channel: self.channel - part.channel,
                stored_hill: self.stored_hill - part.stored_hill,
                stored_channel: self.stored_channel - part.stored_channel,
            },
        )
    }
    fn stored(self) -> Stored {
        Stored {
            stored_hill: self.hill + self.stored_hill,
            stored_channel: self.channel + self.stored_channel,
        }
    }
    // Ordered bounds reject nonfinite values and negatives, including
    // subnormal negatives. Evaluate independent components together.
    #[expect(
        clippy::manual_range_contains,
        reason = "Evaluate both bounds without short-circuiting"
    )]
    fn valid(self) -> bool {
        [
            self.hill,
            self.channel,
            self.stored_hill,
            self.stored_channel,
        ]
        .iter()
        .fold(true, |ok, &x| ok & (x >= 0.) & (x <= f64::MAX))
    }
}

// Once sediment joins the bed it has exactly two possible origins.
// First-pass and lateral fractions exist only in moving loads.
#[derive(Clone, Copy, Default, Debug, PartialEq)]
pub(in crate::channel) struct Stored {
    stored_hill: f64,
    stored_channel: f64,
}

impl Stored {
    fn total(self) -> f64 {
        self.stored_hill + self.stored_channel
    }

    fn add(&mut self, other: Self) {
        self.stored_hill += other.stored_hill;
        self.stored_channel += other.stored_channel;
    }

    fn scale(self, fraction: f64) -> Self {
        Self {
            stored_hill: self.stored_hill * fraction,
            stored_channel: self.stored_channel * fraction,
        }
    }

    fn split(self, fraction: f64) -> (Self, Self) {
        let part = self.scale(fraction);
        (
            part,
            Self {
                stored_hill: self.stored_hill - part.stored_hill,
                stored_channel: self.stored_channel - part.stored_channel,
            },
        )
    }

    #[expect(
        clippy::manual_range_contains,
        reason = "Evaluate both bounds without short-circuiting"
    )]
    fn valid(self) -> bool {
        [self.stored_hill, self.stored_channel]
            .iter()
            .fold(true, |ok, &x| ok & (x >= 0.) & (x <= f64::MAX))
    }
}

#[derive(Default, Clone, Copy)]
struct ExchangeRow {
    transfer: Transfer,
    fresh: f64,
    released: Stored,
    deposited: Stored,
    outgoing: Load,
    closing: Stored,
}

#[derive(Default, Clone, Copy)]
struct Ledger {
    opening: Stored,
    suspended_start: Load,
    suspended_end: Load,
    local: f64,
    incoming: Load,
    fresh: f64,
    released: Stored,
    deposited: Stored,
    outgoing: Load,
    closing: Stored,
}
#[derive(Clone, Default)]
pub(in crate::channel) struct Inventory<const C: usize = 5>
where
    [Load; C]: Default,
    [Stored; C]: Default,
{
    pub(in crate::channel) trace_pollutants: bool,
    pub(in crate::channel) sources: Option<attribution::Sources>,
    loose: [Stored; C],
    suspended: [Load; C],
    parameters: ExchangeParameters,
    response: R3Response,
    // Cumulative fresh erosion in kg. Loose turnover never debits this reserve.
    cut_kg: f64,
}
/// Record the physical split once, independent of the pollutant panel size.
#[derive(Default, Clone, Copy)]
pub(in crate::channel) struct Transfer {
    pub head: f64,
    pub side: f64,
    // Fraction of the mixed bed reaching the mobile pool, then the
    // fraction of mobile load accepted by capacity, in R3 update order.
    pub updates: [(f64, f64); UPDATES],
}
pub(in crate::channel) struct Split {
    pub step: usize,
    pub through: f64,
    pub classes: [Transfer; 5],
}

pub(in crate::channel) struct History {
    pub(in crate::channel) splits: Vec<Split>,
    pub(super) loads: Vec<[Load; 5]>,
    day: [Ledger; 5],
}
impl History {
    pub(in crate::channel) fn stored_hill(&self) -> f64 {
        self.day.iter().map(|r| r.closing.stored_hill).sum()
    }

    pub(super) fn new(stock: &Inventory) -> Box<Self> {
        Box::new(Self {
            splits: Vec::new(),
            loads: Vec::new(),
            day: stock.loose.map(|opening| Ledger {
                opening,
                ..Ledger::default()
            }),
        })
    }
}

impl<const C: usize> Inventory<C>
where
    [Load; C]: Default,
    [Stored; C]: Default,
{
    pub(in crate::channel) fn new(parameters: ExchangeParameters, response: R3Response) -> Self {
        Self {
            parameters,
            response,
            ..Self::default()
        }
    }

    pub(in crate::channel) fn track_sources(
        &mut self,
        hills: [i32; 3],
        outlet: bool,
        threshold_kg: f64,
    ) {
        let mut sources = attribution::Sources::default();
        sources.hills = hills;
        sources.outlet = outlet;
        sources.threshold_kg = threshold_kg;
        self.sources = Some(sources);
    }
    pub(in crate::channel) fn loose_mass(&self) -> f64 {
        self.loose.iter().map(|s| s.total()).sum()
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
}

impl History {
    pub(super) fn route<'p>(
        &mut self,
        stock: &mut Inventory,
        index: usize,
        local: Mass,
        sides: Mass,
        water_store: f64,
        parents: impl Iterator<Item = &'p [Load; 5]>,
        q: f32,
        hydraulics: Option<&WetStep<5>>,
    ) -> Result<(ReachSediment, [Load; 5]), Box<dyn Error>> {
        let mut input: [Load; 5] = std::array::from_fn(|k| Load {
            hill: local[k],
            side: sides[k],
            ..Load::default()
        });
        for src in parents {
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
        let fraction = if water_store > 0. {
            out / (out + water_store)
        } else {
            1.
        };
        let through = std::array::from_fn(|k| {
            let mut supply = opening[k];
            supply.add(input[k]);
            let (moving, held) = supply.split(fraction);
            closing[k] = held;
            moving
        });
        let mut rows = [ExchangeRow::default(); 5];
        stock.exchange(&through, hydraulics, &mut rows)?;
        if (stock.trace_pollutants || stock.sources.is_some())
            && (0..5).any(|k| {
                input[k].hill + input[k].stored_hill > 0.
                    || opening[k].hill + opening[k].stored_hill > 0.
                    || rows[k].released.stored_hill > 0.
            })
        {
            self.splits.push(Split {
                step: index,
                through: fraction,
                classes: rows.each_ref().map(|r| r.transfer),
            });
        }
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

            step.export_by_class_kg[k] = r.outgoing.total();
            step.exchange.det[k] = r.fresh;
            step.exchange.release[k] = r.released.total();
            step.exchange.dep[k] = r.deposited.total();
        }
        Ok((step, rows.each_ref().map(|r| r.outgoing)))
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
    fn moving_and_stored_mass_checks_accept_the_same_finite_range() {
        for x in [
            f64::NEG_INFINITY,
            -1.,
            -f64::from_bits(1),
            -0.,
            0.,
            f64::from_bits(1),
            1.,
            f64::MAX,
            f64::INFINITY,
            f64::NAN,
        ] {
            let expected = x >= 0. && x.is_finite();
            for load in [
                Load {
                    hill: x,
                    ..Default::default()
                },
                Load {
                    channel: x,
                    ..Default::default()
                },
                Load {
                    stored_hill: x,
                    ..Default::default()
                },
                Load {
                    stored_channel: x,
                    ..Default::default()
                },
            ] {
                assert_eq!(load.valid(), expected);
                assert_eq!(load.stored().valid(), expected);
            }
        }
    }

    #[test]
    fn deposition_counts_lateral_mass_once_and_preserves_both_origins() {
        let load = Load {
            side: 1.,
            hill: 3.,
            channel: 5.,
            stored_hill: 7.,
            stored_channel: 11.,
        };
        let bed = load.stored();
        assert_eq!((bed.stored_hill, bed.stored_channel), (10., 16.));
        let (released, retained) = bed.split(0.25);
        assert_eq!((released.stored_hill, released.stored_channel), (2.5, 4.));
        assert_eq!((retained.stored_hill, retained.stored_channel), (7.5, 12.));
    }

    #[test]
    fn mr14_terminal_snapshot_preserves_origins_and_excludes_empty_classes() {
        let mut stock = Inventory::<5>::default();
        stock.loose[1].stored_hill = 5.;
        stock.loose[1].stored_channel = 7.;
        stock.suspended[1] = Load {
            side: 0.,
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
    fn r3_releases_loose_material_first_and_debits_only_the_fresh_residual() {
        let (g, particles) = super::super::super::tests::matched_water_fixture();
        let bed = Bed::new(900., 0.0001, 1e-6, 2.3);
        let critical = 0.0105;
        let (width, tau) = sediment_section(
            f64::from(CHANNEL_FT3_PER_M3),
            f64::from(g.slope).atan().sin(),
            critical,
            0.03,
            f64::from(g.rough),
            bed.bottom[1],
            false,
        );
        let excess = tau - critical;
        let budget =
            bed.erodibility * width * f64::from(g.length) * 3.281 * KG_PER_LB * 600. * excess;
        let potential = budget * (excess / critical).sqrt();
        assert!(potential > budget);
        for share in [0., 0.5 * budget / potential, 1.] {
            let mut stock = Inventory::<5>::new(
                ExchangeParameters {
                    release_share: share,
                    settling: 0.,
                },
                Default::default(),
            );
            // Enough stock to meet demand during both updates, even at full passage.
            stock.loose[4].stored_hill = potential
                * (2.
                    + f64::from(g.normal_depth(1.)) * 3.281
                        / (tau / crate::channel_capacity::WS18_MSDH2O).sqrt()
                        / 300.);
            let rows = stock
                .step(
                    &bed,
                    [Load::default(); 5],
                    &g,
                    1.,
                    critical,
                    0.03,
                    &particles,
                )
                .unwrap();
            let gross = rows.iter().map(|r| r.released.total()).sum::<f64>();
            let fresh = rows.iter().map(|r| r.fresh).sum::<f64>();
            let tolerance = 32. * f64::EPSILON * potential;
            assert!((gross - share * potential).abs() <= tolerance);
            assert!((fresh - (budget - share * potential).max(0.)).abs() <= tolerance);
            assert!((stock.cut_kg - fresh).abs() <= tolerance);
        }
    }

    #[test]
    fn a_pulse_survives_drought_and_repeated_storage_without_losing_its_origin() {
        let (g, particles) = super::super::super::tests::matched_water_fixture();
        // An exhausted substrate can still release stored grains.
        let bed = Bed::new(0., 0.0001, 1e-6, 2.3);
        let mut stock = Inventory::<10>::default();
        let empty = [Load::default(); 10];
        let mut input = empty;
        input[9].hill = 8.;
        input[9].channel = 2.;
        let route = |s: &mut Inventory<10>, v, q| {
            s.step(&bed, v, &g, q, 0.0105, 0.03, &[particles[4]; 10])
                .unwrap()
        };
        route(&mut stock, input, 0.);
        let mut restarted = stock.clone();
        route(&mut stock, empty, 0.);
        assert_eq!(stock.loose, restarted.loose);
        let mut delivered = 0.;
        for _ in 0..2 {
            let pulse = route(&mut stock, empty, 1.);
            route(&mut restarted, empty, 1.);
            assert_eq!(restarted.loose, stock.loose);
            assert_eq!(pulse[9].fresh, 0.);
            assert!(pulse[9].deposited.total() > 0.);
            let sent = pulse[9].outgoing;
            assert!(sent.stored_channel > 0.);
            assert_eq!(sent.stored_hill, 4. * sent.stored_channel);
            assert_eq!(sent.channel + sent.hill, 0.);
            delivered += sent.total();
            assert!((stock.loose[9].total() + delivered - 10.).abs() <= 32. * f64::EPSILON * 10.);
        }
    }

    #[test]
    fn finite_substrate_is_debited_once_even_after_the_bed_refills() {
        let (g, particles) = super::super::super::tests::matched_water_fixture();
        let bed = Bed::new(1e-9, 0.0001, 1e-6, 2.3);
        let mut stock = Inventory::<5>::default();
        stock.parameters.release_share = 0.;
        let reserve =
            bed.depth_ft[1] * bed.bottom[1] * f64::from(g.length) * 3.281 * 96. * KG_PER_LB;
        for expected in [reserve, 0.] {
            let rows = stock
                .step(&bed, [Load::default(); 5], &g, 1., 0.0105, 0.03, &particles)
                .unwrap();
            let fresh = rows.iter().map(|r| r.fresh).sum::<f64>();
            assert!((fresh - expected).abs() <= 8. * f64::EPSILON * expected);
            assert_eq!(stock.cut_kg, reserve);
            assert!(stock.loose.iter().any(|m| m.total() > 0.));
        }
    }

    #[test]
    fn lateral_arrivals_have_less_distance_to_settle_than_head_arrivals() {
        let (g, p) = super::super::super::tests::matched_water_fixture();
        let bed = Bed::new(900., 0.0001, 0., 2.3);
        let pulse = |side| {
            let mut stock = Inventory::<5>::default();
            let mut load = [Load::default(); 5];
            load[4].hill = 0.01;
            load[4].side = side;
            let rows = stock.step(&bed, load, &g, 1., 0.0105, 0.03, &p).unwrap();
            assert_eq!(rows[4].outgoing.side, 0.);
            rows[4].outgoing.hill
        };
        assert!(pulse(0.01) > pulse(0.));
    }

    #[test]
    fn midnight_confluence_carries_both_origins_through_a_dry_day() {
        let (g, particles) = super::super::super::tests::matched_water_fixture();
        let grid = WaterGrid::default();
        let source = |k, load: Load| {
            let mut h = History::new(&Inventory::default());
            let mut masses = [[0.; 5]; N];
            h.loads.resize(N, [Load::default(); 5]);
            h.loads[N - 1][k] = load;
            masses[N - 1][k] = load.total();
            Transport {
                sources: Default::default(),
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
        let mut bed = Bed::new(0., 0.0001, 1e-6, 2.3);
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
        let bed = Bed::new(900., 0.0001, 1e-6, 2.3);
        let start = bed.depth_ft;
        let mut stock = Inventory::<5>::default();
        particles[4].3 = f64::NAN;
        assert!(
            stock
                .step(&bed, [Load::default(); 5], &g, 1., 0.0105, 0.03, &particles,)
                .is_err()
        );
        assert_eq!(bed.depth_ft, start);
        assert_eq!(stock.loose, [Stored::default(); 5]);
    }
    #[test]
    fn conservative_front_retains_classes_until_the_water_leaves() {
        let (g, particles) = super::super::super::tests::matched_water_fixture();
        let bed = Bed::new(900., 0.0001, 0., 2.3);
        let mut stock = Inventory::new(
            ExchangeParameters {
                settling: 0.,
                release_share: 0.,
            },
            Default::default(),
        );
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
            let hydraulics = stock
                .hydraulics(&bed, &g, q, 0.0105, 0.03, &particles)
                .unwrap();
            let (step, _) = day
                .route(
                    &mut stock,
                    i,
                    local,
                    [0.; 5],
                    water,
                    std::iter::empty(),
                    q,
                    hydraulics.as_ref(),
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
