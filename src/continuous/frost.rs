//! Adapted from openWEPP ce22bcd, hydrology/support_helpers_mod/coupling/frost.rs.
//! Keep FROSTN, FRWATC and WATDST at the column precision through publication.
use super::math::{exp, log, pow};
use super::soil::Column;
use openwepp_input_contract::parsers::frost::FrostParseOutput;
// Forest WINTER and FROSTN_HOUR. The historical activation and
// retirement limits have no documented physical basis (metres).
const ACTIVE_SURFACE_ICE_M: Depth = 0.00001;
const SHALLOW_FRONT_RETIREMENT_M: Depth = 0.0001;
const WB11_ZERO_THRESHOLD: Depth = 1e-12;
const FROST_RUNTIME_TILLAGE_DEPTH_M: Depth = 0.20;
const FROST_RUNTIME_KFTILL_W_M_K: Depth = 1.75;
const FROST_RUNTIME_KFUTIL_W_M_K: Depth = 2.1;
const FROST_RUNTIME_LATENT_HEAT_WATER_J_M3: Depth = 3.35e8;
const FROST_RUNTIME_SECONDS_PER_HOUR: Depth = 3_600.0;
// Forest src/mlttp.for:443 and src/mltbtm.for:410 advance the clock
// even when a completed cell has too little ice to change elapsed time.
const LEGACY_MIN_COMPLETED_THAW_SECONDS: Depth = 1.;
const FROST_RUNTIME_UNFROZEN_LOWER_HEAT_PATH_M: Depth = 1.0;
const FROST_RUNTIME_UNFROZEN_CONDUCTIVITY_FALLBACK_W_M_K: Depth = 0.2;
const FROST_RUNTIME_SOIL_DAMPING_DEPTH_M: Depth = 2.0;
const FROST_RUNTIME_SHALLOW_FRONT_MIN_CONDUCTION_PATH_M: Depth = 0.005;
const SIMIMPL29_MIN_CONDUCTIVE_SNOW_DEPTH_M: Depth = 0.001;

fn completed_thaw_seconds(required_j_m2: Depth, flux_w_m2: Depth) -> Depth {
    (required_j_m2 / flux_w_m2).max(LEGACY_MIN_COMPLETED_THAW_SECONDS)
}

#[derive(Debug, Clone, Default)]
struct FrostLayerWaterState {
    layer_index: usize,
    fine_layer_count: usize,
    saxton: Saxton,
    fine_layer_thickness_m: Depth,
    dg_m: Depth,
    bulk_density_kg_m3: Depth,
    thetdr: Depth,
    theta_m: Depth,
    upper_limit_m: Depth,
    frozen_depth_m: Depth,
    frzw_m: Depth,
}

#[derive(Debug, Clone, Default)]
struct FrostFineLayerState {
    bottom_depth_m: Depth,
    layer_index: usize,
    fine_layer_thickness_m: Depth,
    fgfrst: Depth,
    slfsd_m: Depth,
    slsic_m: Depth,
    slsw_theta: Depth,
}

impl FrostFineLayerState {
    // Forest FRSOIL uses a strict 1 mm ice criterion for conductivity alone.
    fn affects_conductivity(&self) -> bool {
        self.slsic_m > 0.001
    }

    fn active_front(&self) -> bool {
        self.fgfrst != 0. || self.slsic_m > 0.
    }
}

#[derive(Debug, Clone, Default)]
struct FrostLayerExchangeState {
    // FRWATC retains total unfrozen water separately from available water ST.
    soil_water_m: Depth,
    st_m: Depth,
    yst_m: Depth,
    nwfrzz_m: Depth,
    frozen_m: Depth,
    frzw_m: Depth,
}

#[derive(Debug, Clone, Copy, Default)]
struct FrostDepthSummary {
    frdp: Depth,
    thdp: Depth,
    tfrdp: Depth,
    tthawd: Depth,
}
impl FrostDepthSummary {
    fn surface_frozen(self) -> bool {
        self.frdp > 0. && self.thdp <= 0.
    }
}

// MLTBTM branch 4 transmits signed surface heat through the frost layer
// while the lower front retreats. Other bottom thaw branches use QDRY alone.
struct BottomOnlyThaw {
    surface_temperature_c: Depth,
    initial_resistance: Depth,
    initial_depth_m: Depth,
}

impl BottomOnlyThaw {
    fn surface_flux(&self, depth_m: Depth) -> Depth {
        let till = FROST_RUNTIME_TILLAGE_DEPTH_M;
        let lost_resistance = (self.initial_depth_m.min(till) - depth_m.min(till))
            / FROST_RUNTIME_KFTILL_W_M_K
            + ((self.initial_depth_m - till).max(0.) - (depth_m - till).max(0.))
                / FROST_RUNTIME_KFUTIL_W_M_K;
        let resistance = self.initial_resistance - lost_resistance;
        if resistance.abs() > 1e-10 {
            self.surface_temperature_c / resistance
        } else {
            0.
        }
    }
}

#[derive(Debug, Clone, Copy)]
struct ActiveFrostTmpadjContext {
    wind_m_s: Depth,
    albedo: Depth,
    canopy_height_m: Depth,
    random_roughness_m: Depth,
}

#[derive(Clone, Copy)]
struct FrostSeasonalTemperatureCurve {
    annual_mean_c: Depth,
    amplitude_c: Depth,
    phase_shift_days: Depth,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum DailyExchange {
    Inactive,
    Pending,
    Published,
}

pub(super) struct Frost {
    fine: Vec<FrostFineLayerState>,
    layers: Vec<FrostLayerWaterState>,
    exchange: Vec<FrostLayerExchangeState>,
    curve: FrostSeasonalTemperatureCurve,
    controls: FrostParseOutput,
    ponded: Depth,
    bottom_water: Depth,
    initial_front: Option<FrostDepthSummary>,
    front_retired: bool,
    frozen_at_ingress: bool,
    daily_exchange: DailyExchange,
    cycles: u32,
    cycle_armed: bool,
    frost_free_days: u8,
}
use super::{Depth, PassFrost, TAU};
const TMPADJ_WIND_MEASUREMENT_HEIGHT_M: Depth = 2.0;

#[derive(Debug, Clone, Copy)]
#[allow(clippy::struct_field_names)]
struct TmpadjAerodynamicRoughness {
    displacement_m: Depth,
    wind_roughness_m: Depth,
    transfer_roughness_m: Depth,
}

#[derive(Debug, Clone, Copy)]
#[allow(clippy::struct_field_names)]
struct TmpadjGradientDepths {
    total_m: Depth,
    tilled_m: Depth,
    untilled_m: Depth,
}

impl Frost {
    fn fine_layer_unfrozen_depth_m(fine: &FrostFineLayerState) -> Depth {
        (fine.fine_layer_thickness_m - fine.slfsd_m).max(0.0)
    }

    // FRWATC(1) distributes the change in coarse-layer storage since the
    // previous winter update. A withdrawal can pass to the next fine cell.
    fn ingress_layer(
        fine: &mut [FrostFineLayerState],
        e: &mut FrostLayerExchangeState,
        l: &FrostLayerWaterState,
    ) {
        if e.st_m == 0. {
            e.nwfrzz_m = 0.;
            for f in fine {
                f.slsw_theta = l.thetdr;
            }
            return;
        }
        let mut delta = e.st_m - e.yst_m;
        // Aggregation replaces ST from the mesh, so skipped changes are lost.
        if delta == 0. {
            return;
        }
        if delta < 0. {
            let debit = e.nwfrzz_m.min(-delta);
            e.nwfrzz_m -= debit;
            delta += debit;
            for f in fine.iter_mut() {
                let dz = Self::fine_layer_unfrozen_depth_m(f);
                if dz > 0. && delta < 0. {
                    let debit = ((f.slsw_theta - l.saxton.fc as Depth) * dz)
                        .max(0.)
                        .min(-delta);
                    f.slsw_theta -= debit / dz;
                    delta += debit;
                }
            }
        } else if e.frozen_m >= 0.001 {
            let room = (l.upper_limit_m / l.dg_m * e.frozen_m - e.frzw_m - e.nwfrzz_m).max(0.);
            let fill = (delta / l.dg_m * e.frozen_m).min(room);
            delta -= fill;
            e.nwfrzz_m += fill;
            if delta < 1e-5 {
                e.nwfrzz_m += delta;
                delta = 0.;
            }
        }
        let open: Depth = fine.iter().map(Self::fine_layer_unfrozen_depth_m).sum();
        let change = if open > 0. { delta / open } else { 0. };
        if change != 0. {
            let mut shortfall = 0.;
            for f in fine.iter_mut() {
                let dz = Self::fine_layer_unfrozen_depth_m(f);
                if dz > 0. {
                    let theta = f.slsw_theta + change - shortfall / dz;
                    shortfall = (l.thetdr - theta).max(0.) * dz;
                    f.slsw_theta = theta.max(l.thetdr);
                }
            }
            // FRWATC(1) can leave a debit at the last dry cell. The daily
            // withdrawal belongs to this layer. Revisit the nearest wet
            // cells above it before leaving the layer (N4 Niwot, day 349).
            for f in fine.iter_mut().rev() {
                if shortfall == 0. {
                    break;
                }
                let dz = Self::fine_layer_unfrozen_depth_m(f);
                if dz > 0. && f.slsw_theta > l.thetdr {
                    let debit = ((f.slsw_theta - l.thetdr) * dz).min(shortfall);
                    f.slsw_theta = (f.slsw_theta - debit / dz).max(l.thetdr);
                    shortfall -= debit;
                }
            }
        }
    }

    fn push_frost_segment(segments: &mut Vec<(bool, Depth)>, frozen: bool, length_m: Depth) {
        if length_m <= WB11_ZERO_THRESHOLD {
            return;
        }
        if let Some((last_frozen, last_length_m)) = segments.last_mut()
            && *last_frozen == frozen
        {
            *last_length_m += length_m;
            return;
        }
        segments.push((frozen, length_m));
    }

    fn derived_frost_depths_from_fine_state(
        fine_layers: &[FrostFineLayerState],
    ) -> FrostDepthSummary {
        let mut segments = Vec::new();
        for fine in fine_layers {
            let frozen_m = fine.slfsd_m.clamp(0.0, fine.fine_layer_thickness_m);
            let thawed_m = (fine.fine_layer_thickness_m - frozen_m).max(0.0);
            let flag = fine.fgfrst.round();
            if frozen_m <= WB11_ZERO_THRESHOLD && fine.slsic_m > 0. && flag == 3. {
                // A zero-thickness cell with ice at its base still locates
                // the lower front at the cell bottom.
                Self::push_frost_segment(&mut segments, false, fine.fine_layer_thickness_m);
                segments.push((true, 0.));
            } else if frozen_m <= WB11_ZERO_THRESHOLD {
                if flag == 2.
                    && fine.slsic_m > 0.
                    && segments.last().is_some_and(|&(frozen, _)| !frozen)
                {
                    segments.push((true, 0.));
                }
                Self::push_frost_segment(&mut segments, false, fine.fine_layer_thickness_m);
            } else if frozen_m >= fine.fine_layer_thickness_m - WB11_ZERO_THRESHOLD {
                Self::push_frost_segment(&mut segments, true, fine.fine_layer_thickness_m);
            } else if (flag - 3.0).abs() <= WB11_ZERO_THRESHOLD {
                if let Some((false, length_m)) = segments.last_mut() {
                    *length_m = (*length_m + fine.fine_layer_thickness_m) - frozen_m;
                } else {
                    Self::push_frost_segment(&mut segments, false, thawed_m);
                }
                Self::push_frost_segment(&mut segments, true, frozen_m);
            } else {
                Self::push_frost_segment(&mut segments, true, frozen_m);
                Self::push_frost_segment(&mut segments, false, thawed_m);
            }
        }

        let mut cursor_m = 0.0;
        let mut index = 0usize;
        while index < segments.len() && !segments[index].0 {
            cursor_m += segments[index].1;
            index += 1;
        }
        if index >= segments.len() {
            // FROSTN retains an active surface front while incipient ice
            // occupies the first cell, even before its thickness advances.
            let active_surface = fine_layers.first().is_some_and(|cell| cell.fgfrst != 0.);
            return FrostDepthSummary {
                frdp: if active_surface { 0.005 } else { 0. },
                thdp: 0.0,
                tfrdp: 0.0,
                tthawd: 0.0,
            };
        }

        let thdp_m = cursor_m;
        let mut top_frozen_m = 0.0;
        while index < segments.len() && segments[index].0 {
            top_frozen_m += segments[index].1;
            index += 1;
        }

        let mut top_thawed_m = 0.0;
        while index < segments.len() && !segments[index].0 {
            top_thawed_m += segments[index].1;
            index += 1;
        }

        let surface = &fine_layers[0];
        // Forest src/watdst.for:355–361, 427–433, 493–495. Flag 2 puts
        // the open interval below the surface front, even when FRZNG
        // returned all its ice to liquid at the dry point.
        let incipient_surface = thdp_m > 0. && surface.fgfrst == 2. && surface.slfsd_m == 0.;
        if incipient_surface || segments[index..].iter().any(|(frozen, _)| *frozen) {
            // WATDST uses the deepest flagged cell's position within its soil
            // layer. Summing segment lengths can move LOCATE across a boundary.
            let bottom = fine_layers
                .iter()
                .rev()
                .find(|cell| cell.fgfrst != 0.)
                .expect("separated frozen layers have a flagged cell");
            let bottom_frost_depth_m = if bottom.fgfrst == 2. {
                bottom.bottom_depth_m + bottom.slfsd_m - bottom.fine_layer_thickness_m
            } else {
                bottom.bottom_depth_m
            };
            if incipient_surface {
                return FrostDepthSummary {
                    frdp: bottom_frost_depth_m,
                    thdp: 0.,
                    tfrdp: 0.,
                    tthawd: thdp_m,
                };
            }
            let tfrdp_m = thdp_m + top_frozen_m;
            FrostDepthSummary {
                frdp: bottom_frost_depth_m,
                thdp: thdp_m,
                tfrdp: tfrdp_m,
                tthawd: tfrdp_m + top_thawed_m,
            }
        } else {
            FrostDepthSummary {
                frdp: thdp_m + top_frozen_m,
                thdp: thdp_m,
                tfrdp: 0.0,
                tthawd: 0.0,
            }
        }
    }

    fn refresh_fine_frost_flag(fine: &mut FrostFineLayerState) {
        fine.slfsd_m = fine.slfsd_m.clamp(0.0, fine.fine_layer_thickness_m);
        // openWEPP WB11 normalizes the front near either endpoint.
        // Snapping a partial cell would erase its ice or its open liquid.
        let snap = if super::DISTRIBUTED {
            0.
        } else {
            WB11_ZERO_THRESHOLD
        };
        if fine.slfsd_m <= snap {
            fine.slfsd_m = 0.0;
            if !super::DISTRIBUTED {
                fine.slsic_m = 0.0;
            }
            fine.fgfrst = 0.0;
        } else if fine.slfsd_m >= fine.fine_layer_thickness_m - snap {
            fine.slfsd_m = fine.fine_layer_thickness_m;
            fine.fgfrst = 1.0;
        } else if (fine.fgfrst.round() - 3.0).abs() <= WB11_ZERO_THRESHOLD {
            fine.fgfrst = 3.0;
        } else {
            fine.fgfrst = 2.0;
        }
    }

    // FRWATC(0). The dry-point correction carries a deficit to the next
    // unfrozen cell, including across a coarse-layer boundary.
    fn aggregate_active_layers_from_fine_state(
        fine: &mut [FrostFineLayerState],
        exchange: &mut [FrostLayerExchangeState],
        layers: &mut [FrostLayerWaterState],
    ) {
        let mut deficit = 0.;
        let mut start = 0;
        for (e, l) in exchange.iter_mut().zip(layers) {
            let end = start + l.fine_layer_count;
            let mut depth = 0.;
            let mut ice = 0.;
            let mut liquid = 0.;
            let mut total_liquid = 0.;
            for f in &mut fine[start..end] {
                depth += f.slfsd_m;
                ice += f.slsic_m;
                let open = Self::fine_layer_unfrozen_depth_m(f);
                if open > 0. {
                    let theta = f.slsw_theta - deficit / open;
                    deficit = (l.thetdr - theta).max(0.) * open;
                    f.slsw_theta = theta.max(l.thetdr);
                    liquid += (f.slsw_theta - l.thetdr) * open;
                    total_liquid += f.slsw_theta * open;
                }
            }
            l.frozen_depth_m = depth;
            l.frzw_m = ice - l.thetdr * depth;
            l.theta_m = liquid + e.nwfrzz_m;
            e.frozen_m = depth;
            e.frzw_m = l.frzw_m;
            e.st_m = l.theta_m;
            e.soil_water_m = total_liquid + e.nwfrzz_m;
            e.yst_m = e.st_m;
            if depth < 0.001 && e.nwfrzz_m > 0. && l.dg_m >= WB11_ZERO_THRESHOLD {
                // FRWATC already counted the reserve in the layer totals.
                let cells = &mut fine[start..end];
                let open: Depth = cells.iter().map(Self::fine_layer_unfrozen_depth_m).sum();
                if open > 0. {
                    let change = e.nwfrzz_m / open;
                    for cell in cells {
                        if Self::fine_layer_unfrozen_depth_m(cell) > 0. {
                            cell.slsw_theta += change;
                        }
                    }
                    e.nwfrzz_m = 0.;
                }
            }
            start = end;
        }
    }
    // Forest FRZNW. Refreezing fills pores within the existing frozen zone.
    fn refreeze_cell(
        cell: &mut FrostFineLayerState,
        exchange: &mut FrostLayerExchangeState,
        layer: &FrostLayerWaterState,
        surface_flux: Depth,
        lower_flux: Depth,
        seconds: Depth,
    ) -> Depth {
        if seconds <= 0. || surface_flux >= 0. || surface_flux + lower_flux >= 0. {
            return 0.;
        }
        let reserve = exchange.nwfrzz_m;
        let share = if exchange.frozen_m > 0. {
            reserve.min(reserve / exchange.frozen_m * cell.slfsd_m)
        } else {
            reserve
        };
        let room = layer.upper_limit_m / layer.dg_m * cell.slfsd_m - cell.slsic_m;
        let available = share.min(room);
        if available <= 0. {
            return 0.;
        }
        let cooling = -surface_flux;
        let latent = FROST_RUNTIME_LATENT_HEAT_WATER_J_M3;
        let (amount, used) = if latent * available >= cooling * seconds {
            (cooling * seconds / latent, seconds)
        } else {
            (available, latent * available / cooling)
        };
        cell.slsic_m += amount;
        exchange.nwfrzz_m -= amount;
        used
    }

    fn frost_surface_heat_path(
        frdp_m: Depth,
        snow_depth_m: Depth,
        snow_conductivity_w_m_k: Depth,
        residue_depth_m: Depth,
        residue_conductivity_w_m_k: Depth,
        apply_shallow_front_minimum: bool,
        shallow_front_minimum_path_m: Depth,
    ) -> (Depth, Depth, Depth) {
        let effective_frdp_m = if apply_shallow_front_minimum {
            frdp_m.max(shallow_front_minimum_path_m.max(0.0))
        } else {
            frdp_m
        };
        let tilled_frozen_depth_m = effective_frdp_m.min(FROST_RUNTIME_TILLAGE_DEPTH_M);
        let untilled_frozen_depth_m = (effective_frdp_m - tilled_frozen_depth_m).max(0.0);
        let mut resistance_m2_c_w = 0.0;
        let mut total_frozen_path_m = 0.0;
        if snow_depth_m > SIMIMPL29_MIN_CONDUCTIVE_SNOW_DEPTH_M
            && snow_conductivity_w_m_k > WB11_ZERO_THRESHOLD
        {
            resistance_m2_c_w += snow_depth_m / snow_conductivity_w_m_k;
            total_frozen_path_m += snow_depth_m;
        }
        if residue_depth_m > SIMIMPL29_MIN_CONDUCTIVE_SNOW_DEPTH_M
            && residue_conductivity_w_m_k > WB11_ZERO_THRESHOLD
        {
            resistance_m2_c_w += residue_depth_m / residue_conductivity_w_m_k;
            total_frozen_path_m += residue_depth_m;
        }
        if tilled_frozen_depth_m > WB11_ZERO_THRESHOLD {
            resistance_m2_c_w += tilled_frozen_depth_m / FROST_RUNTIME_KFTILL_W_M_K;
            total_frozen_path_m += tilled_frozen_depth_m;
        }
        if untilled_frozen_depth_m > WB11_ZERO_THRESHOLD {
            resistance_m2_c_w += untilled_frozen_depth_m / FROST_RUNTIME_KFUTIL_W_M_K;
            total_frozen_path_m += untilled_frozen_depth_m;
        }

        if resistance_m2_c_w <= WB11_ZERO_THRESHOLD {
            resistance_m2_c_w = 0.5 / FROST_RUNTIME_KFTILL_W_M_K;
        }
        let ksrf_w_m_k = total_frozen_path_m.max(0.005) / resistance_m2_c_w;
        (resistance_m2_c_w, total_frozen_path_m, ksrf_w_m_k)
    }

    fn shallow_front_minimum_conduction_path_m(fine_layers: &[FrostFineLayerState]) -> Depth {
        fine_layers
            .first()
            .map(|fine| fine.fine_layer_thickness_m / 2.0)
            .filter(|path| path.is_finite() && *path > WB11_ZERO_THRESHOLD)
            .unwrap_or(FROST_RUNTIME_SHALLOW_FRONT_MIN_CONDUCTION_PATH_M)
    }

    fn legacy_tmpfun(
        annual_mean_c: Depth,
        amplitude_c: Depth,
        monthly_mean_c: &[Depth; 12],
        phase_shift_days: Depth,
    ) -> Depth {
        let mut square_error = 0.0;
        for (index, observed) in monthly_mean_c.iter().enumerate() {
            let tday = 15.0 + index as Depth * 30.5;
            let estimated =
                annual_mean_c + amplitude_c * ((TAU / 365.0) * (tday - phase_shift_days)).sin();
            square_error += (estimated - observed).powi(2);
        }
        (square_error / 12.0).sqrt()
    }
    fn fit_legacy_tmpcft_curve(
        monthly_max_c: &[Depth; 12],
        monthly_min_c: &[Depth; 12],
    ) -> FrostSeasonalTemperatureCurve {
        let mut monthly_mean_c = [0.0; 12];
        let mut annual_mean_c = 0.0;
        let mut maximum_mean_c = Depth::NEG_INFINITY;
        let mut minimum_mean_c = Depth::INFINITY;
        for (index, value) in monthly_mean_c.iter_mut().enumerate() {
            *value = Depth::midpoint(monthly_max_c[index], monthly_min_c[index]);
            annual_mean_c += *value;
            maximum_mean_c = maximum_mean_c.max(*value);
            minimum_mean_c = minimum_mean_c.min(*value);
        }
        annual_mean_c /= 12.0;
        let amplitude_c = (maximum_mean_c - minimum_mean_c) / 2.0;
        if amplitude_c <= WB11_ZERO_THRESHOLD {
            return FrostSeasonalTemperatureCurve {
                annual_mean_c,
                amplitude_c,
                phase_shift_days: 0.0,
            };
        }

        let mut phase_shift_days = 0.0;
        let mut delta_phase_days: Depth = 1.0;
        let mut iteration = 0;
        while delta_phase_days.abs() > 0.00001 && iteration < 20 {
            let mut first_derivative = 0.0;
            let mut second_derivative = 0.0;
            iteration += 1;
            for (index, observed) in monthly_mean_c.iter().enumerate() {
                let tday = 15.0 + index as Depth * 30.5;
                let theta = (TAU / 365.0) * (tday - phase_shift_days);
                first_derivative -=
                    (annual_mean_c + amplitude_c * theta.sin() - observed) * theta.cos();
                second_derivative -= (TAU / 365.0)
                    * ((annual_mean_c - observed) * theta.sin()
                        - amplitude_c * (2.0 * theta).cos());
            }
            if second_derivative < 0.0 {
                phase_shift_days += 365.0 / 2.0;
            } else if second_derivative.abs() > WB11_ZERO_THRESHOLD {
                delta_phase_days = -first_derivative / second_derivative;
                phase_shift_days += delta_phase_days;
            } else {
                iteration = 20;
                break;
            }
            phase_shift_days %= 365.0;
            if phase_shift_days < 0.0 {
                phase_shift_days += 365.0;
            }
        }

        if iteration >= 20 || !phase_shift_days.is_finite() {
            let mut minimum_error =
                Self::legacy_tmpfun(annual_mean_c, amplitude_c, &monthly_mean_c, 0.0);
            phase_shift_days = 0.0;
            for day in 1..=365 {
                let candidate = day as Depth;
                let error =
                    Self::legacy_tmpfun(annual_mean_c, amplitude_c, &monthly_mean_c, candidate);
                if error < minimum_error {
                    minimum_error = error;
                    phase_shift_days = candidate;
                }
            }
        }

        FrostSeasonalTemperatureCurve {
            annual_mean_c,
            amplitude_c,
            phase_shift_days,
        }
    }

    fn seasonal_lower_front_temperature_c(
        seasonal_curve: FrostSeasonalTemperatureCurve,
        sdate: Depth,
        frdp_m: Depth,
    ) -> Depth {
        const PHASE_PER_DAY: Depth = TAU / 365.0;
        let tmpdp = frdp_m + FROST_RUNTIME_UNFROZEN_LOWER_HEAT_PATH_M;
        seasonal_curve.annual_mean_c
            + seasonal_curve.amplitude_c
                * exp(-tmpdp / FROST_RUNTIME_SOIL_DAMPING_DEPTH_M)
                * super::math::sin(
                    PHASE_PER_DAY * (sdate - seasonal_curve.phase_shift_days)
                        - tmpdp / FROST_RUNTIME_SOIL_DAMPING_DEPTH_M,
                )
    }

    fn unfrozen_soil_conductivity_w_m_k(
        slsw_theta: Depth,
        bulk_density_kg_m3: Depth,
        ksoilf: Depth,
    ) -> Depth {
        let moisture_factor = 0.5096 + 7.4493 * slsw_theta - 8.7484 * slsw_theta.powi(2);
        let density_factor = 0.001_413_9 * bulk_density_kg_m3 - 1.0588;
        let conductivity_w_m_k = moisture_factor * density_factor * ksoilf;
        if conductivity_w_m_k.is_finite() && conductivity_w_m_k > WB11_ZERO_THRESHOLD {
            conductivity_w_m_k
        } else {
            0.0
        }
    }

