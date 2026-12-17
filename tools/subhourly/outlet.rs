// Appended only to the scratch copy of continuous/erosion/timed.rs.
// Observe accepted hydraulic steps before the ten-minute pass aggregation.
#[derive(Default)]
struct Observation {
    water_m3: f64,
    liquid_m: f64,
    sediment: Budget,
    closing: Option<Classes>,
    steps: usize,
}

pub(super) struct Outlet {
    clock: Clock,
    bins: Vec<Observation>,
    // Save the native order of summation independently of report spacing.
    hourly_direct_m3: [f64; 24],
    mobile_m: f64,
    suspended: Classes,
}

// Two sums of nonnegative terms grouped by hydraulic step or reporting bin.
// Allow one rounding per term in each sum plus unit conversions.
fn same_total(name: &str, observed: f64, reference: f64, terms: usize) -> Result<(), String> {
    let bound = 2. * (terms + 2) as f64 * f64::EPSILON * observed.max(reference);
    if !observed.is_finite() || !reference.is_finite() || (observed - reference).abs() > bound {
        return Err(format!("{name}: observed {observed}, expected {reference}"));
    }
    Ok(())
}

impl Outlet {
    pub(super) fn new(clock: Clock) -> Self {
        Self {
            clock,
            bins: (0..clock.per_day())
                .map(|_| Observation::default())
                .collect(),
            hourly_direct_m3: [0.; 24],
            mobile_m: 0.,
            suspended: [0.; 5],
        }
    }

    fn observe(
        &mut self,
        step: &Step,
        direct: f64,
        b: &Budget,
        state: &State,
        next: Option<f64>,
    ) -> Result<(), String> {
        let i = self.clock.slot(step.start, step.end)?;
        let bin = &mut self.bins[i];
        bin.water_m3 += direct;
        bin.liquid_m += step.rain_rate * step.dt;
        bin.sediment.accumulate(b);
        bin.steps += 1;
        if next.is_none_or(|start| start >= self.clock.end(i)) {
            bin.closing = Some(state.inventory().classes());
        }
        Ok(())
    }

    #[allow(clippy::too_many_arguments)]
    pub(super) fn report(
        &mut self,
        daily: &mut Csv,
        intervals: &mut Csv,
        chain: &Chain,
        plane: &SlopeOfe,
        day: &Daily,
        flow: &Flow,
        base: f64,
        year: i32,
        j: i32,
        mobile_m: f64,
    ) -> DiagResult {
        let width = plane.fwidth;
        let opening_mm = self.mobile_m * 1000.;
        let closing_mm = mobile_m * 1000.;
        self.mobile_m = mobile_m;
        let opening_mass = total(self.suspended) / width;
        let water = flow.water.iter().sum::<f64>() * 1000.;
        let hourly = flow.water.iter().copied().fold(0., f64::max) * 1000.;
        let Some(history) = &day.history else {
            // The driver can use the hourly path on a rainless date (e.g.
            // winter release or soil return alone). No timed fluxes exist.
            let method = if water == 0. { "dry" } else { "hourly" };
            writeln!(
                daily,
                "{year},{j},1,{method},60,{water},{hourly},{hourly},{base},{base},,,{opening_mm},{closing_mm},{opening_mass},{opening_mass}"
            )?;
            return Ok(());
        };
        if self.suspended != chain.exchange.opening.classes() {
            return Err("breakpoint opening sediment differs from previous close".into());
        }
        let minutes = self.clock.minutes;
        let n = self.clock.per_hour();
        let area = history.area_m2;
        let mut direct_peak = 0_f64;
        let mut hourly_direct = 0_f64;
        let mut peak = 0_f64;
        let mut mass = 0.;
        for (h, hour) in self.bins.chunks_exact_mut(n).enumerate() {
            let returned = history.returns_m3[h];
            let volume = hour.iter().map(|b| b.water_m3).sum::<f64>();
            let rain = hour.iter().map(|b| b.liquid_m).sum::<f64>();
            let steps = hour.iter().map(|b| b.steps).sum::<usize>();
            let mut exported = 0.;
            let native_direct = self.hourly_direct_m3[h];
            hourly_direct = hourly_direct.max(native_direct / area * 1000.);
            same_total(
                "routed surface water (m3)",
                volume,
                native_direct,
                steps + n,
            )?;
            same_total(
                "hourly water (m3)",
                volume + returned,
                flow.water[h] * area,
                steps + n,
            )?;
            same_total("hourly liquid (m)", rain, flow.rain[h], steps + n)?;
            for (i, slot) in hour.iter_mut().enumerate() {
                let bin = std::mem::take(slot);
                let b = bin.sediment;
                let opening = self.suspended;
                if bin.steps > 0 {
                    self.suspended = bin.closing.ok_or("missing interval closing stock")?;
                }
                // Same class balance as State::advance, including the stored
                // load when a dry slot has no departures.
                b.check(opening, self.suspended, CELLS * (1 + bin.steps))?;
                let direct = bin.water_m3 / area * 1000.;
                // WATBAL returns at the toe at hour close. Keep this booking
                // separate from the resolved surface wave and erosion.
                let toe = if i + 1 == n {
                    returned / area * 1000.
                } else {
                    0.
                };
                let surface_rate = direct * n as f64;
                let rate = if n == 1 {
                    flow.water[h] * 1000.
                } else {
                    (direct + toe) * n as f64
                };
                direct_peak = direct_peak.max(surface_rate);
                peak = peak.max(rate);
                let kg = total(b.exported);
                exported += kg;
                let start = (h * n + i) * minutes;
                writeln!(
                    intervals,
                    "{year},{j},1,{start},{minutes},{},{direct},{toe},{rate},{},{},{},{surface_rate},{},{}",
                    bin.liquid_m * 1000.,
                    kg / width,
                    (total(b.interrill) + total(b.rill)) / width,
                    total(b.deposited) / width,
                    total(opening) / width,
                    total(self.suspended) / width
                )?;
            }
            same_total(
                "hourly export (kg)",
                exported,
                chain.hourly_kg[h],
                steps + n + self.suspended.len(),
            )?;
            mass += exported;
        }
        same_total(
            "daily export (kg/m)",
            mass / width,
            base,
            history.steps.len() + self.bins.len(),
        )?;
        if self.suspended != chain.exchange.closing.classes() {
            return Err("breakpoint closing sediment differs from production".into());
        }
        // Rebinning cannot change the native integrated export.
        let closing_mass = total(self.suspended) / width;
        writeln!(
            daily,
            "{year},{j},1,routed,{minutes},{water},{hourly},{peak},{base},{base},{hourly_direct},{direct_peak},{opening_mm},{closing_mm},{opening_mass},{closing_mass}"
        )?;
        Ok(())
    }
}
