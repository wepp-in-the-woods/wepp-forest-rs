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
pub(super) mod timed;
use super::hourly::{Flow, HOUR};
use adjustments::*;
pub(super) use adjustments::{ErosionFrostRegime, ErosionIfrostCarry};

use enrichment::*;
use erosion_continuity::*;
use openwepp_input_contract::parsers::{
    management::InitialCroplandData, slope::SlopeOfe, soil::SoilOfe,
};
pub(crate) use operands::ErosionParticleClass;
use operands::*;
use std::sync::Arc;
#[derive(Clone, Debug, PartialEq)]
struct Composition {
    soil: [f64; 5],
    interrill: [f64; 5],
    theta: f64,
    regions: Vec<DepositRegion>,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Boundary {
    composition: Option<Composition>,
    pub intensity_m_s: f64,
    pub enrichment: f64,
    pub interrill_kg_m2: f64,
    pub load_scale_kg_m: f64,
    pub loads: Vec<f64>,
    pub gross: Vec<[f64; 2]>,
    pub fractions: [f64; 5],
    pub det: f64,
    pub dep: f64,
    pub radius: f64,
    pub friction: f64,
    slopes: ErosionShearSlopes,
    shear: (f64, f64, f64),
    transport: (f64, f64, f64),
}

// Only these fields cross the interface into another Wave-1 solve.
#[derive(Debug, Clone, Copy, PartialEq)]
struct Inlet {
    fractions: [f64; 5],
    slopes: ErosionShearSlopes,
    shear: Polynomial,
    transport: Polynomial,
}

impl Boundary {
    fn inlet(&self) -> Inlet {
        Inlet {
            fractions: self.fractions,
            slopes: self.slopes,
            shear: self.shear,
            transport: self.transport,
        }
    }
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
    frost: Option<(f32, f32, f32, u32)>,
    top: &super::soil::Layer,
    carry: &mut ErosionIfrostCarry,
) -> Result<ErosionFrostRegime, DirectRuntimeError> {
    let Some(frost) = frost else {
        return Ok(ErosionFrostRegime::Unfrozen);
    };
    let (depth, thaw, frozen_thickness, cycles) = frost;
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
    if soil.nsl == 0 {
        // No substrate to consolidate. Detachment coefficients are zero.
        return Ok(ErosionAdjustmentFactors {
            kiadjf: 1.,
            kradjf: 1.,
            tcadjf: 1.,
        });
    }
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
    let (width, mass, next) = solve::<false>(
        plane,
        soil,
        ini,
        day,
        inflow,
        incoming_load,
        top_width,
        boundary.as_ref().map(Boundary::inlet),
        Quantum {
            tail: None,
            runoff: day.equivalent_runoff,
            duration: day.duration,
            peak: day.q / day.duration,
            width: day.surface.rill_width_m,
            rows: &day.rows,
            length: day.effective,
        },
        &mut None,
    )?;
    *boundary = next;
    Ok((width, mass))
}

struct Quantum<'a> {
    // Preserve positive recession when the f32 rate becomes subnormal.
    tail: Option<f64>,
    runoff: f32,
    duration: f32,
    peak: f32,
    width: f32,
    rows: &'a [crate::event::Row],
    length: f32,
}

// At a dry toe XINFLO locates the flow end at efflen / slplen.
// A full reach must use the same length twice. HourlyChain can also
// select a shorter, partially wetted reach, which must stay shorter.
fn continuity_length(hydraulic: f32, route: f64, peak: f64, inflow: f64) -> f64 {
    if peak == 0. && inflow > 0. && hydraulic == route as f32 {
        route
    } else {
        hydraulic.into()
    }
}

fn upper_shears(
    q: f64,
    slopes: ErosionShearSlopes,
    cover: &ErosionRillCoverInputs,
    width: &mut f64,
    spacing: f64,
    temporary: bool,
) -> Result<(f64, f64), DirectRuntimeError> {
    let mut at = |slope| erosion_sheart(q, slope, cover, width, spacing, temporary);
    Ok((at(slopes.slpend)?, at(slopes.cnslp)?))
}

fn upper_transport(
    end: f64,
    average: f64,
    classes: &[ErosionParticleClass; 5],
    sand: f64,
) -> Result<(f64, f64), DirectRuntimeError> {
    let kt = erosion_trcoef(end, classes, sand)?;
    Ok((
        kt * average.powf(1.5),
        erosion_trcoef((end + average) / 2., classes, sand)? / kt,
    ))
}

// Owned by one daily call for one OFE. Publish only after the first
// successful distributed solution so inactive and failed calls retain order.
struct DailyInputs {
    classes: Arc<[ErosionParticleClass; 5]>,
    adj: ErosionAdjustmentFactors,
    ratio: f64,
    fractions: [f64; 5],
    veleff: f64,
    segments: Vec<DirectWave1SlopeSegment>,
    ssa: f64,
    friction: f64,
}

