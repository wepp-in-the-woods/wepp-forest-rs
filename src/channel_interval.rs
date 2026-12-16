//! Adapted from openWEPP ce22bcd2 kernel/hourly.rs, ws11_route_interval_sediment.
//! Consume accepted MC4 water once. Same-step transfer has no suspended store.
use super::*;
#[path = "channel_storage.rs"]
mod storage;
pub(super) use storage::Inventory;

#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub enum SedimentMode {
    #[default]
    Auto,
    Daily,
    Runoff,
    Hourly,
}

// Keep persistent deposits on the interval path in both output formats.
const BED_STORAGE: bool = true;
impl SedimentMode {
    pub(super) fn stores_bed(self) -> bool {
        BED_STORAGE && matches!(self, Self::Hourly | Self::Runoff)
    }
}

type Mass<const C: usize = 5> = [f64; C];
const PER_HOUR: usize = N / 24;

pub(super) struct WaterGrid {
    head: Rates,
    side: Rates,
    min_c: f32,
    raw_min: f32,
    sampling: SourceSampling,
}
impl Default for WaterGrid {
    fn default() -> Self {
        Self {
            head: [0.; N + 1],
            side: [0.; N + 1],
            min_c: 0.,
            raw_min: 0.,
            sampling: SourceSampling::Point,
        }
    }
}
impl WaterGrid {
    pub(super) fn record(
        &mut self,
        head: Rates,
        hourly_head: &Rates,
        side: Rates,
        out: &Rates,
        min_c: f32,
        sampling: SourceSampling,
    ) {
        // Store the same interval discharge used in the MC4 budget.
        for i in 1..=N {
            self.head[i] =
                mean(head[i - 1] - hourly_head[i - 1], head[i] - hourly_head[i]) + hourly_head[i];
        }
        self.side = side;
        self.min_c = min_c;
        self.raw_min = out[1..].iter().copied().fold(0., f32::min);
        self.sampling = sampling;
    }
}

pub(super) struct Exchange<const C: usize = 5> {
    det: Mass<C>,
    dep: Mass<C>,
    release: Mass<C>,
}
impl<const C: usize> Default for Exchange<C> {
    fn default() -> Self {
        Self {
            det: [0.; C],
            dep: [0.; C],
            release: [0.; C],
        }
    }
}
impl<const C: usize> Exchange<C> {
    pub(super) fn add(&mut self, k: usize, change: f64) {
        self.det[k] += change.max(0.);
        self.dep[k] += (-change).max(0.);
    }
    fn check(
        &self,
        k: usize,
        input: f64,
        output: f64,
        steps: usize,
    ) -> Result<f64, Box<dyn Error>> {
        let left = input + self.det[k] + self.release[k];
        let right = output + self.dep[k];
        let error = (left - right).abs();
        // Each of the ten segments can have two exchange phases. Allow
        // roundoff in the flux differences, conversions and daily sums.
        let tolerance = (steps + 10 * 2 * 8) as f64 * f64::EPSILON * left.max(right);
        if !(left.is_finite()
            && right.is_finite()
            && input >= 0.
            && output >= 0.
            && error <= tolerance)
        {
            return Err(format!(
                "class {}: {input} + {} fresh + {} released != {output} + {} kg",
                k + 1,
                self.det[k],
                self.release[k],
                self.dep[k]
            )
            .into());
        }
        Ok(error)
    }
}

pub(super) struct Transport {
    load: [Mass; N],
    pub(super) history: Option<Box<storage::History>>,
    dry: f64,
    residual: f64,
    local: f64,
}

fn mean(a: f32, b: f32) -> f32 {
    0.5 * (a + b)
}