    // Forest LOCATE uses millimetres, with two 100 mm soil layers above
    // the 200 mm layers. Return the index in the flattened fine-cell array.
    fn locate_heat_path_cell(
        layers: &[FrostLayerWaterState],
        depth_m: Depth,
        ending: bool,
    ) -> usize {
        let mm = depth_m * 1000.;
        if mm < 10. {
            return 0;
        }
        let (index, within_mm) = if mm < 200. {
            ((mm / 100.) as usize, mm % 100.)
        } else {
            ((mm / 200.) as usize + 1, mm % 200.)
        };
        let offset: usize = layers.iter().take(index).map(|l| l.fine_layer_count).sum();
        let Some(layer) = layers.get(index) else {
            return offset.saturating_sub(1);
        };
        if ending && within_mm < 1. {
            return offset - 1;
        }
        let cell_mm = layer.dg_m * 1000. / layer.fine_layer_count as Depth;
        let cell = ((within_mm / cell_mm) as usize).min(layer.fine_layer_count - 1);
        if ending && within_mm % cell_mm < 1. {
            offset + cell.saturating_sub(1)
        } else {
            offset + cell
        }
    }

    fn lower_front_unfrozen_conductivity_w_m_k(
        fine_layers: &[FrostFineLayerState],
        water_layers: &[FrostLayerWaterState],
        frdp_m: Depth,
        ksoilf: Depth,
    ) -> Depth {
        let path_top_m = frdp_m.max(0.0);
        let path_bottom_m = path_top_m + FROST_RUNTIME_UNFROZEN_LOWER_HEAT_PATH_M;
        let profile_depth: Depth = water_layers.iter().map(|layer| layer.dg_m).sum();
        // Forest lower_heat_start uses the frozen cell's lower face.
        // Reconstructing its depth can move LOCATE by one whole cell.
        let front = if path_top_m > 0. {
            fine_layers.iter().rposition(|cell| cell.fgfrst != 0.)
        } else {
            None
        };
        let start = match front {
            Some(i) => {
                let c = &fine_layers[i];
                if c.fgfrst == 2. && c.slfsd_m < c.fine_layer_thickness_m {
                    i
                } else {
                    i + 1
                }
            }
            None => Self::locate_heat_path_cell(water_layers, path_top_m, false),
        };
        let end = if path_bottom_m > profile_depth - 0.001 {
            fine_layers.len().saturating_sub(1)
        } else {
            Self::locate_heat_path_cell(water_layers, path_bottom_m, true)
        };
        let mut resistance_m2_c_w = 0.0;
        for fine in fine_layers.iter().take(end + 1).skip(start) {
            let Some(water_layer) = water_layers
                .iter()
                .find(|layer| layer.layer_index == fine.layer_index)
            else {
                continue;
            };
            let conductivity_w_m_k = Self::unfrozen_soil_conductivity_w_m_k(
                fine.slsw_theta,
                water_layer.bulk_density_kg_m3,
                ksoilf,
            );
            if conductivity_w_m_k > WB11_ZERO_THRESHOLD {
                resistance_m2_c_w += fine.fine_layer_thickness_m / conductivity_w_m_k;
            }
        }

        if resistance_m2_c_w > WB11_ZERO_THRESHOLD {
            1.0 / resistance_m2_c_w
        } else {
            FROST_RUNTIME_UNFROZEN_CONDUCTIVITY_FALLBACK_W_M_K
        }
    }

    fn lower_front_heat_w_m2(
        seasonal_curve: FrostSeasonalTemperatureCurve,
        sdate: Depth,
        frdp_m: Depth,
        fine_layers: &[FrostFineLayerState],
        water_layers: &[FrostLayerWaterState],
        ksoilf: Depth,
    ) -> Depth {
        let tmpbl_c = Self::seasonal_lower_front_temperature_c(seasonal_curve, sdate, frdp_m);
        if tmpbl_c <= 0.0 {
            0.0
        } else {
            Self::lower_front_unfrozen_conductivity_w_m_k(fine_layers, water_layers, frdp_m, ksoilf)
                * tmpbl_c
                / FROST_RUNTIME_UNFROZEN_LOWER_HEAT_PATH_M
        }
    }

    fn freeze_fine_front_step(
        fine_layers: &mut [FrostFineLayerState],
        water_layers: &[FrostLayerWaterState],
        mut energy_j_m2: Depth,
        watbtm_m: &mut Depth,
    ) -> (Depth, bool) {
        for index in 0..fine_layers.len() {
            if energy_j_m2 <= WB11_ZERO_THRESHOLD {
                break;
            }
            let water_layer = &water_layers[fine_layers[index].layer_index - 1];
            let unfrozen_depth_m =
                (fine_layers[index].fine_layer_thickness_m - fine_layers[index].slfsd_m).max(0.0);
            if unfrozen_depth_m <= WB11_ZERO_THRESHOLD {
                Self::refresh_fine_frost_flag(&mut fine_layers[index]);
                continue;
            }
            let water_per_m = fine_layers[index].slsw_theta;
            if water_per_m <= WB11_ZERO_THRESHOLD {
                continue;
            }
            let required_energy_j_m2 =
                FROST_RUNTIME_LATENT_HEAT_WATER_J_M3 * water_per_m * unfrozen_depth_m;
            let frozen_fraction = (energy_j_m2 / required_energy_j_m2).min(1.);
            let freeze_depth_m = frozen_fraction * unfrozen_depth_m;
            if freeze_depth_m <= WB11_ZERO_THRESHOLD {
                return (0., false);
            }
            // FRZNG accumulates ice in a thin incipient front before advancing it.
            let fine = &mut fine_layers[index];
            if fine.slfsd_m < 0.001 && freeze_depth_m < 0.001 && frozen_fraction < 1. {
                // FRZNG rounds the two fractions separately before advancing the front.
                let water = water_per_m * frozen_fraction * unfrozen_depth_m;
                fine.slsic_m += water;
                fine.slsw_theta *= 1. - frozen_fraction;
                if fine.slsw_theta < water_layer.thetdr {
                    let correction = ((water_layer.thetdr - fine.slsw_theta) * unfrozen_depth_m)
                        .min(fine.slsic_m);
                    fine.slsw_theta += correction / unfrozen_depth_m;
                    fine.slsic_m -= correction;
                }
                let candidate = (fine.slsic_m / 0.5).min(fine.fine_layer_thickness_m);
                if candidate > fine.fine_layer_thickness_m - 0.0001 {
                    let rest = fine.slsw_theta * unfrozen_depth_m;
                    fine.slfsd_m = fine.fine_layer_thickness_m;
                    fine.fgfrst = 1.;
                    // FRZNG displaces liquid downward. Only the open pore
                    // volume of each receiver contributes to FRWATC storage.
                    Self::route_liquid(fine_layers, water_layers, index, false, rest, watbtm_m);
                    return (0., true);
                }
                if candidate > 0.001 && candidate > fine.slfsd_m {
                    fine.slsw_theta = fine.slsw_theta * unfrozen_depth_m
                        / (fine.fine_layer_thickness_m - candidate);
                    fine.slfsd_m = candidate;
                }
                fine.fgfrst = 2.;
                return (0., true);
            }
            fine_layers[index].slsic_m += water_per_m * freeze_depth_m;
            fine_layers[index].slfsd_m += freeze_depth_m;
            // FRZNG reorients partial ice to the top when freezing advances.
            fine_layers[index].fgfrst = 2.;
            energy_j_m2 = (energy_j_m2 - required_energy_j_m2).max(0.);
            Self::refresh_fine_frost_flag(&mut fine_layers[index]);
            return (energy_j_m2, true);
        }
        (energy_j_m2, false)
    }

    // Forest src/frzng.for selects a surface restart or the upper frost
    // front in branch 2. Its legacy depth criterion has no documented
    // physical basis. It does not constrain how far either face can thaw.
    fn freezing_front_depth(branch: Depth, depth: FrostDepthSummary) -> Depth {
        const LEGACY_SURFACE_RESTART_M: Depth = 0.001;
        if branch == 1. {
            depth.frdp
        } else if depth.thdp > LEGACY_SURFACE_RESTART_M {
            0.
        } else {
            depth.tfrdp
        }
    }

    #[allow(clippy::too_many_arguments)]
    fn freeze_fine_front_with_resistance_feedback(
        fine_layers: &mut [FrostFineLayerState],
        exchange_layers: &mut [FrostLayerExchangeState],
        water_layers: &[FrostLayerWaterState],
        frzflg: Depth,
        surface_temp_c: Depth,
        lower_front_heat_w_m2: Depth,
        snow_depth_m: Depth,
        snow_conductivity_w_m_k: Depth,
        residue_depth_m: Depth,
        residue_conductivity_w_m_k: Depth,
        watbtm_m: &mut Depth,
        ksoil: Depth,
        ponded: &mut Depth,
    ) {
        let mut remaining_seconds = FROST_RUNTIME_SECONDS_PER_HOUR;
        let snow_r = if snow_depth_m > 0.001 {
            snow_depth_m / snow_conductivity_w_m_k
        } else {
            0.
        };
        let residue_r =
            if residue_depth_m > 0.001 && residue_conductivity_w_m_k > WB11_ZERO_THRESHOLD {
                residue_depth_m / residue_conductivity_w_m_k
            } else {
                0.
            };
        let cover_resistance = snow_r + residue_r;
        if *ponded > 1e-5 {
            let soil_r = fine_layers[0].fine_layer_thickness_m / FROST_RUNTIME_KFTILL_W_M_K;
            let flux = -surface_temp_c / (cover_resistance + soil_r);
            if flux > 0. {
                // FRZNG consumes the entire hour if ponded water alone
                // needs all the available heat. Reconstructing elapsed
                // time from rounded ice can leave a spurious front step.
                let needed = FROST_RUNTIME_LATENT_HEAT_WATER_J_M3 * *ponded;
                let available = flux * remaining_seconds;
                let frozen = if needed > available {
                    remaining_seconds = 0.;
                    available / FROST_RUNTIME_LATENT_HEAT_WATER_J_M3
                } else {
                    remaining_seconds -= needed / flux;
                    *ponded
                };
                *ponded -= frozen;
                fine_layers[0].slsic_m += frozen;
            }
        }
        // Forest FROSTN/FRZNG use LOCATE at the advancing front.
        // A small thawed pocket can remain above the bottom front.
        // Refreezing that pocket instead applies the flux to the wrong cell.
        let initial = Self::derived_frost_depths_from_fine_state(fine_layers);
        let start_depth = Self::freezing_front_depth(frzflg, initial);
        let first = Self::locate_heat_path_cell(water_layers, start_depth, false);
        let mut next_cell = None;
        while remaining_seconds > WB11_ZERO_THRESHOLD {
            let depth = Self::derived_frost_depths_from_fine_state(fine_layers);
            // FRZNW revisits cells following a completed front cell.
            let working = (next_cell.unwrap_or(first)..fine_layers.len()).find(|&i| {
                let c = &fine_layers[i];
                c.fine_layer_thickness_m - c.slfsd_m > WB11_ZERO_THRESHOLD
            });
            let revisit = if let Some(start) = next_cell {
                let end = working.map_or(fine_layers.len(), |index| index + 1);
                start..end.max(start)
            } else if depth.frdp < 1e-5 {
                0..1
            } else {
                0..0
            };
            for cell in &mut fine_layers[revisit] {
                let i = cell.layer_index - 1;
                if cell.slfsd_m <= 0. || exchange_layers[i].nwfrzz_m <= 1e-5 {
                    continue;
                }
                let z = cell.bottom_depth_m;
                let resistance = cover_resistance
                    + z.min(FROST_RUNTIME_TILLAGE_DEPTH_M) / FROST_RUNTIME_KFTILL_W_M_K
                    + (z - FROST_RUNTIME_TILLAGE_DEPTH_M).max(0.) / FROST_RUNTIME_KFUTIL_W_M_K;
                if resistance > WB11_ZERO_THRESHOLD {
                    remaining_seconds -= Self::refreeze_cell(
                        cell,
                        &mut exchange_layers[i],
                        &water_layers[i],
                        surface_temp_c / resistance,
                        lower_front_heat_w_m2,
                        remaining_seconds,
                    );
                }
                if remaining_seconds <= WB11_ZERO_THRESHOLD {
                    return;
                }
            }
            next_cell = working.map(|index| index + 1);
            let (resistance_m2_c_w, _, _) = Self::frost_surface_heat_path(
                Self::tmpadj_freezing_gradient_depth_m(depth),
                snow_depth_m,
                snow_conductivity_w_m_k,
                residue_depth_m,
                residue_conductivity_w_m_k,
                surface_temp_c < 0.0,
                Self::shallow_front_minimum_conduction_path_m(fine_layers),
            );
            let resistance_m2_c_w = if depth.frdp < 0.001 {
                let k = Self::unfrozen_soil_conductivity_w_m_k(
                    fine_layers[0].slsw_theta,
                    water_layers[0].bulk_density_kg_m3,
                    ksoil,
                );
                resistance_m2_c_w + fine_layers[0].fine_layer_thickness_m / 4. / k.max(1e-12)
            } else {
                resistance_m2_c_w
            };
            let signed_surface_flux_w_m2 = surface_temp_c / resistance_m2_c_w;
            let signed_net_flux_w_m2 = signed_surface_flux_w_m2 + lower_front_heat_w_m2;
            // FRZNG checks QHTOUT + QDRY before advancing either freezing front.
            if signed_net_flux_w_m2 > 0.0 {
                break;
            }
            let freeze_flux_w_m2 = if (frzflg - 2.0).abs() <= WB11_ZERO_THRESHOLD {
                (-signed_surface_flux_w_m2).max(0.0)
            } else {
                (-signed_net_flux_w_m2).max(0.0)
            };
            if freeze_flux_w_m2 <= WB11_ZERO_THRESHOLD {
                break;
            }

            // FRZNG starts at the first cell with unfrozen thickness.
            // Reuse the cell selected for this step so a rounded face
            // cannot spend time or change stocks in the preceding cell.
            let Some(start) = working else { break };
            let energy_for_remaining_hour_j_m2 = freeze_flux_w_m2 * remaining_seconds;
            let (after_front_j_m2, advanced) = Self::freeze_fine_front_step(
                &mut fine_layers[start..],
                water_layers,
                energy_for_remaining_hour_j_m2,
                watbtm_m,
            );
            let front_consumed_j_m2 = energy_for_remaining_hour_j_m2 - after_front_j_m2;
            if front_consumed_j_m2 > WB11_ZERO_THRESHOLD {
                remaining_seconds =
                    (remaining_seconds - front_consumed_j_m2 / freeze_flux_w_m2).max(0.0);
            }
            if !advanced
                || remaining_seconds <= WB11_ZERO_THRESHOLD
                || after_front_j_m2 <= WB11_ZERO_THRESHOLD
                || front_consumed_j_m2 <= WB11_ZERO_THRESHOLD
            {
                break;
            }
        }
    }

    // Forest src/thaw_water.inc. UL excludes water at wilting point.
    // Both the donor and receivers store liquid only in their open depth.
    fn route_liquid(
        fine: &mut [FrostFineLayerState],
        layers: &[FrostLayerWaterState],
        i: usize,
        top: bool,
        mut excess: Depth,
        held: &mut Depth,
    ) {
        let capacity = |cell: &FrostFineLayerState| {
            let layer = &layers[cell.layer_index - 1];
            debug_assert!(layer.dg_m > 0.);
            layer.thetdr + layer.upper_limit_m / layer.dg_m
        };
        let donor = &mut fine[i];
        let open = donor.fine_layer_thickness_m - donor.slfsd_m;
        let limit = capacity(donor);
        if open > 0. && donor.slsw_theta > limit {
            excess += (donor.slsw_theta - limit) * open;
            donor.slsw_theta = limit;
        }
        let mut current = i;
        while excess > 0. {
            let Some(next) = current.checked_add_signed(if top { -1 } else { 1 }) else {
                break;
            };
            let Some(cell) = fine.get_mut(next) else {
                break;
            };
            current = next;
            let open = cell.fine_layer_thickness_m - cell.slfsd_m;
            let limit = capacity(cell);
            if open > 0. && cell.slsw_theta < limit {
                let room = (limit - cell.slsw_theta) * open;
                if excess <= room {
                    cell.slsw_theta = (cell.slsw_theta + excess / open).min(limit);
                    return;
                }
                cell.slsw_theta = limit;
                excess -= room;
            }
        }
        *held += excess;
    }

    // MLTTP / MLTBTM share the phase change and water partitioning rules.
    fn thaw_front(
        fine: &mut [FrostFineLayerState],
        exchange: &mut [FrostLayerExchangeState],
        layers: &[FrostLayerWaterState],
        i: usize,
        energy: Depth,
        top: bool,
        held: &mut Depth,
    ) -> (Depth, bool) {
        let at_boundary = if top { i == 0 } else { i + 1 == fine.len() };
        let f = &mut fine[i];
        let e = &mut exchange[f.layer_index - 1];
        // Forest src/thaw_water.inc, APPLY_THAW. A uniform frozen cell
        // loses the same fraction of its ice and frozen thickness.
        let required_energy = FROST_RUNTIME_LATENT_HEAT_WATER_J_M3 * f.slsic_m;
        let ratio = if energy < required_energy {
            energy / required_energy
        } else {
            1.
        };
        let melted = f.slsic_m * ratio;
        f.slsic_m *= 1. - ratio;
        let thickness = f.slfsd_m;
        let retreat = ratio * thickness;
        f.slfsd_m -= retreat;
        if ratio == 1. {
            f.fgfrst = 0.;
        } else if f.slfsd_m < thickness {
            f.fgfrst = if top { 3. } else { 2. };
        }

        let open = f.fine_layer_thickness_m - f.slfsd_m;
        let mut displaced = melted;
        if open > 0. {
            let old_open = f.fine_layer_thickness_m - thickness;
            let mut water = f.slsw_theta * old_open + melted;
            if at_boundary && retreat > 0. {
                water += *held;
                *held = 0.;
            }
            // The layer reserve is distributed over its frozen thickness.
            if e.frozen_m > 0. && retreat > 0. {
                let released = e.nwfrzz_m * (retreat / e.frozen_m).min(1.);
                e.nwfrzz_m -= released;
                e.frozen_m = (e.frozen_m - retreat).max(0.);
                water += released;
            }
            f.slsw_theta = water / open;
            displaced = 0.;
        }
        // If a retreat rounds away in a fully frozen cell, route the
        // melt directly. Otherwise only water above capacity moves on.
        Self::route_liquid(fine, layers, i, top, displaced, held);
        (
            if energy < required_energy {
                0.
            } else {
                (energy - melted * FROST_RUNTIME_LATENT_HEAT_WATER_J_M3).max(0.)
            },
            melted > 0.,
        )
    }

    // Forest src/mltbtm.for, thaw_through. Surface thaw can clear
    // the last front before bottom thaw starts. Only the pond is
    // returned here. FRWATC owns the remaining frozen-zone reserve.
    fn finish_bottom_thaw(
        fine: &mut [FrostFineLayerState],
        layers: &[FrostLayerWaterState],
        ponded: &mut Depth,
    ) {
        let Some(surface) = fine.first_mut() else {
            return;
        };
        surface.slsw_theta += *ponded / surface.fine_layer_thickness_m;
        *ponded = 0.;
        Self::route_liquid(fine, layers, 0, true, 0., ponded);
    }

    fn thaw_fine_bottom_with_resistance_feedback(
        fine_layers: &mut [FrostFineLayerState],
        exchange_layers: &mut [FrostLayerExchangeState],
        water_layers: &[FrostLayerWaterState],
        seasonal_curve: FrostSeasonalTemperatureCurve,
        sdate: Depth,
        ksoilf: Depth,
        mut lower_flux_w_m2: Depth,
        surface: Option<BottomOnlyThaw>,
        watbtm_m: &mut Depth,
        ponded: &mut Depth,
    ) {
        let mut elapsed = 0.;
        let mut lower_depth = Self::derived_frost_depths_from_fine_state(fine_layers).frdp;
        while elapsed < FROST_RUNTIME_SECONDS_PER_HOUR {
            let depth = Self::derived_frost_depths_from_fine_state(fine_layers);
            if lower_depth - depth.frdp > 0.1 {
                lower_depth = depth.frdp;
                lower_flux_w_m2 = Self::lower_front_heat_w_m2(
                    seasonal_curve,
                    sdate,
                    depth.frdp,
                    fine_layers,
                    water_layers,
                    ksoilf,
                );
            }
            let bottom_flux_w_m2 =
                lower_flux_w_m2 + surface.as_ref().map_or(0., |s| s.surface_flux(depth.frdp));
            if bottom_flux_w_m2 <= WB11_ZERO_THRESHOLD {
                break;
            }
            let energy_j_m2 = bottom_flux_w_m2 * (FROST_RUNTIME_SECONDS_PER_HOUR - elapsed);
            let Some(index) = fine_layers
                .iter()
                .rposition(FrostFineLayerState::active_front)
            else {
                Self::finish_bottom_thaw(fine_layers, water_layers, ponded);
                break;
            };
            let required = FROST_RUNTIME_LATENT_HEAT_WATER_J_M3 * fine_layers[index].slsic_m;
            Self::thaw_front(
                fine_layers,
                exchange_layers,
                water_layers,
                index,
                energy_j_m2,
                false,
                watbtm_m,
            );
            if index == 0 && !fine_layers[0].active_front() {
                Self::finish_bottom_thaw(fine_layers, water_layers, ponded);
                break;
            }
            // Forest src/mltbtm.for spends the rest of the hour on a
            // partial melt. A completed cell costs at least one second,
            // even when dry-point restoration left its flag but no ice.
            if energy_j_m2 < required {
                break;
            }
            elapsed += completed_thaw_seconds(required, bottom_flux_w_m2);
        }
    }

    // Return the starting cell, total resistance and the portion above
    // the starting cell that remains unchanged when that cell melts.
    fn thaw_surface_heat_path(
        fine_layers: &[FrostFineLayerState],
        water_layers: &[FrostLayerWaterState],
        ksoil: Depth,
        depth_summary: FrostDepthSummary,
        snow_depth_m: Depth,
        snow_conductivity_w_m_k: Depth,
        residue_depth_m: Depth,
        residue_conductivity_w_m_k: Depth,
    ) -> (usize, Depth, Depth) {
        let mut resistance_m2_c_w = 0.0;
        if snow_depth_m > SIMIMPL29_MIN_CONDUCTIVE_SNOW_DEPTH_M
            && snow_conductivity_w_m_k > WB11_ZERO_THRESHOLD
        {
            resistance_m2_c_w += snow_depth_m / snow_conductivity_w_m_k;
        }
        if residue_depth_m > SIMIMPL29_MIN_CONDUCTIVE_SNOW_DEPTH_M
            && residue_conductivity_w_m_k > WB11_ZERO_THRESHOLD
        {
            resistance_m2_c_w += residue_depth_m / residue_conductivity_w_m_k;
        }
        // Forest MLTTP. The nominal initial thaw can extend past
        // several ice-bearing cells. Surface heat reaches the first one.
        let candidate = Self::locate_heat_path_cell(water_layers, depth_summary.thdp, false)
            .min(fine_layers.len().saturating_sub(2));
        let working = fine_layers[..candidate]
            .iter()
            .position(|cell| cell.slsic_m > 0.)
            .unwrap_or(candidate);
        if depth_summary.thdp < 0.001
            || (working == 0 && Self::fine_layer_unfrozen_depth_m(&fine_layers[0]) == 0.)
        {
            return (
                0,
                resistance_m2_c_w + fine_layers[0].fine_layer_thickness_m / 2. / 1.75,
                resistance_m2_c_w,
            );
        }
        let mut above = resistance_m2_c_w;
        for (i, cell) in fine_layers[..=working].iter().enumerate() {
            let path = if i == working {
                above = resistance_m2_c_w;
                Self::fine_layer_unfrozen_depth_m(cell)
            } else {
                cell.fine_layer_thickness_m
            };
            let layer = &water_layers[cell.layer_index - 1];
            let k = Self::unfrozen_soil_conductivity_w_m_k(
                cell.slsw_theta,
                layer.bulk_density_kg_m3,
                ksoil,
            );
            resistance_m2_c_w += path / if k > 0. { k } else { 1.75 };
        }
        (working, resistance_m2_c_w, above)
    }

    // MLTTP signals FGTHWD when it reaches the end of the profile.
    // If the last pulse exhausts the hour it can clear the remaining
    // ice without making that final traversal. FROSTN then calls MLTBTM.
    fn thaw_fine_top_with_resistance_feedback(
        fine_layers: &mut [FrostFineLayerState],
        exchange_layers: &mut [FrostLayerExchangeState],
        water_layers: &[FrostLayerWaterState],
        surface_temp_c: Depth,
        snow_depth_m: Depth,
        snow_conductivity_w_m_k: Depth,
        residue_depth_m: Depth,
        residue_conductivity_w_m_k: Depth,
        ksoil: Depth,
        ponded: &mut Depth,
    ) -> bool {
        if surface_temp_c <= WB11_ZERO_THRESHOLD {
            return false;
        }
        let mut elapsed = 0.;

        let mut carried_resistance = None;
        while elapsed < FROST_RUNTIME_SECONDS_PER_HOUR {
            let Some(front) = fine_layers
                .iter()
                .position(FrostFineLayerState::active_front)
            else {
                return true;
            };
            let (index, resistance_m2_c_w, above_cell) =
                if let Some((resistance, above)) = carried_resistance {
                    (front, resistance, above)
                } else {
                    let (working, resistance, above) = Self::thaw_surface_heat_path(
                        fine_layers,
                        water_layers,
                        ksoil,
                        Self::derived_frost_depths_from_fine_state(fine_layers),
                        snow_depth_m,
                        snow_conductivity_w_m_k,
                        residue_depth_m,
                        residue_conductivity_w_m_k,
                    );
                    // MLTTP processes even an empty starting cell. Its completed
                    // visit advances time and extends the heat path through the
                    // open part of the next ice-bearing cell before applying heat.
                    if working <= front {
                        (working, resistance, above)
                    } else {
                        (front, resistance, resistance)
                    }
                };
            let top_flux_w_m2 = surface_temp_c / resistance_m2_c_w;
            if top_flux_w_m2 <= WB11_ZERO_THRESHOLD {
                break;
            }
            let energy_j_m2 = top_flux_w_m2 * (FROST_RUNTIME_SECONDS_PER_HOUR - elapsed);
            let required = FROST_RUNTIME_LATENT_HEAT_WATER_J_M3 * fine_layers[index].slsic_m;
            Self::thaw_front(
                fine_layers,
                exchange_layers,
                water_layers,
                index,
                energy_j_m2,
                true,
                ponded,
            );
            // A partial melt uses the rest of the hour. For a completed
            // cell, subtracting two nearly equal energy stocks can round
            // its entire heat demand to zero. Use the entering ice directly.
            if energy_j_m2 < required {
                break;
            }
            elapsed += completed_thaw_seconds(required, top_flux_w_m2);
            // MLTTP mixes meltwater throughout the cleared cell. Replace
            // the old partial path or starting minimum with the whole cell.
            if !fine_layers[index].active_front() {
                let mut resistance = above_cell;
                for (offset, cell) in fine_layers[index..].iter().enumerate() {
                    let above = resistance;
                    let layer = &water_layers[cell.layer_index - 1];
                    let k = Self::unfrozen_soil_conductivity_w_m_k(
                        cell.slsw_theta,
                        layer.bulk_density_kg_m3,
                        ksoil,
                    );
                    if !cell.active_front() {
                        if k > 0. {
                            resistance += cell.fine_layer_thickness_m / k;
                        } else if offset == 0 {
                            resistance += cell.fine_layer_thickness_m / 1.75;
                        }
                    } else {
                        if cell.fgfrst == 3. && k > 0. {
                            resistance += Self::fine_layer_unfrozen_depth_m(cell) / k;
                        }
                        carried_resistance = Some((resistance, above));
                        break;
                    }
                }
            }
        }
        false
    }

