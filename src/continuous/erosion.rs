//! Forest event assembly using openWEPP ce22bcd direct_runtime kernels (third_party/openwepp).
#[path = "../../third_party/openwepp/erosion/erosion_adjustments.rs"]
#[allow(dead_code)]
mod adjustments;
#[path = "../../third_party/openwepp/erosion/erosion_enrichment.rs"]
#[allow(dead_code)]
mod enrichment;
#[path = "../../third_party/openwepp/erosion/erosion_continuity.rs"]
#[allow(dead_code)]
mod erosion_continuity;
#[path = "../../third_party/openwepp/erosion/erosion_operands.rs"]
mod operands;
use adjustments::*;
pub(super) use adjustments::{ErosionFrostRegime, ErosionIfrostCarry};

use enrichment::*;
use erosion_continuity::*;
use openwepp_input_contract::parsers::{
    management::InitialCroplandData, slope::SlopeOfe, soil::SoilOfe,
};
pub(crate) use operands::ErosionParticleClass;
use operands::*;
#[derive(Clone)]
pub struct Boundary {
    pub intensity_m_s: f64,
    pub enrichment: f64,
    pub interrill_kg_m2: f64,
    pub load_scale_kg_m: f64,
    pub loads: Vec<f64>,
    pub fractions: [f64; 5],
    pub det: f64,
    pub dep: f64,
    pub radius: f64,
    pub friction: f64,
    slopes: ErosionShearSlopes,
    shear: (f64, f64, f64),
    transport: (f64, f64, f64),
}
const WB11_ZERO_THRESHOLD: f64 = 1e-12;
#[derive(Debug)]
pub enum DirectRuntimeError {
    ClassSupplyDeficit { routed: f64, supply: [f64; 5] },
    DirectDomainViolation { field: &'static str },
    NegativeDirectValue { field: &'static str },
    DirectClosureToleranceExceeded { field: &'static str },
}
impl std::fmt::Display for DirectRuntimeError {
    fn fmt(&self, fmt: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::ClassSupplyDeficit { routed, supply } => {
                write!(
                    fmt,
                    "ENRICH class supply deficit for routed load {routed:e}, class supplies {supply:?}"
                )
            }
            Self::DirectDomainViolation { field } => write!(fmt, "Invalid erosion operand {field}"),
            Self::NegativeDirectValue { field } => write!(fmt, "Negative erosion operand {field}"),
            Self::DirectClosureToleranceExceeded { field } => {
                write!(fmt, "Erosion closure tolerance exceeded for {field}")
            }
        }
    }
}
impl std::error::Error for DirectRuntimeError {}
fn validate_finite(field: &'static str, value: f64) -> Result<(), DirectRuntimeError> {
    if value.is_finite() {
        Ok(())
    } else {
        Err(DirectRuntimeError::DirectDomainViolation { field })
    }
}
fn validate_nonnegative_direct_m(
    field: &'static str,
    value: f64,
) -> Result<(), DirectRuntimeError> {
    validate_finite(field, value)?;
    if value >= 0. {
        Ok(())
    } else {
        Err(DirectRuntimeError::NegativeDirectValue { field })
    }
}
pub(super) fn daily_frost(
    frost: Option<&mut super::frost::Frost>,
    top: &super::soil::Layer,
    carry: &mut ErosionIfrostCarry,
) -> Result<ErosionFrostRegime, DirectRuntimeError> {
    let Some(frost) = frost else {
        return Ok(ErosionFrostRegime::Unfrozen);
    };
    let (depth, thaw, frozen_thickness, cycles) = frost.entering_soil_frost();
    let unfrozen = (top.dz - frozen_thickness) / top.dz;
    let available = if unfrozen > 0.01 {
        top.st / unfrozen
    } else {
        top.st
    };
    let water = (available + top.wp * top.dz) / top.dz;
    let (regime, next) = resolve_erosion_frost_regime(
        &ErosionFrostInputs {
            frost_depth_m: depth.into(),
            thaw_depth_m: thaw.into(),
            surface_layer_water: water.into(),
            surface_layer_thetfc: top.theta_fc.into(),
            porosity: top.por,
            freeze_cycles: cycles,
        },
        *carry,
    )?;
    *carry = next;
    Ok(regime)
}

pub(super) fn factors(
    day: &super::Daily,
    soil: &SoilOfe,
) -> Result<ErosionAdjustmentFactors, DirectRuntimeError> {
    let top = &day.top;
    let surface = &day.surface;
    let sand = f64::from(top.sand);
    let silt = 1. - sand - f64::from(top.clay);
    let orgmat = f64::from(top.organic);
    let gradient = f64::from(surface.slope);
    let rough = f64::from(surface.roughness_m);
    let baselines = erosion_consolidation_baselines(&ErosionConsolidationInputs {
        sand,
        silt,
        orgmat,
        thetfc: top.theta_fc.into(),
        rock_fragment_fraction: top.rock.into(),
        ki: soil.ki,
        kr: soil.kr,
        shcrit: soil.shcrit,
    })?;
    erosion_adjustment_factors(&ErosionAdjustmentInputs {
        canopy_cover_fraction: day.canopy.into(),
        canopy_height_m: surface.canopy_height_m.into(),
        interrill_cover_fraction: surface.interrill_cover.into(),
        live_root_mass_kg_m2: day.root,
        dead_root_mass_kg_m2: day.dead_root,
        buried_residue_mass_kg_m2: day.buried_residue,
        days_since_disturbance: day.age,
        avg_slope: day.contour.map_or(gradient, |row| row.field_grade.into()),
        ridge_height_m: day.ridge_height,
        rill_spacing_m: surface.rill_spacing_m.into(),
        random_roughness_m: rough,
        baselines,
        frost_regime: day.erosion_frost,
    })
}

pub fn route(
    plane: &SlopeOfe,
    soil: &SoilOfe,
    ini: &InitialCroplandData,
    day: &super::Daily,
    inflow: f64,
    incoming_load: f64,
    top_width: &mut f64,
    boundary: &mut Option<Boundary>,
) -> Result<(f32, f64), DirectRuntimeError> {
    let surface = &day.surface;
    let top = &day.top;
    let (runoff, peak, melt) = (day.equivalent_runoff, day.q / day.duration, day.melt);
    let width = surface.rill_width_m as f64;
    if runoff <= 0. && inflow <= 0. {
        *boundary = None;
        return Ok((width as f32, 0.));
    }
    // XINFLO updates spacing after SOIL and CONRUN. PARAM uses the
    // current row for shear and interrill delivery.
    let spacing = f64::from(
        day.contour
            .map_or(surface.rill_spacing_m, |row| row.spacing),
    );
    let width = if day.contour.is_some() {
        width.min(spacing)
    } else {
        width
    };
    let gradient = surface.slope as f64;
    // XINFLO and PARAM route a uniform furrow. Replicate its kg/m export
    // across the field by contributing area before publishing toe loads.
    let route_length = day
        .contour
        .map_or(plane.slplen, |row| f64::from(row.length));
    let strip_scale = plane.slplen / route_length;
    let hydraulic_length = day.contour.map_or(day.effective, |row| row.length);
    let sand = f64::from(top.sand);
    let clay = f64::from(top.clay);
    let silt = 1. - sand - clay;
    let orgmat = f64::from(top.organic);
    let classes = particles(top)?;
    let slopes = ErosionShearSlopes {
        cnslp: gradient,
        slpend: if day.contour.is_some() {
            gradient
        } else if runoff > 0. {
            plane.points.last().unwrap().slpinp
        } else {
            plane.points[0].slpinp
        },
    };
    let dry_furrow = day.furrow_inflow > 0. && day.water[0] == 0.;
    let cover = ErosionRillCoverInputs {
        rilcov: surface.rill_cover.into(),
        // On a dry furrow day CONTIN skips IRS. PARAM therefore precedes
        // the WATBAL growth step, using the same height as FURROW.
        canhgt_m: if dry_furrow {
            surface.canopy_height_m
        } else {
            day.post_growth_canopy_height_m
        }
        .into(),
        hmax_m: surface.max_height_m.into(),
        flivmx: surface.max_live_friction.into(),
    };
    let discharge = f64::from(peak * hydraulic_length);
    let hydraulics = erosion_rill_hydraulics(
        if discharge > 0. { discharge } else { inflow } * spacing,
        &slopes,
        &cover,
        width,
        spacing,
        ini.rtyp == 1,
    )?;
    let transport =
        erosion_transport_coefficients(hydraulics.shrsol_pa, hydraulics.shrend_pa, &classes, sand)?;
    let rough = f64::from(surface.roughness_m);
    let adj = factors(day, soil)?;
    let intervals = day
        .rows
        .windows(2)
        .filter(|pair| pair[1].time > pair[0].time)
        .map(|pair| {
            let dt = pair[1].time - pair[0].time;
            ErosionExcessInterval {
                duration_s: dt.into(),
                rainfall_intensity_m_s: pair[0].rainfall_rate.into(),
                excess_m: (pair[1].excess - pair[0].excess).max(0.).into(),
                snowmelt_active: melt,
            }
        })
        .collect::<Vec<_>>();
    let intensity = erosion_effective_intensity(&intervals)?;
    let duration = f64::from(day.duration);
    let width = hydraulics.width_m;
    let delivery = erosion_interrill_delivery(true, rough, &classes)?;
    let detachment = erosion_detinr(
        soil.ki,
        adj.kiadjf,
        intensity.effint_m_s * f64::from(day.nozzle_energy),
        runoff.into(),
        intensity.effdrr_s,
        delivery.ratio,
        spacing,
        width,
    )?;
    let (diameter, gravity) = erosion_effective_particle(&classes)?;
    let points = if day.contour.is_some() {
        vec![(0., gradient), (route_length, gradient)]
    } else {
        plane.points.iter().map(|p| (p.xinput, p.slpinp)).collect()
    };
    let segments = derive_wave1_slope_segments(&points, route_length, gradient)?;
    let inter_ofe =
        if let Some(previous) = boundary.as_ref().filter(|_| inflow > 0. && discharge > 0.) {
            // PARAM uses the donor's slopes with the receiver's cover and
            // separately evolving upper rill width (SHEART's WDHTOP).
            let mut upper_shear = |slope| {
                erosion_sheart(
                    inflow * spacing,
                    slope,
                    &cover,
                    top_width,
                    spacing,
                    ini.rtyp == 1,
                )
            };
            let end = upper_shear(previous.slopes.slpend)?;
            let average = upper_shear(previous.slopes.cnslp)?;
            let kt = erosion_trcoef(end, &classes, sand)?;
            Some(Wave1InterOfeContinuity {
                shrspv_pa: average,
                tcprev_kg_s_m: kt * average.powf(1.5),
                ktrprv: erosion_trcoef((end + average) / 2., &classes, sand)? / kt,
                prior_shear_last: previous.shear,
                prior_transport_last: previous.transport,
            })
        } else {
            None
        };
    let result = compute_direct_wave1_continuity_quantum(
        &DirectWave1ContinuityInputs {
            enabled: true,
            enrichment: Some(Box::new(Wave1EnrichmentInputs {
                classes,
                fidel: delivery.fractions,
                tcf1: erosion_yalin_with_class_shares(
                    0.5 * (hydraulics.shrend_pa + hydraulics.shrsol_pa),
                    &classes,
                    sand,
                )?
                .1,
                ssasol: erosion_surface_soil_ssa(sand, silt, clay, orgmat)?,
                inflow_fractions: boundary.as_ref().map(|b| b.fractions),
            })),
            segments,
            inter_ofe,
            peakro_m_s: peak.into(),
            runoff_depth_m: runoff.into(),
            // XINFLO takes irrigation supply per row width at the inlet.
            qin_m2_s: inflow + f64::from(day.furrow_inflow),
            efflen_m: hydraulic_length.into(),
            slplen_m: route_length,
            cntlen_m: route_length,
            rspace_m: spacing,
            width_m: width,
            field_width_m: plane.fwidth * strip_scale,
            effdrn_s: duration,
            effdrr_s: if intensity.effdrr_s > 0. {
                intensity.effdrr_s
            } else {
                duration
            },
            kr_s_m: soil.kr,
            kradjf: adj.kradjf,
            shcrit_pa: soil.shcrit,
            tcadjf: adj.tcadjf,
            detinr_kg_s_m2: detachment,
            shrsol_pa: hydraulics.shrsol_pa,
            tcend_kg_s_m: transport.tcend_kg_s_m,
            ktrato: transport.ktrato,
            veleff_m_s: erosion_falvel(gravity, diameter),
            beta: if melt || dry_furrow { 1. } else { 0.5 },
            strldn: incoming_load * spacing / (duration * width * transport.tcend_kg_s_m),
            surface_frozen: day.surface_frozen,
            theta_suppressed: melt || day.furrow_inflow > 0.,
            ..DirectWave1ContinuityInputs::zero()
        },
        true,
    )?;
    let friction = 1.11
        + 4.5 * cover.rilcov.powf(1.5544)
        + if cover.hmax_m > 0. {
            cover.canhgt_m / cover.hmax_m * cover.flivmx
        } else {
            0.
        };
    *boundary = Some(Boundary {
        intensity_m_s: intensity.effint_m_s,
        enrichment: result.enrichment_ratio.unwrap_or_default(),
        interrill_kg_m2: result.interrill_contribution_kg_m2,
        load_scale_kg_m: duration * transport.tcend_kg_s_m.max(WAVE1_TCEND_FLOOR) * width / spacing
            * strip_scale,
        loads: result.load,
        fractions: result
            .exit_class_fractions
            .unwrap_or(classes.map(|p| p.frac)),
        det: result.total_detachment_kg,
        dep: result.total_deposition_kg,
        radius: hydraulics.shrsol_pa * friction / (1.11 * 9810. * gradient),
        friction,
        slopes,
        shear: result.end_shear_coefficients,
        transport: result.end_transport_coefficients,
    });
    Ok((width as f32, result.exported_sediment_kg_m * strip_scale))
}

pub fn particles(
    top: &super::soil::Layer,
) -> Result<[ErosionParticleClass; 5], DirectRuntimeError> {
    let sand = f64::from(top.sand);
    let clay = f64::from(top.clay);
    let silt = 1. - sand - clay;
    let orgmat = f64::from(top.organic);
    erosion_particle_composition(&ErosionTextureInputs {
        sand,
        clay,
        silt,
        orgmat,
    })
}
