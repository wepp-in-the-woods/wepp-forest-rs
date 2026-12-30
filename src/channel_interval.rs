//! Adapted from openWEPP ce22bcd2 kernel/hourly.rs, ws11_route_interval_sediment.
//! Consume accepted MC4 water once. Mixed suspended load follows accepted water.
use super::*;
#[path = "channel_storage.rs"]
pub(super) mod storage;
pub(super) use storage::Inventory;

// Keep persistent deposits on the interval path in both output formats.
pub(super) fn stores_bed(mode: SedimentMode) -> bool {
    matches!(mode, SedimentMode::Hourly | SedimentMode::Runoff)
}

type Mass<const C: usize = 5> = [f64; C];
const PER_HOUR: usize = N / 24;

pub(super) struct WaterGrid {
    head: Rates,
    pub(super) opening: f64,
    pub(super) supplied: [f64; N],
    pub(super) storage: [f64; N],
    side: Rates,
    min_c: f32,
    raw_min: f32,
    sampling: SourceSampling,
}
impl Default for WaterGrid {
    fn default() -> Self {
        Self {
            head: [0.; N + 1],
            opening: 0.,
            supplied: [0.; N],
            storage: [0.; N],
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
        side: Rates,
        out: &Rates,
        min_c: f32,
        sampling: SourceSampling,
    ) {
        self.head = head;
        self.side = side;
        self.min_c = min_c;
        self.raw_min = out[1..].iter().copied().fold(0., f32::min);
        self.sampling = sampling;
    }
}

pub(super) struct Exchange<const C: usize = 5> {
    opening: Mass<C>,
    closing: Mass<C>,
    det: Mass<C>,
    dep: Mass<C>,
    pub(super) release: Mass<C>,
}
impl<const C: usize> Default for Exchange<C> {
    fn default() -> Self {
        Self {
            opening: [0.; C],
            closing: [0.; C],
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
    // Fold the subnormal tolerance floor for the hot single-step caller.
    // The daily check still scales with the number of parents.
    #[inline(always)]
    fn check(
        &self,
        k: usize,
        input: f64,
        output: f64,
        steps: usize,
    ) -> Result<f64, Box<dyn Error>> {
        let left = self.opening[k] + input + self.det[k] + self.release[k];
        let right = self.closing[k] + output + self.dep[k];
        let error = (left - right).abs();
        // Each of the ten segments can have two exchange phases. Allow
        // roundoff in the flux differences, conversions and daily sums.
        let tolerance = (steps + 10 * 2 * 8) as f64 * f64::EPSILON * left.max(right);
        // Near underflow a relative tolerance can itself round to zero.
        // Bound the split, scaling and accumulation roundoff by eight
        // binary64 spacings per exchange update at zero.
        let tolerance = tolerance.max((steps * storage::UPDATES * 8) as f64 * f64::from_bits(1));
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
    sources: [Option<attribution::Published>; attribution::BLOCKS],
    pub(super) load: [Mass; N],
    pub(super) history: Option<Box<storage::History>>,
    dry: f64,
    residual: f64,
    local: f64,
}

fn mean(a: f32, b: f32) -> f32 {
    0.5 * (a + b)
}

#[path = "channel_pipeline.rs"]
pub(super) mod pipeline;

trait Tributary {
    fn mass(&self, interval: usize) -> &Mass;
    fn origins(&self, interval: usize) -> &[storage::Load; 5];
}

impl Tributary for Transport {
    fn mass(&self, interval: usize) -> &Mass {
        &self.load[interval]
    }
    fn origins(&self, interval: usize) -> &[storage::Load; 5] {
        &self.history.as_ref().expect("storage parent").loads[interval]
    }
}

struct IntervalInputs<'a> {
    grid: &'a WaterGrid,
    out: &'a Rates,
    hills: [Hill<'a>; 3],
    weights: [Option<&'a [f64; 24]>; 3],
    geometry: &'a Geometry,
    critical: f64,
    bare: f64,
    particles: &'a [(f64, f64, f64, f64); 5],
}

struct SedimentDay {
    track_local: [bool; 3],
    day: ReachSediment,
    steps: Box<Transport>,
    incoming: Mass,
    hydraulics: Vec<Result<Option<storage::WetStep<5>>, &'static str>>,
    lookup: [u8; N],
}

impl SedimentDay {
    fn new(
        inputs: &IntervalInputs,
        bed: &Bed,
        inventory: Option<&Inventory>,
        parallel_coefficients: bool,
    ) -> Self {
        let IntervalInputs {
            out,
            hills,
            geometry: g,
            critical,
            bare,
            particles,
            ..
        } = inputs;
        let (critical, bare) = (*critical, *bare);
        let steps = Box::new(Transport {
            sources: Default::default(),
            load: [[0.; 5]; N],
            history: inventory.map(storage::History::new),
            dry: 0.,
            residual: 0.,
            local: hills.iter().flat_map(|h| h.classes).sum(),
        });
        // All hydraulic inputs except flow are fixed for this reach-day.
        // Reuse exact repeats, including short oscillations. Keep coefficients
        // in first-use order so eviction only causes a fresh calculation.
        let mut hydraulics = Vec::new();
        let mut lookup = [0u8; N];
        if let Some(stock) = inventory {
            const _: () = assert!(N <= u8::MAX as usize);
            let mut recent = [(0u32, 0u8); 8];
            let mut count = 0;
            let mut flows = Vec::new();
            for (i, pair) in out.windows(2).enumerate() {
                let flow = mean(pair[0], pair[1]);
                let key = flow.to_bits();
                let found = recent[..count].iter().position(|&(q, _)| q == key);
                let (slot, pos) = match found {
                    Some(pos) => (recent[pos].1, pos),
                    None => {
                        let slot = flows.len() as u8;
                        flows.push(flow);
                        count = (count + 1).min(recent.len());
                        (slot, count - 1)
                    }
                };
                recent[..=pos].rotate_right(1);
                recent[0] = (key, slot);
                lookup[i] = slot;
            }
            let prepare = |flow| stock.hydraulics(bed, g, flow, critical, bare, particles);
            hydraulics = if parallel_coefficients {
                flows.into_par_iter().map(prepare).collect()
            } else {
                flows.into_iter().map(prepare).collect()
            };
        }

        let track_local = inventory
            .and_then(|s| s.sources.as_ref())
            .map_or([false; 3], |s| {
                hills.map(|h| attribution::track_event(&h.classes, s.threshold_kg))
            });
        Self {
            track_local,
            day: ReachSediment::default(),
            steps,
            incoming: [0.; 5],
            hydraulics,
            lookup,
        }
    }
    fn advance<P: Tributary>(
        &mut self,
        range: std::ops::Range<usize>,
        inputs: &IntervalInputs,
        parents: &[&P],
        bed: &mut Bed,
        mut inventory: Option<&mut Inventory>,
        source_parents: &[std::sync::Arc<attribution::Series>],
        source_out: &mut attribution::Series,
        mut publish: impl FnMut(Mass, [storage::Load; 5]),
    ) -> Result<(), Box<dyn Error>> {
        let IntervalInputs {
            grid,
            out,
            hills,
            weights,
            geometry: g,
            critical,
            bare,
            particles,
        } = inputs;
        let (critical, bare) = (*critical, *bare);
        let Self {
            track_local,
            day,
            steps,
            incoming,
            hydraulics,
            lookup,
        } = self;
        let mut source_steps = Vec::new();
        for i in range {
            let hour = i / PER_HOUR;
            let local: [Mass; 3] = std::array::from_fn(|slot| {
                if let Some(rows) = &hills[slot].intervals {
                    return rows.classes(i);
                }
                let i = slot;
                let share = weights[i].map_or(0., |v| v[hour]) / PER_HOUR as f64;
                hills[i].classes.map(|m| m * share)
            });
            let sides = std::array::from_fn(|k| local[0][k] + local[1][k]);
            let mut head = local[2];
            for parent in parents {
                for (v, x) in head.iter_mut().zip(*parent.mass(i)) {
                    *v += x;
                }
            }
            let q = mean(out[i], out[i + 1]);
            let top = if grid.sampling == SourceSampling::IntervalAverage {
                grid.head[i + 1]
            } else {
                mean(grid.head[i], grid.head[i + 1])
            };
            let side = match grid.sampling {
                SourceSampling::Point => mean(grid.side[i], grid.side[i + 1]),
                SourceSampling::IntervalAverage => grid.side[i + 1],
            };
            let input: Mass = std::array::from_fn(|k| head[k] + sides[k]);
            // Losses can draw on the head or storage. Only positive lateral
            // contributions elongate the discharge profile.
            let lateral = profile_lateral(top, side);
            let step = if let Some(stock) = inventory.as_deref_mut() {
                let prepared = hydraulics[usize::from(lookup[i])]
                    .as_ref()
                    .map_err(|e| format!("step {}: {e}", i + 1))?;
                let history = steps.history.as_mut().unwrap();
                let total_local = std::array::from_fn(|k| local[2][k] + sides[k]);
                let (step, origins) = history
                    .route(
                        stock,
                        i,
                        total_local,
                        sides,
                        grid.storage[i],
                        parents.iter().map(|p| p.origins(i)),
                        q,
                        prepared.as_ref(),
                    )
                    .map_err(|e| format!("step {}: {e}", i + 1))?;
                if stock.sources.is_some()
                    && let Some(split) = history.splits.last().filter(|s| s.step == i)
                {
                    let tagged = std::array::from_fn(|slot| {
                        if track_local[slot] {
                            local[slot]
                        } else {
                            [0.; 5]
                        }
                    });
                    source_steps.push(attribution::Step::new(split, tagged));
                    if !stock.trace_pollutants {
                        history.splits.pop();
                    }
                }
                publish(step.export_by_class_kg, origins);
                step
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
            if inventory.is_some() && q <= 0. {
                steps.dry += step.exchange.dep.iter().sum::<f64>();
            }
            steps.load[i] = step.export_by_class_kg;
            if i == 0 {
                day.exchange.opening = step.exchange.opening;
            }
            day.exchange.closing = step.exchange.closing;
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
        if let Some(sources) = inventory.and_then(|stock| stock.sources.as_mut()) {
            *source_out = sources.block(&source_steps, source_parents);
        }
        Ok(())
    }
    fn finish(
        self,
        hills: &[Hill; 3],
        parents: &[&Transport],
    ) -> Result<(ReachSediment, Box<Transport>), Box<dyn Error>> {
        let Self {
            mut day,
            mut steps,
            incoming,
            ..
        } = self;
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
    inventory: Option<&mut Inventory>,
) -> Result<(ReachSediment, Box<Transport>), Box<dyn Error>> {
    let inputs = IntervalInputs {
        grid,
        out,
        hills: *hills,
        weights,
        geometry: g,
        critical,
        bare,
        particles,
    };
    let mut state = SedimentDay::new(&inputs, bed, inventory.as_deref(), true);
    let mut origins = if inventory.is_some() {
        Vec::with_capacity(N)
    } else {
        Vec::new()
    };
    let consumers = inventory
        .as_ref()
        .and_then(|s| s.sources.as_ref())
        .map_or(0, |s| s.consumers);
    if inventory.as_ref().is_none_or(|i| i.sources.is_none()) {
        state.advance(
            0..N,
            &inputs,
            parents,
            bed,
            inventory,
            &[],
            &mut attribution::Series::default(),
            |_, row| origins.push(row),
        )?;
    } else {
        let mut inventory = inventory;
        for block in 0..attribution::BLOCKS {
            let source_parents = parents
                .iter()
                .filter_map(|p| {
                    p.sources[block]
                        .as_ref()
                        .map(attribution::Published::consume)
                })
                .collect::<Vec<_>>();
            let mut source_out = attribution::Series::default();
            let start = block * attribution::WIDTH;
            state.advance(
                start..start + attribution::WIDTH,
                &inputs,
                parents,
                bed,
                inventory.as_deref_mut(),
                &source_parents,
                &mut source_out,
                |_, row| origins.push(row),
            )?;
            state.steps.sources[block] = source_out.publish(consumers);
        }
    }
    if let Some(history) = &mut state.steps.history {
        history.loads = origins;
    }
    state.finish(hills, parents)
}

#[derive(Default)]
struct Totals {
    unmet: f64,
    opening: f64,
    closing: f64,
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
                "year,day,hills_kg,detached_kg,deposited_kg,dry_deposit_kg,outlet_kg,residual_kg,max_class_error_kg,negative_coeff_reaches,negative_raw_reaches,water_residual_m3,released_kg,opening_suspended_kg,closing_suspended_kg,unmet_m3"
            )?;
        }
        if let Some(file) = &mut series {
            writeln!(
                file,
                "year,day,element,end_s,mean_m3_s,class1_kg,class2_kg,class3_kg,class4_kg,class5_kg,supply_m3,opening_m3,closing_m3"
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
        unmet: f64,
    ) {
        let t = &mut self.totals;
        t.opening += day.exchange.opening.iter().sum::<f64>();
        t.closing += day.exchange.closing.iter().sum::<f64>();
        t.local += steps.local;
        t.det += day.detached_kg;
        t.released += day.exchange.release.iter().sum::<f64>();
        t.dep += day.deposited_kg;
        t.dry += steps.dry;
        t.residual = t.residual.max(steps.residual);
        t.negative += usize::from(grid.min_c < 0.);
        t.raw += usize::from(grid.raw_min < 0.);
        t.unmet += unmet;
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
        grid: &WaterGrid,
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
                t.opening + t.local + t.det + t.released - t.dep - day.export_kg - t.closing,
                t.residual,
                t.negative,
                t.raw,
                t.balance
            )?;
            writeln!(
                daily,
                ",{},{},{},{}",
                t.released, t.opening, t.closing, t.unmet
            )?;
        }
        let Some(series) = &mut self.series else {
            return Ok(());
        };
        for (i, [a, b, c, d, e]) in steps.load.iter().enumerate() {
            writeln!(
                series,
                "{year},{j},{element},{},{},{a},{b},{c},{d},{e},{},{},{}",
                (i + 1) * DT as usize,
                (f64::from(out[i]) + f64::from(out[i + 1])) * 0.5,
                grid.supplied[i],
                if i == 0 {
                    grid.opening
                } else {
                    grid.storage[i - 1]
                },
                grid.storage[i]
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
    fn hydraulic_slots_keep_exact_flows_across_reuse_and_eviction() {
        let (g, particles) = super::super::tests::matched_water_fixture();
        let mut out = [0.; N + 1];
        // Return to 1 after 2, then distinguish its next representable neighbor.
        out[..7].copy_from_slice(&[0., 2., 2., 0., 0., 2_f32.next_up(), 0.]);
        for i in 0..10 {
            out[7 + 2 * i] = (i + 3) as f32 * 2.;
        }
        out[27] = 2.;
        let inputs = IntervalInputs {
            grid: &WaterGrid::default(),
            out: &out,
            hills: Default::default(),
            weights: [None; 3],
            geometry: &g,
            critical: 0.0105,
            bare: 0.03,
            particles: &particles,
        };
        let bed = Bed::new(900., 0.0001, 1e-6, 2.3);
        for parallel in [false, true] {
            let day = SedimentDay::new(&inputs, &bed, Some(&Inventory::default()), parallel);
            assert_eq!(&day.lookup[..6], &[0, 1, 0, 2, 3, 3]);
            assert_ne!(day.lookup[26], day.lookup[0]);
            let mut seen = vec![None; day.hydraulics.len()];
            for (pair, slot) in out.windows(2).zip(day.lookup) {
                let flow = mean(pair[0], pair[1]);
                let i = usize::from(slot);
                assert_eq!(*seen[i].get_or_insert(flow.to_bits()), flow.to_bits());
                assert_eq!(day.hydraulics[i].as_ref().unwrap().is_some(), flow > 0.);
            }
        }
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
    fn exchange_bounds_roundoff_when_relative_tolerance_underflows() {
        let e = Exchange::<5>::default();
        let bound = (storage::UPDATES * 8) as u64;
        for n in [bound - 1, bound, bound + 1] {
            assert_eq!(e.check(0, f64::from_bits(n), 0., 1).is_ok(), n <= bound);
        }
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
    #[test]
    fn class_arrivals_keep_pulse_order_across_cuts_and_confluences() {
        let grid = WaterGrid {
            head: [1.; N + 1],
            ..Default::default()
        };
        let out = [1.; N + 1];
        for (a, b) in [(0, 4), (4, 0)] {
            let physical = |start: usize| {
                let mut series = Vec::new();
                for d in 0..=1 {
                    let mut hills: [Hill; 3] = Default::default();
                    let mut arrivals = [None, None, None];
                    for (i, k, kg, slot) in [
                        (start, a, 1., 2),
                        (start + 2, b, 2., 0),
                        (start + 2, 2, 0.25, 1),
                    ] {
                        if i / N == d {
                            let h = &mut hills[slot];
                            h.classes[k] = kg;
                            let r = arrivals[slot].get_or_insert_with(|| Box::new([[0.; 6]; N]));
                            r[i % N][0] = 1.;
                            r[i % N][1 + k] = kg;
                        }
                    }
                    for (hill, rows) in hills.iter_mut().zip(&arrivals) {
                        hill.intervals = rows.as_deref().map(crate::pass_store::Intervals::Full);
                    }
                    let (_, steps) = run(&grid, &out, &hills, [None; 3], &[]);
                    series.extend(steps.load);
                }
                let mut expected = vec![[0.; 5]; N * 2];
                expected[start][a] = 1.;
                expected[start + 2][b] = 2.;
                expected[start + 2][2] = 0.25;
                for (r, e) in series.iter().zip(expected) {
                    for (&kg, m) in r.iter().zip(e) {
                        assert!((kg - m).abs() <= 32. * f64::EPSILON * m);
                    }
                }
                series[start..start + 3].to_vec()
            };
            assert_eq!(physical(30), physical(N - 1));
        }
    }
    #[test]
    fn fixed_grid_pulse_carries_the_same_hydrograph_across_the_report_cut() {
        check_pulse(60.);
    }

    #[test]
    fn rising_pulse_preserves_water_and_classes_across_a_midnight_regrid() {
        check_pulse(1200.);
    }

    fn check_pulse(second: f64) {
        // Exercise a fixed grid and an increase of reference flow at midnight.
        // Shift the cut inside a 1200 s pulse while preserving its support.
        let route = |g: &Geometry, first: usize| {
            let mut reach = Reach {
                interval: Some(Box::default()),
                ..Default::default()
            };
            let (_, particles) = super::super::tests::matched_water_fixture();
            let mut bed = Bed::new(900., 0.0001, 0., 2.3);
            let mut stock = Inventory::new(
                wepp_forest_rs::runfile::ExchangeParameters {
                    settling: 1.,
                    release_share: 1.,
                },
                Default::default(),
            );
            let mut samples = Vec::new();
            for day in 0..2 {
                let mut rows = Box::new([[0.; 6]; N]);
                for i in first..first + 2 {
                    if i / N == day {
                        rows[i % N][0] = if i == first { 60. } else { second };
                        rows[i % N][1 + 4 * (i - first)] = 0.1;
                    }
                }
                let mut hills: [Hill; 3] = Default::default();
                let volume = rows.iter().map(|r| r[0]).sum::<f64>();
                if volume > 0. {
                    hills[2].classes = std::array::from_fn(|k| rows.iter().map(|r| r[1 + k]).sum());
                    hills[2].intervals = Some(crate::pass_store::Intervals::Full(&rows));
                    hills[2].surface = volume as f32;
                }
                let (out, _, delta) = reach.route(g, &hills, 0., 0.).unwrap();
                super::super::confluence_tests::check_supply(&out, delta, volume);
                let grid = reach.interval.as_ref().unwrap();
                let (_, steps) = super::route(
                    grid,
                    &out,
                    &hills,
                    [None; 3],
                    &[],
                    g,
                    0.0105,
                    0.03,
                    &particles,
                    &mut bed,
                    Some(&mut stock),
                )
                .unwrap();
                for i in 0..N {
                    samples.push((out[1 + i], grid.storage[i], steps.load[i]));
                }
            }
            assert!(
                samples[..first]
                    .iter()
                    .all(|&(q, _, m)| q == 0. && m == [0.; 5])
            );
            samples[first..first + N / 2].to_vec()
        };
        for g in [
            super::super::confluence_tests::grand_lake(),
            Geometry {
                length: 6.,
                slope: 0.001,
                ..super::super::confluence_tests::grand_lake()
            },
        ] {
            let whole = route(&g, 20);
            let split = route(&g, N - 1);
            assert!(whole.iter().any(|&(q, _, _)| q > 0.));
            for (i, ((a, sa, ma), (b, sb, mb))) in whole.into_iter().zip(split).enumerate() {
                assert_eq!(sa, sb);
                assert_eq!(ma, mb);
                assert!(
                    (a - b).abs() <= N as f32 * f32::EPSILON * 0.1,
                    "step {i}: {a} vs {b}"
                );
            }
        }
    }
}