#[allow(clippy::too_many_arguments)]
fn solve<const DISTRIBUTED: bool>(
    plane: &SlopeOfe,
    soil: &SoilOfe,
    ini: &InitialCroplandData,
    day: &super::Daily,
    inflow: f64,
    incoming_load: f64,
    top_width: &mut f64,
    boundary: Option<Inlet>,
    step: Quantum<'_>,
    cache: &mut Option<Box<DailyInputs>>,
) -> Result<(f32, f64, Option<Boundary>), DirectRuntimeError> {
    let surface = &day.surface;
    let top = &day.top;
    let melt = day.melt;
    let (runoff, peak) = match step.tail {
        Some(d) => (d, d / f64::from(step.duration)),
        None => (f64::from(step.runoff), f64::from(step.peak)),
    };
    let width = f64::from(step.width);
    if runoff <= 0. && inflow <= 0. {
        return Ok((width as f32, 0., None));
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
    // Scale the route to contributing area before publishing toe loads.
    let route_length = day
        .contour
        .map_or(plane.slplen, |row| f64::from(row.length));
    let strip_scale = plane.slplen / route_length;
    let hydraulic_length = day.contour.map_or(step.length, |row| row.length);
    let sand = f64::from(top.sand);
    let clay = f64::from(top.clay);
    let silt = 1. - sand - clay;
    let orgmat = f64::from(top.organic);
    let classes = match cache {
        Some(c) => *c.classes,
        None => particles(top)?,
    };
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
    let cover = ErosionRillCoverInputs {
        rilcov: surface.rill_cover.into(),
        canhgt_m: day.post_growth_canopy_height_m.into(),
        hmax_m: surface.max_height_m.into(),
        flivmx: surface.max_live_friction.into(),
    };
    let discharge = if step.tail.is_some() {
        peak * f64::from(hydraulic_length)
    } else {
        f64::from(step.peak * hydraulic_length)
    };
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
    let adj = match cache {
        Some(c) => c.adj,
        None => factors(day, soil)?,
    };
    let intervals = step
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
    let duration = f64::from(step.duration);
    let width = hydraulics.width_m;
    let delivery = match cache {
        Some(c) => InterrillDelivery {
            ratio: c.ratio,
            fractions: c.fractions,
        },
        None => erosion_interrill_delivery(true, rough, &classes)?,
    };
    let mineral = day.mineral;
    let detachment = erosion_detinr(
        soil.ki * mineral,
        adj.kiadjf,
        intensity.effint_m_s * f64::from(day.nozzle_energy),
        runoff,
        intensity.effdrr_s,
        delivery.ratio,
        spacing,
        width,
    )?;
    let veleff = if let Some(c) = cache {
        c.veleff
    } else {
        let (diameter, gravity) = erosion_effective_particle(&classes)?;
        erosion_falvel(gravity, diameter)
    };
    let segments = if let Some(c) = cache {
        std::mem::take(&mut c.segments)
    } else {
        let points = if day.contour.is_some() {
            vec![(0., gradient), (route_length, gradient)]
        } else {
            plane.points.iter().map(|p| (p.xinput, p.slpinp)).collect()
        };
        derive_wave1_slope_segments(&points, route_length, gradient)?
    };
    let inter_ofe =
        if let Some(previous) = boundary.as_ref().filter(|_| inflow > 0. && discharge > 0.) {
            // PARAM uses the donor's slopes with the receiver's cover and
            // separately evolving upper rill width (SHEART's WDHTOP).
            let (end, average) = upper_shears(
                inflow * spacing,
                previous.slopes,
                &cover,
                top_width,
                spacing,
                ini.rtyp == 1,
            )?;
            let (tcprev_kg_s_m, ktrprv) = upper_transport(end, average, &classes, sand)?;
            Some(Wave1InterOfeContinuity {
                shrspv_pa: average,
                tcprev_kg_s_m,
                ktrprv,
                prior_shear_last: previous.shear,
                prior_transport_last: previous.transport,
            })
        } else {
            None
        };
    let tcf1 = erosion_yalin_with_class_shares(
        0.5 * (hydraulics.shrend_pa + hydraulics.shrsol_pa),
        &classes,
        sand,
    )?
    .1;
    let ssa = match cache {
        Some(c) => c.ssa,
        None => erosion_surface_soil_ssa(sand, silt, clay, orgmat)?,
    };
    let inputs = DirectWave1ContinuityInputs {
        enabled: true,
        enrichment: Some(Box::new(Wave1EnrichmentInputs {
            classes,
            fidel: delivery.fractions,
            tcf1,
            ssasol: ssa,
            inflow_fractions: boundary.as_ref().map(|b| b.fractions),
        })),
        segments,
        inter_ofe,
        peakro_m_s: peak,
        runoff_depth_m: runoff,
        qin_m2_s: inflow,
        efflen_m: continuity_length(hydraulic_length, route_length, peak, inflow),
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
        kr_s_m: soil.kr * mineral,
        kradjf: adj.kradjf,
        shcrit_pa: soil.shcrit,
        tcadjf: adj.tcadjf,
        detinr_kg_s_m2: detachment,
        shrsol_pa: hydraulics.shrsol_pa,
        tcend_kg_s_m: transport.tcend_kg_s_m,
        ktrato: transport.ktrato,
        veleff_m_s: veleff,
        beta: if melt { 1. } else { 0.5 },
        strldn: incoming_load * spacing / (duration * width * transport.tcend_kg_s_m),
        surface_frozen: day.surface_frozen || mineral == 0.,
        theta_suppressed: melt,
        ..DirectWave1ContinuityInputs::zero()
    };
    let result = if DISTRIBUTED {
        distributed_quantum(&inputs)?
    } else {
        compute_direct_wave1_continuity_quantum(&inputs, true)?
    };
    let friction = if let Some(c) = cache {
        c.segments = inputs.segments;
        c.friction
    } else {
        let friction = 1.11
            + 4.5 * cover.rilcov.powf(1.5544)
            + if cover.hmax_m > 0. {
                cover.canhgt_m / cover.hmax_m * cover.flivmx
            } else {
                0.
            };
        if DISTRIBUTED {
            *cache = Some(Box::new(DailyInputs {
                classes: Arc::new(classes),
                adj,
                ratio: delivery.ratio,
                fractions: delivery.fractions,
                veleff,
                segments: inputs.segments,
                ssa,
                friction,
            }));
        }
        friction
    };
    let next = Some(Boundary {
        composition: DISTRIBUTED.then(|| Composition {
            soil: classes.map(|p| p.frac),
            interrill: delivery.fractions,
            theta: result.theta,
            regions: result.regions,
        }),
        intensity_m_s: intensity.effint_m_s,
        enrichment: result.enrichment_ratio.unwrap_or_default(),
        interrill_kg_m2: result.interrill_contribution_kg_m2,
        load_scale_kg_m: duration * transport.tcend_kg_s_m.max(WAVE1_TCEND_FLOOR) * width / spacing
            * strip_scale,
        loads: result.load,
        gross: Vec::new(),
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
    Ok((
        width as f32,
        result.exported_sediment_kg_m * strip_scale,
        next,
    ))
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

// openWEPP ce22bcd direct_runtime/erosion.rs:732-982 and
// direct_runtime/03_executor.rs:1059-1077. Preserve the *hour's* donor
// coefficients and particle composition as well as its water and mass.
#[derive(Default)]
struct Outlet {
    discharge: f64, // m²/s
    load: f64,      // kg/m integrated over the hour
    boundary: Option<Boundary>,
}
#[derive(Default)]
pub(super) struct HourlyChain {
    hours: [Outlet; 24],
}

/// Gross changes per cell, kg/m. A reach may deposit and detach on the
/// same day. Scale each hour before adding, retaining both signs.
fn accumulate_cells(cells: &mut Vec<[f64; 2]>, loads: &[f64], scale: f64) {
    cells.resize(loads.len() - 1, [0.; 2]);
    for (cell, edge) in cells.iter_mut().zip(loads.windows(2)) {
        let delta = (edge[1] - edge[0]) * scale;
        cell[usize::from(delta < 0.)] += delta;
    }
}
impl HourlyChain {
    pub fn arrivals(
        &self,
        days: &[super::Daily],
        planes: &[SlopeOfe],
        width: f64,
    ) -> Box<crate::pass_day::Arrivals> {
        // Hourly erosion has no within-hour sorting. Keep concentration
        // by class constant in each hour of the reconstructed water export.
        let shares = super::hourly::outlet_shares(days, planes);
        Box::new(std::array::from_fn(|i| {
            let slot = &self.hours[i / super::hourly::PER_HOUR];
            let mut r = [0.; 6];
            r[0] = shares[i]; // scaled to the pass volume by the common writer
            if let Some(b) = &slot.boundary {
                for (m, f) in r[1..].iter_mut().zip(b.fractions) {
                    *m = slot.load * width * f * shares[i];
                }
            }
            r
        }))
    }
    pub fn exports(&self) -> [f64; 24] {
        std::array::from_fn(|i| self.hours[i].load)
    }

    #[allow(clippy::too_many_arguments)]
    pub fn route(
        &mut self,
        plane: &SlopeOfe,
        soil: &SoilOfe,
        ini: &InitialCroplandData,
        day: &super::Daily,
        flow: &Flow,
        top_width: &mut f64,
        trace: bool,
    ) -> Result<(f32, f64, Option<Boundary>), String> {
        let mut width = day.surface.rill_width_m;
        let mut mass = 0.;
        let mut classes = [0.; 5];
        let mut enrichment = 0.;
        let mut intensity = 0.;
        let mut excess_hours = 0;
        let mut det = 0.;
        let mut dep = 0.;
        let mut inter = 0.;
        let mut cells = Vec::new();
        let mut crest = 0.;
        let mut result = None;
        let length = plane.slplen as f32;
        for (h, slot) in self.hours.iter_mut().enumerate() {
            let depth = flow.water[h] as f32;
            let entering = slot.discharge;
            if depth == 0. && entering == 0. {
                continue;
            }
            // A fully absorbed hour can end partway down the receiver.
            // ROCHEK's shorter reach applies only when it ends the event.
            let hydraulic_length = if depth > 0. {
                day.effective.max(length)
            } else {
                day.effective.min(length)
            };
            let runoff = if hydraulic_length == length {
                depth
            } else {
                depth * length / hydraulic_length
            };
            let rate = runoff / HOUR as f32;
            let direct = flow.excess[h];
            let mut rows = [crate::event::Row::default(); 2];
            rows[0].rainfall_rate = if day.melt {
                0.
            } else {
                (flow.rain[h] / HOUR) as f32
            };
            rows[1].time = HOUR as f32;
            rows[1].excess = direct as f32;
            let step = Quantum {
                tail: None,
                runoff,
                peak: rate,
                duration: HOUR as f32,
                rows: &rows,
                width,
                length: hydraulic_length,
            };
            let incoming = slot.load;
            let (next, export, solved) = solve::<false>(
                plane,
                soil,
                ini,
                day,
                entering,
                incoming,
                top_width,
                slot.boundary.as_ref().map(Boundary::inlet),
                step,
                &mut None,
            )
            .map_err(|e| {
                format!(
                    "hour {}: {e}, incoming={entering} m2/s, load={incoming} kg/m, depth={depth} m",
                    h + 1
                )
            })?;
            slot.boundary = solved;
            let b = slot.boundary.as_mut().ok_or("missing hourly boundary")?;
            if depth == 0. && export != 0. {
                return Err(format!(
                    "hour {} exported {export} kg/m without flow",
                    h + 1
                ));
            }
            width = next;
            slot.discharge = f64::from(rate) * f64::from(hydraulic_length);
            slot.load = export;
            if trace {
                eprintln!(
                    "hour={} qin_m2_s={entering} qout_m2_s={} in_kg_m={incoming} out_kg_m={export} det_kg={} dep_kg={} width_m={width}",
                    h + 1,
                    slot.discharge,
                    b.det,
                    b.dep
                );
            }
            if direct > 0. {
                intensity += b.intensity_m_s;
                excess_hours += 1;
            }
            let sum = b.fractions.iter().sum::<f64>();
            if export > 0. {
                if !(sum > 0. && sum.is_finite()) {
                    return Err(format!("missing sediment composition at hour {}", h + 1));
                }
                for (m, frac) in classes.iter_mut().zip(&mut b.fractions) {
                    *frac /= sum;
                    *m += export * *frac;
                }
                enrichment += b.enrichment * export;
            }
            mass += export;
            det += b.det;
            dep += b.dep;
            inter += b.interrill_kg_m2;
            accumulate_cells(&mut cells, &b.loads, b.load_scale_kg_m);
            // Only the peak-flow hydraulic radius and friction enter TCS.
            // Mass, composition and SLOSS always include all active hours.
            b.loads.clear();
            if result.is_none() || depth > crest {
                crest = depth;
                result = Some(b.clone());
            }
            if depth == 0. {
                *slot = Outlet::default();
            }
        }
        if let Some(b) = &mut result {
            b.gross = cells;
            b.det = det;
            b.dep = dep;
            b.interrill_kg_m2 = inter;
            b.intensity_m_s = intensity / f64::from(excess_hours.max(1));
            b.fractions = if mass > 0. {
                classes.map(|x| x / mass)
            } else {
                [0.; 5]
            };
            b.enrichment = if mass > 0. { enrichment / mass } else { 0. };
        }
        Ok((width, mass, result))
    }
}

#[cfg(test)]
mod hourly_tests {
    use super::*;

    #[test]
    fn blackwood_474_dry_receiver_deposits_the_incoming_load() {
        // 1980 day 184, hour 9, OFE 6. The full reach rounds up in f32.
        let length = 59.65;
        let hydraulic = length as f32;
        let qin = 0.000137421251435621;
        let incoming_kg_m = 0.14903659558914126;
        let mut hour = DirectWave1ContinuityInputs {
            enabled: true,
            segments: vec![DirectWave1SlopeSegment {
                xu: 0.,
                xl: 1.,
                a: 0.14581734757770015,
                b: 0.9270913467045355,
            }],
            qin_m2_s: qin,
            efflen_m: hydraulic.into(),
            slplen_m: length,
            cntlen_m: length,
            rspace_m: 2.,
            width_m: 0.18963877856731415,
            field_width_m: 114.7,
            effdrn_s: 3600.,
            effdrr_s: 3600.,
            kr_s_m: 0.0001,
            kradjf: 0.20856594599623096,
            shcrit_pa: 2.,
            tcadjf: 2.,
            shrsol_pa: 3.2330540236880414,
            tcend_kg_s_m: 0.05903892310702996,
            ktrato: 0.9969600211186,
            veleff_m_s: 0.00021332420017713892,
            beta: 0.5,
            strldn: 0.0073952837101917135,
            ..DirectWave1ContinuityInputs::zero()
        };
        let mixed = compute_direct_wave1_continuity_quantum(&hour, true).unwrap();
        assert!(mixed.qostar < -1. && mixed.exported_sediment_kg_m > 0.);

        for reach in [hydraulic.next_down(), hydraulic] {
            hour.efflen_m = continuity_length(reach, length, 0., qin);
            let r = compute_direct_wave1_continuity_quantum(&hour, true).unwrap();
            assert_eq!(r.qostar == -1., reach == hydraulic);
            assert_eq!(r.total_detachment_kg, 0.);
            assert_eq!(r.exported_sediment_kg_m, 0.);
            let supplied = incoming_kg_m * hour.field_width_m;
            assert!((r.total_deposition_kg - supplied).abs() <= 8. * f64::EPSILON * supplied);
        }
        // Positive recession and longer contributing reaches retain their
        // original hydraulic operands, even for the smallest positive peak.
        for reach in [hydraulic.next_down(), hydraulic, hydraulic.next_up()] {
            let wet = continuity_length(reach, length, 0_f64.next_up(), qin);
            assert_eq!(wet, f64::from(reach));
        }
    }

    #[test]
    fn reversing_cell_keeps_gross_masses_and_hourly_scales() {
        let mut cells = Vec::new();
        accumulate_cells(&mut cells, &[0., 2., 1.], 2.);
        accumulate_cells(&mut cells, &[1., 0., 1.], 3.);
        assert_eq!(cells, [[4., -3.], [3., -2.]]);
    }

    // Reuse the Cedar particle and hydraulic fixture. One linear normalized
    // segment puts the critical crossing exactly at the toe for taucn = 1.
    #[test]
    fn zero_load_route_respects_critical_shear_inlet_load_and_partial_flow() {
        let mut q = cedar_298_hour();
        q.segments = vec![DirectWave1SlopeSegment {
            xu: 0.,
            xl: 1.,
            a: 0.,
            b: 1.,
        }];
        q.efflen_m = q.slplen_m;
        q.tcadjf = 1.;
        q.shrsol_pa = 1.;
        q.surface_frozen = false;
        q.ktrato = 1.;
        for critical in [1_f64.next_down(), 1., 1_f64.next_up()] {
            q.shcrit_pa = critical;
            let r = distributed_quantum(&q).unwrap();
            assert_eq!(r.taucn, critical);
            let regime = wave1_xcrit(0., 1., 0., critical, 0., 1.).unwrap().regime;
            assert_eq!(regime == Wave1ShearRegime::BelowCritical, critical >= 1.);
            if critical >= 1. {
                assert!(r.load.iter().all(|v| *v == 0.));
                assert_eq!(r.tcap.last(), Some(&1.));
            }
        }
        q.strldn = 0.01;
        q.qin_m2_s = q.peakro_m_s * q.efflen_m / 2.;
        let loaded = distributed_quantum(&q).unwrap();
        assert!(loaded.inflow_sediment_kg_m > 0.);
        q.peakro_m_s = 0.;
        q.runoff_depth_m = 0.;
        q.efflen_m *= 0.5;
        let partial = distributed_quantum(&q).unwrap();
        assert_eq!(partial.qostar, -0.5);
        assert_eq!(partial.exported_sediment_kg_m, 0.);
        q.strldn = 0.;
        q.ktrato = f64::NAN;
        assert!(distributed_quantum(&q).is_err());
    }

    // Cedar H298, OFE 3, 1990 day 330 hour 17, Kcb 1.0. The lower
    // slope is just above the Shields threshold for primary clay.
    fn cedar_298_hour() -> DirectWave1ContinuityInputs {
        let sand = f64::from(0.427_f32);
        let clay = f64::from(0.14_f32);
        let silt = 1. - sand - clay;
        // Soil initialization caps the deck's 12.5% organic matter at 10%.
        let orgmat = f64::from(0.10_f32);
        let classes = erosion_particle_composition(&ErosionTextureInputs {
            sand,
            clay,
            silt,
            orgmat,
        })
        .unwrap();
        let shrsol_pa = 0.03160940993650973;
        let shrend_pa = 0.0036239983057073785;
        let transport =
            erosion_transport_coefficients(shrsol_pa, shrend_pa, &classes, sand).unwrap();
        let (capacity, tcf1) =
            erosion_yalin_with_class_shares((shrsol_pa + shrend_pa) / 2., &classes, sand).unwrap();
        assert!(capacity > 0. && transport.ktrato < WB11_ZERO_THRESHOLD);
        assert_eq!(tcf1, [1., 0., 0., 0., 0.]);
        let profile = [
            (0., 0.0217),
            (0.1999, 0.0217),
            (0.3001, 0.0365),
            (0.9001, 0.0258),
            (1., 0.0011),
        ];
        let length = 50.77;
        // Use the stored mean slope from the replay, including its f32 rounding.
        let slope = 0.027287306264042854;
        DirectWave1ContinuityInputs {
            enabled: true,
            enrichment: Some(Box::new(Wave1EnrichmentInputs {
                classes,
                tcf1,
                fidel: classes.map(|p| p.frac),
                ssasol: erosion_surface_soil_ssa(sand, silt, clay, orgmat).unwrap(),
                inflow_fractions: None,
            })),
            segments: derive_wave1_slope_segments(&profile, length, slope).unwrap(),
            peakro_m_s: 6.894787674127656e-8,
            runoff_depth_m: 0.00024821236729621887,
            efflen_m: f64::from(50.77_f32),
            slplen_m: length,
            cntlen_m: length,
            rspace_m: 1.,
            width_m: 0.15089266002178192,
            field_width_m: 133.3,
            effdrn_s: 3600.,
            effdrr_s: 3600.,
            kr_s_m: 6e-5,
            kradjf: 0.5910348142543065,
            shcrit_pa: 3.5,
            tcadjf: 0.8750189546421249,
            shrsol_pa,
            tcend_kg_s_m: transport.tcend_kg_s_m,
            ktrato: transport.ktrato,
            veleff_m_s: 0.00023337740497063743,
            beta: 1.,
            surface_frozen: true,
            theta_suppressed: true,
            ..DirectWave1ContinuityInputs::zero()
        }
    }

    #[test]
    fn cedar_822_stiff_inlet_conserves_fresh_detachment() {
        // OFE 2, 1995 day 365, minutes 0–5. No incoming sediment.
        let sand = f64::from(0.455_f32);
        let clay = f64::from(0.085_f32);
        let silt = 1. - sand - clay;
        let orgmat = f64::from(0.095_f32);
        let classes = erosion_particle_composition(&ErosionTextureInputs {
            sand,
            clay,
            silt,
            orgmat,
        })
        .unwrap();
        let profile = [
            (0.0000, 0.0807),
            (0.0770, 0.5102),
            (0.1154, 0.5311),
            (0.2308, 0.2170),
            (0.2692, 0.2086),
            (0.3076, 0.2231),
            (0.3846, 0.1835),
            (0.4616, 0.1824),
            (0.5384, 0.1502),
            (0.5770, 0.2015),
            (0.6924, 0.1723),
            (0.7692, 0.2448),
            (0.8076, 0.1497),
            (1.0000, 0.0652),
        ];
        let input = DirectWave1ContinuityInputs {
            enabled: true,
            inter_ofe: None,
            enrichment: Some(Box::new(Wave1EnrichmentInputs {
                classes,
                tcf1: [0.; 5],
                fidel: [0.; 5],
                ssasol: erosion_surface_soil_ssa(sand, silt, clay, orgmat).unwrap(),
                inflow_fractions: None,
            })),
            segments: derive_wave1_slope_segments(&profile, 58.15, 0.0807 / 0.3710315574509226)
                .unwrap(),
            peakro_m_s: 3.517488522675194e-9,
            runoff_depth_m: 1.055246571013413e-6,
            qin_m2_s: 0.0003965091498133274,
            efflen_m: 58.150001525878906,
            slplen_m: 58.15,
            cntlen_m: 58.15,
            rspace_m: 1.0,
            width_m: 0.15000000596046448,
            field_width_m: 317.3,
            effdrn_s: 300.0,
            effdrr_s: 300.0,
            kr_s_m: 2.94e-5,
            kradjf: 0.2438497877054813,
            shcrit_pa: 1.0,
            tcadjf: 2.0,
            detinr_kg_s_m2: 0.0,
            shrsol_pa: 0.020804309756176344,
            tcend_kg_s_m: 4.2986114287907315e-8,
            ktrato: 6.980745066172588e-5,
            veleff_m_s: 0.0002050022795550679,
            beta: 0.5,
            strldn: 0.0,
            surface_frozen: false,
            theta_suppressed: false,
        };
        let r = distributed_quantum(&input).unwrap();
        let exported = r.exported_sediment_kg_m * input.field_width_m;
        assert_eq!(r.inflow_sediment_kg_m, 0.);
        assert!(exported > 0. && exported < r.total_detachment_kg);
        let roundoff = r.load.len() as f64 * f64::EPSILON * r.total_detachment_kg;
        assert!((r.total_detachment_kg - r.total_deposition_kg - exported).abs() <= roundoff);
    }

    #[test]
    fn cedar_741_retry_keeps_deposition_within_inflow() {
        // 1983 day 32, OFE 4, minutes 20–25. Same Zygore texture as H298.
        // After the first deposition reach, Tc is increasing and there is
        // no interrill input. A coarse RK step falsely re-enters deposition.
        let mut enrichment = cedar_298_hour().enrichment.unwrap();
        enrichment.fidel = [0.; 5];
        enrichment.tcf1 = [0.; 5];
        enrichment.inflow_fractions = Some([
            0.03640000015497208,
            0.1809999823570251,
            0.2520000010728836,
            0.3297276730813973,
            0.200872343333722,
        ]);
        let profile = [
            (0., 0.4745),
            (0.0595, 0.4745),
            (0.209, 0.5952),
            (0.358, 0.4678),
            (0.433, 0.4528),
            (0.5075, 0.4590),
            (0.7315, 0.3700),
            (0.8805, 0.3743),
            (1., 0.2481),
        ];
        let input = DirectWave1ContinuityInputs {
            enabled: true,
            enrichment: Some(enrichment),
            segments: derive_wave1_slope_segments(&profile, 152.36, 0.4745 / 1.0750857423524718)
                .unwrap(),
            inter_ofe: Some(Wave1InterOfeContinuity {
                shrspv_pa: 2.93266263159634,
                tcprev_kg_s_m: 0.18576700310043762,
                ktrprv: 1.0086773990870634,
                prior_shear_last: (
                    0.6542223942265438,
                    0.1356860626574652,
                    0.00014102171020348688,
                ),
                prior_transport_last: (
                    0.6549027161942814,
                    0.13514612916357854,
                    6.332363525379805e-7,
                ),
            }),
            peakro_m_s: 9.693488234319148e-10,
            runoff_depth_m: 2.908046496941097e-7,
            qin_m2_s: 0.00031263390576834557,
            efflen_m: 152.36000061035156,
            slplen_m: 152.36,
            cntlen_m: 152.36,
            rspace_m: 1.0,
            width_m: 0.21313299238681793,
            field_width_m: 43.2,
            effdrn_s: 300.0,
            effdrr_s: 300.0,
            kr_s_m: 2.2322727272727275e-5,
            kradjf: 0.13068048250402506,
            shcrit_pa: 1.0,
            tcadjf: 2.0,
            detinr_kg_s_m2: 0.0,
            shrsol_pa: 0.019893460352798414,
            tcend_kg_s_m: 3.671074153768756e-8,
            ktrato: 7.643149279945214e-5,
            veleff_m_s: 0.00023337740497063743,
            beta: 1.0,
            strldn: 4750.730755607196,
            surface_frozen: false,
            theta_suppressed: true,
        };
        let r = distributed_quantum(&input).unwrap();
        assert!(r.load.len() > DIRECT_WAVE1_GRID_POINTS);
        let kg = r.exported_sediment_kg_m * input.field_width_m;
        let available = r.inflow_sediment_kg_m * input.field_width_m + r.total_detachment_kg;
        assert!(kg > 0. && kg < available);
        // Allow one rounding unit per station in the gross mass sum.
        assert!(
            (available - r.total_deposition_kg - kg).abs()
                <= r.load.len() as f64 * f64::EPSILON * available
        );
        // A genuinely missing supply must still fail at the finest trial.
        let mut missing = input;
        missing.enrichment.as_mut().unwrap().inflow_fractions = Some([0.; 5]);
        assert!(matches!(
            distributed_quantum(&missing),
            Err(DirectRuntimeError::ClassSupplyDeficit { .. })
        ));
    }

    #[test]
    fn cedar_298_1993_deposition_cannot_create_sediment() {
        // Rust 122577e, Cedar 1/8 conductivity, Kcb 1.00, OFE 3,
        // 1993 day 341 hour 19. Same profile as the 1990 test.
        let mut hour = DirectWave1ContinuityInputs {
            peakro_m_s: 8.057389067062104e-8,
            runoff_depth_m: 0.0002900660037994385,
            width_m: 0.1695585548877716,
            kradjf: 0.03,
            tcadjf: 1.0000000004172325,
            detinr_kg_s_m2: 1.4417345091885403e-10,
            shrsol_pa: 0.032486159631799856,
            tcend_kg_s_m: 1.3375806921273268e-6,
            ktrato: 0.0032008892103700276,
            beta: 0.5,
            surface_frozen: false,
            theta_suppressed: false,
            ..cedar_298_hour()
        };
        // Restore the exact interrill class shares recorded for this hour.
        hour.enrichment.as_mut().unwrap().fidel = [
            0.03640000015497208,
            0.18099998235702514,
            0.2520000010728836,
            0.3297276730813972,
            0.200872343333722,
        ];
        let result = compute_direct_wave1_continuity_quantum(&hour, true).unwrap();
        // No upstream supply or above-critical shear. All exported mass
        // must have entered as interrill input over this hour.
        let supply = hour.detinr_kg_s_m2 * hour.effdrr_s * hour.slplen_m;
        assert!(result.exported_sediment_kg_m > 0.);
        let fractions = result.exit_class_fractions.unwrap();
        for (input, output) in hour.enrichment.unwrap().fidel.into_iter().zip(fractions) {
            assert!((0.0..=supply * input).contains(&(result.exported_sediment_kg_m * output)));
        }
        assert!((fractions.iter().sum::<f64>() - 1.).abs() <= 5. * f64::EPSILON);
    }

    #[test]
    fn cedar_298_keeps_positive_transport_and_source_free_balance() {
        let mut hour = cedar_298_hour();
        let old = WB11_ZERO_THRESHOLD;
        for ratio in [hour.ktrato, old.next_down(), old, old.next_up()] {
            hour.ktrato = ratio;
            let result = compute_direct_wave1_continuity_quantum(&hour, true).unwrap();
            assert!(result.active && result.qout_m2_s > 0.);
            // With no runon, the first segment's capacity is linear in x.
            let expected = hour.segments[0].b * 0.1 * ratio;
            assert_eq!(result.tcap[10], expected);
            assert_eq!(result.total_detachment_kg, 0.);
            assert_eq!(result.total_deposition_kg, 0.);
            assert_eq!(result.exported_sediment_kg_m, 0.);
            assert_eq!(
                result.exit_class_fractions.unwrap(),
                hour.enrichment.as_ref().unwrap().fidel
            );
        }
    }

    #[test]
    fn cedar_298_rejects_invalid_transport_ratios() {
        let mut hour = cedar_298_hour();
        for ratio in [
            0.,
            -f64::EPSILON,
            f64::NAN,
            f64::INFINITY,
            f64::NEG_INFINITY,
        ] {
            hour.ktrato = ratio;
            assert!(matches!(
                compute_direct_wave1_continuity_quantum(&hour, true),
                Err(DirectRuntimeError::DirectDomainViolation {
                    field: "erosion.wave1.ktrato"
                })
            ));
        }
    }

    #[test]
    fn cedar_298_tiny_capacity_deposits_only_available_classes() {
        // Give the frozen receiver a uniform slope and upstream sediment.
        // qin = qout / 2 and phi = 1 give capacity C = k (1+x)/2.
        // During deposition d((1+x)L)/dx = C, so L(1) = (L(0) + 3k/4)/2.
        let mut hour = cedar_298_hour();
        hour.segments = vec![DirectWave1SlopeSegment {
            xu: 0.,
            xl: 1.,
            a: 0.,
            b: 1.,
        }];
        hour.qin_m2_s = hour.peakro_m_s * hour.efflen_m / 2.;
        hour.veleff_m_s = hour.qin_m2_s / hour.cntlen_m;
        let mix = hour.enrichment.as_mut().unwrap();
        let incoming = mix.fidel;
        mix.inflow_fractions = Some(incoming);
        let old = WB11_ZERO_THRESHOLD;
        for k in [hour.ktrato, old.next_down(), old, old.next_up()] {
            hour.ktrato = k;
            hour.strldn = 2. * k;
            let result = compute_direct_wave1_continuity_quantum(&hour, true).unwrap();
            let expected = (hour.strldn + 0.75 * k) / 2.;
            let toe = *result.load.last().unwrap();
            assert!(
                (toe - expected).abs() <= 4. * f64::EPSILON * expected,
                "{toe} {expected}"
            );
            assert_eq!(result.total_detachment_kg, 0.);
            let exiting = result.exit_class_fractions.unwrap();
            let mut deposited = 0.;
            for (supply, fraction) in incoming.into_iter().zip(exiting) {
                let out = toe * fraction;
                let available = hour.strldn * supply;
                assert!((0.0..=available).contains(&out), "{out} {available}");
                deposited += available - out;
            }
            assert!((deposited + toe - hour.strldn).abs() <= 5. * f64::EPSILON * hour.strldn);
        }
    }
}
