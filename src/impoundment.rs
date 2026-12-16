//! Impoundment inlets, hydraulic step accounting and sediment-fill reporting.
//! Class order is clay, silt, small aggregates, large aggregates, sand.

use crate::KG_PER_LB;

/// One stage-discharge function prepared by Forest src/impint.for.
#[derive(Clone, Copy, Default)]
pub struct RatingTerm {
    pub a: f32,
    pub b: f32,
    pub c: f32,
    pub d: f32,
    pub e: f32,
    pub adjustment_ft: f32,
}

/// The 15 outlet functions for one interval in the Forest transition table.
pub struct OutletRegime {
    pub lower_ft: f32,
    pub upper_ft: f32,
    pub floor_ft: f32,
    pub terms: [RatingTerm; 15],
}

impl OutletRegime {
    /// Forest src/impflo.for, IMPRATE. Discharge is in cubic feet per second.
    pub fn discharge_cfs(&self, stage_ft: f32, tailwater_ft: f32) -> f32 {
        let stage = stage_ft.max(self.floor_ft);
        let head = |t: RatingTerm| stage - t.adjustment_ft;
        let power = |t: RatingTerm| t.b * head(t).powf(t.c);
        let pipe = |t: RatingTerm| {
            if tailwater_ft > t.a {
                t.b * (stage - (t.adjustment_ft + tailwater_ft - t.a)).powf(t.c)
            } else {
                power(t)
            }
        };
        let inlet = |t: RatingTerm| t.a * (head(t) / t.b).powf(t.c);
        let submerged = |t: RatingTerm| t.a * ((head(t) / t.b + t.c) / t.d).sqrt();
        let [
            weir,
            orifice,
            drop_pipe,
            inlet1,
            sub1,
            pipe1,
            inlet2,
            sub2,
            pipe2,
            rockfill,
            spillway,
            barrier,
            riser,
            riser_orifice,
            riser_pipe,
        ] = self.terms;
        let x = head(spillway);
        let y = stage - barrier.d;
        power(weir).min(power(orifice)).min(pipe(drop_pipe))
            + inlet(inlet1).min(submerged(sub1)).min(pipe(pipe1))
            + inlet(inlet2).min(submerged(sub2)).min(pipe(pipe2))
            + (inlet(rockfill) + rockfill.d * (stage - rockfill.e).powf(1.5))
            + (spillway.a
                + spillway.b * x
                + spillway.c * x.powi(2)
                + spillway.d * x.powi(3)
                + spillway.e * x.powi(4))
            + (barrier.a * head(barrier) + (barrier.b + barrier.c * y) * y.powf(1.5))
            + (riser.a / (riser.b + riser.c / head(riser).powf(1.5)))
                .min(riser_orifice.a * head(riser_orifice).sqrt())
                .min(power(riser_pipe))
    }
}

/// Daily outlet accounting for Forest src/impmai.for and src/impflo.for.
/// The hydraulic solver supplies each accepted duration and closing discharge.
pub struct PondOutletDay {
    pub hour: f32,
    pub outflow_cfs: f32,
    pub released_ft3: f32,
}

impl PondOutletDay {
    pub fn new(opening_outflow_cfs: f32) -> Self {
        Self {
            hour: 0.,
            outflow_cfs: opening_outflow_cfs,
            released_ft3: 0.,
        }
    }

    /// Rate the current stage before the daily dry-flow decision (Forest IMPMAI).
    /// Supply current regimes in ascending transition order and use WSHIMP's zero tailwater.
    pub fn from_opening_stage(stage_ft: f32, bed_ft: f32, regimes: &[OutletRegime]) -> Self {
        let mut rate = 0.;
        if stage_ft > bed_ft {
            if let Some(regime) = regimes
                .iter()
                .find(|r| stage_ft >= r.lower_ft && stage_ft <= r.upper_ft)
            {
                rate = regime.discharge_cfs(stage_ft, 0.);
            }
        }
        Self::new(rate)
    }

    /// Close a day with IMPMAI's infiltration and pan evaporation losses.
    /// For a fixed bed, return the next opening stage and outlet state.
    /// Use PondStageArea::apply_deposition when the sediment bed moves.
    pub fn after_daily_losses(
        closing_stage_ft: f32,
        infiltration_ft: f32,
        pan_evaporation_ft: f32,
        bed_ft: f32,
        regimes: &[OutletRegime],
    ) -> (f32, Self) {
        let stage = (closing_stage_ft - infiltration_ft - 0.7 * pan_evaporation_ft).max(bed_ft);
        (stage, Self::from_opening_stage(stage, bed_ft, regimes))
    }

    /// Limit the proposed step to the next change in inlet rate or midnight.
    pub fn trial_hours(&self, suggested_hours: f32, inlet_end_hour: f32) -> f32 {
        let mut step = suggested_hours.min(24. - self.hour);
        if self.hour < inlet_end_hour {
            step = step.min(inlet_end_hour - self.hour);
        }
        step
    }

    pub fn accept(&mut self, accepted_hours: f32, closing_outflow_cfs: f32) {
        let end_hour = self.hour + accepted_hours;
        self.released_ft3 +=
            (end_hour - self.hour) * 3600. * (closing_outflow_cfs + self.outflow_cfs) / 2.;
        self.hour = end_hour;
        self.outflow_cfs = closing_outflow_cfs;
    }
}

/// Sediment-routing mean water level during inflow (Forest src/impmai.for).
/// Supply the hydraulic trace from hour zero through inlet shutoff or midnight.
/// For negligible inlet duration Forest uses the solver's daily peak stage.
pub fn inflow_mean_stage_ft(trace: &[(f32, f32)], inlet_end_hour: f32, peak_stage_ft: f32) -> f32 {
    if inlet_end_hour < 0.0001 {
        return peak_stage_ft;
    }
    let duration = inlet_end_hour.min(24.);
    let mut integral = 0.;
    for step in trace.windows(2) {
        let (start, opening) = step[0];
        let (end, closing) = step[1];
        if start >= duration {
            break;
        }
        let dt = end.min(duration) - start;
        let change = if end > duration {
            (closing - opening) * (dt / (end - start))
        } else {
            closing - opening
        };
        integral += (change / 2. + opening) * dt;
    }
    integral / duration
}

/// Surface area in ft² is `base_area_ft2 + coefficient * stage_ft.powf(exponent)`.
pub struct PondStageArea {
    pub base_area_ft2: f32,
    pub coefficient: f32,
    pub exponent: f32,
}

/// IMPMAI mixes routed sediment; during no-flow settling, each subclass
/// retains its own settling front.
pub enum PondDepositionDay {
    Routed,
    NoFlow,
}

impl PondStageArea {
    fn area_ft2(&self, stage_ft: f32) -> f32 {
        self.base_area_ft2 + self.coefficient * stage_ft.powf(self.exponent)
    }

    /// Water storage above a deposited bed (Forest IMPWATVOL, ft³).
    pub fn water_volume_ft3(&self, surface_ft: f32, bed_ft: f32) -> f32 {
        if surface_ft <= bed_ft {
            return 0.;
        }
        let depth = surface_ft - bed_ft;
        let mut volume = 0.;
        let mut previous_offset = 0.;
        let mut previous_area = self.area_ft2(bed_ft);
        for i in 1..=20 {
            let offset = i as f32 * depth / 20.;
            let next_area = self.area_ft2(bed_ft + offset);
            volume += (previous_area + next_area) / 2. * (offset - previous_offset);
            previous_area = next_area;
            previous_offset = offset;
        }
        volume
    }

    /// Water or settling-front elevation over the updated bed, in feet.
    /// Invert Forest IMPWATVOL at REAL precision (src/impmai.for, IMPBEDSTAGE).
    fn stage_after_bed_change(&self, stage: f32, bed: f32, new_bed: f32) -> f32 {
        if bed == new_bed {
            return stage.max(new_bed);
        }
        let target = self.water_volume_ft3(stage, bed);
        if target <= 0. {
            return new_bed;
        }
        let (mut lo, mut vlo) = (new_bed, 0.);
        let mut hi = stage.max(new_bed);
        let mut vhi = self.water_volume_ft3(hi, new_bed);
        while vhi < target {
            (lo, vlo) = (hi, vhi);
            hi *= 2.;
            vhi = self.water_volume_ft3(hi, new_bed);
        }
        while vhi > target {
            let mid = lo + (hi - lo) * 0.5;
            if mid <= lo || mid >= hi {
                break;
            }
            let volume = self.water_volume_ft3(mid, new_bed);
            if volume < target {
                (lo, vlo) = (mid, volume);
            } else {
                (hi, vhi) = (mid, volume);
            }
        }
        if target - vlo < vhi - target { lo } else { hi }
    }