    fn select_frost_branch(
        signed_surface_flux_w_m2: Depth,
        lower_front_heat_w_m2: Depth,
        signed_net_flux_w_m2: Depth,
        depth_summary: FrostDepthSummary,
    ) -> Depth {
        let sandwich_active = depth_summary.tthawd > 0.001 || depth_summary.thdp > 0.001;
        if sandwich_active {
            if signed_surface_flux_w_m2 < -WB11_ZERO_THRESHOLD {
                2.0
            } else if signed_surface_flux_w_m2 > WB11_ZERO_THRESHOLD {
                3.0
            } else if lower_front_heat_w_m2 > WB11_ZERO_THRESHOLD {
                4.0
            } else {
                0.0
            }
        } else if depth_summary.frdp <= WB11_ZERO_THRESHOLD {
            if signed_net_flux_w_m2 < -WB11_ZERO_THRESHOLD {
                1.0
            } else {
                0.0
            }
        } else if signed_surface_flux_w_m2 > WB11_ZERO_THRESHOLD {
            3.0
        } else if signed_net_flux_w_m2 < -WB11_ZERO_THRESHOLD {
            1.0
        } else if lower_front_heat_w_m2 > WB11_ZERO_THRESHOLD {
            4.0
        } else {
            0.0
        }
    }

    fn snow_k(rho: Depth, factor: Depth) -> Depth {
        let d = rho / 1000.;
        (if rho < 156. {
            0.023 + 0.234 * d
        } else {
            0.138 - 1.01 * d + 3.233 * d.powi(2)
        }) * factor
    }
    fn surface(
        hourly_air_temp_c: Depth,
        hourly_rad_mj_m2: Depth,
        cloud_fraction: Depth,
        tmpadj: ActiveFrostTmpadjContext,
        snow_depth_m: Depth,
        snow_k: Depth,
        depth_summary: FrostDepthSummary,
        residue_depth_m: Depth,
        residue_conductivity_w_m_k: Depth,
    ) -> Depth {
        const TMPADJ_STEFAN_BOLTZMANN_W_M2_K4: Depth = 5.6697e-8;
        const TMPADJ_VON_KARMAN: Depth = 0.4;
        const TMPADJ_AIR_DENSITY_KG_M3: Depth = 1.2;
        const TMPADJ_AIR_HEAT_CAPACITY_J_KG_K: Depth = 1012.0;
        const TMPADJ_SURFACE_EMISSIVITY: Depth = 1.0;
        const TMPADJ_SNOW_ALBEDO: Depth = 0.5;
        let albedo = if snow_depth_m > 0.01 {
            TMPADJ_SNOW_ALBEDO
        } else {
            tmpadj.albedo
        };
        let incoming_shortwave_w_m2 = (hourly_rad_mj_m2 / FROST_RUNTIME_SECONDS_PER_HOUR) * 1.0e6;
        let air_temp_k = hourly_air_temp_c + 273.16;
        let atmospheric_emissivity = (1.0 - 0.84 * cloud_fraction)
            * (1.0 - 0.261 * exp(7.77e-4 * hourly_air_temp_c.powi(2)))
            + (0.84 * cloud_fraction);

        let roughness = Self::tmpadj_aerodynamic_roughness(
            snow_depth_m,
            tmpadj.canopy_height_m,
            tmpadj.random_roughness_m,
        );
        let height = TMPADJ_WIND_MEASUREMENT_HEIGHT_M - roughness.displacement_m;
        let wind_log = |z: Depth| log((height + z) / z);
        let convective_heat_transfer_j_m3_k = (TMPADJ_VON_KARMAN.powi(2)
            * TMPADJ_AIR_DENSITY_KG_M3
            * TMPADJ_AIR_HEAT_CAPACITY_J_KG_K)
            / (wind_log(roughness.transfer_roughness_m) * wind_log(roughness.wind_roughness_m));
        let longwave_transfer_w_m2_k =
            4.0 * TMPADJ_SURFACE_EMISSIVITY * TMPADJ_STEFAN_BOLTZMANN_W_M2_K4 * air_temp_k.powi(3);
        let net_radiation_w_m2 = (1.0 - albedo) * incoming_shortwave_w_m2
            + (atmospheric_emissivity - TMPADJ_SURFACE_EMISSIVITY)
                * TMPADJ_STEFAN_BOLTZMANN_W_M2_K4
                * air_temp_k.powi(4);

        let gradient_depths = Self::tmpadj_gradient_depths(hourly_air_temp_c, depth_summary);

        let mut gradient_depth_m = gradient_depths.total_m;
        let mut tilled_gradient_depth_m = gradient_depths.tilled_m;
        let untilled_gradient_depth_m = gradient_depths.untilled_m;
        let mut system_depth_m = snow_depth_m + residue_depth_m + gradient_depth_m;
        let snow_conductivity_w_m_k = if snow_depth_m < 0.0001 { 1.0 } else { snow_k };
        let residue_conductivity_w_m_k = if residue_depth_m < 0.0001 {
            1.0
        } else {
            residue_conductivity_w_m_k
        };
        let mut tilled_conductivity_w_m_k = if tilled_gradient_depth_m < 0.0001 {
            1.0
        } else {
            FROST_RUNTIME_KFTILL_W_M_K
        };
        let untilled_conductivity_w_m_k = if untilled_gradient_depth_m < 0.0001 {
            1.0
        } else {
            FROST_RUNTIME_KFUTIL_W_M_K
        };
        if system_depth_m < 0.0001 {
            tilled_conductivity_w_m_k = FROST_RUNTIME_KFTILL_W_M_K;
            gradient_depth_m = 0.001;
            tilled_gradient_depth_m = 0.001;
            system_depth_m = snow_depth_m + residue_depth_m + gradient_depth_m;
        }

        let numerator = (snow_conductivity_w_m_k
            * residue_conductivity_w_m_k
            * tilled_conductivity_w_m_k
            * untilled_conductivity_w_m_k)
            * (snow_depth_m + residue_depth_m + gradient_depth_m);
        let denominator = (snow_conductivity_w_m_k
            * residue_conductivity_w_m_k
            * tilled_conductivity_w_m_k
            * untilled_gradient_depth_m)
            + (snow_conductivity_w_m_k
                * residue_conductivity_w_m_k
                * tilled_gradient_depth_m
                * untilled_conductivity_w_m_k)
            + (snow_conductivity_w_m_k
                * residue_depth_m
                * tilled_conductivity_w_m_k
                * untilled_conductivity_w_m_k)
            + (snow_depth_m
                * residue_conductivity_w_m_k
                * tilled_conductivity_w_m_k
                * untilled_conductivity_w_m_k);
        let effective_conductivity_w_m_k = if denominator.abs() > 0.0001 {
            numerator / denominator
        } else {
            0.0
        };

        let turbulent_exchange_w_m2_k =
            longwave_transfer_w_m2_k + convective_heat_transfer_j_m3_k * tmpadj.wind_m_s;
        let surface_temp_c = if system_depth_m > 0.0 {
            (net_radiation_w_m2 + turbulent_exchange_w_m2_k * hourly_air_temp_c)
                / (turbulent_exchange_w_m2_k + effective_conductivity_w_m_k / system_depth_m)
        } else {
            (net_radiation_w_m2 + turbulent_exchange_w_m2_k * hourly_air_temp_c)
                / turbulent_exchange_w_m2_k
        };
        if surface_temp_c > 0.0 && snow_depth_m > 0.001 {
            0.0
        } else {
            surface_temp_c
        }
    }

    fn tmpadj_aerodynamic_roughness(
        snow_depth_m: Depth,
        canopy_height_m: Depth,
        random_roughness_m: Depth,
    ) -> TmpadjAerodynamicRoughness {
        let mut displacement_m = 0.77 * canopy_height_m;
        if displacement_m >= TMPADJ_WIND_MEASUREMENT_HEIGHT_M {
            displacement_m = 0.77 * TMPADJ_WIND_MEASUREMENT_HEIGHT_M;
        }
        let wind_roughness_m = if snow_depth_m < 0.01 && canopy_height_m > 0.0 {
            0.13 * canopy_height_m
        } else if snow_depth_m < 0.01 {
            random_roughness_m
        } else if snow_depth_m > canopy_height_m {
            0.0002
        } else {
            0.13 * (canopy_height_m - snow_depth_m)
        }
        .clamp(0.001, 0.26);
        TmpadjAerodynamicRoughness {
            displacement_m,
            wind_roughness_m,
            transfer_roughness_m: 0.2 * wind_roughness_m,
        }
    }

    fn tmpadj_gradient_depths(
        hourly_air_temp_c: Depth,
        depth_summary: FrostDepthSummary,
    ) -> TmpadjGradientDepths {
        let gradient_depth_m = Self::tmpadj_gradient_depth_m(hourly_air_temp_c, depth_summary);
        Self::tmpadj_split_gradient_depth(gradient_depth_m)
    }

    fn tmpadj_gradient_depth_m(
        hourly_air_temp_c: Depth,
        depth_summary: FrostDepthSummary,
    ) -> Depth {
        if hourly_air_temp_c < 0.0 {
            return Self::tmpadj_freezing_gradient_depth_m(depth_summary);
        }
        if depth_summary.thdp > 0.001 && (depth_summary.tfrdp > 0.001 || depth_summary.frdp > 0.001)
        {
            depth_summary.thdp
        } else {
            0.0
        }
    }

    fn tmpadj_freezing_gradient_depth_m(depth_summary: FrostDepthSummary) -> Depth {
        if depth_summary.tfrdp > 0.001 {
            if depth_summary.thdp > 0.001 {
                0.0
            } else {
                depth_summary.tfrdp
            }
        } else if depth_summary.frdp > 0.001 && depth_summary.thdp <= 0.001 {
            depth_summary.frdp
        } else {
            0.0
        }
    }

    fn tmpadj_split_gradient_depth(gradient_depth_m: Depth) -> TmpadjGradientDepths {
        let (mut tilled_m, mut untilled_m) = if gradient_depth_m <= FROST_RUNTIME_TILLAGE_DEPTH_M {
            (gradient_depth_m, 0.0)
        } else {
            (
                FROST_RUNTIME_TILLAGE_DEPTH_M,
                gradient_depth_m - FROST_RUNTIME_TILLAGE_DEPTH_M,
            )
        };
        if tilled_m < 0.001 {
            tilled_m = 0.0;
        }
        if untilled_m < 0.001 {
            untilled_m = 0.0;
        }
        TmpadjGradientDepths {
            total_m: if gradient_depth_m < 0.001 {
                0.0
            } else {
                gradient_depth_m
            },
            tilled_m,
            untilled_m,
        }
    }
}

impl Frost {
    pub(super) fn new(
        column: &Column,
        monthly: &openwepp_input_contract::parsers::climate::ClimateMonthlyStats,
        controls: FrostParseOutput,
    ) -> Self {
        let mut layers = Vec::new();
        let mut exchange = Vec::new();
        let mut fine = Vec::new();
        let mut layer_top_m = 0.;
        for (i, l) in column.layers.iter().enumerate() {
            let n = if i < 2 {
                controls.fine_top
            } else {
                controls.fine_bot
            } as usize;
            let layer = FrostLayerWaterState {
                layer_index: i + 1,
                fine_layer_count: n,
                saxton: Saxton::new(l),
                fine_layer_thickness_m: l.dz as Depth / n as Depth,
                dg_m: l.dz.into(),
                bulk_density_kg_m3: l.density.into(),
                thetdr: l.wp.into(),
                theta_m: l.st.into(),
                upper_limit_m: l.ul.into(),
                ..Default::default()
            };
            exchange.push(FrostLayerExchangeState {
                yst_m: l.st.into(),
                st_m: l.st,
                soil_water_m: l.st + l.wp as Depth * l.dz as Depth,
                ..Default::default()
            });
            for cell in 1..=n {
                fine.push(FrostFineLayerState {
                    bottom_depth_m: layer.fine_layer_thickness_m * cell as Depth + layer_top_m,
                    layer_index: i + 1,
                    fine_layer_thickness_m: layer.fine_layer_thickness_m,
                    slsw_theta: layer.thetdr + layer.theta_m / layer.dg_m,
                    ..Default::default()
                });
            }
            layer_top_m += l.dz as Depth;
            layers.push(layer);
        }
        Self {
            layers,
            fine,
            exchange,
            curve: Self::fit_legacy_tmpcft_curve(
                &monthly.obmaxt.map(|v| v as Depth),
                &monthly.obmint.map(|v| v as Depth),
            ),
            controls,
            ponded: 0.,
            bottom_water: 0.,
            initial_front: None,
            front_retired: false,
            frozen_at_ingress: false,
            daily_exchange: DailyExchange::Inactive,
            cycles: 0,
            cycle_armed: false,
            frost_free_days: 0,
        }
    }
    // Forest INPUT and WINIT supply the front to SOIL and TMPADJ before
    // FROSTN_HOUR transfers the entering water into the new fine mesh.
    pub(super) fn set_initial_front(
        &mut self,
        frost: Depth,
        thaw: Depth,
    ) -> Result<(), &'static str> {
        if !frost.is_finite() || !thaw.is_finite() || frost < 0. || thaw < 0. {
            return Err("invalid initial frost or thaw depth");
        }
        let bottom = self.layers.iter().map(|l| l.dg_m).sum::<Depth>();
        if frost >= 0.0001 && thaw <= bottom {
            self.initial_front = Some(FrostDepthSummary {
                frdp: frost.min(bottom),
                thdp: thaw,
                ..Default::default()
            });
        }
        Ok(())
    }

    // Forest d89190bc4 FROSTN_HOUR, loops 11 and 12. The initial thaw
    // depth enters the heat calculation. The initial ice allocation
    // occupies complete cells through LOCATE's end point.
    fn initialize_frozen_cells(&mut self, depth: Depth) {
        let last = Self::locate_heat_path_cell(&self.layers, depth, true);
        let mut start = 0;
        for (layer, exchange) in self.layers.iter().zip(&mut self.exchange) {
            let end = start + layer.fine_layer_count;
            let frozen = (last + 1).clamp(start, end);
            exchange.yst_m = exchange.st_m;
            for cell in &mut self.fine[start..frozen] {
                cell.fgfrst = 1.;
                cell.slfsd_m = cell.fine_layer_thickness_m;
                cell.slsw_theta = layer.thetdr;
                cell.slsic_m = exchange.soil_water_m / layer.fine_layer_count as Depth;
            }
            for cell in &mut self.fine[frozen..end] {
                cell.fgfrst = 0.;
                cell.slfsd_m = 0.;
                cell.slsw_theta = exchange.soil_water_m / layer.dg_m;
                cell.slsic_m = 0.;
            }
            start = end;
        }
    }

    fn front_depths(&self) -> FrostDepthSummary {
        if let Some(front) = self.initial_front {
            front
        } else if self.front_retired {
            FrostDepthSummary::default()
        } else {
            Self::derived_frost_depths_from_fine_state(&self.fine)
        }
    }
    pub(super) fn thaw_storage(&self) -> Depth {
        self.ponded + self.bottom_water
    }

    pub(super) fn frozen_m(&self, layer: usize) -> Depth {
        self.exchange[layer].frozen_m
    }

    pub(super) fn pass_state(&self, infiltration_enabled: bool) -> PassFrost {
        let depths = self.front_depths();
        let layers = self
            .exchange
            .iter()
            .map(|layer| {
                let new_water = if infiltration_enabled && depths.frdp > 0.001 {
                    layer.nwfrzz_m as f32
                } else {
                    0.
                };
                (layer.frozen_m as f32, new_water)
            })
            .collect();
        PassFrost {
            depth: depths.frdp as f32,
            thaw: depths.thdp as f32,
            top_frost: depths.tfrdp as f32,
            top_thaw: depths.tthawd as f32,
            total_thickness: self.fine.iter().map(|layer| layer.slfsd_m as f32).sum(),
            ponded: self.ponded as f32,
            bottom_water: self.bottom_water as f32,
            layers,
        }
    }
    pub(super) fn top_layer_frozen_depths_m(&self) -> [Depth; 2] {
        [self.layers[0].frozen_depth_m, self.layers[1].frozen_depth_m]
    }
    control_only! {
    pub(super) fn observation(&self) -> (Depth, Depth, Depth) {
        (
            self.layers[0].frozen_depth_m,
            self.layers[0].frzw_m,
            self.fine.iter().map(|f| f.slsic_m).sum(),
        )
    }
    }
    // SOIL reads yesterday's cycle count; CONTIN resets it before today's WINTER.
    pub(super) fn entering_soil_frost(&mut self) -> (Depth, Depth, Depth, u32) {
        let front = self.front_depths();
        let cycles = self.cycles;
        if front.frdp > 0. {
            self.frost_free_days = 0;
        } else {
            self.frost_free_days = (self.frost_free_days + 1).min(51);
            if self.frost_free_days > 50 {
                self.cycles = 0;
                self.cycle_armed = false;
            }
        }
        (
            front.frdp,
            front.thdp,
            self.layers[0].frozen_depth_m,
            cycles,
        )
    }

    pub(super) fn surface_frozen(&self) -> bool {
        self.front_depths().surface_frozen()
    }
    pub(super) fn has_frost_front(&self) -> bool {
        self.front_depths().frdp > 0.
    }
    pub(super) fn frozen(&self) -> bool {
        self.has_frost_front() || self.fine[0].slsic_m >= ACTIVE_SURFACE_ICE_M
    }
    pub(super) fn ingress(&mut self, col: &Column) {
        self.daily_exchange = DailyExchange::Inactive;
        let mut start = 0;
        // WINTER keeps the actual heat path when surface ice activates
        // FROSTN. Retire inactive remnants so warm days can end winter.
        self.front_retired = self.front_depths().frdp < SHALLOW_FRONT_RETIREMENT_M
            && self.fine[0].slsic_m < ACTIVE_SURFACE_ICE_M;
        let frozen = self.frozen();
        self.frozen_at_ingress = frozen;
        for ((e, l), soil) in self.exchange.iter_mut().zip(&self.layers).zip(&col.layers) {
            let end = start + l.fine_layer_count;
            e.st_m = soil.st;
            e.soil_water_m = soil.st + soil.wp as Depth * (soil.dz as Depth - l.frozen_depth_m);
            if !frozen {
                for f in &mut self.fine[start..end] {
                    f.slsw_theta = l.thetdr + e.st_m / l.dg_m;
                }
            } else if self.initial_front.is_none() {
                Self::ingress_layer(&mut self.fine[start..end], e, l);
            }
            start = end;
        }
    }
    // FROSTN imports the coarse layer on the first active hour of the day.
    // Later shallow resets homogenize the current fine-cell liquid and ice.
    fn reset_unfrozen_cells(
        mut fine: &mut [FrostFineLayerState],
        exchange: &mut [FrostLayerExchangeState],
        layers: &[FrostLayerWaterState],
        first_call: bool,
    ) {
        for (e, layer) in exchange.iter_mut().zip(layers) {
            let (cells, remaining) = fine.split_at_mut(layer.fine_layer_count);
            fine = remaining;
            let theta = if first_call {
                // Daily soil water excludes ice carried by the fine cells.
                let ice: f64 = cells.iter().map(|cell| f64::from(cell.slsic_m)).sum();
                ((f64::from(e.soil_water_m) + ice) / f64::from(layer.dg_m)) as Depth
            } else {
                let depth = f64::from(layer.dg_m);
                let thickness = depth / cells.len() as f64;
                let water: f64 = cells
                    .iter()
                    .map(|cell| {
                        f64::from(cell.slsic_m)
                            + (thickness - f64::from(cell.slfsd_m)) * f64::from(cell.slsw_theta)
                    })
                    .sum();
                (water / depth) as Depth
            };
            for cell in cells {
                cell.fgfrst = 0.;
                cell.slfsd_m = 0.;
                cell.slsic_m = 0.;
                cell.slsw_theta = theta;
            }
            e.yst_m = e.st_m;
        }
    }
    pub(super) fn hour(
        &mut self,
        day: u16,
        air: f32,
        raw_air: f32,
        rad: f32,
        cloud: f32,
        wind: f32,
        albedo: f32,
        rough: f32,
        canopy_height: f32,
        residue_depth: f32,
        snow: Depth,
        density: Depth,
    ) {
        let depth = self.front_depths();
        if depth.frdp < 0.001 && self.fine[0].slsic_m < ACTIVE_SURFACE_ICE_M {
            if air >= 0. {
                return;
            }
            Self::reset_unfrozen_cells(
                &mut self.fine,
                &mut self.exchange,
                &self.layers,
                self.daily_exchange == DailyExchange::Inactive,
            );
        } else if self.initial_front.is_some() {
            self.initialize_frozen_cells(depth.frdp);
        }
        self.initial_front = None;
        self.front_retired = false;
        self.daily_exchange = DailyExchange::Pending;
        let snow = snow as Depth;
        let snow_k = Self::snow_k(density.into(), self.controls.ksnowf as Depth);
        let residue_k = 0.05 * self.controls.kresf as Depth;
        let temp = Self::surface(
            raw_air.into(),
            rad.into(),
            cloud.into(),
            ActiveFrostTmpadjContext {
                wind_m_s: wind.into(),
                albedo: albedo.into(),
                canopy_height_m: canopy_height.into(),
                random_roughness_m: rough.into(),
            },
            snow,
            snow_k,
            depth,
            residue_depth.into(),
            residue_k,
        );
        let (r, _, _) = Self::frost_surface_heat_path(
            Self::tmpadj_freezing_gradient_depth_m(depth),
            snow,
            snow_k,
            residue_depth.into(),
            residue_k,
            temp < 0.,
            Self::shallow_front_minimum_conduction_path_m(&self.fine),
        );
        let q = Self::lower_front_heat_w_m2(
            self.curve,
            day.into(),
            depth.frdp,
            &self.fine,
            &self.layers,
            self.controls.ksoilf as Depth,
        );
        let flux = if temp.abs() < 0.01 { 0. } else { temp / r };
        let branch = Self::select_frost_branch(flux, q, flux + q, depth);
        // Ponded water can freeze before a soil front forms. D6 thaws
        // that isolated ice from above. There is no lower front to heat.
        let surface_only = super::DISTRIBUTED
            && branch == 0.
            && depth.frdp == 0.
            && self.fine[0].slsic_m >= ACTIVE_SURFACE_ICE_M
            && flux > WB11_ZERO_THRESHOLD;
        let branch = if surface_only { 3. } else { branch };
        if branch == 1. || branch == 2. {
            Self::freeze_fine_front_with_resistance_feedback(
                &mut self.fine,
                &mut self.exchange,
                &self.layers,
                branch,
                temp,
                q,
                snow,
                snow_k,
                residue_depth.into(),
                residue_k,
                &mut self.bottom_water,
                self.controls.ksoilf as Depth,
                &mut self.ponded,
            );
        }
        let thawed_through = branch == 3.
            && Self::thaw_fine_top_with_resistance_feedback(
                &mut self.fine,
                &mut self.exchange,
                &self.layers,
                temp,
                snow,
                snow_k,
                residue_depth.into(),
                residue_k,
                self.controls.ksoilf as Depth,
                &mut self.ponded,
            );
        if !surface_only && branch >= 2. && !thawed_through {
            Self::thaw_fine_bottom_with_resistance_feedback(
                &mut self.fine,
                &mut self.exchange,
                &self.layers,
                self.curve,
                day.into(),
                self.controls.ksoilf as Depth,
                q,
                (branch == 4.).then_some(BottomOnlyThaw {
                    surface_temperature_c: if temp.abs() < 0.01 { 0. } else { temp },
                    initial_resistance: r,
                    initial_depth_m: depth.frdp,
                }),
                &mut self.bottom_water,
                &mut self.ponded,
            );
        }
        if branch != 0. && self.controls.wint_red == 1 {
            Self::redistribute(&mut self.fine, &self.layers);
        }
        // WATDST updates FGCYCL after a completed freezing or thawing hour.
        if branch != 0. {
            let thaw = self.front_depths().thdp;
            if self.cycle_armed && thaw > 0.01 {
                self.cycles += 1;
            }
            self.cycle_armed = thaw <= 0.01;
        }
        // FROSTN calls FRWATC(0) immediately when the last front thaws.
        if depth.frdp > 0. && branch >= 2. && !self.frozen() {
            self.publish_layers();
        }
    }

    fn publish_layers(&mut self) {
        Self::aggregate_active_layers_from_fine_state(
            &mut self.fine,
            &mut self.exchange,
            &mut self.layers,
        );
        self.daily_exchange = DailyExchange::Published;
    }