pub(super) fn route(
    grid: &WaterGrid,
    out: &Rates,
    hills: &[Hill; 3],
    weights: [Option<&[f64; 24]>; 3],
    parents: &[&Transport],
    g: &Geometry,
    critical: f64,
    bare: f64,
    particles: &[(f64, f64, f64, f64); 5],
    bed: &mut Bed,
    mut inventory: Option<&mut Inventory>,
) -> Result<(ReachSediment, Box<Transport>), Box<dyn Error>> {
    let mut day = ReachSediment::default();
    let mut steps = Box::new(Transport {
        load: [[0.; 5]; N],
        history: inventory.as_deref().map(storage::History::new),
        dry: 0.,
        residual: 0.,
        local: hills.iter().flat_map(|h| h.classes).sum(),
    });
    let mut incoming = [0.; 5];
    for hour in 0..24 {
        let local: [Mass; 3] = std::array::from_fn(|i| {
            let share = weights[i].map_or(0., |v| v[hour]) / PER_HOUR as f64;
            hills[i].classes.map(|m| m * share)
        });
        let sides = std::array::from_fn(|k| local[0][k] + local[1][k]);
        for i in hour * PER_HOUR..(hour + 1) * PER_HOUR {
            let mut head = local[2];
            for parent in parents {
                for (v, x) in head.iter_mut().zip(parent.load[i]) {
                    *v += x;
                }
            }
            let q = mean(out[i], out[i + 1]);
            let top = grid.head[i + 1];
            let side = match grid.sampling {
                SourceSampling::Point => mean(grid.side[i], grid.side[i + 1]),
                SourceSampling::IntervalAverage => grid.side[i + 1],
            };
            let input: Mass = std::array::from_fn(|k| head[k] + sides[k]);
            // Losses can draw on the head or storage. Only positive lateral
            // contributions elongate the discharge profile.
            let lateral = profile_lateral(top, side);
            let step = if let Some(stock) = inventory.as_deref_mut() {
                if q <= 0. {
                    steps.dry += input.iter().sum::<f64>();
                }
                let history = steps.history.as_mut().unwrap();
                let local = std::array::from_fn(|k| local[2][k] + sides[k]);
                history
                    .route(
                        stock, bed, i, local, parents, g, q, critical, bare, particles,
                    )
                    .map_err(|e| format!("step {}: {e}", i + 1))?
            } else if q > 0. {
                sediment_step(
                    g,
                    head,
                    sides,
                    top,
                    lateral,
                    q * DT,
                    q,
                    Clock::Interval(f64::from(DT)),
                    critical,
                    bare,
                    particles,
                    bed,
                )?
            } else {
                // ws11_zero_flow_interval: all arrivals settle locally.
                steps.dry += input.iter().sum::<f64>();
                ReachSediment {
                    exchange: Exchange {
                        dep: input,
                        ..Default::default()
                    },
                    ..Default::default()
                }
            };
            steps.load[i] = step.export_by_class_kg;
            for k in 0..5 {
                let err = step
                    .exchange
                    .check(k, input[k], steps.load[i][k], 1)
                    .map_err(|e| format!("step {}: {e}", i + 1))?;
                steps.residual = steps.residual.max(err);
                incoming[k] += input[k];
                day.export_by_class_kg[k] += steps.load[i][k];
                day.exchange.det[k] += step.exchange.det[k];
                day.exchange.release[k] += step.exchange.release[k];
                day.exchange.dep[k] += step.exchange.dep[k];
            }
        }
    }
    for k in 0..5 {
        let local = hills.iter().map(|h| h.classes[k]).sum::<f64>();
        let expected = local
            + parents
                .iter()
                .flat_map(|p| p.load.iter())
                .map(|v| v[k])
                .sum::<f64>();
        let error = day.exchange.check(
            k,
            expected,
            day.export_by_class_kg[k],
            N * (1 + parents.len()),
        )?;
        steps.residual = steps
            .residual
            .max(error)
            .max((expected - incoming[k]).abs());
    }
    day.downstream_mass_kg = day.export_by_class_kg;
    day.export_kg = day.export_by_class_kg.iter().sum();
    day.detached_kg = day.exchange.det.iter().sum();
    day.deposited_kg = day.exchange.dep.iter().sum();
    Ok((day, steps))
}