    /// Close a deposition step after infiltration and evaporation. Return the
    /// water surface and bed (ft), and update each settling front.
    pub fn apply_deposition(
        &self,
        surface_after_losses_ft: f32,
        old_bed_ft: f32,
        deposited_ft3: f32,
        day: PondDepositionDay,
        settling_bins: &mut [SuspendedSedimentBin],
    ) -> (f32, f32) {
        let mut bed = old_bed_ft;
        let mut filled = 0.;
        if deposited_ft3 > 0. {
            loop {
                let next = filled + 0.01 * (self.area_ft2(bed + 0.01) + self.area_ft2(bed)) / 2.;
                if next > deposited_ft3 {
                    bed += 0.01 * (deposited_ft3 - filled) / (next - filled);
                    break;
                }
                bed += 0.01;
                filled = next;
            }
        }
        let stage = self.stage_after_bed_change(surface_after_losses_ft, old_bed_ft, bed);
        for bin in settling_bins {
            bin.settling_stage_ft = match day {
                PondDepositionDay::Routed => stage,
                PondDepositionDay::NoFlow => self.stage_after_bed_change(
                    bin.settling_stage_ft.min(surface_after_losses_ft),
                    old_bed_ft,
                    bed,
                ),
            };
        }
        (stage, bed)
    }

    /// Closing sediment-balance volume, including IMPMAI's dry-endpoint fallback.
    pub fn sediment_water_volume_ft3(&self, surface_ft: f32, bed_ft: f32) -> f32 {
        let net = self.water_volume_ft3(surface_ft, bed_ft);
        if net <= 0. { 0.00001 } else { net }
    }
}

/// Accepted sediment-routing interval volumes, in cubic feet (Forest IMPMAI).
pub struct PondRoutingVolumes {
    pub opening: f32,
    pub closing: f32,
    pub inflow: f32,
    pub outflow: f32,
}

pub struct PondBinFlux {
    pub deposited_lb: f32,
    pub exported_lb: f32,
}

/// Suspended sediment in one active IMPMAI size subclass.
pub struct SuspendedSedimentBin {
    pub concentration_lb_ft3: f32,
    pub settling_stage_ft: f32,
    pub settling_velocity_ft_s: f32,
}

/// Settle one no-flow day using the opening geometry, before the daily bed and
/// water-level adjustments. Return the total suspended concentration (lb/ft³)
/// to carry into the next hydraulic trace and export integral. Forest src/impmai.for.
pub fn settle_no_flow_day(
    geometry: &PondStageArea,
    surface_ft: f32,
    bed_ft: f32,
    bins: &mut [SuspendedSedimentBin],
) -> f32 {
    PondCleanoutMass::default().settle_no_flow_day(geometry, surface_ft, bed_ft, bins)
}

/// One detailed cleanout event in the Forest ENDCHN loss report.
pub struct PondCleanoutEvent {
    pub number: u32,
    pub volume_m3: f32,
    pub julian_day: u16,
    pub calendar_year: i32,
    pub bed_stage_m: f32,
}

impl std::fmt::Display for PondCleanoutEvent {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(
            f,
            "No. {:3} cleaned out {:10.2} m^3 sediment at Day {:3} of Year {:4} sed-stage={:8.2} m",
            self.number, self.volume_m3, self.julian_day, self.calendar_year, self.bed_stage_m
        )
    }
}

/// Simulated deposition only. An initial bed has geometry but no simulated
/// input mass. Forest src/impmai.for and src/impday.for.
#[derive(Default)]
pub struct PondCleanoutMass {
    bed_lb: f64,
    removed_lb: f64,
}

impl PondCleanoutMass {
    /// Apply the empirical deposition estimate, route the available subclass
    /// mass and retain the closing suspension. Forest src/impmai.for, IMPBINMASS.
    pub fn route_bin(
        &mut self,
        volumes: &PondRoutingVolumes,
        bin: &mut SuspendedSedimentBin,
        inlet_lb_ft3: f32,
        proposed_deposition_lb: f32,
    ) -> PondBinFlux {
        let c0 = f64::from(bin.concentration_lb_ft3);
        let v1 = f64::from(volumes.closing);
        let outlet = f64::from(volumes.outflow);
        let available =
            f64::from(volumes.opening) * c0 + f64::from(volumes.inflow) * f64::from(inlet_lb_ft3);
        let mut deposited = f64::from(proposed_deposition_lb.max(0.)).min(available) as f32;
        let left = (available - f64::from(deposited)).max(0.);
        bin.concentration_lb_ft3 = 0.;
        let exported = if v1 > 0. {
            let c1 = (left - 0.5 * outlet * c0) / (v1 + 0.5 * outlet);
            bin.concentration_lb_ft3 = c1.max(0.) as f32;
            left.min(0.5 * outlet * (c0 + f64::from(bin.concentration_lb_ft3))) as f32
        } else if outlet > 0. {
            left as f32
        } else {
            deposited = available as f32;
            0.
        };
        self.record_deposition_lb(deposited);
        PondBinFlux {
            deposited_lb: deposited,
            exported_lb: exported,
        }
    }

    /// Daily infiltration and evaporation have no particulate outlet. Return
    /// deposition (lb) for the bed-volume calculation when the pond dries.
    pub fn apply_water_loss_to_bin(
        &mut self,
        bin: &mut SuspendedSedimentBin,
        before_ft3: f32,
        after_ft3: f32,
    ) -> f32 {
        let mass = bin.concentration_lb_ft3 * before_ft3;
        if after_ft3 > 0. {
            bin.concentration_lb_ft3 = mass / after_ft3;
            0.
        } else {
            bin.concentration_lb_ft3 = 0.;
            self.record_deposition_lb(mass);
            mass
        }
    }

    /// Record the model's subclass deposition before conversion to bed volume.
    pub fn record_deposition_lb(&mut self, mass: f32) {
        self.bed_lb += f64::from(mass);
    }

    pub fn clean_out(&mut self) {
        self.removed_lb += std::mem::take(&mut self.bed_lb);
    }

    /// Apply Forest's daily cleanout trigger before rating the opening outlet.
    pub fn clean_out_if_full(
        &mut self,
        geometry: &PondStageArea,
        surface_ft: &mut f32,
        bed_ft: &mut f32,
        full_ft: f32,
        bins: &mut [SuspendedSedimentBin],
    ) {
        if *bed_ft > full_ft {
            for bin in bins {
                bin.settling_stage_ft = geometry.stage_after_bed_change(
                    bin.settling_stage_ft.min(*surface_ft),
                    *bed_ft,
                    0.,
                );
            }
            *surface_ft = geometry.stage_after_bed_change(*surface_ft, *bed_ft, 0.);
            *bed_ft = 0.;
            self.clean_out();
        }
    }

    pub fn stored_kg(&self, cumulative_in_kg: f32, cumulative_export_kg: f32) -> f32 {
        (f64::from(cumulative_in_kg)
            - f64::from(cumulative_export_kg)
            - self.removed_lb * KG_PER_LB) as f32
    }

    /// Settle suspended bins and credit the same deposited mass to the bed.
    pub fn settle_no_flow_day(
        &mut self,
        geometry: &PondStageArea,
        surface_ft: f32,
        bed_ft: f32,
        bins: &mut [SuspendedSedimentBin],
    ) -> f32 {
        if surface_ft > bed_ft {
            let volume = geometry.water_volume_ft3(surface_ft, bed_ft);
            for bin in bins.iter_mut() {
                bin.settling_stage_ft -= bin.settling_velocity_ft_s * 24. * 3600.;
                let mass = bin.concentration_lb_ft3 * volume;
                if bin.settling_stage_ft <= bed_ft {
                    self.record_deposition_lb(mass);
                    bin.settling_stage_ft = bed_ft;
                    bin.concentration_lb_ft3 = 0.;
                } else {
                    let settling_volume = geometry.water_volume_ft3(bin.settling_stage_ft, bed_ft);
                    let deposited = mass / settling_volume
                        * bin.settling_velocity_ft_s
                        * geometry.area_ft2(bin.settling_stage_ft)
                        * 24.
                        * 3600.;
                    let deposited = deposited.min(mass);
                    self.record_deposition_lb(deposited);
                    bin.concentration_lb_ft3 = (mass - deposited) / volume;
                }
            }
        }
        bins.iter().map(|bin| bin.concentration_lb_ft3).sum()
    }
}