    fn redistribute(fine: &mut [FrostFineLayerState], layers: &[FrostLayerWaterState]) {
        for i in 0..fine.len().saturating_sub(1) {
            let (above, below) = fine.split_at_mut(i + 1);
            let a = &mut above[i];
            let b = &mut below[0];
            if a.fgfrst != 0. || b.fgfrst != 0. {
                continue;
            }
            let la = &layers[a.layer_index - 1];
            let lb = &layers[b.layer_index - 1];
            let ta = a.slsw_theta as Depth;
            let tb = b.slsw_theta as Depth;
            let k = (la.saxton.conductivity(ta) + lb.saxton.conductivity(tb)) / 2.;
            let dz = a.fine_layer_thickness_m;
            let transfer = (-k
                * (1. + (la.saxton.potential(ta) - lb.saxton.potential(tb)) / dz as Depth)
                / 2.) as Depth
                * 3600.;
            let (w, d, limit, other) = if transfer > 0. {
                (b, a, lb.thetdr, la.thetdr)
            } else {
                (a, b, la.thetdr, lb.thetdr)
            };
            let dw = w.fine_layer_thickness_m;
            let dd = d.fine_layer_thickness_m;
            let delta = transfer.abs();
            // The concentration limiter permits no transfer when Darcy flow
            // selects the drier cell as donor. Averaging would reverse flow.
            if delta == 0. || w.slsw_theta <= limit || w.slsw_theta <= d.slsw_theta {
                continue;
            }
            let loss = delta / dw;
            let gain = delta / dd;
            let reaches_floor = loss >= w.slsw_theta - limit;
            if reaches_floor || d.slsw_theta + gain >= w.slsw_theta - loss {
                let avg = (w.slsw_theta * dw + d.slsw_theta * dd) / (dw + dd);
                if avg > other {
                    if reaches_floor && avg < limit {
                        d.slsw_theta += (w.slsw_theta - limit) * dw / dd;
                        w.slsw_theta = limit;
                    } else if reaches_floor || avg > limit {
                        w.slsw_theta = avg;
                        d.slsw_theta = avg;
                    }
                }
            } else {
                w.slsw_theta -= delta / dw;
                d.slsw_theta += delta / dd;
            }
        }
    }
    pub(super) fn finish(&mut self, col: &mut Column) {
        // WINTER can process snow for a whole day without calling FROSTN.
        match self.daily_exchange {
            DailyExchange::Inactive => return,
            DailyExchange::Pending => self.publish_layers(),
            DailyExchange::Published => {}
        }
        // PERC selects vertical SSCV only while the profile is frozen.
        // FRSOIL supplied both depth-weighted means before today's WINTER.
        let thawed = self.frozen_at_ingress && !self.frozen();
        for (s, l) in col.layers.iter_mut().zip(&self.layers) {
            if thawed {
                s.frost_k = s.frost_mean_k;
            }
            s.ice = l.frzw_m as Depth;
            s.st = l.theta_m as Depth;
        }
    }
    // GETFREEZECOND selects the frozen conductivity floor by cropland stem
    // diameter and maximum perennial root mass.
    pub(super) fn cropland_floor(&self, diameter: f32, root_mass_max: f32) -> f32 {
        if diameter > 0.1 {
            self.controls.kfactor3 as f32
        } else if root_mass_max > 0. {
            self.controls.kfactor2 as f32
        } else {
            self.controls.kfactor1 as f32
        }
    }
    pub(super) fn conductivity(
        &self,
        col: &mut Column,
        sealing: f32,
        cover: f32,
        warm_precip: f32,
        crop_factor: f32,
        freeze_factor: f32,
    ) -> f32 {
        let mut start = 0;
        for (l, profile) in col.layers.iter_mut().zip(&self.layers) {
            let mut resistance = 0.;
            let mut weighted = 0.;
            let end = start + profile.fine_layer_count;
            let cells = &self.fine[start..end];
            start = end;
            // Preserve the measured value exactly when every cell uses it.
            if !cells.iter().any(FrostFineLayerState::affects_conductivity) {
                l.frost_mean_k = l.ks;
                l.frost_k = l.ks;
                continue;
            }
            for f in cells {
                let k = if f.affects_conductivity() {
                    let theta = profile.saxton.por - f.slsic_m / f.fine_layer_thickness_m;
                    let floor = l.ks * freeze_factor;
                    if theta <= 0.01 {
                        floor
                    } else {
                        (profile.saxton.conductivity(theta) as f32).max(floor)
                    }
                } else {
                    l.ks
                };
                let dz = f.fine_layer_thickness_m as f32;
                weighted += dz * k;
                if k > 0. {
                    resistance += f64::from(dz) / f64::from(k);
                } else {
                    resistance = f64::INFINITY;
                }
            }
            l.frost_mean_k = weighted / l.dz;
            l.frost_k = (f64::from(l.dz) / resistance) as f32;
        }
        let a = &col.layers[0];
        let b = &col.layers[1];
        let mut ks = if self.layers[0].frozen_depth_m > 0. {
            (a.dz + b.dz) / (a.dz / a.frost_k + b.dz / b.frost_k)
        } else {
            let avks = (a.dz + b.dz) / (a.dz / a.frost_mean_k + b.dz / b.frost_mean_k);
            adjusted_conductivity(avks, sealing, cover, warm_precip, crop_factor)
        };
        for l in &col.layers {
            if l.st < 0.95 * (l.ul as Depth - l.ice) {
                break;
            }
            ks = ks.min(l.frost_k).min(l.frost_mean_k);
        }
        ks
    }
}
// Forest INFPAR applies the perennial multiplier before testing wet layers
// for a limiting conductivity.
fn adjusted_conductivity(
    avks: f32,
    sealing: f32,
    cover: f32,
    warm_precip: f32,
    crop_factor: f32,
) -> f32 {
    let bare = sealing * avks;
    let covered = ((0.0534 + 0.01179 * avks * 3.6e6) * warm_precip * 1000. / 3.6e6).max(0.5 * avks);
    (bare * (1. - cover) + covered * cover).max(bare) * crop_factor
}
control_tests! {
mod conductivity_tests {
    use super::adjusted_conductivity;

    #[test]
    fn nonstop_shroud_refreezes_from_the_thawed_layer_mean() {
        use super::{Frost, FrostFineLayerState, FrostLayerExchangeState, FrostLayerWaterState};
        // Forest FROSTN 2002/062 hour 12 and 13, following complete thaw.
        // Nine dry cells and one moist cell make up the upper 0.10 m.
        let wp = 0.147395298;
        let mut fine = vec![
            FrostFineLayerState {
                layer_index: 1,
                fine_layer_thickness_m: 0.01,
                slsw_theta: wp,
                ..Default::default()
            };
            10
        ];
        fine[9].slsw_theta = 0.168957606;
        let mut layers = [FrostLayerWaterState {
            layer_index: 1,
            fine_layer_count: 10,
            thetdr: wp,
            dg_m: 0.1,
            ..Default::default()
        }];
        let mut exchange = [FrostLayerExchangeState::default()];
        Frost::aggregate_active_layers_from_fine_state(&mut fine, &mut exchange, &mut layers);
        assert!((exchange[0].st_m - 0.000215623077).abs() < 1e-10);
        Frost::reset_unfrozen_cells(&mut fine, &mut exchange, &layers, false);
        assert!(
            fine.iter()
                .all(|c| (c.slsw_theta - 0.149551511).abs() < 2e-8)
        );
        assert_eq!(exchange[0].yst_m, exchange[0].st_m);
    }

    #[test]
    fn shallow_reset_preserves_intraday_water_and_imports_the_next_days_stock() {
        use super::{Frost, FrostFineLayerState, FrostLayerExchangeState, FrostLayerWaterState};
        let mut fine: Vec<_> = [
            0.223064452,
            0.262915760,
            0.262438029,
            0.261715204,
            0.260736823,
            0.259486228,
            0.257940561,
            0.256072491,
            0.256322533,
            0.256194144,
        ]
        .into_iter()
        .map(|theta| FrostFineLayerState {
            slsw_theta: theta,
            fine_layer_thickness_m: 0.01,
            ..Default::default()
        })
        .collect();
        fine[0].slfsd_m = 8.41331203e-5;
        fine[0].slsic_m = 2.67928408e-6;
        let layers = [FrostLayerWaterState {
            dg_m: 0.1,
            fine_layer_count: 10,
            ..Default::default()
        }];
        let mut exchange = [FrostLayerExchangeState {
            soil_water_m: 0.0254510976,
            nwfrzz_m: 0.0005,
            ..Default::default()
        }];
        for (first, expected) in [(false, 0.02555277482), (true, 0.0254510976)] {
            Frost::reset_unfrozen_cells(&mut fine, &mut exchange, &layers, first);
            for cell in &fine {
                assert!((cell.slsw_theta * 0.1 - expected).abs() < 3e-9);
                assert_eq!((cell.slfsd_m, cell.slsic_m), (0., 0.));
            }
            assert_eq!(exchange[0].nwfrzz_m, 0.0005);
        }
    }

    #[test]
    fn first_active_frost_hour_retains_carried_ice_with_daily_liquid() {
        use super::{Frost, FrostFineLayerState, FrostLayerExchangeState, FrostLayerWaterState};
        let layers = [FrostLayerWaterState {
            dg_m: 0.1,
            fine_layer_count: 10,
            ..Default::default()
        }];
        let carried_ice = 1.665328e-6;
        for (top, second) in [
            (0., 0.),
            (carried_ice, 0.),
            (0.25 * carried_ice, 0.75 * carried_ice),
        ] {
            let mut fine = vec![
                FrostFineLayerState {
                    fine_layer_thickness_m: 0.01,
                    ..Default::default()
                };
                10
            ];
            fine[0].slfsd_m = 5.01545146e-5;
            fine[0].slsic_m = top;
            fine[1].slsic_m = second;
            let liquid = 0.0201608799;
            let mut exchange = [FrostLayerExchangeState {
                soil_water_m: liquid,
                ..Default::default()
            }];
            Frost::reset_unfrozen_cells(&mut fine, &mut exchange, &layers, true);
            for cell in fine {
                let retained = f64::from(cell.slsw_theta) * f64::from(layers[0].dg_m);
                let expected = f64::from(liquid) + f64::from(top) + f64::from(second);
                assert!((retained - expected).abs() < 2e-9);
                assert_eq!((cell.slfsd_m, cell.slsic_m), (0., 0.));
            }
        }
    }

    #[test]
    fn hoytville_incipient_ice_retains_liquid_at_native_precision() {
        use super::{Frost, FrostFineLayerState, FrostLayerWaterState};
        // FRZNG, OFE 1 layer 1 cell 1. The first hour leaves a thin
        // ice store. In the second example the measured front advances.
        let layer = FrostLayerWaterState {
            thetdr: 0.179401875,
            ..Default::default()
        };
        for (theta, ice, cooling, next_theta, next_ice, depth) in [
            // 2014/003 hour 2
            (
                0.365947306,
                1.15700386e-5,
                1.68097973,
                0.364140898,
                2.96342987e-5,
                0.,
            ),
            // 2015/333 hour 3
            (
                0.283284783,
                3.17731290e-4,
                24.8781281,
                0.290548861,
                5.85078320e-4,
                1.17015664e-3,
            ),
        ] {
            let mut cell = FrostFineLayerState {
                layer_index: 1,
                fine_layer_thickness_m: 0.01,
                slsic_m: ice,
                slsw_theta: theta,
                fgfrst: 2.,
                ..Default::default()
            };
            let initial = theta * cell.fine_layer_thickness_m + ice;
            let mut bottom = 0.;
            Frost::freeze_fine_front_step(
                std::slice::from_mut(&mut cell),
                std::slice::from_ref(&layer),
                cooling * 3600.,
                &mut bottom,
            );
            assert_eq!(cell.slsw_theta, next_theta);
            assert_eq!(cell.slsic_m, next_ice);
            assert_eq!(cell.slfsd_m, depth);
            assert_eq!(bottom, 0.);
            let total = cell.slsw_theta * (cell.fine_layer_thickness_m - depth) + cell.slsic_m;
            assert!((total - initial).abs() <= initial * f32::EPSILON);
        }
    }

    #[test]
    fn hoytville_snow_conductivity_matches_tmpadj() {
        // 2014/011 hour 9, density in kg/m³ and conductivity in W/(m K).
        assert_eq!(super::Frost::snow_k(156.032852, 1.), 0.0591182485);
    }

    #[test]
    fn thaw_clears_an_incipient_front_at_wilting_point() {
        // Nonstop-shroud P1, December 24 1993. FRZNG can return its
        // entire ice donor to a fine cell at the wilting point.
        use super::{Frost, FrostFineLayerState, FrostLayerExchangeState, FrostLayerWaterState};
        for ice in [0., 1e-19] {
            let mut cell = [FrostFineLayerState {
                layer_index: 1,
                fgfrst: 2.,
                slsic_m: ice,
                slsw_theta: 0.147395298,
                fine_layer_thickness_m: 0.01,
                ..Default::default()
            }];
            let layer = [FrostLayerWaterState {
                upper_limit_m: 0.05,
                dg_m: 0.1,
                ..Default::default()
            }];
            let mut exchange = [FrostLayerExchangeState::default()];
            let mut held = 0.;
            Frost::thaw_front(&mut cell, &mut exchange, &layer, 0, 1., true, &mut held);
            assert_eq!(Frost::derived_frost_depths_from_fine_state(&cell).frdp, 0.);
            assert_eq!(cell[0].slsic_m, 0.);
            assert!((cell[0].slsw_theta - 0.147395298).abs() < 1e-12);
        }
    }

    #[test]
    fn p143_surface_thaws_while_the_lower_front_remains_frozen() {
        use super::FrostDepthSummary;
        // Dated Forest PARAM on consecutive 1998/362 and 363 events.
        let front = FrostDepthSummary {
            frdp: 0.200000018,
            thdp: 0.,
            tfrdp: 0.,
            tthawd: 0.,
        };
        assert!(front.surface_frozen());
        let thawed = FrostDepthSummary {
            frdp: 0.190000013,
            thdp: 0.016202865,
            ..front
        };
        assert!(!thawed.surface_frozen());
    }

    fn p1_column_and_frost() -> (crate::continuous::soil::Column, super::Frost) {
        use super::Frost;
        use crate::continuous::soil::Column;
        use openwepp_input_contract::parsers::{climate, frost, soil};
        let profile = soil::parse_soil(
            include_str!("../../examples/delicate-game/p1.sol"),
            soil::SoilParserOptions {
                mode: soil::ParserMode::Compatibility,
                ..Default::default()
            },
        )
        .unwrap();
        let column = Column::new(&profile, 0, true).unwrap();
        let monthly = climate::ClimateMonthlyStats {
            obmaxt: [8.; 12],
            obmint: [-2.; 12],
            radave: [0.; 12],
            obrain: [0.; 12],
        };
        let state = Frost::new(
            &column,
            &monthly,
            frost::FrostParseOutput::defaults_for_missing_file(frost::ParseMode::Compatibility),
        );
        (column, state)
    }

    #[test]
    fn initial_frost_conserves_each_layer_below_partial_and_full_fronts() {
        use openwepp_input_contract::parsers::{climate, frost};
        // Same entering soil water (m) and geometries as Forest's
        // 20261213_initial_frost/probe.for, before the first heat flux.
        let water = [
            0.0392131321,
            0.0392131321,
            0.0784702152,
            0.0716957152,
            0.0713445768,
            0.0713445768,
            0.0691862851,
            0.068646677,
            0.068646677,
            0.068646684,
        ];
        let (mut column, _) = p1_column_and_frost();
        column.layers.resize(10, column.layers[0].clone());
        for (i, l) in column.layers.iter_mut().enumerate() {
            l.dz = if i < 2 { 0.1 } else { 0.2 };
            l.wp = 0.096;
            l.st = water[i] - l.wp * l.dz;
        }
        let monthly = climate::ClimateMonthlyStats {
            obmaxt: [8.; 12],
            obmint: [-2.; 12],
            radave: [0.; 12],
            obrain: [0.; 12],
        };
        for (front, bottom_cells, frozen) in [
            (0.15, 10, 15),
            (0.15, 4, 15),
            (0.2, 10, 20),
            (0.26, 10, 23),
            (1.8, 10, 100),
        ] {
            let mut controls =
                frost::FrostParseOutput::defaults_for_missing_file(frost::ParseMode::Compatibility);
            controls.fine_top = 10;
            controls.fine_bot = bottom_cells;
            let mut state = super::Frost::new(&column, &monthly, controls);
            state.set_initial_front(front, 0.02).unwrap();
            state.ingress(&column);
            let depths = state.front_depths();
            assert_eq!(depths.thdp, 0.02);
            // Poison untouched cells so a skipped assignment cannot pass.
            for cell in &mut state.fine {
                cell.slsw_theta = f32::NAN;
            }
            state.initialize_frozen_cells(depths.frdp);
            let mut retained = [0.; 10];
            for (i, cell) in state.fine.iter().enumerate() {
                assert_eq!(cell.fgfrst != 0., i < frozen);
                assert_eq!(cell.slsic_m > 0., i < frozen);
                assert!(cell.slsw_theta.is_finite());
                retained[cell.layer_index - 1] +=
                    cell.slsic_m + cell.slsw_theta * (cell.fine_layer_thickness_m - cell.slfsd_m);
            }
            for (actual, expected) in retained.into_iter().zip(water) {
                assert!((actual - expected).abs() < 2e-8, "{actual} vs {expected}");
            }
        }
    }

    #[test]
    fn initial_frost_is_consumed_once_by_the_first_active_hour() {
        let (mut column, mut state) = p1_column_and_frost();
        assert!(state.set_initial_front(f32::NAN, 0.).is_err());
        state.set_initial_front(0.15, 2.).unwrap();
        assert!(!state.frozen());
        state.set_initial_front(0.15, 0.02).unwrap();
        let before = column.total();
        assert!(!state.surface_frozen());
        assert_eq!(state.entering_soil_frost().0, 0.15);
        state.ingress(&column);
        assert!(state.fine.iter().all(|c| c.slsic_m == 0.));
        state.hour(1, -3., -3., 0., 0., 1., 0.2, 0.006, 0., 0., 0., 0.);
        assert!(state.initial_front.is_none());
        state.finish(&mut column);
        assert!(column.layers[0].ice > 0.);
        assert!((column.total() + state.thaw_storage() - before).abs() < 1e-7);
    }

    #[test]
    fn plenty_layer_conductivity_depends_only_on_its_own_ice() {
        // Forest docs/work-packages/20261213_frsoil, P8 OFE 1 on 1990/358.
        let (mut column, mut state) = p1_column_and_frost();
        let start = state.layers[0].fine_layer_count;
        let layer = &mut state.layers[1];
        assert_eq!(layer.fine_layer_count, 10);
        assert_eq!(column.layers[1].dz, 0.1);
        layer.saxton.por = 0.384817034;
        layer.saxton.b = 3.58552241;
        layer.saxton.k = 2.64860137e-6;
        let unfrozen = 8.99999941e-6;
        column.layers[1].ks = unfrozen;
        for first in [0., 0.00218478357] {
            state.fine[0].slsic_m = first;
            for (ice, mean, vertical) in [
                ([0.00218478357, 0.00102788431], 7.21128072e-6, 5.19856647e-9),
                ([0., 0.], unfrozen, unfrozen),
                ([0.001, 0.], unfrozen, unfrozen),
            ] {
                state.fine[start].slsic_m = ice[0];
                state.fine[start + 1].slsic_m = ice[1];
                state.conductivity(&mut column, 1., 0., 0., 1., 1e-5);
                assert_eq!(column.layers[1].frost_k, vertical);
                assert_eq!(column.layers[1].frost_mean_k, mean);
            }
        }
    }

    #[test]
    fn frozen_layer_series_conductivity_retains_resistive_cells() {
        let (mut column, mut state) = p1_column_and_frost();
        let n = state.layers[0].fine_layer_count;
        assert_eq!(n % 2, 0);
        column.layers[0].ks = 5e-8;
        state.layers[0].frozen_depth_m = column.layers[0].dz / 2.;
        for cell in &mut state.fine[..n / 2] {
            cell.slsic_m = cell.fine_layer_thickness_m * state.layers[0].saxton.por;
        }
        for (factor, expected) in [
            (1e-5, 9.9999e-13),
            (2e-5, 1.99996e-12),
            (4e-5, 3.99984e-12),
            (1e-33, 1e-40),
            (1e-40, 0.),
        ] {
            state.conductivity(&mut column, 1., 0., 0., 1., factor);
            let actual = f64::from(column.layers[0].frost_k);
            assert!((actual - expected).abs() <= 2e-5 * expected);
            assert!((column.layers[0].frost_mean_k - (1. + factor) * 2.5e-8).abs() < 1e-14);
        }
    }

    #[test]
    fn winter_keeps_the_front_used_by_the_first_thermal_branch() {
        let cutoff = 0.0001_f32;
        let active = 0.00001_f32;
        for depth in [cutoff.next_down(), cutoff, cutoff.next_up()] {
            for ice in [0., active.next_down(), active, active.next_up()] {
                let (column, mut state) = p1_column_and_frost();
                state.fine[0].fgfrst = 2.;
                state.fine[0].slfsd_m = depth;
                state.fine[0].slsic_m = ice;
                state.ingress(&column);
                let expected = if ice >= active || depth >= cutoff {
                    depth
                } else {
                    0.
                };
                assert_eq!(state.front_depths().frdp, expected);
                assert_eq!(state.fine[0].slfsd_m, depth);
                assert_eq!(state.fine[0].slsic_m, ice);
            }
        }
    }

    #[test]
    fn winter_leaves_an_incipient_cell_without_measured_thickness_unchanged() {
        let (column, mut state) = p1_column_and_frost();
        state.fine[0].fgfrst = 2.;
        state.fine[0].slsic_m = 2e-5;
        let before = state.front_depths().frdp;
        state.ingress(&column);
        assert_eq!(state.front_depths().frdp, before);
        assert_eq!(state.fine[0].slfsd_m, 0.);
        assert_eq!(state.fine[0].slsic_m, 2e-5);
    }

    #[test]
    fn p114_shallow_ice_can_thaw_in_the_first_hour() {
        // Forest OFE 1, 1986/016 and 1996/036. Reuse the cell geometry
        // and compare branch selection on the native incoming heat.
        for (day, depth, ice, top, lower) in [
            (16, 6.26665133e-5, 1.94143122e-5, 0., 4.62870646),
            (36, 6.90843590e-5, 2.19559388e-5, -1.24786472, 3.49461508),
        ] {
            let (mut column, mut state) = p1_column_and_frost();
            state.fine[0].fgfrst = 2.;
            state.fine[0].slfsd_m = depth;
            state.fine[0].slsic_m = ice;
            state.publish_layers();
            state.finish(&mut column);
            let stock = column.total() + state.thaw_storage();
            state.ingress(&column);
            let front = state.front_depths();
            assert_eq!(front.frdp, depth);
            assert!((top + lower) * 3600. > ice * 335e6);
            assert_eq!(
                super::Frost::select_frost_branch(top, lower, top + lower, front),
                4.
            );
            // Independent warm-hour check on the test column.
            state.hour(day, 15., 15., 1., 0., 1., 0.2, 0.006, 0., 0., 0., 0.);
            state.finish(&mut column);
            assert_eq!(state.fine[0].slsic_m, 0.);
            assert_eq!(state.front_depths().frdp, 0.);
            assert_eq!(column.layers[0].ice, 0.);
            assert!((column.total() + state.thaw_storage() - stock).abs() <= f32::EPSILON * stock);
        }
    }

    #[test]
    fn winter_retires_a_shallow_front_without_discarding_ice() {
        // Conventional till, year 5 day 270. CONTIN selects WINTER with
        // yesterday's depth. WINTER clears the summary before hour 1.
        for (depth, active) in [(6.42715022e-5, false), (0.0001, true)] {
            let (mut column, mut state) = p1_column_and_frost();
            let ice = 6.1699393e-6;
            state.fine[0].fgfrst = 2.;
            state.fine[0].slfsd_m = depth;
            state.fine[0].slsic_m = ice;
            state.layers[0].frozen_depth_m = depth;
            column.layers[0].ice = ice;
            assert!(state.frozen());
            let stock = column.total();
            state.ingress(&column);
            for _ in 0..24 {
                state.hour(270, 5., 5., 0., 0., 1., 0.2, 0.006, 0., 0., 0., 0.);
            }
            state.finish(&mut column);
            assert_eq!(state.frozen(), active);
            assert_eq!(
                state.pass_state(true).depth,
                if active { depth } else { 0. }
            );
            assert_eq!(
                state.entering_soil_frost().0,
                if active { depth } else { 0. }
            );
            assert_eq!(state.fine[0].slsic_m, ice);
            assert_eq!(column.total(), stock);
        }
    }

    #[test]
    fn inactive_frost_day_preserves_available_water_after_an_active_day() {
        let (mut column, mut state) = p1_column_and_frost();
        state.ingress(&column);
        state.hour(46, -3., -3., 0., 0., 1., 0.2, 0.006, 0., 0., 0., 0.);
        state.finish(&mut column);

        // Start a thawed day beneath snow, as on P143 in February 1997.
        // A small positive stock exposes a lossy round trip through concentration.
        for cell in &mut state.fine {
            cell.fgfrst = 0.;
            cell.slfsd_m = 0.;
            cell.slsic_m = 0.;
        }
        column.layers[0].st = 1e-10;
        state.ingress(&column);
        for _ in 0..24 {
            state.hour(47, 5., 5., 0., 0., 1., 0.2, 0.006, 0., 0., 0.05, 300.);
        }
        state.finish(&mut column);
        assert_eq!(column.layers[0].st, 1e-10);
    }

    #[test]
    fn early_last_active_hour_publishes_liquid_and_ice_at_day_end() {
        let (mut column, mut frost) = p1_column_and_frost();
        frost.ingress(&column);
        frost.hour(4, -1., -1., 0., 0., 1., 0.2, 0.006, 0., 0., 0., 0.);
        // Reproduce a warm, skipped hour following a subthreshold front.
        for cell in &mut frost.fine {
            cell.slfsd_m = 0.;
            cell.slsic_m = 0.;
            cell.fgfrst = 0.;
        }
        frost.fine[0].slsic_m = 1.65622214e-6;
        for _ in 9..=24 {
            frost.hour(4, 5., 5., 0., 0., 1., 0.2, 0.006, 0., 0., 0., 0.);
        }
        assert_eq!(frost.daily_exchange, super::DailyExchange::Pending);
        let layer = &frost.layers[0];
        let available = frost.fine[..layer.fine_layer_count]
            .iter()
            .map(|cell| (cell.slsw_theta - layer.thetdr) * cell.fine_layer_thickness_m)
            .sum::<f32>()
            + frost.exchange[0].nwfrzz_m;
        frost.finish(&mut column);
        assert_eq!(frost.daily_exchange, super::DailyExchange::Published);
        assert!((column.layers[0].st - available).abs() < 1e-7);
        assert_eq!(column.layers[0].ice, 1.65622214e-6);
    }

    #[test]
    fn complete_thaw_publishes_once_until_frost_resumes() {
        let (mut column, mut frost) = p1_column_and_frost();
        frost.fine[0].fgfrst = 2.;
        frost.fine[0].slfsd_m = 0.005;
        frost.fine[0].slsic_m = 0.00001;
        frost.ingress(&column);
        frost.hour(4, 15., 15., 1., 0., 1., 0.2, 0.006, 0., 0., 0., 0.);
        assert_eq!(frost.daily_exchange, super::DailyExchange::Published);
        let published = frost.layers[0].theta_m;
        frost.finish(&mut column);
        assert_eq!(column.layers[0].st, published);
        frost.hour(4, -2., -2., 0., 0., 1., 0.2, 0.006, 0., 0., 0., 0.);
        assert_eq!(frost.daily_exchange, super::DailyExchange::Pending);
        frost.finish(&mut column);
        assert_eq!(frost.daily_exchange, super::DailyExchange::Published);
    }

    #[test]
    fn daily_column_receives_the_already_published_reserve() {
        let (mut column, mut frost) = p1_column_and_frost();
        let top = &frost.layers[0];
        for cell in &mut frost.fine[..top.fine_layer_count] {
            cell.slsw_theta = top.thetdr;
        }
        // FRWATC counts this available water before retiring the reserve.
        // Redistributing it to fine-cell concentration rounds to the dry point.
        frost.exchange[0].nwfrzz_m = 1e-10;
        frost.publish_layers();
        assert_eq!(frost.layers[0].theta_m, 1e-10);
        assert_eq!(frost.exchange[0].nwfrzz_m, 0.);
        frost.finish(&mut column);
        assert_eq!(column.layers[0].st, 1e-10);
    }

    #[test]
    fn p127_fifth_layer_matches_forest_saxton_wilting_point() {
        let (mut column, _) = p1_column_and_frost();
        let layer = &mut column.layers[0];
        layer.sand = 0.09210001;
        layer.clay = 0.248;
        layer.organic = 0.008625003;
        assert_eq!(super::Saxton::new(layer).wp, 0.152307242);
    }

    #[test]
    fn thawed_p2_percolation_uses_the_arithmetic_conductivity() {
        let (mut column, mut state) = p1_column_and_frost();
        // Frozen at SOIL entry, fully thawed before the first PERC on
        // Palouse P2, 2008/052. GDB values of SSC and SSCV in m/s.
        state.fine[0].fgfrst = 2.;
        state.fine[0].slfsd_m = 0.005;
        state.fine[0].slsic_m = 0.001;
        state.ingress(&column);
        state.hour(52, 0., 0., 0., 1., 0., 0.2, 0.006, 0., 0., 0.05, 300.);
        column.layers[0].frost_mean_k = 2.43e-6;
        column.layers[0].frost_k = 2.69976e-10;
        state.finish(&mut column);
        assert_eq!(column.layers[0].frost_k, 2.69976e-10);
        state.fine[0].fgfrst = 0.;
        state.fine[0].slfsd_m = 0.;
        state.fine[0].slsic_m = 0.;
        state.finish(&mut column);
        assert_eq!(column.layers[0].frost_k, 2.43e-6);
    }

    #[test]
    fn hand_to_mouth_established_perennial_first_runoff() {
        // P1, January 9 1980. The 0.1 m roughness gives no crust reduction.
        // The pinned Forest INFPAR exit was 5.43530086e-6 m/s.
        let canopy = 0.3 * (-0.3358 * 0.441495538_f32 / 2.).exp();
        let residue = 0.999000072;
        let cover = canopy + residue - canopy * residue;
        let actual = adjusted_conductivity(2.91738934e-6, 1., cover, 0.0610000044, 1.81);
        assert!((actual - 5.43530086e-6).abs() < 2e-12);
    }
}
}
// Forest SAXPAR, SAXFUN and FRSOIL. Ice is total ice per unit fine-cell depth.
#[derive(Clone, Debug, Default)]
struct Saxton {
    fc: Depth,
    wp: Depth,
    por: Depth,
    b: Depth,
    k: Depth,
    entry: Depth,
}
impl Saxton {
    fn new(l: &super::soil::Layer) -> Self {
        Self::from_texture(l.sand.into(), l.clay.into(), l.organic.into())
    }
    fn from_texture(s: Depth, c: Depth, o: Depth) -> Self {
        let w = -0.024 * s + 0.487 * c + 0.006 * o + 0.005 * s * o - 0.013 * c * o
            + 0.068 * s * c
            + 0.031;
        let wp = (w + 0.14 * w - 0.02).max(1e-16);
        let t = -0.251 * s + 0.195 * c + 0.011 * o + 0.006 * s * o - 0.027 * c * o
            + 0.452 * s * c
            + 0.299;
        let fc = t + 1.283 * t.powi(2) - 0.374 * t - 0.015;
        let d = 0.278 * s + 0.034 * c + 0.022 * o - 0.018 * s * o - 0.027 * c * o - 0.584 * s * c
            + 0.078;
        let s33 = d + 0.636 * d - 0.107;
        let por = fc + s33 - 0.097 * s + 0.043;
        let b = (log(1500.) - log(33.)) / (log(fc) - log(wp));
        let k = 1930. * pow(por - fc, 3. - 1. / b) / 3.6e6;

        let e = -21.67 * s - 27.93 * c - 81.97 * s33
            + 71.12 * s * s33
            + 8.29 * c * s33
            + 14.05 * s * c
            + 27.16;
        Self {
            fc,
            wp,
            por,
            b,
            k,
            entry: e + 0.02 * e.powi(2) - 0.113 * e - 0.70,
        }
    }
    fn conductivity(&self, theta: Depth) -> Depth {
        if self.por <= 1e-12 {
            return 0.;
        }
        self.k * pow((theta / self.por).clamp(0., 1.), 3. + 2. * self.b)
    }
    fn potential(&self, theta: Depth) -> Depth {
        let p = if self.por <= 1e-12 || theta <= self.wp.max(1e-12) {
            1500.
        } else if theta < self.fc {
            let a = exp(log(33.) + self.b * log(self.fc));
            (a * pow(theta, -self.b)).min(1500.)
        } else if theta >= self.por {
            0.
        } else {
            33. - (33. - self.entry) * (theta - self.fc) / (self.por - self.fc)
        };
        -p / 10.
    }
}