#[derive(Default)]
struct Totals {
    local: f64,
    det: f64,
    released: f64,
    dep: f64,
    dry: f64,
    residual: f64,
    negative: usize,
    raw: usize,
    balance: f64,
}
pub(super) struct Diagnostics {
    daily: Option<BufWriter<fs::File>>,
    series: Option<BufWriter<fs::File>>,
    totals: Totals,
    pub(super) storage: Option<storage::Report>,
}
impl Diagnostics {
    pub(super) fn new(
        output: &Path,
        reports: &wepp_forest_rs::runfile::Reports,
    ) -> std::io::Result<Self> {
        let open = |name: &String| fs::File::create_new(output.join(name)).map(BufWriter::new);
        let mut daily = reports.budget.as_ref().map(open).transpose()?;
        let mut series = reports.steps.as_ref().map(open).transpose()?;
        let storage = reports
            .storage
            .as_ref()
            .map(|name| storage::Report::new(&output.join(name)))
            .transpose()?;
        if let Some(file) = &mut daily {
            writeln!(
                file,
                "year,day,hills_kg,detached_kg,deposited_kg,dry_deposit_kg,outlet_kg,residual_kg,max_class_error_kg,negative_coeff_reaches,negative_raw_reaches,water_residual_m3,released_kg"
            )?;
        }
        if let Some(file) = &mut series {
            writeln!(
                file,
                "year,day,element,end_s,mean_m3_s,class1_kg,class2_kg,class3_kg,class4_kg,class5_kg"
            )?;
        }
        Ok(Self {
            daily,
            series,
            totals: Totals::default(),
            storage,
        })
    }
    pub(super) fn add(
        &mut self,
        grid: &WaterGrid,
        steps: &Transport,
        day: &ReachSediment,
        balance: f32,
    ) {
        let t = &mut self.totals;
        t.local += steps.local;
        t.det += day.detached_kg;
        t.released += day.exchange.release.iter().sum::<f64>();
        t.dep += day.deposited_kg;
        t.dry += steps.dry;
        t.residual = t.residual.max(steps.residual);
        t.negative += usize::from(grid.min_c < 0.);
        t.raw += usize::from(grid.raw_min < 0.);
        t.balance += f64::from(balance);
    }
    pub(super) fn finish_day(
        &mut self,
        year: i32,
        j: i32,
        element: i32,
        out: &Rates,
        steps: &Transport,
        day: &ReachSediment,
    ) -> std::io::Result<()> {
        let t = std::mem::take(&mut self.totals);
        if let Some(daily) = &mut self.daily {
            write!(
                daily,
                "{year},{j},{},{},{},{},{},{},{},{},{},{}",
                t.local,
                t.det,
                t.dep,
                t.dry,
                day.export_kg,
                t.local + t.det + t.released - t.dep - day.export_kg,
                t.residual,
                t.negative,
                t.raw,
                t.balance
            )?;
            writeln!(daily, ",{}", t.released)?;
        }
        let Some(series) = &mut self.series else {
            return Ok(());
        };
        for (i, [a, b, c, d, e]) in steps.load.iter().enumerate() {
            writeln!(
                series,
                "{year},{j},{element},{},{},{a},{b},{c},{d},{e}",
                (i + 1) * DT as usize,
                mean(out[i], out[i + 1])
            )?;
        }
        Ok(())
    }
    pub(super) fn flush(mut self) -> std::io::Result<()> {
        if let Some(storage) = self.storage {
            storage.flush()?;
        }
        for file in self.daily.iter_mut().chain(&mut self.series) {
            file.flush()?;
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exposure_uses_real_seconds_and_resolves_deep_bed_incision() {
        let critical = 0.4_f64;
        let width = 2.;
        let k = 1e-6;
        for shear in [critical.next_down(), critical, critical.next_up(), 0.6] {
            for dt in [600., 300.] {
                let mut bed = Bed::new(900., 0.0001, k, width);
                let opening = bed.depth_ft[1];
                let n = (86400. / dt) as usize;
                let mut mass = 0.;
                for _ in 0..n {
                    mass += dt
                        * bed
                            .rate(
                                1,
                                shear,
                                critical,
                                width,
                                Clock::Interval(dt),
                                1.,
                                f64::INFINITY,
                                1.,
                                0.02,
                                0.03,
                            )
                            .unwrap();
                }
                let expected = k * (shear - critical).max(0.) * 86400.;
                assert!((mass - expected * width).abs() <= n as f64 * f64::EPSILON * mass);
                assert!(
                    (opening - bed.depth_ft[1] - expected / 96.).abs()
                        <= n as f64 * f64::EPSILON * opening
                );
                if shear == 0.6 {
                    assert!(bed.depth_ft[1] < opening);
                }
            }
        }
    }

    fn run(
        grid: &WaterGrid,
        out: &Rates,
        hills: &[Hill; 3],
        weights: [Option<&[f64; 24]>; 3],
        parents: &[&Transport],
    ) -> (ReachSediment, Box<Transport>) {
        let (g, particles) = super::super::tests::matched_water_fixture();
        let mut bed = Bed::new(900., 0.0001, 0., 2.29669996);
        route(
            grid, out, hills, weights, parents, &g, 0.0105, 0.03, &particles, &mut bed, None,
        )
        .unwrap()
    }

    #[test]
    fn near_uniform_flow_preserves_the_distributed_load() {
        // A binary fraction keeps each adjacent f32 ratio exact.
        let side = 1. / 131072.;
        let mut hills: [Hill; 3] = Default::default();
        hills[0].classes[1] = 6.;
        let mut pulse = [0.; 24];
        pulse[0] = 1.;
        for ratio in [
            HEAD_LATERAL_LIMIT.next_down(),
            HEAD_LATERAL_LIMIT,
            HEAD_LATERAL_LIMIT.next_up(),
        ] {
            let head = side * ratio;
            assert_eq!(
                profile_lateral(head, side) > 0.,
                ratio <= HEAD_LATERAL_LIMIT
            );
            let grid = WaterGrid {
                head: [head; N + 1],
                side: [side; N + 1],
                ..Default::default()
            };
            let (day, _) = run(
                &grid,
                &[head + side; N + 1],
                &hills,
                [Some(&pulse), None, None],
                &[],
            );
            assert!((day.export_kg - 6.).abs() < 32. * f64::EPSILON * 6.);
            assert_eq!(day.export_kg, day.export_by_class_kg[1]);
        }
    }

    #[test]
    fn tributary_pulses_keep_class_and_slot_at_midnight() {
        let grid = WaterGrid {
            head: [1.; N + 1],
            ..Default::default()
        };
        let out = [1.; N + 1];
        let source = |k, hr| {
            let mut hills: [Hill; 3] = Default::default();
            hills[2].classes[k] = 6.;
            let mut pulse = [0.; 24];
            pulse[hr] = 1.;
            run(&grid, &out, &hills, [None, None, Some(&pulse)], &[]).1
        };
        let first = source(1, 0);
        let last = source(4, 23);
        let (day, steps) = run(
            &grid,
            &out,
            &Default::default(),
            [None; 3],
            &[&first, &last],
        );
        assert!((day.export_kg - 12.).abs() <= N as f64 * f64::EPSILON * 12.);
        assert_eq!(day.export_by_class_kg, day.downstream_mass_kg);
        for (i, row) in steps.load.iter().enumerate() {
            let mut expected = [0.; 5];
            if i < PER_HOUR {
                expected[1] = 1.;
            }
            if i >= N - PER_HOUR {
                expected[4] = 1.;
            }
            for (kg, e) in row.iter().zip(expected) {
                assert!((kg - e).abs() <= 32. * f64::EPSILON * e);
            }
        }
        // A carried discharge endpoint has no new sediment payload.
        let (next, _) = run(&grid, &out, &Default::default(), [None; 3], &[]);
        assert_eq!(next.export_kg, 0.);
    }

    #[test]
    fn dry_front_settles_only_the_arrivals_before_flow() {
        let grid = WaterGrid {
            head: [1.; N + 1],
            ..Default::default()
        };
        let mut out = [1.; N + 1];
        out[..4].fill(0.);
        let mut hills: [Hill; 3] = Default::default();
        hills[2].classes = [6.; 5];
        let mut pulse = [0.; 24];
        pulse[0] = 1.;
        let (day, steps) = run(&grid, &out, &hills, [None, None, Some(&pulse)], &[]);
        assert_eq!(steps.dry, 15.);
        assert_eq!(day.exchange.dep, [3.; 5]);
        assert_eq!(steps.load[..3], [[0.; 5]; 3]);
        assert!((day.export_kg - 15.).abs() < 32. * f64::EPSILON * 15.);
    }

    #[test]
    fn exchange_cannot_balance_a_missing_class_against_another() {
        let mut e: Exchange = Exchange::default();
        e.add(0, 1.);
        e.add(1, -1.);
        assert!(e.check(0, 0., 1., 1).is_ok());
        assert!(e.check(1, 1., 0., 1).is_ok());
        assert!(e.check(0, 0., 0., 1).is_err());
        assert!(e.check(1, 1., 1., 1).is_err());
        assert!(e.check(2, 0., -1., 1).is_err());
        assert!(e.check(2, 0., f64::NAN, 1).is_err());
    }
}