/// Overtopping day counts for one pond (Forest IMPDAY, IMPYR and IMPEOS).
#[derive(Default)]
pub struct PondOvertopping {
    year_days: u32,
    simulation_days: u32,
}

impl PondOvertopping {
    /// Call once per day. IMPDAY compares stages after conversion to metres.
    pub fn record_day(&mut self, maximum_stage_ft: f32, overtopping_stage_ft: f32) {
        if maximum_stage_ft / 3.281 > overtopping_stage_ft / 3.281 {
            self.year_days += 1;
            self.simulation_days += 1;
        }
    }

    /// Return the annual report count. Zero means the pond did not overtop this year.
    pub fn close_year(&mut self) -> u32 {
        std::mem::take(&mut self.year_days)
    }

    pub fn simulation_days(&self) -> u32 {
        self.simulation_days
    }
}

/// Current bed level and fill marker for daily and period-end pond reports.
/// Forest impday.for, impmon.for, impyr.for and impeos.for store stages in feet.
pub struct PondBedReport {
    pub depth_m: f32,
    pub filled: bool,
}

impl PondBedReport {
    pub fn from_stages_ft(bed_ft: f32, full_ft: f32) -> Self {
        Self {
            depth_m: bed_ft / 3.281,
            filled: bed_ft > full_ft,
        }
    }

    /// Retain the first (simulation year, day of year) across subsequent reports.
    pub fn record_first_fill(&self, first: &mut Option<(i32, u16)>, year: i32, day: u16) {
        if self.filled {
            first.get_or_insert((year, day));
        }
    }
}

/// Daily volume, peak and inflow duration for a direct hillslope connection.
/// WSHIQI uses the WSHRED total of subsurface and tile water as a steady
/// background flow. Groundwater baseflow is admitted separately by channels.
pub fn hillslope_water_inflow(hill: &crate::pass_day::HillDay) -> (f32, f32, f32) {
    if hill.lateral > 0. {
        (
            hill.surface + hill.lateral,
            hill.peak.max(hill.surface / 86400.) + hill.lateral / 86400.,
            86400.,
        )
    } else {
        (hill.surface, hill.peak, hill.duration)
    }
}

/// Daily channel state consumed by WSHIQI and WSHSCS.
#[derive(Default, Clone, Copy)]
pub struct PondChannelFlow {
    pub volume_m3: f32,
    pub peak_m3_s: f32,
    pub watershed_area_m2: f32,
    pub runoff_depth_m: f32,
}

/// Return the inlet volume and peak for the left, right and top channels.
/// Unconnected slots use the default zero flow. Source: Forest src/wshiqi.for.
pub fn channel_water_inflow(channels: [PondChannelFlow; 3]) -> (f32, f32) {
    let volume = channels.iter().map(|c| c.volume_m3).sum::<f32>();
    let mut peak = volume / 86400.;
    let mut count = 0;
    let mut peaks = [0.; 3];
    let mut base_minutes = [0.; 3];
    for channel in channels.iter().filter(|c| c.volume_m3 > 0.) {
        let q = channel.peak_m3_s.max(channel.volume_m3 / 86400.);
        peaks[count] = q;
        peak = peak.max(q);
        base_minutes[count] =
            33.333 * (channel.watershed_area_m2 / 1e6) * (channel.runoff_depth_m * 1e3) / q;
        count += 1;
    }
    if count > 1 {
        // WSHSCS samples each triangle at whole minutes. Its first sample
        // at or after time-to-peak takes the channel peak exactly.
        let minutes = base_minutes.iter().copied().fold(0., f32::max).min(1440.) as usize;
        let mut discharge = [0_f32; 3];
        let mut peaked = [false; 3];
        for minute in 1..=minutes {
            let mut combined = 0.;
            for i in 0..count {
                let base = base_minutes[i];
                if minute as f32 > base {
                    continue;
                }
                let crest = base / 2.67;
                if (minute as f32) < crest {
                    discharge[i] += peaks[i] / crest;
                } else if !peaked[i] {
                    discharge[i] = peaks[i];
                    peaked[i] = true;
                } else {
                    discharge[i] = (discharge[i] - peaks[i] / (base - crest)).max(0.);
                }
                combined += discharge[i];
            }
            peak = peak.max(combined);
        }
    }
    (volume, peak)
}

#[derive(Clone, Copy)]
pub struct ChannelSediment {
    pub volume_m3: f32,
    pub concentration_kg_m3: [f32; 5],
    pub diameter_ft: [f32; 5],
}

/// Sediment published by WSHIMP after daily pond routing.
pub struct PondSedimentRelease {
    pub downstream: ChannelSediment,
    pub event_load_lb: [f32; 5],
    pub fraction: [f32; 5],
}

impl PondSedimentRelease {
    /// All arrays use watershed class order. Fractions and median diameters
    /// come from the pond solver. Forest src/wshimp.for.
    pub fn from_export(
        volume_m3: f32,
        class_mass_kg: [f32; 5],
        fraction: [f32; 5],
        diameter_mm: [f32; 5],
    ) -> Option<Self> {
        if volume_m3 <= 0. {
            return None;
        }
        Some(Self {
            downstream: ChannelSediment {
                volume_m3,
                concentration_kg_m3: class_mass_kg.map(|kg| kg / volume_m3),
                diameter_ft: diameter_mm.map(|mm| mm * (3.281 / 1000.)),
            },
            event_load_lb: class_mass_kg.map(|kg| kg / KG_PER_LB as f32),
            fraction,
        })
    }

    pub fn counts_as_outlet_event(&self, is_watershed_outlet: bool) -> bool {
        is_watershed_outlet && self.downstream.volume_m3 >= 0.001
    }
}

pub struct PondSediment {
    pub concentration_mg_l: f32,
    pub fraction: [f32; 5],
    /// Physical class medians, before conversion to the pond settling scale.
    pub diameter_mm: [f32; 5],
}

/// Aggregate classes whose physical and equivalent settling diameters differ.
#[derive(Clone, Copy)]
pub enum PondAggregate {
    Small,
    Large,
}

impl PondAggregate {
    fn settling_scale(self) -> f32 {
        match self {
            Self::Small => (0.8_f32 / 1.65).sqrt(),
            Self::Large => (0.6_f32 / 1.65).sqrt(),
        }
    }
}

#[derive(Clone, Copy)]
pub enum PondParticle {
    Clay,
    Silt,
    Aggregate(PondAggregate),
    Sand,
}

/// Inlet concentration maxima for one pond, in mg/L. Forest src/impmai.for,
/// impmon.for, impyr.for and impeos.for.
#[derive(Default)]
pub struct PondInletPeaks {
    month: f32,
    year: f32,
    simulation: f32,
}

impl PondInletPeaks {
    pub fn observe(&mut self, inlet: &PondSediment) {
        let concentration = inlet.concentration_mg_l;
        self.month = self.month.max(concentration);
        self.year = self.year.max(concentration);
        self.simulation = self.simulation.max(concentration);
    }

    pub fn close_month(&mut self) -> f32 {
        std::mem::take(&mut self.month)
    }

    pub fn close_year(&mut self) -> f32 {
        std::mem::take(&mut self.year)
    }

    pub fn simulation_peak(&self) -> f32 {
        self.simulation
    }
}

/// Daily outlet concentration peak (mg/L), including the midnight sample
/// when the outlet is flowing. Forest src/impmai.for.
pub fn pond_outlet_peak_mg_l(
    opening_outflow_cfs: f32,
    opening_mg_l: f32,
    closing_samples_mg_l: &[f32],
    mean_mg_l: f32,
) -> f32 {
    let opening = if opening_outflow_cfs > 0. {
        opening_mg_l
    } else {
        0.
    };
    closing_samples_mg_l
        .iter()
        .copied()
        .fold(opening.max(0.), f32::max)
        .max(mean_mg_l)
}