#[cfg(test)]
mod withdrawal_tests {
    use super::*;

    #[test]
    fn dry_tail_collects_only_open_liquid_after_the_reserve() {
        // Binary fractions make the dry-point boundary exact at both precisions.
        // Two donors above a dry cell, one half frozen and one fully open.
        let mut layer = [FrostLayerWaterState {
            dg_m: 0.5,
            thetdr: 0.125,
            fine_layer_count: 4,
            ..Default::default()
        }];
        layer[0].saxton.fc = 0.5;
        for target in [0., 0.001, 0.015625, 0.03125, 0.04] {
            let mut fine = [0.375, 0.375, 0.125, 0.125].map(|slsw_theta| FrostFineLayerState {
                fine_layer_thickness_m: 0.125,
                slsw_theta,
                ..Default::default()
            });
            fine[0].slfsd_m = 0.0625;
            fine[0].slsic_m = 0.015625;
            fine[3].slfsd_m = 0.125;
            fine[3].slsic_m = 0.03125;
            let mut exchange = [FrostLayerExchangeState {
                nwfrzz_m: 0.00390625,
                ..Default::default()
            }];
            Frost::aggregate_active_layers_from_fine_state(&mut fine, &mut exchange, &mut layer);
            exchange[0].st_m = target;
            Frost::ingress_layer(&mut fine, &mut exchange[0], &layer[0]);
            let liquid =
                (fine[0].slsw_theta - 0.125) * 0.0625 + (fine[1].slsw_theta - 0.125) * 0.125;
            assert!((liquid - target).abs() <= Depth::EPSILON * layer[0].dg_m);
            assert_eq!(exchange[0].nwfrzz_m, 0.);
            assert_eq!(fine[0].slsic_m, 0.015625);
            assert_eq!(fine[3].slsic_m, 0.03125);
            assert!(fine.iter().all(|f| f.slsw_theta >= layer[0].thetdr));
            assert_eq!(fine[2].slsw_theta, 0.125);
        }
    }

    #[test]
    fn niwot_withdrawal_stays_in_layer_three() {
        // OFE 1, 1980-12-14. See the full profile in the N4 frost investigation.
        let mut layer = [FrostLayerWaterState {
            dg_m: 0.20000000298023224,
            thetdr: 0.026943881064653397,
            fine_layer_count: 10,
            ..Default::default()
        }];
        layer[0].saxton.fc = 0.1404043652819259;
        let mut fine = [
            0.04305307487682013,
            0.026950830751807466,
            0.02695079575256767,
            0.026950795746229425,
            0.026950795739897608,
            0.026950795733562252,
            0.026950795727217963,
            0.026950795720862043,
            0.026950795714494494,
            0.026950795484616995,
        ]
        .map(|slsw_theta| FrostFineLayerState {
            fine_layer_thickness_m: layer[0].dg_m / 10.,
            slsw_theta,
            ..Default::default()
        });
        let target = 0.00031071223221992535;
        let mut exchange = [FrostLayerExchangeState {
            yst_m: 0.0003234292168503125,
            st_m: target,
            ..Default::default()
        }];
        Frost::ingress_layer(&mut fine, &mut exchange[0], &layer[0]);
        Frost::aggregate_active_layers_from_fine_state(&mut fine, &mut exchange, &mut layer);
        let returned = exchange[0].st_m;
        let scale = layer[0].dg_m * layer[0].thetdr + target;
        assert!(
            (returned - target).abs() <= fine.len() as Depth * Depth::EPSILON * scale,
            "target {target}, returned {returned}"
        );
        assert!(fine.iter().all(|f| f.slsw_theta >= layer[0].thetdr));
        assert_eq!(exchange[0].nwfrzz_m, 0.);
    }
}