/// Monthly, annual or simulation trapping efficiency from period sediment masses.
/// Forest src/impmon.for, impyr.for and impeos.for report N/A for zero inflow.
pub fn pond_trapping_efficiency_percent(incoming_kg: f32, exported_kg: f32) -> Option<f32> {
    if incoming_kg == 0. {
        return None;
    }
    Some(((incoming_kg - exported_kg) / incoming_kg) * 100.)
}

/// Daily net change in pond sediment mass (Forest src/impday.for).
pub struct PondDailyRetention {
    pub total_kg: f32,
    pub class_kg: [f32; 5],
}

impl PondSediment {
    /// Negative retention records release from storage. The routing solver
    /// accumulates total and class exports separately, before report rounding.
    pub fn daily_retention(
        &self,
        inflow_volume_ft3: f32,
        exported_kg: f32,
        class_exports_kg: [f32; 5],
    ) -> PondDailyRetention {
        let concentration_lb_ft3 = self.concentration_mg_l * 0.00006241778465;
        let incoming_kg = concentration_lb_ft3 * inflow_volume_ft3 * KG_PER_LB as f32;
        PondDailyRetention {
            total_kg: incoming_kg - exported_kg,
            class_kg: std::array::from_fn(|i| self.fraction[i] * incoming_kg - class_exports_kg[i]),
        }
    }

    pub fn aggregate_inlet_concentrations(
        &self,
        aggregate: PondAggregate,
        edges_mm: &[f32],
    ) -> Option<Vec<f32>> {
        self.inlet_concentrations(PondParticle::Aggregate(aggregate), edges_mm)
    }

    /// Distribute one class's inlet concentration (mg/L) across IMPINT's
    /// ordered settling-diameter bin edges (mm). Forest WSHIMP and IMPBINS.
    pub fn inlet_concentrations(
        &self,
        particle: PondParticle,
        edges_mm: &[f32],
    ) -> Option<Vec<f32>> {
        if edges_mm.len() < 2
            || edges_mm[0] <= 0.
            || !edges_mm.iter().all(|x| x.is_finite())
            || edges_mm.windows(2).any(|pair| pair[0] >= pair[1])
        {
            return None;
        }
        let (class, scale) = match particle {
            PondParticle::Clay => (0, 1.),
            PondParticle::Silt => (1, 1.),
            PondParticle::Aggregate(aggregate) => (
                match aggregate {
                    PondAggregate::Small => 2,
                    PondAggregate::Large => 3,
                },
                aggregate.settling_scale(),
            ),
            PondParticle::Sand => (4, 1.),
        };
        let median = self.diameter_mm[class] * scale;
        let concentration = self.concentration_mg_l * self.fraction[class];
        let count = edges_mm.len() - 1;
        let mut bins = vec![concentration / (2. * count as f32); count];
        if median <= edges_mm[0] {
            bins[0] += concentration / 2.;
            return Some(bins);
        }
        if let Some(i) = edges_mm[1..].iter().position(|&upper| median < upper) {
            let lower = edges_mm[i].log10();
            let part = (median.log10() - lower) / (edges_mm[i + 1].log10() - lower);
            let left = i as f32 + part;
            let right = count as f32 - left;
            if left <= 0. {
                bins[0] += concentration / 2.;
                return Some(bins);
            }
            if right > 0. {
                bins[..i].fill(concentration / (2. * left));
                bins[i] = (part / left + (1. - part) / right) * concentration / 2.;
                bins[i + 1..].fill(concentration / (2. * right));
                return Some(bins);
            }
        }
        bins[count - 1] += concentration / 2.;
        Some(bins)
    }
}

/// Direct hillslope connection to WSHIMP. The pass supplies physical diameters
/// in meters and separately records the fractions entering each particle class.
pub fn hillslope_sediment_inflow(
    hill: &crate::pass_day::HillDay,
    fraction: [f32; 5],
    diameter_m: [f32; 5],
) -> PondSediment {
    let volume = hillslope_water_inflow(hill).0;
    let load = hill.classes.iter().sum::<f64>();
    let shares = fraction.iter().map(|&x| f64::from(x)).sum::<f64>();
    let fraction = if shares > 0. {
        fraction.map(|x| (f64::from(x) / shares) as f32)
    } else if load > 0. && volume > 0. {
        hill.classes.map(|x| (x / load) as f32)
    } else {
        fraction
    };
    PondSediment {
        concentration_mg_l: if volume > 0. {
            (load / f64::from(volume) * 1000.) as f32
        } else {
            0.
        },
        fraction,
        diameter_mm: diameter_m.map(|d| (d * 3.281) * (1000. / 3.281)),
    }
}

/// One IMPINT size bin. Diameters are equivalent settling diameters in mm.
pub struct PondSedimentBin {
    pub lower_mm: f32,
    pub upper_mm: f32,
    pub mass_lb: f32,
}

/// Physical median diameter of exported or suspended large aggregates
/// (Forest src/impmai.for). Supply just this class's bins, fine to coarse,
/// and its total mass, as accumulated by the corresponding sediment path.
pub fn large_aggregate_median_mm(bins: &[PondSedimentBin], class_mass_lb: f32) -> Option<f32> {
    let scale = PondAggregate::Large.settling_scale();
    if class_mass_lb <= 0.001 {
        return Some(bins.first()?.lower_mm / scale);
    }

    let mut cumulative_lb = 0.;
    let mut previous_fraction = 0.;
    for bin in bins {
        cumulative_lb += bin.mass_lb;
        let fraction = cumulative_lb / class_mass_lb;
        if fraction >= 0.5 {
            let position = (0.5 - previous_fraction) / (fraction - previous_fraction);
            let lower = bin.lower_mm.log10();
            let settling_mm = 10_f32.powf(lower + position * (bin.upper_mm.log10() - lower));
            return Some(settling_mm / scale);
        }
        previous_fraction = fraction;
    }
    None
}