control_tests! {
mod tests {
    use super::*;

    // Heat-path controls need enough real pore space to isolate heat
    // transfer. Use the same 100 mm soil and 50% porosity as the probes.
    fn thaw_test_layer() -> FrostLayerWaterState {
        FrostLayerWaterState {
            dg_m: 0.1,
            upper_limit_m: 0.05,
            ..Default::default()
        }
    }

    #[test]
    fn completed_thaw_time_follows_heat_demand_above_one_second() {
        let flux = 8_f32;
        let below = f32::from_bits(flux.to_bits() - 1);
        let above = f32::from_bits(flux.to_bits() + 1);
        assert_eq!(completed_thaw_seconds(below, flux), 1.);
        assert_eq!(completed_thaw_seconds(flux, flux), 1.);
        assert_eq!(completed_thaw_seconds(above, flux), above / flux);
    }

    #[test]
    fn grand_lake_top_thaw_continues_past_a_trace_of_ice_or_an_empty_flag() {
        // Archive 1502, 2020/344 hour 13. Forest MLTTP visits cells
        // 3, 4 and 10 of the first 100 mm. Only these cells contain ice.
        let layer = FrostLayerWaterState {
            layer_index: 1,
            fine_layer_count: 10,
            fine_layer_thickness_m: 0.01,
            upper_limit_m: 0.05,
            dg_m: 0.1,
            bulk_density_kg_m3: 1192.59998,
            ..Default::default()
        };
        for trace in [9.09494702e-12, 0.] {
            let mut cells: Vec<_> = [
                0.0603805259,
                0.0557093844,
                0.0557047464,
                0.0557047464,
                0.0557047464,
                0.0563794822,
                0.0777934119,
                0.0994095951,
                0.109622203,
                0.141415283,
            ]
            .into_iter()
            .enumerate()
            .map(|(i, theta)| FrostFineLayerState {
                layer_index: 1,
                bottom_depth_m: (i + 1) as f32 * 0.01,
                fine_layer_thickness_m: 0.01,
                slsw_theta: theta,
                ..Default::default()
            })
            .collect();
            cells[2].fgfrst = 3.;
            cells[2].slfsd_m = 5.36911283e-3;
            cells[2].slsic_m = 2.99085019e-4;
            cells[3].fgfrst = 2.;
            cells[3].slsic_m = trace;
            cells[9].fgfrst = 3.;
            cells[9].slfsd_m = 4.01639845e-3;
            cells[9].slsic_m = 4.20766475e-4;
            let stock = |c: &FrostFineLayerState| {
                c.slsic_m + c.slsw_theta * (c.fine_layer_thickness_m - c.slfsd_m)
            };
            let before: f32 = cells.iter().map(stock).sum();
            let mut ponded = 0.;
            Frost::thaw_fine_top_with_resistance_feedback(
                &mut cells,
                &mut [FrostLayerExchangeState::default()],
                std::slice::from_ref(&layer),
                6.93691921,
                0.,
                1.,
                2.37894361e-3,
                0.05,
                1.,
                &mut ponded,
            );
            assert!(!cells[2].active_front() && !cells[3].active_front());
            // Independently integrate the measured flux after clearing
            // cell 3 and spending one second on the marker in cell 4.
            let melt = 34.2597961 * (3600. - 1310.71155 - 1.) / 335e6;
            let last = &cells[9];
            assert!(
                (last.slsic_m - (4.20766475e-4 - melt)).abs() < 1e-9,
                "{last:?}"
            );
            assert!((last.slfsd_m - 1.78258750e-3).abs() < 1e-8);
            assert!((last.slsw_theta - 0.131451532).abs() < 1e-6);
            let after: f32 = cells.iter().map(stock).sum();
            assert!((after + ponded - before).abs() <= before * f32::EPSILON);
        }
    }

    #[test]
    fn p2_first_layer_matches_saxpar() {
        let s = Saxton::from_texture(0.142, 0.14, 0.025);
        assert_eq!(s.wp, 0.090860546);
        assert_eq!(s.fc, 0.28805444);
        assert_eq!(s.por, 0.39190537);
        assert_eq!(s.b, 3.3078823);
        assert_eq!(s.k, 1.1907842e-6);
        assert_eq!(s.entry, 17.366163);
    }

    #[test]
    fn grand_lake_winter_pair_transfers_match_forest() {
        let saxton = Saxton {
            wp: 0.058565956,
            fc: 0.145095065,
            por: 0.385359764,
            b: 4.20697021,
            k: 1.04360251e-5,
            entry: 1.25709629,
        };
        // WATDST hour 3 on 2020-01-02. Include the October 11 near-crossing,
        // a deeper receiver, and a donor limited by its dry point.
        for (upper, lower, du, dl, floors, expected) in [
            // January 2, hour 1. Gravity selects the drier upper cell.
            (
                0.346876800,
                0.347741008,
                0.02,
                0.02,
                [0.0548486374; 2],
                [0.346876800, 0.347741008],
            ),
            (
                0.145165592,
                0.202175379,
                0.01,
                0.01,
                [0.0557; 2],
                [0.173670471; 2],
            ),
            (
                0.183916748,
                0.232325017,
                0.02,
                0.02,
                [0.0557, 0.05485],
                [0.208120897; 2],
            ),
            (
                0.202175379,
                0.145165592,
                0.01,
                0.02,
                [0.0557; 2],
                [0.16416885; 2],
            ),
            (
                0.145165592,
                0.202175379,
                0.01,
                0.01,
                [0.0557, 0.19],
                [0.157340974, 0.19],
            ),
        ] {
            let layers = floors.map(|thetdr| FrostLayerWaterState {
                thetdr,
                saxton: saxton.clone(),
                ..Default::default()
            });
            let mut cells = [(1, upper, du), (2, lower, dl)].map(
                |(layer_index, slsw_theta, fine_layer_thickness_m)| FrostFineLayerState {
                    layer_index,
                    fine_layer_thickness_m,
                    slsw_theta,
                    ..Default::default()
                },
            );
            Frost::redistribute(&mut cells, &layers);
            for (cell, target) in cells.iter().zip(expected) {
                assert!((cell.slsw_theta - target).abs() < 1e-7);
            }
            let total = cells[0].slsw_theta * du + cells[1].slsw_theta * dl;
            assert!((total - (upper * du + lower * dl)).abs() < 1e-9);
        }
    }

    #[test]
    fn p143_hour_24_transfers_water_upward_across_the_soil_layer_boundary() {
        // WATDST, P143 on 2011/036. Native SAXPAR coefficients and liquid
        // concentrations at the 0.20 m interface just before the pair update.
        let upper = Saxton {
            wp: 0.12984154,
            fc: 0.28768063,
            por: 0.40425983,
            b: 4.797661,
            k: 1.3294339e-6,
            entry: 10.510325,
        };
        let lower = Saxton {
            wp: 0.13198991,
            fc: 0.28949845,
            por: 0.40512201,
            b: 4.859426,
            k: 1.2918299e-6,
            entry: 10.495566,
        };
        let layers = [upper, lower].map(|saxton| FrostLayerWaterState {
            thetdr: saxton.wp,
            saxton,
            ..Default::default()
        });
        let mut cells = [
            FrostFineLayerState {
                layer_index: 1,
                fine_layer_thickness_m: 0.01,
                slsw_theta: 0.289414555,
                ..Default::default()
            },
            FrostFineLayerState {
                layer_index: 2,
                fine_layer_thickness_m: 0.02,
                slsw_theta: 0.291766763,
                ..Default::default()
            },
        ];
        let initial = cells.each_ref().map(|cell| cell.slsw_theta);
        Frost::redistribute(&mut cells, &layers);
        let gain_m = (cells[0].slsw_theta - initial[0]) * cells[0].fine_layer_thickness_m;
        let loss_m = (initial[1] - cells[1].slsw_theta) * cells[1].fine_layer_thickness_m;
        assert!(
            (gain_m - 2.49415e-6).abs() < 1e-8,
            "upper cell gain {gain_m} m"
        );
        assert!(
            (gain_m - loss_m).abs() < 5e-10,
            "gain {gain_m} m, loss {loss_m} m"
        );
    }

    #[test]
    fn one_millimetre_snow_pack_retains_the_bare_conduction_path() {
        // Palouse channel, 2012/046 hour 24. FROSTN uses a strict 1 mm boundary.
        let snow = 0.001_f32;
        let resistance =
            |depth| Frost::frost_surface_heat_path(0., depth, 0.0464, 0., 0.05, true, 0.005).0;
        assert_eq!(resistance(snow), resistance(0.));
        assert!(resistance(f32::from_bits(snow.to_bits() + 1)) > resistance(0.));
        assert!((-0.809505105 / resistance(snow) + 283.32678).abs() < 0.001);
    }

    #[test]
    fn separated_frost_ends_at_the_indexed_soil_cell_boundary() {
        // January 1, 1999. LOCATE starts the lower heat path in cell 8
        // of layer 2 when the last frozen cell ends at 170 mm.
        let layer = FrostLayerWaterState {
            dg_m: 0.1,
            fine_layer_count: 10,
            ..Default::default()
        };
        let layers = [layer.clone(), layer];
        let mut cells = Vec::new();
        for i in 0..20 {
            let mut cell = FrostFineLayerState {
                layer_index: i / 10 + 1,
                bottom_depth_m: 0.01 * (i % 10 + 1) as f32 + 0.1 * (i / 10) as f32,
                fine_layer_thickness_m: 0.01,
                ..Default::default()
            };
            if i == 0 || (5..17).contains(&i) {
                cell.fgfrst = 1.;
                cell.slfsd_m = 0.01;
            }
            cells.push(cell);
        }
        let front = Frost::derived_frost_depths_from_fine_state(&cells);
        assert_eq!(front.frdp, 0.17);
        assert_eq!(Frost::locate_heat_path_cell(&layers, front.frdp, false), 17);
    }

    #[test]
    fn pullman_thaw_routes_only_excess_through_open_pores() {
        // P16, 1986/43 hour 22. Also mirror the flux and vary the
        // receiving layer, its ice and the distance to the boundary.
        let phi = 0.520894170_f32;
        let layers = [
            FrostLayerWaterState {
                dg_m: 0.1,
                thetdr: 0.134,
                upper_limit_m: (phi - 0.134) * 0.1,
                ..Default::default()
            },
            FrostLayerWaterState {
                dg_m: 0.1,
                upper_limit_m: 0.04,
                ..Default::default()
            },
        ];
        let donor = FrostFineLayerState {
            layer_index: 1,
            fine_layer_thickness_m: 0.01,
            slfsd_m: 0.00818707142,
            slsic_m: 0.00193338457,
            slsw_theta: 0.505349576,
            fgfrst: 2.,
            ..Default::default()
        };
        let open = 0.01 - donor.slfsd_m;
        let melt = 3.68873811 * 3600. / 335e6;
        let retreat = donor.slfsd_m * melt / donor.slsic_m;
        // The P16 state fits now that the melt opens pores. Also exercise
        // overflow with the overfilled liquid fraction from P16 in 1990.
        for initial in [donor.slsw_theta, 0.994885445] {
            let local = initial * open + melt;
            let excess = (local - phi * (open + retreat)).max(0.);
            for top in [false, true] {
                for (index, theta, frozen) in [(1, 0.25, 0.), (1, phi, 0.), (2, 0.3998, 0.005)] {
                    let receiver = FrostFineLayerState {
                        layer_index: index,
                        fine_layer_thickness_m: 0.01,
                        slfsd_m: frozen,
                        slsw_theta: theta,
                        ..Default::default()
                    };
                    let mut cells = [donor.clone(), receiver];
                    cells[0].slsw_theta = initial;
                    if top {
                        cells.reverse();
                    }
                    let i = usize::from(top);
                    let mut held = 0.;
                    Frost::thaw_front(
                        &mut cells,
                        &mut [FrostLayerExchangeState::default()],
                        &layers,
                        i,
                        3.68873811 * 3600.,
                        top,
                        &mut held,
                    );
                    assert!((cells[i].slfsd_m - (donor.slfsd_m - retreat)).abs() < 1e-9);
                    assert!((cells[i].slsic_m - 0.00189374445).abs() < 1e-9);
                    assert!(cells[i].slsw_theta <= phi);
                    let retained = cells[i].slsw_theta * (0.01 - cells[i].slfsd_m);
                    assert!((retained + excess - local).abs() < 1e-9);
                    let other = cells[1 - i].slsw_theta;
                    let limit = if index == 1 { phi } else { 0.04_f32 / 0.1 };
                    assert!(other <= limit);
                    let received = (other - theta) * (0.01 - frozen);
                    assert!(
                        (received - excess.min((limit - theta) * (0.01 - frozen))).abs() < 1e-9
                    );
                    assert!((received + held - excess).abs() < 1e-9);
                }
            }
        }
    }

    #[test]
    fn pullman_thaw_rechecks_capacity_after_returning_held_water() {
        let mut cells = [FrostFineLayerState {
            layer_index: 1,
            fine_layer_thickness_m: 0.01,
            slfsd_m: 0.01,
            slsic_m: 0.00129035558,
            slsw_theta: 0.252658963,
            fgfrst: 3.,
            ..Default::default()
        }];
        let layer = FrostLayerWaterState {
            dg_m: 0.1,
            thetdr: 0.134,
            upper_limit_m: (0.520894170 - 0.134) * 0.1,
            ..Default::default()
        };
        let mut held = 0.0014;
        let before = held + cells[0].slsic_m;
        Frost::thaw_front(
            &mut cells,
            &mut [FrostLayerExchangeState::default()],
            &[layer],
            0,
            14.3980598 * 3600.,
            true,
            &mut held,
        );
        let c = &cells[0];
        assert_eq!(c.slsw_theta, 0.520894170);
        assert!((held - 0.000930125883).abs() < 1e-9);
        let after = c.slsic_m + held + (0.01 - c.slfsd_m) * c.slsw_theta;
        assert!((after - before).abs() < 1e-9);
    }

    #[test]
    fn partial_thaw_retains_the_energy_limited_frozen_thickness() {
        for top in [true, false] {
            for flux in [20., 30., 200., 220., 240.] {
                let mut cells = [FrostFineLayerState {
                    layer_index: 1,
                    fine_layer_thickness_m: 0.01,
                    slfsd_m: 0.01,
                    slsic_m: 0.0025,
                    fgfrst: 1.,
                    ..Default::default()
                }];
                let mut held = 0.;
                Frost::thaw_front(
                    &mut cells,
                    &mut [FrostLayerExchangeState::default()],
                    &[thaw_test_layer()],
                    0,
                    flux * 3600.,
                    top,
                    &mut held,
                );
                let expected_ice = (0.0025 - flux * 3600. / 335e6).max(0.);
                let cell = &cells[0];
                assert!((cell.slfsd_m - expected_ice / 0.25).abs() < 5e-9);
                assert!((cell.slsic_m - expected_ice).abs() < 1e-9);
                assert_eq!(cell.fgfrst != 0., expected_ice > 0.);
                let liquid = (0.01 - cell.slfsd_m) * cell.slsw_theta;
                assert!((liquid + held + cell.slsic_m - 0.0025).abs() < 1e-9);
                if !top && flux == 220. {
                    let depth = Frost::derived_frost_depths_from_fine_state(&cells);
                    assert!((depth.frdp - expected_ice / 0.25).abs() < 5e-9);
                    assert_eq!(Frost::select_frost_branch(60., 0., 60., depth), 3.);
                }
            }
        }
    }

    #[test]
    fn palouse_bottom_freezing_advances_below_the_shallow_surface_opening() {
        // Archive 1341, OFE 1, 2009/345 hour 20. Forest FRZNG starts
        // at cell 3 despite the 0.081593 mm of open soil in cell 1.
        let mut cells = vec![
            FrostFineLayerState {
                layer_index: 1,
                fine_layer_thickness_m: 0.01,
                ..Default::default()
            };
            10
        ];
        for (i, (flag, frozen, ice, liquid)) in [
            (3., 0.009918407, 0.0028739641, 0.28976136),
            (1., 0.01, 0.0028855726, 0.2659955),
            (2., 0.008635849, 0.002472667, 0.2863261),
        ]
        .into_iter()
        .enumerate()
        {
            cells[i].fgfrst = flag;
            cells[i].slfsd_m = frozen;
            cells[i].slsic_m = ice;
            cells[i].slsw_theta = liquid;
            cells[i].bottom_depth_m = (i + 1) as f32 * 0.01;
        }
        let layer = FrostLayerWaterState {
            fine_layer_count: 10,
            ..thaw_test_layer()
        };
        Frost::freeze_fine_front_with_resistance_feedback(
            &mut cells,
            &mut [FrostLayerExchangeState::default()],
            &[layer],
            1.,
            -8.17422,
            9.974612,
            0.,
            0.023,
            0.038627446,
            0.05,
            &mut 0.,
            1.,
            &mut 0.,
        );
        assert_eq!(cells[0].slfsd_m, 0.009918407);
        assert_eq!(cells[0].slsic_m, 0.0028739641);
        assert_eq!(cells[2].slfsd_m, 0.008650364);
        assert_eq!(cells[2].slsic_m, 0.0024768233);
    }

    #[test]
    fn freezing_restart_selects_the_native_front() {
        let limit = 0.001_f32;
        for (thdp, start) in [
            (limit.next_down(), 0.02),
            (limit, 0.02),
            (limit.next_up(), 0.),
        ] {
            let depth = FrostDepthSummary {
                thdp,
                tfrdp: 0.02,
                frdp: 0.06,
                tthawd: 0.04,
            };
            assert_eq!(Frost::freezing_front_depth(2., depth), start);
            assert_eq!(Frost::freezing_front_depth(1., depth), 0.06);
        }
    }

    #[test]
    fn partial_thaw_releases_only_the_exposed_share_of_frozen_zone_water() {
        for top in [true, false] {
            for (ice, flux, reserve, initial_held) in [
                (0.0025, 20., 0.0005, 0.001),
                (0.00001, 0.05, 0.000005, 0.),
                (0.0025, 0.000001, 0., 0.),
            ] {
                let mut cells = [FrostFineLayerState {
                    layer_index: 1,
                    fine_layer_thickness_m: 0.01,
                    slfsd_m: 0.01,
                    slsic_m: ice,
                    fgfrst: 1.,
                    ..Default::default()
                }];
                let mut exchange = [FrostLayerExchangeState {
                    frozen_m: 0.01,
                    nwfrzz_m: reserve,
                    ..Default::default()
                }];
                let mut held = initial_held;
                Frost::thaw_front(
                    &mut cells,
                    &mut exchange,
                    &[thaw_test_layer()],
                    0,
                    flux * 3600.,
                    top,
                    &mut held,
                );
                let c = &cells[0];
                let melt = flux * 3600. / 335e6;
                let fraction = melt / ice;
                let open = 0.01 - c.slfsd_m;
                assert!((open - 0.01 * fraction).abs() < 1e-9);
                assert!((c.slsic_m - (ice - melt)).abs() < 1e-9);
                assert_eq!(exchange[0].frozen_m, c.slfsd_m);
                assert!((exchange[0].nwfrzz_m - reserve * (1. - fraction)).abs() < 1e-9);
                assert!(c.slsw_theta <= 0.5);
                if open == 0. {
                    assert_eq!(held, ice * (flux * 3600. / (335e6 * ice)));
                }
                let after = c.slsic_m + c.slsw_theta * open + exchange[0].nwfrzz_m + held;
                assert!((after - (ice + reserve + initial_held)).abs() < 1e-9);
            }
        }
    }

    #[test]
    fn partial_thaw_is_continuous_across_one_millimetre() {
        // Bracket the former MLTTP and MLTBTM cutoff.
        // The middle pulse gives exactly 0.001 m in default REAL.
        for top in [true, false] {
            for energy in [33_800.5, 33_801.5, 33_802.5] {
                let mut cells = [FrostFineLayerState {
                    layer_index: 1,
                    fine_layer_thickness_m: 0.01,
                    slfsd_m: 0.01,
                    slsic_m: 0.001009,
                    fgfrst: 1.,
                    ..Default::default()
                }];
                let mut held = 0.;
                Frost::thaw_front(
                    &mut cells,
                    &mut [FrostLayerExchangeState::default()],
                    &[thaw_test_layer()],
                    0,
                    energy,
                    top,
                    &mut held,
                );
                let c = &cells[0];
                let melt = energy / 335e6;
                let expected = 0.01 * (1. - melt / 0.001009);
                assert!((c.slfsd_m - expected).abs() < 1e-9);
                assert!((c.slsic_m - (0.001009 - melt)).abs() < 1e-9);
                assert_eq!(c.fgfrst, if top { 3. } else { 2. });
                assert_eq!(held, 0.);
                let water = c.slsic_m + held + (0.01 - c.slfsd_m) * c.slsw_theta;
                assert!((water - 0.001009).abs() < 1e-9);
            }
        }
    }

    #[test]
    fn warm_start_thaws_the_first_ice_and_keeps_the_melt() {
        // Same ten-cell layer and pulse as Forest 20261213_frozen_receiver.
        let layers = [FrostLayerWaterState {
            layer_index: 1,
            fine_layer_count: 10,
            upper_limit_m: 0.1 * 0.5,
            dg_m: 0.1,
            fine_layer_thickness_m: 0.01,
            bulk_density_kg_m3: 1200.,
            ..Default::default()
        }];
        let stock = |cells: &[FrostFineLayerState]| {
            cells
                .iter()
                .map(|c| {
                    f64::from(c.slsic_m)
                        + f64::from(c.slsw_theta) * f64::from(Frost::fine_layer_unfrozen_depth_m(c))
                })
                .sum::<f64>()
        };
        for (thdp, opened) in [(0., 0), (0.02, 0), (0.05, 0), (0.02, 2), (0.05, 2)] {
            let mut cells: Vec<_> = (1..=10)
                .map(|i| FrostFineLayerState {
                    layer_index: 1,
                    fine_layer_thickness_m: 0.01,
                    bottom_depth_m: i as f32 * 0.01,
                    slfsd_m: 0.01,
                    slsic_m: 0.003921313,
                    slsw_theta: 0.096,
                    fgfrst: 1.,
                })
                .collect();
            for c in &mut cells[..opened] {
                c.slsw_theta = c.slsic_m / c.fine_layer_thickness_m;
                c.slsic_m = 0.;
                c.slfsd_m = 0.;
                c.fgfrst = 0.;
            }
            let residue = 0.003603648;
            let (working, r, _) = Frost::thaw_surface_heat_path(
                &cells,
                &layers,
                1.,
                FrostDepthSummary {
                    frdp: 0.15,
                    thdp,
                    ..Default::default()
                },
                0.,
                1.,
                residue,
                0.05,
            );
            assert_eq!(working, opened, "nominal thaw {thdp}");
            if opened == 0 {
                assert_eq!(r, residue / 0.05 + 0.005 / 1.75);
            }
            let before = stock(&cells);
            let mut pond = 0.;
            Frost::thaw_fine_top_with_resistance_feedback(
                &mut cells,
                &mut [FrostLayerExchangeState::default()],
                &layers,
                0.41815466,
                0.,
                1.,
                residue,
                0.05,
                1.,
                &mut pond,
            );
            assert!(cells[opened].slsic_m < 0.003921313);
            assert_eq!(cells[opened + 1].slsic_m, 0.003921313);
            assert!((stock(&cells) + f64::from(pond) - before).abs() < 1e-9);
            if opened == 0 {
                let released = cells[0].slsw_theta * (0.01 - cells[0].slfsd_m);
                assert!((released - 0.00005997059).abs() < 1e-9);
                assert_eq!(cells[0].slsic_m, 0.0038613428);
            }
            assert_eq!(pond, 0.);
        }
    }

    #[test]
    fn initial_thaw_resistance_includes_unfrozen_thickness_in_the_working_cell() {
        // P143, 1986/021 hour 16: the first cell is thawed and the second
        // contains 4.436 mm of ice-bearing soil at its top.
        let layer = FrostLayerWaterState {
            dg_m: 0.1,
            fine_layer_count: 10,
            bulk_density_kg_m3: 1300.,
            ..Default::default()
        };
        let mut cells = vec![
            FrostFineLayerState {
                layer_index: 1,
                fine_layer_thickness_m: 0.01,
                slsw_theta: 0.32,
                ..Default::default()
            };
            10
        ];
        cells[1].fgfrst = 2.;
        cells[1].slfsd_m = 0.004435734;
        cells[1].slsic_m = 0.001006759;
        let k = Frost::unfrozen_soil_conductivity_w_m_k(0.32, 1300., 1.);
        for (residual_ice, expected_path) in [(0., 0.02 - cells[1].slfsd_m), (0.00001, 0.01)] {
            // MLTTP steps back if the preceding cell still contains ice.
            cells[0].slsic_m = residual_ice;
            let (_, resistance, _) = Frost::thaw_surface_heat_path(
                &cells,
                std::slice::from_ref(&layer),
                1.,
                Frost::derived_frost_depths_from_fine_state(&cells),
                0.,
                1.,
                0.,
                1.,
            );
            assert!((resistance * k - expected_path).abs() < 1e-8);
        }
    }

    #[test]
    fn skid_thaw_reaches_the_open_part_of_the_last_cell() {
        // Forest MLTTP on Grand Lake skid sandy loam, 2021/098 hour 15.
        // The search backs up from cell 30 to the already clear cell 29.
        let upper = FrostLayerWaterState {
            dg_m: 0.1,
            fine_layer_count: 10,
            bulk_density_kg_m3: 1192.59998,
            thetdr: 5.57047464e-2,
            upper_limit_m: 4.77874838e-2,
            ..Default::default()
        };
        let layers = [
            upper.clone(),
            upper,
            FrostLayerWaterState {
                dg_m: 0.2,
                fine_layer_count: 10,
                bulk_density_kg_m3: 1194.04004,
                thetdr: 5.48486374e-2,
                upper_limit_m: 9.56822857e-2,
                ..Default::default()
            },
        ];
        let theta = [
            6.05171658E-02,
            6.30823821E-02,
            6.76111281E-02,
            7.38677382E-02,
            8.22755247E-02,
            9.26704183E-02,
            0.104031622,
            0.115509547,
            0.126195312,
            0.134768918,
            0.141142979,
            0.147111386,
            0.161214888,
            0.166848794,
            0.169849709,
            0.171581373,
            0.172542319,
            0.172294050,
            0.171870738,
            0.171169847,
            0.169842988,
            0.161575839,
            0.144116625,
            0.135838315,
            0.125807315,
            0.116585024,
            0.108148381,
            0.103401668,
            0.101688050,
            0.100927949,
        ];
        let mut cells: Vec<_> = theta
            .into_iter()
            .enumerate()
            .map(|(i, slsw_theta)| {
                let layer = i / 10;
                FrostFineLayerState {
                    layer_index: layer + 1,
                    fine_layer_thickness_m: layers[layer].dg_m / 10.,
                    slsw_theta,
                    ..Default::default()
                }
            })
            .collect();
        cells[29].fgfrst = 3.;
        cells[29].slfsd_m = 1.80048235e-2;
        cells[29].slsic_m = 1.54351455e-3;
        let mut exchange = vec![FrostLayerExchangeState::default(); 3];
        exchange[2].nwfrzz_m = 2.73675338e-4;
        exchange[2].frozen_m = cells[29].slfsd_m;
        let mut pond = 0.;
        let stock = |cell: &FrostFineLayerState, e: &FrostLayerExchangeState| {
            cell.slsic_m
                + cell.slsw_theta * (cell.fine_layer_thickness_m - cell.slfsd_m)
                + e.nwfrzz_m
        };
        let initial = stock(&cells[29], &exchange[2]);
        Frost::thaw_fine_top_with_resistance_feedback(
            &mut cells,
            &mut exchange,
            &layers,
            19.1605225,
            0.,
            1.,
            2.37933104e-3,
            0.05,
            1.,
            &mut pond,
        );
        // The thawed 1.995 mm adds resistance before the remaining 3599 s.
        assert_eq!(cells[29].slsic_m, 1.14766776e-3);
        assert_eq!(cells[29].slfsd_m, 1.33873411e-2);
        assert_eq!(cells[29].slsw_theta, 0.100927956);
        assert_eq!(pond, 0.);
        assert!((stock(&cells[29], &exchange[2]) - initial).abs() <= f32::EPSILON * initial);
    }

    #[test]
    fn surface_thaw_spends_one_second_visiting_an_ice_free_starting_cell() {
        // P143 on 1995/012: LOCATE rounds the 60 mm boundary into cell 6.
        let layer = FrostLayerWaterState {
            fine_layer_count: 10,
            bulk_density_kg_m3: 1300.,
            ..thaw_test_layer()
        };
        let mut cells = vec![
            FrostFineLayerState {
                layer_index: 1,
                fine_layer_thickness_m: 0.01,
                slsw_theta: 0.3,
                ..Default::default()
            };
            10
        ];
        cells[6].fgfrst = 1.;
        cells[6].slfsd_m = 0.01;
        cells[6].slsic_m = 0.0027;
        let k = Frost::unfrozen_soil_conductivity_w_m_k(0.3, 1300., 1.);
        let temp = 10. * (0.06 / k);
        let mut ponded = 0.;
        Frost::thaw_fine_top_with_resistance_feedback(
            &mut cells,
            &mut [FrostLayerExchangeState::default()],
            &[layer],
            temp,
            0.,
            1.,
            0.,
            1.,
            1.,
            &mut ponded,
        );
        let expected_ice = 0.0027 - 10. * 3599. / FROST_RUNTIME_LATENT_HEAT_WATER_J_M3;
        assert!((cells[6].slsic_m - expected_ice).abs() < 1e-9);
    }

    #[test]
    fn top_thaw_reports_whether_it_traversed_the_cleared_profile() {
        // Fractious Injustice, 2009/353. P22 finishes early at hour 3.
        // P144 consumes the entire hour at 22 and leaves the exit to MLTBTM.
        let layer = FrostLayerWaterState {
            fine_layer_count: 10,
            fine_layer_thickness_m: 0.01,
            bulk_density_kg_m3: 1200.,
            ..thaw_test_layer()
        };
        for (depth, ice, theta, flux, pond, through) in [
            (
                4.44862060e-4,
                1.43705793e-5,
                0.179504439,
                1.73136783,
                7.97452522e-4,
                true,
            ),
            (
                1.25098298e-3,
                3.85571475e-5,
                0.122558661,
                2.66315556,
                1.10338919e-3,
                false,
            ),
        ] {
            let mut fine = [FrostFineLayerState {
                layer_index: 1,
                bottom_depth_m: 0.01,
                fine_layer_thickness_m: 0.01,
                fgfrst: 2.,
                slfsd_m: depth,
                slsic_m: ice,
                slsw_theta: theta,
            }];
            let mut held = pond;
            let completed = Frost::thaw_fine_top_with_resistance_feedback(
                &mut fine,
                &mut [FrostLayerExchangeState::default()],
                std::slice::from_ref(&layer),
                flux * 0.005 / 1.75,
                0.,
                1.,
                0.,
                1.,
                1.,
                &mut held,
            );
            assert_eq!(completed, through);
            assert_eq!(held, 0.);
            assert_eq!(fine[0].active_front(), !through);
            let water = theta * (0.01 - depth) + ice + pond;
            let remaining = (ice - flux * 3600. / 335e6).max(0.);
            assert!((fine[0].slsic_m - remaining).abs() < 1e-9);
            let liquid = fine[0].slsw_theta * (0.01 - fine[0].slfsd_m);
            assert!((liquid + remaining - water).abs() < 1e-9);
        }
    }

    #[test]
    fn p144_bottom_thaw_after_surface_clear_returns_pond_without_spending_reserve() {
        // Forest MLTBTM, P144 2009/353 hour 22, just after MLTTP.
        let layer = FrostLayerWaterState {
            dg_m: 0.1,
            thetdr: 0.134,
            upper_limit_m: (0.520894170 - 0.134) * 0.1,
            fine_layer_count: 10,
            fine_layer_thickness_m: 0.01,
            ..Default::default()
        };
        for (initial, theta, remainder) in [
            (0.00110338919, 0.221421406, 0.),
            (0.005, 0.520894170, 0.000901883235),
            (0., 0.111082487, 0.),
        ] {
            let mut ponded = initial;
            let mut bottom = 0.;
            let mut fine = [FrostFineLayerState {
                layer_index: 1,
                bottom_depth_m: 0.01,
                fine_layer_thickness_m: 0.01,
                slsw_theta: 0.111082487,
                ..Default::default()
            }];
            let mut exchange = [FrostLayerExchangeState {
                nwfrzz_m: 1.05734536e-4,
                frozen_m: 1.95834343e-3,
                ..Default::default()
            }];
            let before = fine[0].slsw_theta * 0.01 + ponded;
            Frost::thaw_fine_bottom_with_resistance_feedback(
                &mut fine,
                &mut exchange,
                std::slice::from_ref(&layer),
                FrostSeasonalTemperatureCurve {
                    annual_mean_c: 0.,
                    amplitude_c: 0.,
                    phase_shift_days: 0.,
                },
                353.,
                1.,
                6.24087811,
                None,
                &mut bottom,
                &mut ponded,
            );
            let surface = &fine[0];
            assert_eq!(exchange[0].nwfrzz_m, 1.05734536e-4);
            assert_eq!(exchange[0].frozen_m, 1.95834343e-3);
            assert_eq!((surface.slfsd_m, surface.slsic_m, bottom), (0., 0., 0.));
            assert_eq!(surface.slsw_theta, theta);
            assert_eq!(ponded, remainder);
            assert!((before - (surface.slsw_theta * 0.01 + ponded)).abs() < 1e-9);
        }
    }

    #[test]
    fn bottom_thaw_returns_surface_pond_when_the_last_ice_melts() {
        let thickness = 0.01;
        let ice = 0.0001;
        let frozen_thickness = 0.002;
        let initial_pond = 0.00022115337;
        let mut ponded = initial_pond;
        let mut bottom_water = 0.;
        let mut cells = [FrostFineLayerState {
            layer_index: 1,
            fine_layer_thickness_m: thickness,
            bottom_depth_m: thickness,
            fgfrst: 2.,
            slfsd_m: frozen_thickness,
            slsic_m: ice,
            slsw_theta: 0.2,
            ..Default::default()
        }];
        Frost::thaw_fine_bottom_with_resistance_feedback(
            &mut cells,
            &mut [FrostLayerExchangeState::default()],
            &[thaw_test_layer()],
            FrostSeasonalTemperatureCurve {
                annual_mean_c: 0.,
                amplitude_c: 0.,
                phase_shift_days: 0.,
            },
            6.,
            1.,
            ice * FROST_RUNTIME_LATENT_HEAT_WATER_J_M3 / FROST_RUNTIME_SECONDS_PER_HOUR,
            None,
            &mut bottom_water,
            &mut ponded,
        );
        let expected = 0.2 * (thickness - frozen_thickness) + ice + initial_pond;
        assert!(!cells[0].active_front());
        assert_eq!(ponded, 0.);
        assert!((cells[0].slsw_theta * thickness - expected).abs() < 1e-9);
    }

    #[test]
    fn retiring_frozen_zone_liquid_survives_an_unchanged_exchange() {
        for (frozen, reserve) in [(0.000543284, 0.000054328), (0.0014, 0.00014), (0., 0.0001)] {
            let mut cells = [0., frozen].map(|thickness| FrostFineLayerState {
                fine_layer_thickness_m: 0.01,
                slfsd_m: thickness,
                slsic_m: 0.25 * thickness,
                slsw_theta: 0.25,
                ..Default::default()
            });
            let mut water = [FrostLayerWaterState {
                dg_m: 0.02,
                fine_layer_count: 2,
                thetdr: 0.1,
                ..Default::default()
            }];
            let mut exchange = [FrostLayerExchangeState {
                nwfrzz_m: reserve,
                ..Default::default()
            }];
            let open = 0.02 - frozen;
            for _ in 0..2 {
                Frost::aggregate_active_layers_from_fine_state(
                    &mut cells,
                    &mut exchange,
                    &mut water,
                );
                assert!((exchange[0].soil_water_m - (0.25 * open + reserve)).abs() < 1e-9);
                assert!((exchange[0].st_m - (0.15 * open + reserve)).abs() < 1e-9);
                let retained = if frozen < 0.001 { 0. } else { reserve };
                assert_eq!(exchange[0].nwfrzz_m, retained);
                for cell in &cells {
                    assert!((cell.slsw_theta - (0.25 + (reserve - retained) / open)).abs() < 1e-7);
                }
                Frost::ingress_layer(&mut cells, &mut exchange[0], &water[0]);
            }
        }
    }

    #[test]
    fn grand_lake_frozen_zone_refreezing_is_energy_limited() {
        let mut cell = FrostFineLayerState {
            slsic_m: 0.00156662625,
            slfsd_m: 0.01,
            ..Default::default()
        };
        let mut exchange = FrostLayerExchangeState {
            nwfrzz_m: 0.0101016723,
            frozen_m: 0.0981653109,
            ..Default::default()
        };
        let layer = FrostLayerWaterState {
            dg_m: 0.1,
            upper_limit_m: 0.047787484,
            ..Default::default()
        };
        let used = Frost::refreeze_cell(
            &mut cell,
            &mut exchange,
            &layer,
            -5.69920731,
            0.,
            1301.30615,
        );
        assert_eq!(used, 1301.30615);
        assert!((cell.slsic_m - 0.00158876483).abs() < 1e-9);
        assert!((exchange.nwfrzz_m - 0.0100795338).abs() < 1e-9);
        assert_eq!(exchange.frozen_m, 0.0981653109);
    }

    #[test]
    fn advancing_front_refreezes_reserve_in_the_next_frozen_cell() {
        let mut cells = [
            FrostFineLayerState {
                layer_index: 1,
                bottom_depth_m: 0.01,
                fine_layer_thickness_m: 0.01,
                slsw_theta: 0.2,
                slfsd_m: 0.0099,
                fgfrst: 2.,
                slsic_m: 0.002,
                ..Default::default()
            },
            FrostFineLayerState {
                layer_index: 1,
                bottom_depth_m: 0.02,
                fine_layer_thickness_m: 0.01,
                slfsd_m: 0.01,
                fgfrst: 1.,
                slsic_m: 0.002,
                ..Default::default()
            },
        ];
        let mut exchange = [FrostLayerExchangeState {
            nwfrzz_m: 0.001,
            frozen_m: 0.0199,
            ..Default::default()
        }];
        let layer = FrostLayerWaterState {
            layer_index: 1,
            fine_layer_count: 2,
            dg_m: 0.02,
            upper_limit_m: 0.008,
            ..Default::default()
        };
        Frost::freeze_fine_front_with_resistance_feedback(
            &mut cells,
            &mut exchange,
            &[layer],
            2.,
            -1.,
            0.,
            0.,
            1.,
            0.,
            1.,
            &mut 0.,
            1.,
            &mut 0.,
        );
        let share = 0.001 / 0.0199 * 0.01;
        assert!((exchange[0].nwfrzz_m - (0.001 - share)).abs() < 1e-9);
        assert!((cells[1].slsic_m - (0.002 + share)).abs() < 1e-9);
    }

    #[test]
    fn thin_unfrozen_cells_exchange_liquid_with_the_water_balance() {
        // FRWATC: total liquid includes water below the dry point; ST excludes it.
        for (open, delta, field_capacity) in [
            (0.0011, 0., 0.30),
            (0.0009, 0., 0.30),
            (0.0009, -0.00005, 0.30),
            (0.0009, -0.00005, 0.22),
            (0.0009, 0.00005, 0.30),
            (0., 0., 0.30),
        ] {
            let mut fine = vec![
                FrostFineLayerState {
                    fine_layer_thickness_m: 0.01,
                    slfsd_m: 0.01,
                    slsic_m: 0.0025,
                    slsw_theta: 0.25,
                    ..Default::default()
                };
                10
            ];
            fine[9].slfsd_m -= open;
            fine[9].slsic_m -= 0.25 * open;
            let mut layers = [FrostLayerWaterState {
                dg_m: 0.1,
                fine_layer_count: 10,
                thetdr: 0.1,
                ..Default::default()
            }];
            layers[0].saxton.fc = field_capacity;
            let mut exchange = [FrostLayerExchangeState::default()];
            Frost::aggregate_active_layers_from_fine_state(&mut fine, &mut exchange, &mut layers);
            assert!((exchange[0].soil_water_m - open * 0.25).abs() < 1e-9);
            assert!((exchange[0].st_m - open * 0.15).abs() < 1e-9);
            exchange[0].st_m += delta;
            Frost::ingress_layer(&mut fine, &mut exchange[0], &layers[0]);
            Frost::aggregate_active_layers_from_fine_state(&mut fine, &mut exchange, &mut layers);
            assert!((exchange[0].soil_water_m - (open * 0.25 + delta)).abs() < 1e-9);
            assert!((exchange[0].st_m - (open * 0.15 + delta)).abs() < 1e-9);
        }
    }

    #[test]
    fn frost_exchange_preserves_small_daily_storage_changes() {
        // FRWATC day 116, layer 9. No flux occurs during the round trip.
        let mut layer = [FrostLayerWaterState {
            dg_m: 0.200000048,
            thetdr: 0.0810000002,
            fine_layer_count: 10,
            upper_limit_m: 0.09,
            ..Default::default()
        }];
        layer[0].saxton.fc = 0.46;
        let cells = vec![
            FrostFineLayerState {
                fine_layer_thickness_m: layer[0].dg_m / 10.,
                slsw_theta: 0.457634181,
                ..Default::default()
            };
            10
        ];
        for (delta, frozen, dry_first) in [
            (0., false, false),
            (3.14414501e-6, false, false),
            (5.43892384e-7, false, false),
            (-5.43892384e-7, false, false),
            (8e-8, false, false),
            (-8e-8, false, false),
            (8e-8, true, false),
            (-8e-8, true, false),
            (-5.43892384e-7, false, true),
        ] {
            let mut fine = cells.clone();
            let mut exchange = [FrostLayerExchangeState::default()];
            if frozen {
                fine[0].slfsd_m = 0.01;
                fine[0].slsic_m = 0.002;
                exchange[0].nwfrzz_m = 0.0001;
            }
            if dry_first {
                fine[0].slsw_theta = layer[0].thetdr;
            }
            Frost::aggregate_active_layers_from_fine_state(&mut fine, &mut exchange, &mut layer);
            let initial = exchange[0].st_m;
            let target = initial + delta;
            exchange[0].st_m = target;
            Frost::ingress_layer(&mut fine, &mut exchange[0], &layer[0]);
            Frost::aggregate_active_layers_from_fine_state(&mut fine, &mut exchange, &mut layer);
            let returned = exchange[0].st_m;
            assert!(
                (returned - target).abs() <= 3e-8,
                "{initial} -> {target} returned {returned}"
            );
            assert!(fine.iter().all(|cell| cell.slsw_theta >= layer[0].thetdr));
            if frozen {
                assert_eq!(fine[0].slsic_m, 0.002);
                assert!((exchange[0].nwfrzz_m - 0.0001 - (target - initial)).abs() < 1e-9);
            }
        }
    }

    #[test]
    fn freezing_recomputes_resistance_at_the_first_cell_boundary() {
        // Forest 20261212_freezing_path. The initial half-cell minimum
        // and dry surface term no longer apply at the 10 mm interface.
        for (depth, theta, temp, lower, marker, branch, expected_mm) in [
            (0., 0.096, -0.8218191, 7.6635213, 0., 1., 14.18454),
            (
                0.002531686,
                0.12023791,
                -0.43494138,
                7.602699,
                0.,
                1.,
                12.585406,
            ),
            (0.005, 0.12023791, -0.43494138, 7.602699, 0., 1., 13.754686),
            (
                0.,
                0.096,
                -0.39429393,
                12.198216,
                3.244711e-7,
                1.,
                11.843378,
            ),
            (0., 0.12, -0.5, 7., 0., 2., 12.835821),
        ] {
            let mut cells: Vec<_> = (1..=10)
                .map(|i| FrostFineLayerState {
                    bottom_depth_m: i as f32 * 0.01,
                    layer_index: 1,
                    fine_layer_thickness_m: 0.01,
                    slsw_theta: theta,
                    ..Default::default()
                })
                .collect();
            cells[0].slfsd_m = depth;
            cells[0].slsic_m = depth * theta + marker;
            if cells[0].slsic_m > 0. {
                cells[0].fgfrst = 2.;
            }
            if branch == 2. {
                // A new front advances above a separate buried frozen cell.
                cells[6].fgfrst = 1.;
                cells[6].slfsd_m = 0.01;
                cells[6].slsic_m = theta * 0.01;
            }
            let layer = FrostLayerWaterState {
                layer_index: 1,
                fine_layer_count: 10,
                dg_m: 0.1,
                fine_layer_thickness_m: 0.01,
                bulk_density_kg_m3: 1200.,
                thetdr: 0.096,
                ..Default::default()
            };
            Frost::freeze_fine_front_with_resistance_feedback(
                &mut cells,
                &mut [FrostLayerExchangeState::default()],
                &[layer],
                branch,
                temp,
                lower,
                0.,
                1.,
                0.,
                0.05,
                &mut 0.,
                1.,
                &mut 0.,
            );
            let end: f32 = cells[..2].iter().map(|c| c.slfsd_m).sum();
            let ice: f32 = cells[..2].iter().map(|c| c.slsic_m).sum();
            assert!((end * 1000. - expected_mm).abs() < 0.00002, "{end}");
            assert!((ice - marker - theta * end).abs() < 3e-9);
        }
    }

    #[test]
    fn frozen_path_splits_at_tillage_depth_and_counts_cover_once() {
        // A 210 mm front spans 200 mm tilled and 10 mm untilled soil.
        let (resistance, length, _) =
            Frost::frost_surface_heat_path(0.21, 0.02, 0.2, 0.003, 0.05, true, 0.005);
        let expected = 0.02 / 0.2 + 0.003 / 0.05 + 0.2 / 1.75 + 0.01 / 2.1;
        assert!((resistance - expected).abs() < 5e-8);
        assert!((length - 0.233).abs() < 5e-8);
    }

    #[test]
    fn freeze_front_uses_only_available_cooling_near_a_cell_boundary() {
        // Forest FRZNG work package 20261211_freeze_front_energy.
        let layers = [FrostLayerWaterState::default()];
        let latent = FROST_RUNTIME_LATENT_HEAT_WATER_J_M3;
        for advance in [0.0009, 0.0011, 0.00195, 0.0022] {
            let mut cells = [FrostFineLayerState {
                layer_index: 1,
                fine_layer_thickness_m: 0.01,
                fgfrst: 2.,
                slfsd_m: 0.008,
                slsic_m: 0.002,
                slsw_theta: 0.25,
                ..Default::default()
            }];
            let energy = advance * 0.25 * latent;
            for hour in [1., 2.] {
                let prior_ice = cells[0].slsic_m;
                let (remaining, _) =
                    Frost::freeze_fine_front_step(&mut cells, &layers, energy, &mut 0.);
                let depth = (0.008 + hour * advance).min(0.01);
                let ice = cells[0].slsic_m;
                assert!((cells[0].slfsd_m - depth).abs() < 2e-8);
                assert_eq!(cells[0].fgfrst, if depth == 0.01 { 1. } else { 2. });
                assert!((ice - depth * 0.25).abs() < 5e-10);
                assert!(remaining >= 0.);
                assert!(((ice - prior_ice) * latent - (energy - remaining)).abs() < 0.2);
            }
        }
    }

    #[test]
    fn thaw_returns_held_water_to_the_whole_open_cell() {
        // Forest's two-hour surface control, also mirrored at the bottom.
        for held_at_top in [true, false] {
            let mut cell = [FrostFineLayerState {
                layer_index: 1,
                fine_layer_thickness_m: 0.01,
                fgfrst: 1.,
                slfsd_m: 0.01,
                slsic_m: 0.0025,
                slsw_theta: 0.25,
                ..Default::default()
            }];
            let mut exchange = [FrostLayerExchangeState::default()];
            // Start with more boundary water than the first opening can hold.
            let initial = 0.0002;
            let mut held = initial;
            let mut opposite = 0.;
            for (same_face, flux) in [(true, 8.), (false, 35.), (true, 60.)] {
                Frost::thaw_front(
                    &mut cell,
                    &mut exchange,
                    &[thaw_test_layer()],
                    0,
                    flux * 3600.,
                    same_face == held_at_top,
                    if same_face { &mut held } else { &mut opposite },
                );
                let c = &cell[0];
                let liquid = c.slsw_theta * (c.fine_layer_thickness_m - c.slfsd_m);
                assert!((liquid + c.slsic_m + held + opposite - (0.0025 + initial)).abs() < 1e-9);
                if flux == 60. {
                    assert_eq!(held, 0.);
                } else {
                    assert!(
                        (held - (initial - 8. * 3600. / FROST_RUNTIME_LATENT_HEAT_WATER_J_M3))
                            .abs()
                            < 1e-9
                    );
                }
            }
        }
    }

    #[test]
    fn p116_partial_surface_thaw_matches_the_native_remaining_ice() {
        let mut cells = [FrostFineLayerState {
            layer_index: 1,
            fine_layer_thickness_m: 0.01,
            fgfrst: 3.,
            slfsd_m: 0.00657684123,
            slsic_m: 0.00195016712,
            slsw_theta: 0.296520293,
            ..Default::default()
        }];
        let mut ponded = 0.;
        Frost::thaw_front(
            &mut cells,
            &mut [FrostLayerExchangeState::default()],
            &[thaw_test_layer()],
            0,
            117_524.648,
            true,
            &mut ponded,
        );
        assert_eq!(cells[0].slsic_m, 0.00159934734);
        assert_eq!(cells[0].slfsd_m, 0.00539371883);
        assert_eq!(cells[0].slsw_theta, 0.296520293);
    }

    #[test]
    fn p121_partial_thaw_preserves_the_thickness_of_residual_ice() {
        let mut cells = [FrostFineLayerState {
            layer_index: 1,
            fine_layer_thickness_m: 0.01,
            fgfrst: 3.,
            slfsd_m: 0.00120074,
            slsic_m: 0.00018945054,
            slsw_theta: 0.339217,
            ..Default::default()
        }];
        let mut ponded = 0.;
        let (remaining, thawed) = Frost::thaw_front(
            &mut cells,
            &mut [FrostLayerExchangeState::default()],
            &[thaw_test_layer()],
            0,
            61_837.46,
            true,
            &mut ponded,
        );
        assert!(thawed);
        assert_eq!(remaining, 0.);
        let expected_depth = 0.00120074 * (4.861105e-6 / 0.00018945054);
        assert!((cells[0].slfsd_m - expected_depth).abs() < 1e-9);
        assert_eq!(cells[0].slsic_m, 4.861105e-6);
        assert_eq!(cells[0].fgfrst, 3.);
    }

    #[test]
    fn bottom_thaw_continues_past_an_empty_frost_flag() {
        // Conservation till rotation, year 1 day 129 hour 4. FRZNG returned
        // the second cell's ice to liquid at the dry point, leaving flag 2.
        let flux = 8.42457962;
        for trace in [0., 1e-9] {
            let mut cells = [
                FrostFineLayerState {
                    layer_index: 1,
                    fine_layer_thickness_m: 0.01,
                    bottom_depth_m: 0.01,
                    fgfrst: 1.,
                    slfsd_m: 0.01,
                    slsic_m: 0.00096,
                    slsw_theta: 0.096,
                },
                FrostFineLayerState {
                    layer_index: 1,
                    fine_layer_thickness_m: 0.01,
                    bottom_depth_m: 0.02,
                    fgfrst: 2.,
                    slfsd_m: 0.,
                    slsic_m: trace,
                    slsw_theta: 0.096,
                },
            ];
            let mut held = 0.;
            let mut ponded = 0.;
            Frost::thaw_fine_bottom_with_resistance_feedback(
                &mut cells,
                &mut [FrostLayerExchangeState::default()],
                &[FrostLayerWaterState {
                    dg_m: 0.1,
                    ..Default::default()
                }],
                FrostSeasonalTemperatureCurve {
                    annual_mean_c: 0.,
                    amplitude_c: 0.,
                    phase_shift_days: 0.,
                },
                129.,
                1.,
                flux,
                None,
                &mut held,
                &mut ponded,
            );
            assert!(!cells[1].active_front());
            // MLTBTM spends one second on cell 2. The remaining heat
            // opens less than 1 mm in cell 1.
            let melt = flux * 3599. / FROST_RUNTIME_LATENT_HEAT_WATER_J_M3;
            assert!((cells[0].slsic_m - (0.00096 - melt)).abs() < 1e-10);
            let opened = 0.01 - cells[0].slfsd_m;
            assert!((opened - melt / 0.096).abs() < 1e-9);
            let water = cells[0].slsic_m
                + cells[0].slsw_theta * opened
                + cells[1].slsw_theta * 0.01
                + held
                + ponded;
            assert!((water - (0.00192 + trace)).abs() < 3e-10);
        }
    }

    #[test]
    fn p30_partial_bottom_thaw_spends_the_remaining_hour() {
        let mut cells = [FrostFineLayerState {
            layer_index: 1,
            fine_layer_thickness_m: 0.01,
            slfsd_m: 0.0024084216,
            slsic_m: 0.00018228588,
            fgfrst: 2.,
            ..Default::default()
        }];
        let mut held = 0.;
        let (remaining, thawed) = Frost::thaw_front(
            &mut cells,
            &mut [FrostLayerExchangeState::default()],
            &[thaw_test_layer()],
            0,
            27_241.373,
            false,
            &mut held,
        );
        assert!(thawed);
        assert!(cells[0].slsic_m > 0.);
        assert_eq!(remaining, 0.);
    }

    #[test]
    fn day5_mixed_thaw_path() {
        let layer = FrostLayerWaterState {
            layer_index: 1,
            fine_layer_count: 10,
            upper_limit_m: 0.1 * 0.5,
            dg_m: 0.1,
            fine_layer_thickness_m: 0.01,
            bulk_density_kg_m3: 1200.,
            ..Default::default()
        };
        // Re-enter at the exact same mixed boundary. The original
        // day 5 case starts in cell 1. Also retain the path above cell 3.
        for (n, ice) in [
            (0, 0.259235233 * 0.00225696689),
            (0, 0.000537114625),
            (0, 0.00059),
            (1, 0.00032),
            (2, 0.00046),
        ] {
            let mut cells: Vec<_> = (1..=10)
                .map(|i| FrostFineLayerState {
                    bottom_depth_m: i as f32 * 0.01,
                    layer_index: 1,
                    fine_layer_thickness_m: 0.01,
                    ..Default::default()
                })
                .collect();
            for cell in &mut cells[..n] {
                cell.slsw_theta = 0.22;
            }
            cells[n].slsw_theta = 0.259235233;
            cells[n].slfsd_m = 0.00225696689;
            cells[n].slsic_m = ice;
            cells[n].fgfrst = 3.;
            cells[n + 1].slsw_theta = 0.254438132;
            cells[n + 1].slfsd_m = 0.01;
            cells[n + 1].slsic_m = 0.00231112028;
            cells[n + 1].fgfrst = 1.;
            let second = cells[n + 1].clone();
            let layers = std::slice::from_ref(&layer);
            let path = |cells: &[FrostFineLayerState]| {
                Frost::thaw_surface_heat_path(
                    cells,
                    layers,
                    1.,
                    Frost::derived_frost_depths_from_fine_state(cells),
                    0.,
                    1.,
                    0.00537146302,
                    0.05,
                )
                .1
            };
            // In the two-crossing case, first clear a fully frozen
            // surface cell and then visit the partly thawed second cell.
            let mut boundary = cells.clone();
            let first_seconds = if n == 1 {
                cells[0].fgfrst = 1.;
                cells[0].slfsd_m = 0.01;
                cells[0].slsic_m = 0.0001;
                boundary[0].slsw_theta = 0.0001 / 0.01;
                0.0001 * 335e6 * path(&cells) / 8.82621574
            } else {
                0.
            };
            let seconds = first_seconds + ice * 335e6 * path(&boundary) / 8.82621574;
            Frost::thaw_fine_top_with_resistance_feedback(
                &mut cells,
                &mut [FrostLayerExchangeState::default()],
                layers,
                8.82621574,
                0.,
                1.,
                0.00537146302,
                0.05,
                1.,
                &mut 0.,
            );
            let observed = cells[n + 1].slsic_m * 1000.;
            cells[n + 1] = second;
            let expected = 1000. * cells[n + 1].slsic_m
                - 8.82621574 / path(&cells) * (3600. - seconds) / 335000.;
            assert_eq!(cells[n].slsic_m, 0.);
            assert!((observed - expected).abs() < 2e-6);
        }
    }

    #[test]
    fn thaw_crossing_day79() {
        let mut cells: Vec<_> = (1..=10)
            .map(|i| FrostFineLayerState {
                bottom_depth_m: i as f32 * 0.01,
                layer_index: 1,
                fine_layer_thickness_m: 0.01,
                ..Default::default()
            })
            .collect();
        cells[0].slsw_theta = 0.131873339;
        cells[0].slsic_m = 0.000880677602;
        cells[1].slsw_theta = 0.152819306;
        cells[1].slfsd_m = 0.00506095961;
        cells[1].slsic_m = 0.000673222006;
        cells[1].fgfrst = 2.;
        let layer = FrostLayerWaterState {
            layer_index: 1,
            fine_layer_count: 10,
            upper_limit_m: 0.1 * 0.5,
            dg_m: 0.1,
            fine_layer_thickness_m: 0.01,
            bulk_density_kg_m3: 1200.,
            ..Default::default()
        };
        for (depth, flag, expected_mm) in [(0.01, 1., 0.14336183), (0.0095, 3., 0.14125936)] {
            let mut cells = cells.clone();
            cells[0].slfsd_m = depth;
            cells[0].fgfrst = flag;
            Frost::thaw_fine_top_with_resistance_feedback(
                &mut cells,
                &mut [FrostLayerExchangeState::default()],
                std::slice::from_ref(&layer),
                15.1642628,
                0.,
                1.,
                0.00541908201,
                0.05,
                1.,
                &mut 0.,
            );
            let ice_mm = cells[1].slsic_m * 1000.;
            // Day 79 hour 10. The independent series resistance and latent heat
            // calculation is in docs/work-packages/20261212_surface_thaw.
            assert_eq!(cells[0].slsic_m, 0.);
            assert!((ice_mm - expected_mm).abs() < 1e-5);
        }
    }

    #[test]
    fn surface_thaw_counts_the_full_cell_after_clearing_a_zero_thickness_front() {
        let cell = FrostFineLayerState {
            layer_index: 1,
            fine_layer_thickness_m: 0.01,
            fgfrst: 2.,
            slsic_m: 0.00001,
            ..Default::default()
        };
        let mut cells = [
            cell.clone(),
            FrostFineLayerState {
                slfsd_m: 0.01,
                slsic_m: 0.001,
                fgfrst: 1.,
                ..cell
            },
        ];
        // The marker melts in 335 s at 10 W/m². The next front lies
        // beneath 10 mm of thawed soil, including the released water.
        let temp = 10. * 0.005 / 1.75;
        let mut ponded = 0.;
        Frost::thaw_fine_top_with_resistance_feedback(
            &mut cells,
            &mut [FrostLayerExchangeState::default()],
            &[FrostLayerWaterState {
                bulk_density_kg_m3: 1300.,
                ..thaw_test_layer()
            }],
            temp,
            0.,
            1.,
            0.,
            1.,
            1.,
            &mut ponded,
        );
        assert_eq!(cells[0].slsic_m, 0.);
        let k = Frost::unfrozen_soil_conductivity_w_m_k(0.001, 1300., 1.);
        let expected =
            0.001 - temp * k / 0.01 * (3600. - 335.) / FROST_RUNTIME_LATENT_HEAT_WATER_J_M3;
        assert!((cells[1].slsic_m - expected).abs() < 1e-9);
    }

    #[test]
    fn p2_partial_thaw_keeps_the_heat_path_in_cell_eleven() {
        let mut cells = vec![
            FrostFineLayerState {
                fine_layer_thickness_m: 0.01,
                ..Default::default()
            };
            12
        ];
        cells[4].fgfrst = 3.;
        cells[4].slfsd_m = 0.0060492363;
        for cell in &mut cells[5..11] {
            cell.fgfrst = 1.;
            cell.slfsd_m = cell.fine_layer_thickness_m;
        }
        let layers = vec![
            FrostLayerWaterState {
                fine_layer_count: 10,
                dg_m: 0.1,
                ..Default::default()
            };
            2
        ];
        let front = Frost::derived_frost_depths_from_fine_state(&cells);
        assert_eq!(Frost::locate_heat_path_cell(&layers, front.frdp, false), 10);
    }

    #[test]
    fn p47_residual_ice_preserves_the_lower_frost_boundary() {
        let mut cells = [
            FrostFineLayerState {
                fine_layer_thickness_m: 0.01,
                bottom_depth_m: 0.01,
                fgfrst: 2.,
                slfsd_m: 0.0056738914,
                slsic_m: 0.001310817,
                ..Default::default()
            },
            FrostFineLayerState {
                fine_layer_thickness_m: 0.01,
                bottom_depth_m: 0.02,
                fgfrst: 2.,
                slsic_m: 0.000004349843,
                ..Default::default()
            },
        ];
        let depth = Frost::derived_frost_depths_from_fine_state(&cells);
        assert_eq!(depth.tfrdp, cells[0].slfsd_m);
        assert_eq!(depth.tthawd, 0.01);
        assert_eq!(depth.frdp, 0.01);

        cells[1].slsic_m = 0.;
        let depth = Frost::derived_frost_depths_from_fine_state(&cells);
        assert_eq!(depth.frdp, cells[0].slfsd_m);
        assert_eq!(depth.tthawd, 0.);
    }

    #[test]
    fn grand_lake_surface_marker_preserves_the_open_interval_after_dry_point_restoration() {
        // 1532, 2020/343 hour 3, inputs to Forest WATDST. Cells 7–24
        // contain the deeper front. The first two layers use 10 mm cells.
        let mut cells = Vec::new();
        for i in 1..=24 {
            let dz = if i <= 20 { 0.01 } else { 0.02 };
            let (fgfrst, slfsd_m) = match i {
                1..=6 => (0., 0.),
                7 => (3., 0.0084613692),
                _ => (1., dz),
            };
            cells.push(FrostFineLayerState {
                fine_layer_thickness_m: dz,
                bottom_depth_m: if i <= 20 {
                    i as f32 * dz
                } else {
                    0.2 + (i - 20) as f32 * dz
                },
                fgfrst,
                slfsd_m,
                ..Default::default()
            });
        }
        for (cell, ice) in cells[6..].iter_mut().zip([
            1.08162279e-3,
            1.67712034e-3,
            1.67712034e-3,
            1.68761867e-3,
            1.85130583e-3,
            1.72896474e-3,
            1.89949234e-3,
            1.72263477e-3,
            1.93384569e-3,
            1.93358387e-3,
            1.51775894e-3,
            2.10706191e-3,
            2.02278327e-3,
            1.97756430e-3,
            3.95840267e-3,
            3.95311927e-3,
            3.95689579e-3,
            1.33522192e-3,
        ]) {
            cell.slsic_m = ice;
        }
        let open = 0.07 - cells[6].slfsd_m;
        let plain = Frost::derived_frost_depths_from_fine_state(&cells);
        assert!((plain.thdp - open).abs() < 1e-8);
        assert_eq!(plain.tthawd, 0.);
        cells[0].fgfrst = 2.;
        for ice in [1.74622983e-10, 0.] {
            cells[0].slsic_m = ice;
            let depth = Frost::derived_frost_depths_from_fine_state(&cells);
            assert_eq!(depth.thdp, 0.);
            assert_eq!(depth.tfrdp, 0.);
            assert!((depth.tthawd - open).abs() < 1e-8);
            assert_eq!(depth.frdp, 0.28);
            // The incipient front adds no frozen thickness.
            assert!((depth.frdp - depth.tthawd - 0.21846135).abs() < 5e-8);
        }
    }

    #[test]
    fn incipient_surface_ice_caps_the_thawed_interval_above_deeper_frost() {
        // P143 on 2023/065. The top cell refreezes between hours 23 and 24.
        let mut cells = [
            FrostFineLayerState {
                fine_layer_thickness_m: 0.01,
                ..Default::default()
            },
            FrostFineLayerState {
                fine_layer_thickness_m: 0.01,
                bottom_depth_m: 0.02,
                fgfrst: 3.,
                slfsd_m: 0.00405,
                slsic_m: 0.00055,
                ..Default::default()
            },
        ];
        let before = Frost::derived_frost_depths_from_fine_state(&cells);
        assert!((before.thdp - 0.01595).abs() < 1e-8);
        assert!(!before.surface_frozen());

        cells[0].fgfrst = 2.;
        cells[0].slsic_m = 0.0000625;
        let after = Frost::derived_frost_depths_from_fine_state(&cells);
        assert!(after.surface_frozen());
        assert_eq!(after.thdp, 0.);
        assert_eq!(after.tfrdp, 0.);
        assert_eq!(after.tthawd, before.thdp);
        assert_eq!(after.frdp, before.frdp);
    }

    #[test]
    fn p130_freezing_remainder_stops_at_the_current_front() {
        let mut cells = [
            FrostFineLayerState {
                layer_index: 1,
                fine_layer_thickness_m: 0.01,
                slsw_theta: 0.51088554,
                slfsd_m: 0.008775706,
                slsic_m: 0.0024343329,
                fgfrst: 2.,
                ..Default::default()
            },
            FrostFineLayerState {
                layer_index: 1,
                fine_layer_thickness_m: 0.01,
                slsw_theta: 0.30236176,
                ..Default::default()
            },
        ];
        let remainder_j_m2 = 0.00013609114;
        let result = Frost::freeze_fine_front_step(
            &mut cells,
            &[FrostLayerWaterState::default()],
            remainder_j_m2,
            &mut 0.,
        );
        assert_eq!(cells[1].slsic_m, 0.);
        assert_eq!(cells[1].fgfrst, 0.);
        assert_eq!(result, (0., false));
    }

    #[test]
    fn one_mm_remaining_stays_partial_at_the_available_cooling() {
        let mut cells = [FrostFineLayerState {
            layer_index: 1,
            fine_layer_thickness_m: 0.01,
            slfsd_m: 0.003,
            slsw_theta: 0.2,
            slsic_m: 0.0006,
            fgfrst: 2.,
            ..Default::default()
        }];
        let mut bottom_water = 0.;
        Frost::freeze_fine_front_step(
            &mut cells,
            &[FrostLayerWaterState::default()],
            401_999.97,
            &mut bottom_water,
        );
        assert!((cells[0].slfsd_m - 0.009).abs() < 1e-9);
        assert!((cells[0].slsic_m - 0.0018).abs() < 5e-10);
        assert_eq!(cells[0].fgfrst, 2.);
    }

    #[test]
    fn refreezing_a_bottom_frozen_cell_advances_from_the_surface() {
        // P143, January 19, 2011. The surface thaws before evening refreezing.
        let cell = FrostFineLayerState {
            layer_index: 1,
            fine_layer_thickness_m: 0.01,
            slsw_theta: 0.35,
            slfsd_m: 0.0036,
            slsic_m: 0.00067,
            fgfrst: 3.,
            ..Default::default()
        };
        for (advance_m, expected_flag) in [(0.00034, 2.), (0.0064, 1.)] {
            let energy = FROST_RUNTIME_LATENT_HEAT_WATER_J_M3 * cell.slsw_theta * advance_m;
            let mut cells = [cell.clone()];
            let mut bottom_water = 0.;
            let (_, advanced) = Frost::freeze_fine_front_step(
                &mut cells,
                &[FrostLayerWaterState::default()],
                energy,
                &mut bottom_water,
            );
            assert!(advanced);
            assert_eq!(cells[0].fgfrst, expected_flag);
            assert!(Frost::derived_frost_depths_from_fine_state(&cells).surface_frozen());
        }
    }

    #[test]
    fn lower_heat_path_uses_full_endpoint_cells() {
        let mut layers = Vec::new();
        let mut cells = Vec::new();
        for index in 1..=7 {
            let dz = if index <= 2 { 0.1 } else { 0.2 };
            layers.push(FrostLayerWaterState {
                layer_index: index,
                fine_layer_count: 10,
                dg_m: dz,
                bulk_density_kg_m3: 1300.,
                ..Default::default()
            });
            cells.extend(vec![
                FrostFineLayerState {
                    layer_index: index,
                    fine_layer_thickness_m: dz / 10.,
                    slsw_theta: 0.25,
                    ..Default::default()
                };
                10
            ]);
        }
        let k = Frost::unfrozen_soil_conductivity_w_m_k(0.25, 1300., 1.);
        // FROSTN sums whole cells. LOCATE backs up at an ending boundary
        // within 1 mm. The last case runs past the 1.2 m profile bottom.
        for (front, included_depth) in [(0.005, 1.02), (0.0205, 1.), (0.1005, 1.), (0.4, 0.8)] {
            let actual = Frost::lower_front_unfrozen_conductivity_w_m_k(&cells, &layers, front, 1.);
            assert!((actual - k / included_depth).abs() < 2e-6, "front {front}");
        }
    }

    #[test]
    fn lower_heat_path_at_subtle_shipowner_frost_face() {
        let layers = [FrostLayerWaterState {
            layer_index: 1,
            fine_layer_count: 10,
            dg_m: 0.1,
            bulk_density_kg_m3: 1300.,
            ..Default::default()
        }];
        let mut cells = vec![
            FrostFineLayerState {
                layer_index: 1,
                fine_layer_thickness_m: 0.01,
                slsw_theta: 0.25,
                ..Default::default()
            };
            10
        ];
        let k = Frost::unfrozen_soil_conductivity_w_m_k(0.25, 1300., 1.);
        // Dec 10, 1995: cell 1 frozen at its bottom, cells 2 and 3 full.
        cells[0].fgfrst = 3.;
        cells[0].slfsd_m = 0.0058336174;
        cells[1].fgfrst = 1.;
        cells[1].slfsd_m = 0.01;
        for (flag, ice_depth, front, path) in [
            (1., 0.01, 0.03_f32.next_down(), 0.07),
            (1., 0.01, 0.03, 0.07),
            (2., 0.004, 0.024, 0.08),
            (3., 0.004, 0.03_f32.next_down(), 0.07),
        ] {
            cells[2].fgfrst = flag;
            cells[2].slfsd_m = ice_depth;
            let actual = Frost::lower_front_unfrozen_conductivity_w_m_k(&cells, &layers, front, 1.);
            assert!(
                (actual - k / path).abs() < 0.0001,
                "front {front}, flag {flag}"
            );
        }
    }

    #[test]
    fn lower_front_temperature_matches_forest_seasonal_phase() {
        // P143 on January 19, 2011 with the frost front at 5 mm.
        let curve = FrostSeasonalTemperatureCurve {
            annual_mean_c: 8.608333,
            amplitude_c: 10.125,
            phase_shift_days: 110.66612,
        };
        let temp = Frost::seasonal_lower_front_temperature_c(curve, 19., 0.005);
        let native =
            include_str!("../../docs/work-packages/20261213_sediment_precision/temperature.txt")
                .trim()
                .parse::<f32>()
                .unwrap();
        assert!((temp - native).abs() < 2e-6);
    }

    #[test]
    fn grand_lake_top_freezing_starts_below_full_cells() {
        // Forest 20261213_freeze_start/probe.for, P23 hour 24 on 2020/346
        // and 2021/77. Supply the measured cover resistance as snow alone.
        // The last case leaves 0.1 mm of unfrozen soil above the 110 mm face.
        for (face_mm, temp, lower, cover, reserve, expected_depth, expected_ice) in [
            (
                100.,
                -6.3750625,
                4.4757733,
                0.32305136,
                0.,
                0.0015557411,
                0.00020476262,
            ),
            (
                110.,
                -9.163457,
                0.,
                6.361625,
                0.01124917,
                0.005473805,
                0.0005440657,
            ),
            (
                109.9,
                -9.163457,
                0.,
                6.361625,
                0.01124917,
                0.009996873,
                0.0015665356,
            ),
        ] {
            let index = if face_mm == 110. { 11 } else { 10 };
            let layers = [1, 2, 3, 4].map(|layer_index| FrostLayerWaterState {
                layer_index,
                fine_layer_count: 10,
                dg_m: if layer_index <= 2 { 0.1 } else { 0.2 },
                thetdr: 0.055704746,
                upper_limit_m: 0.047787484,
                ..Default::default()
            });
            let mut cells: Vec<_> = (0..40)
                .map(|i| {
                    let layer = &layers[i / 10];
                    let thickness = layer.dg_m / 10.;
                    FrostFineLayerState {
                        layer_index: layer.layer_index,
                        fine_layer_thickness_m: thickness,
                        bottom_depth_m: if i < 20 {
                            (i + 1) as f32 * 0.01
                        } else {
                            0.2 + (i - 19) as f32 * 0.02
                        },
                        slfsd_m: thickness,
                        slsic_m: 0.0011455949,
                        slsw_theta: 0.114559494,
                        fgfrst: 1.,
                    }
                })
                .collect();
            cells[11].fgfrst = 3.;
            if face_mm == 100. {
                for cell in &mut cells[23..] {
                    cell.slfsd_m = 0.;
                    cell.slsic_m = 0.;
                    cell.fgfrst = 0.;
                }
                cells[10].fgfrst = 2.;
                cells[10].slfsd_m = 0.;
                cells[10].slsic_m = 0.000024570136;
                cells[10].slsw_theta = 0.11582421;
                cells[11].slfsd_m = 0.007779293;
                cells[11].slsic_m = 0.0009475774;
                cells[11].slsw_theta = 0.24938154;
            } else {
                if face_mm < 110. {
                    cells[10].fgfrst = 2.;
                    cells[10].slfsd_m = 0.0099;
                }
                cells[10].slsic_m = 0.0015512076;
                cells[10].slsw_theta = 0.15822646;
                cells[11].slfsd_m = 0.0054288693;
                cells[11].slsic_m = 0.00052873796;
                cells[11].slsw_theta = 0.3411036;
            }
            let depth = Frost::derived_frost_depths_from_fine_state(&cells);
            assert!((depth.tfrdp * 1000. - face_mm).abs() < 0.0001);
            if face_mm == 100. || face_mm == 110. {
                assert!(depth.tfrdp < face_mm / 1000.);
            }
            let mut exchange = layers
                .each_ref()
                .map(|_| FrostLayerExchangeState::default());
            exchange[1].nwfrzz_m = reserve;
            let before = cells.clone();
            Frost::freeze_fine_front_with_resistance_feedback(
                &mut cells,
                &mut exchange,
                &layers,
                2.,
                temp,
                lower,
                cover,
                1.,
                0.,
                1.,
                &mut 0.,
                1.,
                &mut 0.,
            );
            assert_eq!(exchange[1].nwfrzz_m, reserve);
            for (i, cell) in cells.iter().enumerate() {
                assert_eq!(cell.slsw_theta, before[i].slsw_theta);
                if i == index {
                    assert_eq!(cell.fgfrst, 2.);
                    assert!((cell.slfsd_m - expected_depth).abs() < 2e-9);
                    assert!((cell.slsic_m - expected_ice).abs() < 2e-10);
                } else {
                    assert_eq!(cell.fgfrst, before[i].fgfrst);
                    assert_eq!(cell.slfsd_m, before[i].slfsd_m);
                    assert_eq!(cell.slsic_m, before[i].slsic_m);
                }
            }
        }
    }

    #[test]
    fn pullman_bottom_freezing_spends_the_full_hour_in_cell_six() {
        // Forest FRZNG, P133 and P138 on 1986/039, hour 5. Supply DMFRSN
        // as the cover resistance and compare the native cell 6 outputs.
        let layer = FrostLayerWaterState {
            layer_index: 1,
            dg_m: 0.1,
            fine_layer_count: 10,
            thetdr: 0.134,
            ..Default::default()
        };
        for (temp, lower, cover, theta, ice, frozen, final_ice) in [
            (
                -5.51443195,
                3.83830690,
                0.0497560725,
                0.279872596,
                1.64122175e-5,
                2.55585555e-3,
                7.31726177e-4,
            ),
            (
                -5.43061256,
                3.79469061,
                0.0486374609,
                0.277579218,
                3.56881865e-5,
                2.57612043e-3,
                7.50765670e-4,
            ),
        ] {
            let mut cells = vec![
                FrostFineLayerState {
                    layer_index: 1,
                    fine_layer_thickness_m: 0.01,
                    slsw_theta: 0.28,
                    ..Default::default()
                };
                10
            ];
            for (i, cell) in cells.iter_mut().enumerate() {
                cell.bottom_depth_m = (i + 1) as f32 * 0.01;
                if i < 5 {
                    cell.fgfrst = 1.;
                    cell.slfsd_m = 0.01;
                    cell.slsic_m = 0.0028;
                }
            }
            cells[5].fgfrst = 2.;
            cells[5].slsw_theta = theta;
            cells[5].slsic_m = ice;
            let depth = Frost::derived_frost_depths_from_fine_state(&cells);
            assert!(depth.frdp < 0.05);
            Frost::freeze_fine_front_with_resistance_feedback(
                &mut cells,
                &mut [FrostLayerExchangeState::default()],
                std::slice::from_ref(&layer),
                1.,
                temp,
                lower,
                cover,
                1.,
                0.,
                1.,
                &mut 0.,
                1.,
                &mut 0.,
            );
            assert_eq!(cells[5].slfsd_m, frozen);
            assert_eq!(cells[5].slsic_m, final_ice);
            assert_eq!(cells[5].slsw_theta, theta);
            for cell in &cells[..5] {
                assert_eq!(cell.slsw_theta, 0.28);
                assert_eq!(cell.slsic_m, 0.0028);
                assert_eq!(cell.slfsd_m, 0.01);
            }
        }
    }

    #[test]
    fn freezing_preserves_a_fully_frozen_profile() {
        // P143, 1986/042 hour 3: LOCATE selects the tenth frozen 10 mm cell.
        let layer = FrostLayerWaterState {
            layer_index: 1,
            dg_m: 0.1,
            fine_layer_count: 10,
            thetdr: 0.12987293,
            ..Default::default()
        };
        let cell = FrostFineLayerState {
            layer_index: 1,
            fine_layer_thickness_m: 0.01,
            slfsd_m: 0.01,
            bottom_depth_m: 0.1,
            slsic_m: 0.0024148987,
            slsw_theta: 0.23316997,
            fgfrst: 1.,
        };
        for (branch, temperature) in [(1., -1.), (1., 1.), (2., -1.)] {
            let mut cells = vec![cell.clone(); 10];
            let mut bottom_water = 0.;
            let mut ponded = 0.;
            Frost::freeze_fine_front_with_resistance_feedback(
                &mut cells,
                &mut [FrostLayerExchangeState::default()],
                std::slice::from_ref(&layer),
                branch,
                temperature,
                0.,
                0.,
                1.,
                0.,
                1.,
                &mut bottom_water,
                1.,
                &mut ponded,
            );
            assert!(cells.iter().all(|c| c.slsw_theta == cell.slsw_theta));
            assert!(
                cells
                    .iter()
                    .all(|c| c.slsic_m == cell.slsic_m && c.slfsd_m == cell.slfsd_m)
            );
        }
    }

    #[test]
    fn refreezing_pond_for_the_entire_hour_preserves_the_thawed_surface() {
        // Regional tile P2, 2017/15 hour 24. FRZNG uses all 3600 s
        // freezing water in WATPDG. Even a tiny extra step flips flag 3.
        let mut cells = [FrostFineLayerState {
            layer_index: 1,
            fine_layer_thickness_m: 0.01,
            bottom_depth_m: 0.01,
            slfsd_m: 0.00787321199,
            slsic_m: 0.00225060363,
            slsw_theta: 0.489912391,
            fgfrst: 3.,
        }];
        let mut ponded = 0.000523979892;
        let before = ponded + cells[0].slsic_m;
        Frost::freeze_fine_front_with_resistance_feedback(
            &mut cells,
            &mut [FrostLayerExchangeState::default()],
            &[thaw_test_layer()],
            2.,
            -4.70830870,
            6.52077150,
            0.,
            1.,
            0.301902443 * 0.05,
            0.05,
            &mut 0.,
            1.,
            &mut ponded,
        );
        assert_eq!(cells[0].fgfrst, 3.);
        assert_eq!(cells[0].slfsd_m, 0.00787321199);
        assert_eq!(cells[0].slsic_m, 0.00241508335);
        assert_eq!(ponded, 0.000359500060);
        assert!((ponded + cells[0].slsic_m - before).abs() < 1e-9);
    }

    #[test]
    fn ponded_water_refreezes_through_surface_residue() {
        // Forest P143, 1994/365 hour 16. A 6.90 mm residue layer covers frozen soil.
        let initial_pond = 0.00045586625;
        for (residue_depth, expected_pond) in [(0.006899558, 0.00028736825), (0.001, 0.)] {
            let mut ponded = initial_pond;
            let mut cells = [FrostFineLayerState {
                layer_index: 1,
                fine_layer_thickness_m: 0.01,
                slfsd_m: 0.01,
                slsic_m: 0.0022492523,
                fgfrst: 1.,
                ..Default::default()
            }];
            let initial_ice = cells[0].slsic_m;
            let mut bottom_water = 0.;
            Frost::freeze_fine_front_with_resistance_feedback(
                &mut cells,
                &mut [FrostLayerExchangeState::default()],
                &[FrostLayerWaterState {
                    fine_layer_count: 1,
                    dg_m: 0.01,
                    ..Default::default()
                }],
                1.,
                -2.2532547,
                0.,
                0.,
                1.,
                residue_depth,
                0.05,
                &mut bottom_water,
                1.,
                &mut ponded,
            );
            assert!((ponded - expected_pond).abs() < 1e-9);
            assert!((cells[0].slsic_m - initial_ice - (initial_pond - ponded)).abs() < 1e-9);
        }
    }

    #[test]
    fn top_freezing_stops_only_when_net_heat_is_positive() {
        // FRZNG branch 2 on P143: a thawed surface over a frozen layer.
        let surface = FrostFineLayerState {
            layer_index: 1,
            fine_layer_thickness_m: 0.01,
            slsw_theta: 0.25,
            ..Default::default()
        };
        let frozen = FrostFineLayerState {
            slfsd_m: 0.01,
            slsic_m: 0.0025,
            fgfrst: 1.,
            ..surface.clone()
        };
        // Bare surface: half a cell of frozen-soil thermal resistance.
        // This temperature gives exactly -1 W/m² at the first update.
        let temperature = -0.005 / FROST_RUNTIME_KFTILL_W_M_K;
        for (lower_heat, freezes) in [(1.25, false), (1., true), (0.75, true)] {
            let mut cells = [surface.clone(), frozen.clone()];
            let mut ponded = 0.;
            let mut bottom_water = 0.;
            Frost::freeze_fine_front_with_resistance_feedback(
                &mut cells,
                &mut [FrostLayerExchangeState::default()],
                &[FrostLayerWaterState::default()],
                2.,
                temperature,
                lower_heat,
                0.,
                1.,
                0.,
                1.,
                &mut bottom_water,
                1.,
                &mut ponded,
            );
            assert_eq!(cells[0].slsic_m > 0., freezes, "lower heat {lower_heat}");
        }
    }

    #[test]
    fn bottom_thaw_moves_the_heat_path_endpoint_with_the_front() {
        // Forest 20261211_retreating_thaw_endpoint control. Two separated
        // frozen cells put the front at 0.20 m, then 0.05 m in the same hour.
        let mut layers = Vec::new();
        let mut cells = Vec::new();
        let mut top = 0.;
        for index in 1..=9 {
            let dz = if index <= 2 { 0.1 } else { 0.2 };
            layers.push(FrostLayerWaterState {
                layer_index: index,
                upper_limit_m: dz * 0.5,
                dg_m: dz,
                fine_layer_count: 10,
                bulk_density_kg_m3: 1300.,
                ..Default::default()
            });
            for j in 1..=10 {
                cells.push(FrostFineLayerState {
                    layer_index: index,
                    bottom_depth_m: top + j as f32 * (dz / 10.),
                    fine_layer_thickness_m: dz / 10.,
                    slsw_theta: 0.25,
                    ..Default::default()
                });
            }
            top += dz;
        }
        for (i, ice) in [(4, 0.0025), (19, 0.00015)] {
            cells[i].fgfrst = 1.;
            cells[i].slfsd_m = 0.01;
            cells[i].slsic_m = ice;
        }
        for theta in [0.10, 0.40] {
            let mut probe = cells.clone();
            // 1.10–1.20 m lies inside the old path and below the new path.
            for cell in &mut probe[65..70] {
                cell.slsw_theta = theta;
            }
            Frost::thaw_fine_bottom_with_resistance_feedback(
                &mut probe,
                &mut vec![FrostLayerExchangeState::default(); layers.len()],
                &layers,
                FrostSeasonalTemperatureCurve {
                    annual_mean_c: 5.,
                    amplitude_c: 0.,
                    phase_shift_days: 0.,
                },
                1.,
                1.,
                20.,
                None,
                &mut 0.,
                &mut 0.,
            );
            assert_eq!(probe[19].slsic_m, 0.);
            assert!(
                (probe[4].slsic_m - 0.00247757509).abs() < 5e-10,
                "theta {theta}, ice {}",
                probe[4].slsic_m
            );
        }
    }

    #[test]
    fn bottom_thaw_requires_positive_heat_after_the_first_cell_melts() {
        // Forest 20261211_bottom_thaw_net_heat. Two 10 mm frozen cells;
        // melting the lower one halves the resistance to surface cooling.
        let layers = [FrostLayerWaterState {
            layer_index: 1,
            upper_limit_m: 0.1 * 0.5,
            dg_m: 0.1,
            fine_layer_count: 10,
            ..Default::default()
        }];
        for (temp, upper_ice) in [(-0.20, 0.0025), (-0.10, 0.0023774365)] {
            let mut cells: Vec<_> = (1..=10)
                .map(|i| FrostFineLayerState {
                    layer_index: 1,
                    bottom_depth_m: i as f32 * 0.01,
                    fine_layer_thickness_m: 0.01,
                    slsw_theta: 0.25,
                    ..Default::default()
                })
                .collect();
            for (cell, ice) in cells.iter_mut().zip([0.0025, 0.00002]) {
                cell.fgfrst = 1.;
                cell.slfsd_m = 0.01;
                cell.slsic_m = ice;
            }
            Frost::thaw_fine_bottom_with_resistance_feedback(
                &mut cells,
                &mut [FrostLayerExchangeState::default()],
                &layers,
                FrostSeasonalTemperatureCurve {
                    annual_mean_c: 0.,
                    amplitude_c: 0.,
                    phase_shift_days: 0.,
                },
                1.,
                1.,
                30.,
                Some(BottomOnlyThaw {
                    surface_temperature_c: temp,
                    initial_resistance: 0.02 / 1.75,
                    initial_depth_m: 0.02,
                }),
                &mut 0.,
                &mut 0.,
            );
            assert_eq!(cells[1].slsic_m, 0.);
            assert!((cells[0].slsic_m - upper_ice).abs() < 5e-10);
            assert!((cells[1].slsw_theta - 0.002).abs() < 1e-7);
            let water = cells[0].slsw_theta * (0.01 - cells[0].slfsd_m);
            assert!((water - (0.0025 - upper_ice)).abs() < 1e-9);
        }
    }

    #[test]
    fn bottom_thaw_accounts_for_surface_cooling() {
        // Palouse 2008/6 at 08:00, from FROSTN in the pinned candidate.
        let cooling = BottomOnlyThaw {
            surface_temperature_c: -5.28435,
            initial_resistance: 5.28435 / 13.81777,
            initial_depth_m: 0.01211,
        };
        let melt_flux = 14.35958 + cooling.surface_flux(0.01211);
        assert!((melt_flux - 0.54181).abs() < 1e-5);
        assert!(cooling.surface_flux(0.01) < cooling.surface_flux(0.01211));
    }
}
}

#[test]
fn front_rounding_at_both_wb11_endpoints() {
    let dz: Depth = 0.01;
    for edge in [WB11_ZERO_THRESHOLD, dz - WB11_ZERO_THRESHOLD] {
        for depth in [edge.next_down(), edge, edge.next_up()] {
            let mut cell = FrostFineLayerState {
                fine_layer_thickness_m: dz,
                slfsd_m: depth,
                slsic_m: depth * 0.25,
                slsw_theta: 0.125,
                ..Default::default()
            };
            let liquid = |c: &FrostFineLayerState| (dz - c.slfsd_m) * c.slsw_theta;
            let before = (cell.slsic_m, liquid(&cell));
            Frost::refresh_fine_frost_flag(&mut cell);
            if super::DISTRIBUTED {
                assert_eq!((cell.slsic_m, liquid(&cell)), before);
                assert_eq!(cell.fgfrst, 2.);
            } else if depth <= WB11_ZERO_THRESHOLD {
                assert_eq!(cell.slsic_m, 0.);
            } else if depth >= dz - WB11_ZERO_THRESHOLD {
                assert_eq!(liquid(&cell), 0.);
            }
        }
    }
}

#[test]
fn partial_freeze_then_thaw_returns_the_same_water() {
    let mut fine = [FrostFineLayerState {
        layer_index: 1,
        fine_layer_thickness_m: 0.01,
        slsw_theta: 0.25,
        ..Default::default()
    }];
    let layers = [FrostLayerWaterState {
        dg_m: 0.1,
        upper_limit_m: 0.05,
        ..Default::default()
    }];
    let mut held = 0.;
    let energy = FROST_RUNTIME_LATENT_HEAT_WATER_J_M3 * 0.001;
    assert!(Frost::freeze_fine_front_step(&mut fine, &layers, energy, &mut held).1);
    assert!((fine[0].slsic_m - 0.001).abs() <= Depth::EPSILON * 0.001);
    let mut exchange = [FrostLayerExchangeState::default()];
    assert!(
        Frost::thaw_front(
            &mut fine,
            &mut exchange,
            &layers,
            0,
            2. * energy,
            true,
            &mut held
        )
        .1
    );
    assert_eq!(fine[0].slsic_m + held, 0.);
    assert!((fine[0].slsw_theta - 0.25).abs() <= Depth::EPSILON);
}