/// Mix connected channels at the WSHIMP inlet. The caller supplies their
/// combined water volume as computed by WSHIQI.
pub fn channel_sediment_inflow(channels: &[ChannelSediment], volume_m3: f32) -> PondSediment {
    let mut mass = [0_f64; 5];
    let mut diameter_mm = [0_f32; 5];
    for (i, class_mass) in mass.iter_mut().enumerate() {
        let mut moment = 0.;
        let mut diameter_ft = 0_f32;
        for channel in channels {
            let load = f64::from(channel.volume_m3) * f64::from(channel.concentration_kg_m3[i]);
            *class_mass += load;
            moment += load * f64::from(channel.diameter_ft[i]);
            diameter_ft = diameter_ft.max(channel.diameter_ft[i]);
        }
        if *class_mass > 0. {
            diameter_ft = (moment / *class_mass) as f32;
        }
        diameter_mm[i] = diameter_ft * (1000. / 3.281);
    }
    let total: f64 = mass.iter().sum();
    PondSediment {
        concentration_mg_l: if volume_m3 > 0. {
            (total / f64::from(volume_m3) * 1000.) as f32
        } else {
            0.
        },
        fraction: mass.map(|m| if total > 0. { (m / total) as f32 } else { 0. }),
        diameter_mm,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn inlet_aggregates_follow_the_1980_pulse_bin_fractions() {
        let diameters = [0.000002, 0.00001, 0.000030, 0.000480, 0.0002];
        let hill = crate::pass_day::HillDay {
            surface: 1.,
            classes: [0., 0., 0.5, 0.5, 0.],
            ..Default::default()
        };
        let direct = hillslope_sediment_inflow(&hill, [0., 0., 0.5, 0.5, 0.], diameters);
        let channels = channel_sediment_inflow(
            &[ChannelSediment {
                volume_m3: 1.,
                concentration_kg_m3: [0., 0., 0.5, 0.5, 0.],
                diameter_ft: diameters.map(|d| d * 3.281),
            }],
            1.,
        );
        for inlet in [direct, channels] {
            for (class, edges, expected) in [
                (
                    PondAggregate::Small,
                    [0.0028, 0.00522450032, 0.00974835176, 0.0199432354, 0.0408],
                    0.51056374,
                ),
                (
                    PondAggregate::Large,
                    [0.0408, 0.0992034897, 0.24120909, 0.586489677, 1.42602491],
                    0.27858311,
                ),
            ] {
                let bins = inlet.aggregate_inlet_concentrations(class, &edges).unwrap();
                assert!((bins[3] / 500. - expected).abs() < 1e-6);
                assert!((bins.iter().sum::<f32>() - 500.).abs() < 1e-4);
            }
        }
    }

    #[test]
    fn trace_pond_releases_publish_each_sediment_class() {
        let concentrations = [0.20, 0.10, 0.08, 0.04, 0.02];
        let fractions = concentrations.map(|c| c / 0.44);
        let diameters = [0.002, 0.010, 0.030, 0.480, 0.200];
        assert!(PondSedimentRelease::from_export(0., [0.; 5], fractions, diameters).is_none());
        for volume in [0.000999, 0.001, 0.001001] {
            let mass = concentrations.map(|c| c * volume);
            let release =
                PondSedimentRelease::from_export(volume, mass, fractions, diameters).unwrap();
            assert_eq!(release.fraction, fractions);
            assert!(!release.counts_as_outlet_event(false));
            assert_eq!(release.counts_as_outlet_event(true), volume >= 0.001);
            for i in 0..5 {
                assert!(
                    (release.downstream.concentration_kg_m3[i] * volume - mass[i]).abs() < 1e-10
                );
                assert!((release.event_load_lb[i] * KG_PER_LB as f32 - mass[i]).abs() < 1e-10);
                assert_eq!(
                    release.downstream.diameter_ft[i],
                    diameters[i] * (3.281 / 1000.)
                );
            }
        }
    }

    #[test]
    fn outlet_peak_includes_opening_concentration_during_discharge() {
        // January 2 and 3, 1980. Each day's first endpoint is also its
        // highest closing sample, below the flowing opening concentration.
        for (rate, opening, first, mean) in [
            (0.079713, 0.671959, 0.670782, 0.582313),
            (0.001808, 0.413447, 0.412737, 0.343860),
        ] {
            assert_eq!(
                pond_outlet_peak_mg_l(rate, opening, &[first], mean),
                opening
            );
        }
        assert_eq!(pond_outlet_peak_mg_l(0., 5., &[], 0.), 0.);
        assert_eq!(pond_outlet_peak_mg_l(0., 5., &[1., 3., 2.], 2.), 3.);
        assert_eq!(pond_outlet_peak_mg_l(0., 5., &[1.], 2.), 2.);
    }

    #[test]
    fn cleanout_report_matches_january_1980_replay() {
        let event = PondCleanoutEvent {
            number: 1,
            volume_m3: 0.01,
            julian_day: 2,
            calendar_year: 1980,
            bed_stage_m: 0.,
        };
        assert_eq!(
            event.to_string(),
            "No.   1 cleaned out       0.01 m^3 sediment at Day   2 of Year 1980 sed-stage=    0.00 m"
        );
        let mut balance = PondCleanoutMass::default();
        balance.record_deposition_lb(20.893393 / KG_PER_LB as f32);
        balance.clean_out();
        assert_eq!(format!("{:.2}", balance.stored_kg(21.06, 0.)), "0.17");
    }

    #[test]
    fn deposition_preserves_remaining_water_and_settling_volumes() {
        let pond = PondStageArea {
            base_area_ft2: 2.,
            coefficient: 3.,
            exponent: 1.,
        };
        let mut bins = [SuspendedSedimentBin {
            settling_stage_ft: 1.5,
            concentration_lb_ft3: 2.,
            settling_velocity_ft_s: 0.,
        }];
        let (stage, bed) =
            pond.apply_deposition(2., 1., 2.875, PondDepositionDay::NoFlow, &mut bins);
        assert!((bed - 1.5).abs() < 2e-6);
        assert!((pond.water_volume_ft3(stage, bed) - 6.5).abs() < 3e-6);
        assert!((pond.water_volume_ft3(bins[0].settling_stage_ft, bed) - 2.875).abs() < 3e-6);
        assert_eq!(
            pond.apply_deposition(2., 1., 0., PondDepositionDay::NoFlow, &mut []),
            (2., 1.)
        );
        let (dry, raised) =
            pond.apply_deposition(0.9, 1., 2.875, PondDepositionDay::Routed, &mut []);
        assert_eq!(dry, raised);
        let (mixed, _) = pond.apply_deposition(2., 1., 2.875, PondDepositionDay::Routed, &mut bins);
        assert_eq!(bins[0].settling_stage_ft, mixed);
    }

    #[test]
    fn january_bed_rise_preserves_post_loss_storage() {
        let pond = PondStageArea {
            base_area_ft2: 5382.47998,
            coefficient: 2080.56616,
            exponent: 0.799996614,
        };
        let conversion = 3.281_f32.powi(3);
        let (stage, bed) = pond.apply_deposition(
            3.53089643,
            0.,
            1.16852808 * conversion,
            PondDepositionDay::Routed,
            &mut [],
        );
        assert!((bed - 0.007630835).abs() < 1e-7);
        assert!((pond.water_volume_ft3(stage, bed) / conversion - 854.877441).abs() < 0.001);
    }

    #[test]
    fn cleanout_preserves_water_and_settling_volumes() {
        let pond = PondStageArea {
            base_area_ft2: 2.,
            coefficient: 3.,
            exponent: 1.,
        };
        let (mut surface, mut bed) = (3., 1.);
        let mut bins = [SuspendedSedimentBin {
            concentration_lb_ft3: 4.,
            settling_stage_ft: 2.,
            settling_velocity_ft_s: 0.,
        }];
        let mut mass = PondCleanoutMass::default();
        mass.record_deposition_lb(10.);
        mass.clean_out_if_full(&pond, &mut surface, &mut bed, 1., &mut bins);
        assert_eq!((surface, bed, bins[0].settling_stage_ft), (3., 1., 2.));
        mass.clean_out_if_full(&pond, &mut surface, &mut bed, 0.9, &mut bins);
        assert_eq!(bed, 0.);
        assert!((pond.water_volume_ft3(surface, bed) - 16.).abs() < 1e-5);
        assert!((pond.water_volume_ft3(bins[0].settling_stage_ft, bed) - 6.5).abs() < 1e-5);
        assert_eq!(bins[0].concentration_lb_ft3, 4.);
        assert_eq!(mass.stored_kg(10., 0.), (10.0_f64 - 10. * KG_PER_LB) as f32);
        assert_eq!(pond.stage_after_bed_change(1., 1., 0.), 0.);
    }

    #[test]
    fn january_cleanout_keeps_the_pond_volume() {
        let pond = PondStageArea {
            base_area_ft2: 5382.47998,
            coefficient: 2080.56616,
            exponent: 0.799996614,
        };
        let initial = 3.53089643;
        let bed = 7.63083517e-5;
        let surface = pond.stage_after_bed_change(initial, bed, 0.);
        let volume_m3 = pond.water_volume_ft3(surface, 0.) / 3.281_f32.powi(3);
        assert!((volume_m3 - 854.867676).abs() < 0.001);
    }

    #[test]
    fn rounded_pass_fractions_allocate_the_entire_hillslope_load() {
        let hill = crate::pass_day::HillDay {
            surface: 1.,
            classes: [1., 0., 0., 0., 3.],
            ..Default::default()
        };
        let rounded = [0.062400, 0.088529, 0.28147, 0.46871, 0.098885];
        let inflow = hillslope_sediment_inflow(&hill, rounded, [0.; 5]);
        assert!((inflow.fraction.iter().sum::<f32>() - 1.).abs() < 1e-7);
        let inferred = hillslope_sediment_inflow(&hill, [0.; 5], [0.; 5]);
        assert_eq!(inferred.fraction, [0.25, 0., 0., 0., 0.75]);
    }

    #[test]
    fn pond_bin_routes_only_available_mass() {
        let mut balance = PondCleanoutMass::default();
        for (v1, out, potential, expected) in [
            (8., 4., 3., [1.7, 7.4, 3.]),
            (8., 4., 30., [0., 0., 24.]),
            (8., 4., 23., [0., 1., 23.]),
            (0., 4., 3., [0., 21., 3.]),
            (0., 0., 3., [0., 0., 24.]),
        ] {
            let v = PondRoutingVolumes {
                opening: 10.,
                closing: v1,
                inflow: 2.,
                outflow: out,
            };
            let mut bin = SuspendedSedimentBin {
                concentration_lb_ft3: 2.,
                settling_stage_ft: 2.,
                settling_velocity_ft_s: 0.,
            };
            let flux = balance.route_bin(&v, &mut bin, 2., potential);
            assert_eq!(
                [
                    bin.concentration_lb_ft3,
                    flux.exported_lb,
                    flux.deposited_lb
                ],
                expected
            );
            assert!(
                (v1 * bin.concentration_lb_ft3 + flux.exported_lb + flux.deposited_lb - 24.).abs()
                    < 3e-6
            );
        }
        let mut bin = SuspendedSedimentBin {
            concentration_lb_ft3: 2.,
            settling_stage_ft: 2.,
            settling_velocity_ft_s: 0.,
        };
        assert_eq!(balance.apply_water_loss_to_bin(&mut bin, 4., 2.), 0.);
        assert_eq!(bin.concentration_lb_ft3, 4.);
        assert_eq!(balance.apply_water_loss_to_bin(&mut bin, 2., 0.), 8.);
        assert_eq!(bin.concentration_lb_ft3, 0.);
    }

    #[test]
    fn cleanout_removes_only_accumulated_bed_mass_once() {
        let mut balance = PondCleanoutMass::default();
        let geometry = PondStageArea {
            base_area_ft2: 1.,
            coefficient: 0.,
            exponent: 1.,
        };
        let bin = |velocity| SuspendedSedimentBin {
            concentration_lb_ft3: 1.,
            settling_stage_ft: 2.,
            settling_velocity_ft_s: velocity,
        };
        let mut bins = [bin(1.), bin(0.)];
        // Two pounds settle and two remain suspended.
        let remaining = balance.settle_no_flow_day(&geometry, 2., 0., &mut bins);
        assert_eq!(remaining, 1.);
        balance.record_deposition_lb(3.); // deposition during routed inflow
        assert_eq!(balance.stored_kg(12., 2.), 10.);
        balance.clean_out();
        balance.clean_out();
        assert_eq!(
            balance.stored_kg(12., 2.),
            (10.0_f64 - 5. * KG_PER_LB) as f32
        );
        balance.record_deposition_lb(1.);
        balance.clean_out();
        assert_eq!(
            balance.stored_kg(12., 2.),
            (10.0_f64 - 6. * KG_PER_LB) as f32
        );
    }

    #[test]
    fn annual_overtopping_counts_are_independent_of_prior_years() {
        let mut pond = PondOvertopping::default();
        for (stages, annual, cumulative) in [([6., 5.], 1, 1), ([4., 5.], 0, 1), ([6., 7.], 2, 3)] {
            for stage in stages {
                pond.record_day(stage, 5.);
            }
            assert_eq!(pond.close_year(), annual);
            assert_eq!(pond.simulation_days(), cumulative);
        }
    }

    #[test]
    fn pond_inlet_peaks_close_each_reporting_period_independently() {
        let mut peaks = PondInletPeaks::default();
        for (months, annual) in [([778.06, 100.], 778.06), ([10., 0.], 10.)] {
            for monthly in months {
                if monthly > 0. {
                    for concentration_mg_l in [monthly, monthly / 2.] {
                        peaks.observe(&PondSediment {
                            concentration_mg_l,
                            fraction: [1., 0., 0., 0., 0.],
                            diameter_mm: [0.002; 5],
                        });
                    }
                }
                assert_eq!(peaks.close_month(), monthly);
            }
            assert_eq!(peaks.close_year(), annual);
        }
        assert_eq!(peaks.close_year(), 0.);
        assert_eq!(peaks.simulation_peak(), 778.06);
    }

    #[test]
    fn period_trapping_efficiency_matches_forest_reports() {
        let january = pond_trapping_efficiency_percent(22.135, 1.10922).unwrap();
        assert_eq!(format!("{january:.4}"), "94.9888");
        assert_eq!(pond_trapping_efficiency_percent(0., 0.), None);
        assert_eq!(pond_trapping_efficiency_percent(0., 1.), None);
        assert_eq!(pond_trapping_efficiency_percent(2., 3.), Some(-50.));
        assert_eq!(pond_trapping_efficiency_percent(2., 2.), Some(0.));
    }

    #[test]
    fn daily_retention_includes_sediment_released_from_storage() {
        let inlet = PondSediment {
            concentration_mg_l: 1000.,
            fraction: [0.75, 0., 0., 0., 0.25],
            diameter_mm: [0.; 5],
        };
        // One cubic metre of inflow, using Forest's rounded unit conversions.
        let gain = inlet.daily_retention(3.281_f32.powi(3), 0.25, [0.25, 0., 0., 0., 0.]);
        assert!((gain.total_kg - 0.75).abs() < 0.001);
        assert!((gain.class_kg[0] - 0.50).abs() < 0.001);
        assert!((gain.class_kg[4] - 0.25).abs() < 0.001);

        // January 2, 1980 pulse replay at the sediment report's precision.
        let release = inlet.daily_retention(0., 0.04, [0.04, 0., 0., 0., 0.]);
        assert_eq!(release.total_kg, -0.04);
        assert_eq!(release.class_kg, [-0.04, 0., 0., 0., 0.]);
        assert_eq!(release.total_kg, release.class_kg.iter().sum::<f32>());
    }

    #[test]
    fn mineral_inlet_bins_conserve_each_class_at_physical_diameter_limits() {
        // January 1980 PASS silt median, including WSHIMP's length conversion.
        let inlet = PondSediment {
            concentration_mg_l: 80.,
            fraction: [0.2, 0.5, 0., 0., 0.3],
            diameter_mm: [0.001, (0.000004 * 3.281) * (1000. / 3.281), 0., 0., 1.],
        };
        for (class, edges, expected) in [
            (PondParticle::Clay, [0.001, 0.002, 0.004], [12., 4.]),
            (PondParticle::Sand, [0.063, 0.2, 1.], [6., 18.]),
        ] {
            assert_eq!(inlet.inlet_concentrations(class, &edges).unwrap(), expected);
        }
        assert_eq!(
            inlet
                .inlet_concentrations(PondParticle::Silt, &[0.004, 0.006, 0.010, 0.02, 0.04])
                .unwrap(),
            [25., 5., 5., 5.]
        );
    }

    #[test]
    fn aggregate_bin_limits_conserve_class_concentration() {
        let mut inlet = PondSediment {
            concentration_mg_l: 8.,
            fraction: [0., 0., 1., 0., 0.],
            diameter_mm: [0.; 5],
        };
        let edges = [1., 2., 4., 8., 16.];
        for (median, expected) in [
            (0., [5., 1., 1., 1.]),
            (1., [5., 1., 1., 1.]),
            (4., [2.; 4]),
            (16., [1., 1., 1., 5.]),
            (32., [1., 1., 1., 5.]),
        ] {
            inlet.diameter_mm[2] = median / PondAggregate::Small.settling_scale();
            assert_eq!(
                inlet
                    .aggregate_inlet_concentrations(PondAggregate::Small, &edges)
                    .unwrap(),
                expected
            );
        }
    }

    #[test]
    fn no_flow_handoff_uses_only_sediment_still_suspended() {
        let pond = PondStageArea {
            base_area_ft2: 1.,
            coefficient: 0.,
            exponent: 1.,
        };
        let bin = |concentration, fall_per_day: f32| SuspendedSedimentBin {
            concentration_lb_ft3: concentration,
            settling_stage_ft: 4.,
            settling_velocity_ft_s: fall_per_day / 86400.,
        };
        let mut bins = [bin(9e-6, 1.), bin(3e-6, 4.), bin(2e-6, 0.)];
        let partial = settle_no_flow_day(&pond, 4., 0., &mut bins);
        assert!((partial - 8e-6).abs() < 1e-11);
        assert!((bins[0].concentration_lb_ft3 - 6e-6).abs() < 1e-11);
        assert_eq!(bins[1].concentration_lb_ft3, 0.);
        assert_eq!(bins[2].concentration_lb_ft3, 2e-6);
        for bin in &mut bins {
            bin.settling_velocity_ft_s = 1.;
        }
        assert_eq!(settle_no_flow_day(&pond, 4., 0., &mut bins), 0.);
        assert!(bins.iter().all(|bin| bin.concentration_lb_ft3 == 0.));
    }

    #[test]
    fn sediment_water_volume_preserves_storage_over_a_raised_bed() {
        // Forest 1980-01-01, raised-bed culvert replay at hour 7.57485151.
        let pond = PondStageArea {
            base_area_ft2: 5382.47998,
            coefficient: 2080.56616,
            exponent: 0.799996614,
        };
        // Integral of the fitted power law, independent of the trapezoids.
        let exact = |surface: f32, bed: f32| {
            let depth = f64::from(surface) - f64::from(bed);
            let bed = f64::from(bed);
            let p = f64::from(pond.exponent) + 1.;
            f64::from(pond.base_area_ft2) * depth
                + f64::from(pond.coefficient) * bed.powf(p) * (p * (depth / bed).ln_1p()).exp_m1()
                    / p
        };
        for (stage, tol) in [
            (6.47277451, 1e-5),
            (3.93723536, 2e-6),
            (f32::from_bits(3.93720007_f32.to_bits() + 1), 2e-6),
        ] {
            let expected = exact(stage, 3.93720007);
            let used = pond.sediment_water_volume_ft3(stage, 3.93720007);
            assert!((f64::from(used) / expected - 1.).abs() < tol);
        }
        assert_eq!(pond.water_volume_ft3(3.9372, 3.9372), 0.);
        assert_eq!(pond.sediment_water_volume_ft3(3.9372, 3.9372), 0.00001);
        assert_eq!(pond.sediment_water_volume_ft3(3., 3.9372), 0.00001);

        let flat = PondStageArea {
            base_area_ft2: 1.,
            coefficient: 0.,
            exponent: 1.,
        };
        assert_eq!(flat.sediment_water_volume_ft3(2., 1.), 1.);
        assert_eq!(flat.sediment_water_volume_ft3(1., 0.), 1.);
        let shallow = flat.sediment_water_volume_ft3(0.000001, 0.);
        assert!((shallow - 0.000001).abs() < 1e-12);
    }

    #[test]
    fn large_aggregate_median_uses_the_occupied_bins_bounds() {
        // Four log-spaced bins from IMPINT, with 0.4 mm physical diameter
        // at the boundary between the second and third bins.
        let scale = (0.6_f32 / 1.65).sqrt();
        let ratio = (0.4 * scale / 0.0408).sqrt();
        let median = |masses: [f32; 4]| {
            let bins = std::array::from_fn::<_, 4, _>(|i| PondSedimentBin {
                lower_mm: 0.0408 * ratio.powi(i as i32),
                upper_mm: 0.0408 * ratio.powi(i as i32 + 1),
                mass_lb: masses[i],
            });
            large_aggregate_median_mm(&bins, masses.iter().sum()).unwrap()
        };
        let finest = 0.0408 / scale;
        assert!((median([0., 1., 0., 0.]) - 0.25652318).abs() < 1e-6);
        assert!((median([0.25, 0., 0.75, 0.]) - 0.4 * ratio.powf(1. / 3.)).abs() < 1e-6);
        assert!((median([0.5, 0., 0.5, 0.]) - finest * ratio).abs() < 1e-6);
        assert_eq!(median([0., 0.001, 0., 0.]), finest);
        assert_eq!(large_aggregate_median_mm(&[], 0.), None);
    }

    #[test]
    fn mean_stage_matches_the_1980_culvert_replay() {
        // Forest 20261210_pond_mean_stage, hydout time (h) and stage (ft)
        // for January 1, with 0.24 m³ tile inflow.
        let trace = [
            (0.000000, 7.999078),
            (0.100000, 7.974002),
            (0.500000, 7.873702),
            (2.100000, 7.472619),
            (6.294580, 6.423539),
            (7.975589, 6.005008),
            (9.397617, 5.652319),
            (10.461585, 5.389474),
            (11.467978, 5.141841),
            (14.106353, 4.498498),
            (14.699800, 4.369301),
            (14.799800, 4.350626),
            (15.199800, 4.285159),
            (15.299800, 4.271132),
            (15.699800, 4.193840),
            (16.748444, 4.028812),
            (18.420923, 3.844567),
            (20.381084, 3.703791),
            (22.775822, 3.593701),
            (23.999998, 3.553531),
            (24.000000, 3.553531),
        ];
        let mean = inflow_mean_stage_ft(&trace, 23.999998, trace[0].1);
        assert!((mean - 5.264009).abs() < 2e-6);
    }

    #[test]
    fn mean_stage_counts_only_time_with_inflow() {
        let trace = [(0., 8.), (0.25, 8.), (1., 4.), (24., 0.)];
        assert_eq!(inflow_mean_stage_ft(&trace, 1., 8.), 6.5);
        assert_eq!(inflow_mean_stage_ft(&trace, 0.25, 8.), 8.);
        assert_eq!(inflow_mean_stage_ft(&trace, 0., 8.), 8.);
        assert_eq!(inflow_mean_stage_ft(&trace, 0.00009, 9.), 9.);
        assert_eq!(inflow_mean_stage_ft(&trace, 0.0001, 9.), 8.);
        assert_eq!(inflow_mean_stage_ft(&trace, 30., 8.), 52.5 / 24.);
    }

    fn culvert_test_regimes() -> [OutletRegime; 3] {
        // IMPINT's prepared regime 3, 1980 culvert replay in Forest work
        // package 20261210_pond_opening_rating. Coefficient rows are a..e, ha.
        let rows = [
            [0., 0., 1., 0., 0., 0.],
            [0., 0., 1., 0., 0., 0.],
            [0., 1e8, 1., 0., 0., -200.],
            [0.249753162, 0.519025326, 1.5625, 0., 0., 3.281],
            [0.249753162, 1.00004876, -0.895, 0.0289, 0., 3.281],
            [17.0050278, 0.419046998, 0.5, 0., 0., 0.600029528],
            [0., 1., 1., 0., 0., 0.],
            [1e8, 1., 1e8, 1., 0., 0.],
            [0., 1e8, 1., 0., 0., -100.],
            [0., 1., 1., 0., 0., 0.],
            [0.; 6],
            [0.; 6],
            [0., 1., 1., 0., 0., -0.01],
            [0.; 6],
            [0., 0., 1., 0., 0., 0.],
        ];
        let terms = rows.map(|[a, b, c, d, e, adjustment_ft]| RatingTerm {
            a,
            b,
            c,
            d,
            e,
            adjustment_ft,
        });
        // An inactive culvert regime followed by the observed active regime.
        let mut inactive = terms;
        inactive[3].a = 0.;
        inactive[3].adjustment_ft = 0.;
        inactive[4].adjustment_ft = -1.;
        inactive[5].adjustment_ft = 0.;
        // Below full inlet submergence the prepared table still uses the
        // no-flow regime's nonlimiting submerged-inlet term (Forest IMPINT).
        let mut low = terms;
        low[4] = RatingTerm {
            a: 1e8,
            b: 1.,
            c: 1e8,
            d: 1.,
            ..Default::default()
        };
        [
            OutletRegime {
                lower_ft: 0.,
                upper_ft: 3.281,
                floor_ft: 0.,
                terms: inactive,
            },
            OutletRegime {
                lower_ft: 3.281,
                upper_ft: 4.285,
                floor_ft: 3.281,
                terms: low,
            },
            OutletRegime {
                lower_ft: 4.285,
                upper_ft: 20.,
                floor_ft: 5.,
                terms,
            },
        ]
    }

    #[test]
    fn opening_storage_rates_the_1980_culvert_without_inflow() {
        let regimes = culvert_test_regimes();
        let opening =
            |stage, bed| PondOutletDay::from_opening_stage(stage, bed, &regimes).outflow_cfs;
        assert!((opening(2.438 * 3.281, 0.) - 1.139858).abs() < 0.000001);
        assert_eq!(opening(0.5 * 3.281, 0.), 0.);
        assert_eq!(opening(3.281, 0.), 0.);
        assert_eq!(opening(8., 8.), 0.);
    }

    #[test]
    fn midnight_losses_rerate_the_1980_culvert() {
        let regimes = culvert_test_regimes();
        // January 2 begins above the culvert. January 4 begins below it.
        let infiltration = 0.008640 * 3.281;
        let (stage, next) =
            PondOutletDay::after_daily_losses(3.553531, infiltration, 0.001999, 0., &regimes);
        assert!((stage - 3.523784).abs() < 1e-6);
        assert!((next.outflow_cfs - 0.076196).abs() < 1e-6);
        let (stage, mut next) =
            PondOutletDay::after_daily_losses(3.293427, infiltration, 0.002015, 0., &regimes);
        assert!((stage - 3.263668).abs() < 1e-6);
        assert_eq!(next.outflow_cfs, 0.);
        next.accept(0.1, 0.);
        assert_eq!(next.released_ft3, 0.);
        let (stage, next) = PondOutletDay::after_daily_losses(4., 0.1, 0., 4.1, &regimes);
        assert_eq!((stage, next.outflow_cfs), (4.1, 0.));
    }

    #[test]
    fn pond_release_follows_the_accepted_step() {
        let mut pond = PondOutletDay::new(0.);
        assert_eq!(pond.trial_hours(0.1, 24.), 0.1);
        // An adaptive solver can accept less than its trial step.
        pond.accept(0.05, 1.);
        assert_eq!((pond.hour, pond.released_ft3), (0.05, 90.));
        pond.accept(0.05, 1.);
        assert_eq!((pond.hour, pond.released_ft3), (0.1, 270.));
    }

    #[test]
    fn pond_trials_stop_at_inlet_end_and_midnight() {
        for end in [0.01, 23.95] {
            let mut pond = PondOutletDay::new(1.);
            let first = pond.trial_hours(24., end);
            assert_eq!(first, end);
            pond.accept(first, 1.);
            let last = pond.trial_hours(24., end);
            assert_eq!(last, 24. - end);
            pond.accept(last, 1.);
            assert_eq!(pond.hour, 24.);
            assert_eq!(pond.released_ft3, 86400.);
            assert_eq!(pond.trial_hours(0.1, end), 0.);
        }
    }

    #[test]
    fn direct_hillslope_admits_tile_and_subsurface_water_once() {
        use crate::pass_day::HillDay;
        use openwepp_input_contract::parsers::hbp::{
            HbpLatestEventState, HbpNoEventKind, HbpNoEventPayload,
        };
        let record = HbpLatestEventState::NoEvent(HbpNoEventPayload {
            sim_year_index: 1,
            calendar_year: 1980,
            julian_day: 74,
            source_event_kind: HbpNoEventKind::Subevent,
            subsurface_flow_depth_m: Some(0.00055036),
            subsurface_flow_volume_m3: Some(5.5036),
            tile_drainage_depth_m: Some(0.006),
            tile_drainage_volume_m3: Some(60.),
            baseflow_volume_m3: 0.31605,
            deep_seepage_volume_m3: 0.,
        });
        let (_, mut hill) = HillDay::decode(&record).unwrap();
        assert_eq!(
            hillslope_water_inflow(&hill),
            (65.5036, 65.5036 / 86400., 86400.)
        );
        hill.surface = 10.;
        hill.duration = 600.;
        hill.peak = 0.05;
        assert_eq!(
            hillslope_water_inflow(&hill),
            (75.5036, 0.05 + 65.5036 / 86400., 86400.)
        );
        hill.lateral = 0.;
        assert_eq!(hillslope_water_inflow(&hill), (10., 0.05, 600.));
    }

    #[test]
    fn wet_day_combines_drainage_without_adding_sediment() {
        use crate::pass_day::HillDay;
        use openwepp_input_contract::parsers::hbp::{HbpLatestEventPayload, HbpLatestEventState};
        let record = HbpLatestEventState::EventPayload(HbpLatestEventPayload {
            sim_year_index: 1,
            calendar_year: 1980,
            julian_day: 74,
            forest_source_components: None,
            runoff_volume_m3: 10.,
            duration_seconds: 600.,
            time_of_concentration_hours: 0.1,
            peak_runoff_m3_s: 0.05,
            subsurface_flow_volume_m3: 5.5036,
            tile_drainage_volume_m3: 60.,
            baseflow_volume_m3: 0.31605,
            deep_seepage_volume_m3: 0.,
            sediment_concentration_kg_m3: vec![0.2, 0., 0., 0., 0.],
            particle_diameter_m: vec![],
            particle_flow_fraction: vec![],
            hourly_runoff_volume_m3: vec![],
            intervals: None,
            hourly_sediment_mass_kg: vec![],
            total_detachment_kg: 0.,
            total_deposition_kg: 0.,
        });
        let (_, hill) = HillDay::decode(&record).unwrap();
        assert_eq!(
            hillslope_water_inflow(&hill),
            (75.5036, 0.05 + 65.5036 / 86400., 86400.)
        );
        assert_eq!(hill.classes, [2., 0., 0., 0., 0.]);
    }

    fn flow(volume: f32, peak: f32) -> PondChannelFlow {
        PondChannelFlow {
            volume_m3: volume,
            peak_m3_s: peak,
            watershed_area_m2: 10000.,
            runoff_depth_m: volume / 10000.,
        }
    }

    #[test]
    fn bed_fill_markers_and_first_date_match_forest() {
        let mut first = None;
        for (year, day, depth, filled) in [
            (1, 1, 0.39, false),
            (1, 2, 0.41, true),
            (1, 3, 1.32, true),
            (1, 4, 0.40, false),
            (2, 1, 0.50, true),
        ] {
            let report = PondBedReport::from_stages_ft(depth * 3.281, 0.40 * 3.281);
            assert_eq!(report.filled, filled);
            assert!((report.depth_m - depth).abs() < 1e-6);
            report.record_first_fill(&mut first, year, day);
            assert_eq!(
                first,
                if (year, day) == (1, 1) {
                    None
                } else {
                    Some((1, 2))
                }
            );
        }
    }

    #[test]
    fn trace_pond_peaks_match_native_inlet() {
        let dry = flow(0., 9e-6);
        for q in [11e-6, 1e-5, 9e-6, 2e-8] {
            let volume = q * 86400.;
            let (v, p) = channel_water_inflow([dry, flow(volume, q), dry]);
            assert_eq!(v, volume);
            assert!((p - q).abs() <= q * 2e-7);
        }
        assert_eq!(channel_water_inflow([dry; 3]), (0., 0.));
        let (v, p) = channel_water_inflow([flow(0.7776, 9e-6); 3]);
        assert!((v - 2.3328).abs() < 5e-7 && (p - 27e-6).abs() < 5e-12);
        assert_eq!(channel_water_inflow([dry, dry, flow(0.01, 9e-6)]).1, 9e-6);
        assert_eq!(
            channel_water_inflow([flow(0.7776, 0.), dry, dry]).1,
            0.7776 / 86400.
        );
    }

    #[test]
    fn unequal_channel_hydrographs_match_native_superposition() {
        let (v, p) = channel_water_inflow([flow(10., 0.001), flow(0.2, 9e-6), flow(0.4, 9e-6)]);
        assert!((v - 10.6).abs() < 2e-6);
        assert!((p - 0.00100608275).abs() < 2e-10);
    }

    #[test]
    fn channel_order_preserves_clay_and_sand_loads() {
        let clay = ChannelSediment {
            volume_m3: 100.,
            concentration_kg_m3: [1., 0., 0., 0., 0.],
            diameter_ft: [0.001; 5],
        };
        let sand = ChannelSediment {
            concentration_kg_m3: [0., 0., 0., 0., 1.],
            diameter_ft: [0.003; 5],
            ..clay
        };
        for channels in [[clay, sand], [sand, clay]] {
            let mix = channel_sediment_inflow(&channels, 200.);
            assert_eq!(mix.concentration_mg_l, 1000.);
            assert_eq!(mix.fraction, [0.5, 0., 0., 0., 0.5]);
            assert_eq!(mix.diameter_mm[0], 0.001 * (1000. / 3.281));
            assert_eq!(mix.diameter_mm[4], 0.003 * (1000. / 3.281));
        }
        let third = ChannelSediment {
            volume_m3: 50.,
            concentration_kg_m3: [2., 0., 0., 0., 0.],
            ..sand
        };
        let mix = channel_sediment_inflow(&[clay, sand, third], 250.);
        assert_eq!(mix.concentration_mg_l, 1200.);
        assert_eq!(mix.fraction, [2. / 3., 0., 0., 0., 1. / 3.]);
        assert!((mix.diameter_mm[0] - 0.002 * (1000. / 3.281)).abs() < 1e-6);
        let clear = ChannelSediment {
            concentration_kg_m3: [0.; 5],
            ..third
        };
        let mix = channel_sediment_inflow(&[clear], clear.volume_m3);
        assert_eq!(mix.concentration_mg_l, 0.);
        assert_eq!(mix.fraction, [0.; 5]);
        assert_eq!(mix.diameter_mm, [0.003 * (1000. / 3.281); 5]);
    }
}