#[test]
fn isolated_pond_ice_thaws_from_above_only_in_distributed_mode() {
    use openwepp_input_contract::parsers::{climate, frost, soil};
    let profile = soil::parse_soil(
        include_str!("../../examples/delicate-game/p1.sol"),
        soil::SoilParserOptions {
            mode: soil::ParserMode::Compatibility,
            ..Default::default()
        },
    )
    .unwrap();
    let column = Column::new(&profile, 0, true).unwrap();
    let remaining = |lower| {
        let mut f = Frost::new(
            &column,
            &climate::ClimateMonthlyStats {
                obmaxt: [8.; 12],
                obmint: [-2.; 12],
                radave: [0.; 12],
                obrain: [0.; 12],
            },
            FrostParseOutput::defaults_for_missing_file(frost::ParseMode::Compatibility),
        );
        f.curve.annual_mean_c = lower;
        f.curve.amplitude_c = 0.;
        f.fine[0].slsic_m = 0.002;
        f.fine[0].slsw_theta = 0.2;
        assert_eq!(f.front_depths().frdp, 0.);
        let stock = |f: &Frost| {
            f.ponded
                + f.bottom_water
                + f.fine
                    .iter()
                    .map(|cell| {
                        cell.slsic_m
                            + cell.slsw_theta * (cell.fine_layer_thickness_m - cell.slfsd_m)
                    })
                    .sum::<Depth>()
        };
        let opening = stock(&f);
        f.hour(41, 10., 10., 2., 0.8, 2., 0.2, 0.01, 0.1, 0., 0., 100.);
        assert_eq!(f.front_depths().frdp, 0.);
        assert!(
            (stock(&f) - opening).abs() <= f.fine.len() as Depth * Depth::EPSILON * opening,
            "opening={opening} closing={}",
            stock(&f)
        );
        f.fine[0].slsic_m
    };
    let ice = remaining(0.);
    assert_eq!(ice, remaining(10.));
    if super::DISTRIBUTED {
        assert!(ice > 0. && ice < 0.002);
    } else {
        assert_eq!(ice, 0.002);
    }
}

#[test]
fn blackwood_44_refreeze_displaces_liquid_only_into_open_pores() {
    // 1994-01-12, OFE 11, sixth hour. Pond freezing has already supplied ice
    // to a thin surface front. The remaining cooling closes this cell.
    let dz = 0.010000000149011612;
    let depth = 0.0009253497544653867;
    let ice = 0.005741366229887615 + 0.0008648452171964587;
    let theta = 0.6232961138780762;
    let frozen = 0.0067201605836754675 - ice;
    let displaced = theta * (dz - depth) - frozen;
    let energy = frozen * FROST_RUNTIME_LATENT_HEAT_WATER_J_M3;
    let layer = FrostLayerWaterState {
        dg_m: 0.1,
        thetdr: 0.1,
        upper_limit_m: 0.04,
        ..Default::default()
    };
    let donor = FrostFineLayerState {
        layer_index: 1,
        fine_layer_thickness_m: dz,
        slfsd_m: depth,
        fgfrst: 3.,
        slsic_m: ice,
        slsw_theta: theta,
        ..Default::default()
    };
    let cell = |frozen| FrostFineLayerState {
        layer_index: 1,
        fine_layer_thickness_m: dz,
        slfsd_m: frozen,
        slsic_m: 0.3 * frozen,
        slsw_theta: 0.2,
        ..Default::default()
    };
    let storage = |cells: &[FrostFineLayerState]| {
        cells
            .iter()
            .map(|c| c.slsic_m + c.slsw_theta * (dz - c.slfsd_m))
            .sum::<Depth>()
    };
    for blocked in [dz, dz / 2., 0.] {
        let mut cells = [donor.clone(), cell(blocked), cell(0.)];
        let mut held = 0.001;
        let before = storage(&cells) + held;
        let result = Frost::freeze_fine_front_step(
            &mut cells,
            std::slice::from_ref(&layer),
            energy,
            &mut held,
        );
        assert_eq!(result, (0., true));
        assert_eq!(cells[0].slfsd_m, dz);
        let tol = 8. * Depth::EPSILON * before;
        assert!((storage(&cells) + held - before).abs() <= tol);
        assert!((cells[0].slsic_m - ice - frozen).abs() <= tol);
        let first = 0.3 * (dz - blocked);
        let second = (displaced - first).min(0.3 * dz);
        assert!(((cells[1].slsw_theta - 0.2) * (dz - blocked) - first).abs() <= tol);
        if blocked == dz {
            assert_eq!(cells[1].slsw_theta, 0.2);
        }
        assert!(((cells[2].slsw_theta - 0.2) * dz - second).abs() <= tol);
        assert!((held - 0.001 - (displaced - first - second)).abs() <= tol);
    }
}
