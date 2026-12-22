// Modified by Roger Lew for WEPP-Forest, December 2026. Derived from openWEPP ce22bcd (Apache-2.0).
//! Wave-1 particle-class enrichment (E.4 / Increment 3): the `enrich.for`
//! port. The flow composition `frcflw` is per-quantum solver state,
//! blended at every enrichment call point (`enrich.for` do-10),
//! re-proportioned through each deposition region (do-30 analytic
//! per-class solution and supply-constrained redistribution), and
//! summarized at the OFE end as the specific-surface-area enrichment
//! ratio (`iendfg` arm). Source-intent: `enrich.for` +
//! `route.for:235/250/448/473` call points. The TOTAL load remains the
//! routing authority (`SC-SED-001` hold criterion: the class solve
//! re-normalizes to the total, never redefines it).

use super::{DirectRuntimeError, ErosionParticleClass, validate_finite};

/// Class-count alias (the enrichment arrays are all 5-class).
const CLASS_COUNT: usize = 5;
/// Legacy `phi` caps (`enrich.for`: ±100000).
const ENRICH_MAX_PHI: f64 = 100_000.0;
/// Legacy `pkro` significance threshold (`enrich.for`: 1e-15).
const ENRICH_PKRO_ZERO: f64 = 1.0e-15;
/// Legacy `term4a` underflow floor (`enrich.for`: 1e-8).
const ENRICH_TERM4A_FLOOR: f64 = 1.0e-8;
/// Legacy `ldtop` activation threshold for the do-10 blend (1e-5).
const ENRICH_BLEND_LDTOP_MIN: f64 = 1.0e-5;
/// Legacy SSA constants (`enrich.for:187-190`), m²/g-class scale.
const SSA_SAND: f64 = 0.05;
const SSA_SILT: f64 = 4.0;
const SSA_CLAY: f64 = 20.0;
const SSA_ORG: f64 = 1000.0;

/// Static per-quantum enrichment operands (assembled with the quantum).
#[derive(Debug, Clone, PartialEq)]
pub struct Wave1EnrichmentInputs {
    /// The five classes with mineralogy (`prtcmp` per-OFE lineage).
    pub classes: [ErosionParticleClass; CLASS_COUNT],
    /// Per-class transport shares at the normalizing shear
    /// (`yalin.for:157` `tcf1`).
    pub tcf1: [f64; CLASS_COUNT],
    /// Delivered interrill composition after class-specific retention
    /// on cropland (Forest PARAM). Other land uses retain soil fractions.
    pub fidel: [f64; CLASS_COUNT],
    /// Surface-soil specific surface area (`enrich.for:148-151`
    /// `ssasol`), per-OFE.
    pub ssasol: f64,
    /// Upstream flow composition for the `route.for:142-160`
    /// initialization; `None` for a no-inflow quantum (local `frac`).
    pub inflow_fractions: Option<[f64; CLASS_COUNT]>,
}

/// Nondimensional WEPP loads and composition at a deposition reach.
/// Used to partition the sink among the contributing OFEs and days.
#[derive(Debug, Clone, PartialEq)]
pub struct DepositRegion {
    pub top: f64,
    pub bottom: f64,
    pub inlet: f64,
    pub outlet: f64,
    pub fractions: [f64; CLASS_COUNT],
}

/// Mutable per-quantum enrichment state threaded through the route.
#[derive(Debug, Clone, PartialEq)]
pub struct Wave1EnrichmentState {
    pub regions: Option<Vec<DepositRegion>>,
    /// Flow composition `frcflw` (unit-sum while flow exists).
    pub frcflw: [f64; CLASS_COUNT],
    /// Load at the end of the previous deposition region / top of the
    /// current detachment stretch (`route.for` `lddend`).
    pub lddend: f64,
    /// Distance at the start of the current detachment stretch
    /// (`route.for` `xdetst`).
    pub xdetst: f64,
    /// Specific-surface-area enrichment ratio, set by the terminal call.
    pub enrichment_ratio: Option<f64>,
}

// Forest ENRCLASSES. Each redistribution fixes at least one class at its
// supply limit. Uncapped classes keep their relative analytic weights.
fn allocate_classes(
    target: f64,
    mut weights: [f64; CLASS_COUNT],
    supply: [f64; CLASS_COUNT],
) -> Result<[f64; CLASS_COUNT], DirectRuntimeError> {
    let mut fractions = [0.; CLASS_COUNT];
    if target <= 0. {
        return Ok(fractions);
    }
    let supply = supply.map(|value| value.max(0.));
    let total = supply.iter().sum::<f64>();
    if target - total > CLASS_COUNT as f64 * f64::EPSILON * target || total == 0. {
        return Err(DirectRuntimeError::ClassSupplyDeficit {
            routed: target,
            supply,
        });
    }
    let feasible = target.min(total);
    // Allocate in fractions of the target so a trace target does not
    // underflow when split into otherwise representable class fractions.
    let mut capacity = supply.map(|cap| cap.min(feasible) / feasible);
    let mut remaining = 1.;
    for _ in 0..CLASS_COUNT {
        for (w, cap) in weights.iter_mut().zip(capacity) {
            if cap == 0. {
                *w = 0.;
            }
        }
        let mut sum = weights.iter().sum::<f64>();
        if sum == 0. {
            weights = core::array::from_fn(|i| if capacity[i] > 0. { supply[i] } else { 0. });
            sum = weights.iter().sum();
        }
        if remaining <= 0. || sum == 0. {
            break;
        }
        let shares = weights.map(|w| remaining * (w / sum));
        let mut capped = false;
        for i in 0..CLASS_COUNT {
            if shares[i] > capacity[i] {
                fractions[i] = capacity[i];
                capacity[i] = 0.;
                capped = true;
            }
        }
        if !capped {
            for i in 0..CLASS_COUNT {
                fractions[i] += shares[i];
            }
            break;
        }
        remaining = 1. - fractions.iter().sum::<f64>();
    }
    Ok(fractions)
}

impl Wave1EnrichmentState {
    /// `route.for:117/123` + `:142-160`: initialize the flow composition —
    /// inflow present carries the upstream composition, else the local
    /// detached `frac`; no outflow zeroes the composition.
    #[must_use]
    pub fn initialize(
        inputs: &Wave1EnrichmentInputs,
        qout_positive: bool,
        qin_positive: bool,
        strldn: f64,
    ) -> Self {
        let frcflw = if !qout_positive {
            [0.0; CLASS_COUNT]
        } else if qin_positive {
            match inputs.inflow_fractions {
                Some(fractions) => fractions,
                None => core::array::from_fn(|index| inputs.classes[index].frac),
            }
        } else {
            core::array::from_fn(|index| inputs.classes[index].frac)
        };
        Self {
            regions: None,
            frcflw,
            lddend: strldn,
            xdetst: 0.0,
            enrichment_ratio: None,
        }
    }

    /// `enrich.for` do-10: blend the composition of the load reaching a
    /// call point from the inflow-surviving, rill-detached, and
    /// interrill-detached contributions.
    fn blend(&mut self, inputs: &Wave1EnrichmentInputs, xtop: f64, ldtop: f64, theta: f64) {
        // The distributed source ledger needs the actual mixture even
        // below the legacy cutoff (1143, 2020/356, OFE 5). Otherwise
        // outgoing classes can exceed the material supplied.
        if ldtop <= 0. || (self.regions.is_none() && ldtop <= ENRICH_BLEND_LDTOP_MIN) {
            return;
        }
        let intlod = theta * (xtop - self.xdetst);
        let rillod = (ldtop - self.lddend - intlod).max(0.0);
        for (index, fraction) in self.frcflw.iter_mut().enumerate() {
            *fraction = (*fraction * self.lddend
                + inputs.classes[index].frac * rillod
                + inputs.fidel[index] * intlod)
                / ldtop;
        }
    }

    /// One deposition-region enrichment call (`route.for:235/250/448`
    /// sites): do-10 blend, then the do-30 per-class analytic
    /// re-proportion over `[xtop, xbot]` with the class supply limits.
    /// Caller updates `lddend`/`xdetst` afterwards, exactly
    /// like the legacy call sites.
    #[allow(clippy::too_many_arguments, clippy::too_many_lines)]
    pub fn deposition_region(
        &mut self,
        inputs: &Wave1EnrichmentInputs,
        operands: &Wave1EnrichmentRegionOperands,
        xtop: f64,
        xbot: f64,
        ldtop: f64,
        ldbot: f64,
    ) -> Result<(), DirectRuntimeError> {
        self.blend(inputs, xtop, ldtop, operands.theta);
        if operands.qout_m2_s <= 0.0 {
            return Ok(());
        }

        let pkro = operands.pkro;
        let tmpvr2 = xbot + operands.qostar;
        let tmpvr3 = xtop + operands.qostar;
        let tmpvr4 = tmpvr2 * tmpvr2;
        let tmpvr5 = tmpvr3 * tmpvr3;

        let mut gend = [0.0_f64; CLASS_COUNT];
        let mut gu = [0.0_f64; CLASS_COUNT];
        let mut ftheta = [0.0_f64; CLASS_COUNT];
        let mut supply = [0.; CLASS_COUNT];
        for index in 0..CLASS_COUNT {
            let tmpvr1 = operands.ktrato * inputs.tcf1[index];
            let aa = tmpvr1 * operands.atc;
            let bb = tmpvr1 * operands.btc;
            let cc = tmpvr1 * operands.ctc;
            ftheta[index] = inputs.fidel[index] * operands.theta;
            gu[index] = self.frcflw[index] * ldtop;
            let phi = if pkro.abs() > ENRICH_PKRO_ZERO {
                (operands.beta * inputs.classes[index].fall_m_s / pkro)
                    .clamp(-ENRICH_MAX_PHI, ENRICH_MAX_PHI)
            } else if operands.qostar >= 0.0 {
                ENRICH_MAX_PHI
            } else {
                -ENRICH_MAX_PHI
            };
            let mut ratio = tmpvr3 / tmpvr2;
            if operands.qostar >= 0.0 && ratio > 1.0 {
                ratio = 1.0;
            }
            let (ratio2, expon) = super::wave1_undflo(ratio, phi);
            let coef1 = phi * aa / (phi + 2.0);
            let coef2 = (phi * bb + ftheta[index] - 2.0 * aa * phi * operands.qostar) / (1.0 + phi);
            let term1 = coef1 * tmpvr4;
            let term2 = coef2 * tmpvr2;
            let term3 = aa * operands.qostar * operands.qostar - bb * operands.qostar + cc;
            // Legacy `term4a`/`term4b` — renamed for the lint, same math.
            let mut survivor_factor = ratio2.powf(expon);
            if survivor_factor < ENRICH_TERM4A_FLOOR {
                survivor_factor = 0.0;
            }
            let survivor_load = gu[index] - coef1 * tmpvr5 - coef2 * tmpvr3 - term3;
            gend[index] = (term1 + term2 + term3 + survivor_factor * survivor_load).max(0.0);
            validate_finite("erosion.enrich.gend", gend[index])?;
            supply[index] = gu[index] + ftheta[index] * (xbot - xtop);
        }

        self.frcflw = allocate_classes(ldbot, gend, supply)?;
        if let Some(regions) = &mut self.regions {
            regions.push(DepositRegion {
                top: xtop,
                bottom: xbot,
                inlet: ldtop,
                outlet: ldbot,
                fractions: self.frcflw,
            });
        }
        Ok(())
    }

    /// The terminal OFE-end call (`route.for:473`, `iendfg = 1`):
    /// do-10 blend at `xtop = 1` with `ldtop = ldbot = ldlast`, then the
    /// specific-surface-area enrichment ratio.
    pub fn terminal(
        &mut self,
        inputs: &Wave1EnrichmentInputs,
        theta: f64,
        ldlast: f64,
        qout_positive: bool,
    ) -> Result<(), DirectRuntimeError> {
        self.blend(inputs, 1.0, ldlast, theta);
        let mut sumssa = 0.0;
        for (index, fraction) in self.frcflw.iter_mut().enumerate() {
            if !qout_positive {
                *fraction = 0.0;
            }
            let class = &inputs.classes[index];
            let ssased = *fraction
                * ((class.frsnd * SSA_SAND + class.frslt * SSA_SILT + class.frcly * SSA_CLAY)
                    / (1.0 + class.frorg)
                    + class.frorg * SSA_ORG / 1.73);
            sumssa += ssased;
        }
        if inputs.ssasol <= 0.0 {
            return Err(DirectRuntimeError::DirectDomainViolation {
                field: "erosion.enrich.ssasol",
            });
        }
        let ratio = sumssa / inputs.ssasol + 0.005;
        validate_finite("erosion.enrich.enrato", ratio)?;
        self.enrichment_ratio = Some(ratio);
        Ok(())
    }

    /// Composition sanity envelope (`TOL-SED-006`, `INV-SED-017` (c)):
    /// legacy NEVER re-normalizes after a do-10 blend — when `rillod`
    /// floors on a transport-capacity-limited stretch the blend sum
    /// legitimately exceeds 1 by percent scale, and the legacy ER
    /// consumes that raw sum (`enrich.for` has no gate at all). Only a
    /// do-30 re-proportion normalizes exactly. The gate here is
    /// therefore a CORRUPTION envelope (`[0.5, 1.5]` while flow
    /// exists), not a closure law; the published per-class split keeps
    /// its own tight `TOL-SED-005` closure by normalizing at the
    /// publication boundary.
    pub fn validate_unit_sum(&self, qout_positive: bool) -> Result<(), DirectRuntimeError> {
        if !qout_positive {
            return Ok(());
        }
        let sum: f64 = self.frcflw.iter().sum();
        if sum != 0.0 && !(0.5..=1.5).contains(&sum) {
            return Err(DirectRuntimeError::DirectClosureToleranceExceeded {
                field: "erosion.enrich.frcflw_unit_sum",
            });
        }
        Ok(())
    }
}

/// The per-region operands the route supplies at each enrichment call
/// point (segment transport coefficients + the day drivers).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Wave1EnrichmentRegionOperands {
    pub atc: f64,
    pub btc: f64,
    pub ctc: f64,
    pub ktrato: f64,
    pub qostar: f64,
    pub theta: f64,
    pub beta: f64,
    /// The deposition driver `(qout − qin)/slplen` — the SAME operand the
    /// total-load `phi` uses (`param.for:593-625`).
    pub pkro: f64,
    pub qout_m2_s: f64,
}

/// `enrich.for:148-151`: the surface-soil specific surface area from the
/// OFE's texture + organic matter — the ER denominator, per-OFE.
pub fn erosion_surface_soil_ssa(
    sand: f64,
    silt: f64,
    clay: f64,
    orgmat: f64,
) -> Result<f64, DirectRuntimeError> {
    for (field, value) in [
        ("erosion.enrich.ssa_sand", sand),
        ("erosion.enrich.ssa_silt", silt),
        ("erosion.enrich.ssa_clay", clay),
        ("erosion.enrich.ssa_orgmat", orgmat),
    ] {
        validate_finite(field, value)?;
        if value < 0.0 {
            return Err(DirectRuntimeError::DirectDomainViolation { field });
        }
    }
    let ssasol = orgmat * SSA_ORG / 1.73
        + (sand * SSA_SAND + silt * SSA_SILT + clay * SSA_CLAY) / (1.0 + orgmat);
    validate_finite("erosion.enrich.ssasol", ssasol)?;
    Ok(ssasol)
}

#[cfg(test)]
mod class_supply_tests {
    use super::*;

    #[test]
    fn distributed_blend_keeps_positive_supply_below_the_forest_cutoff() {
        let mut classes =
            super::super::erosion_particle_composition(&super::super::ErosionTextureInputs {
                sand: 0.4,
                silt: 0.4,
                clay: 0.2,
                orgmat: 0.01,
            })
            .unwrap();
        for (i, c) in classes.iter_mut().enumerate() {
            c.frac = if i == 1 { 1. } else { 0. };
        }
        let incoming = [1., 0., 0., 0., 0.];
        let inputs = Wave1EnrichmentInputs {
            classes,
            fidel: [0.; 5],
            tcf1: [0.; 5],
            ssasol: 1.,
            inflow_fractions: Some(incoming),
        };
        let x = ENRICH_BLEND_LDTOP_MIN;
        for load in [0., x.next_down(), x, x.next_up()] {
            for distributed in [false, true] {
                let mut state = Wave1EnrichmentState::initialize(&inputs, true, true, load / 2.);
                if distributed {
                    state.regions = Some(Vec::new());
                }
                state.blend(&inputs, 1., load, 0.);
                if load == 0. || (!distributed && load <= x) {
                    assert_eq!(state.frcflw, incoming);
                } else {
                    assert_eq!(
                        state.frcflw.map(|x| x * load),
                        [load / 2., load / 2., 0., 0., 0.]
                    );
                }
            }
        }
    }

    #[test]
    fn hangman_trace_load_keeps_the_analytic_composition() {
        let weights = [8.93712101e-12, 7.32028869e-18, 0., 0., 0.];
        let supply = [
            1.07654927e-11,
            8.88360108e-16,
            7.78493423e-16,
            7.78493423e-16,
            7.78493423e-16,
        ];
        let fractions = allocate_classes(9.68801941e-17, weights, supply).unwrap();
        let total: f64 = weights.iter().sum();
        for (fraction, weight) in fractions.into_iter().zip(weights) {
            assert!((fraction - weight / total).abs() <= f64::EPSILON);
        }
    }

    #[test]
    fn caps_and_zero_weights_respect_the_available_mass() {
        for (weights, capacity, expected) in [
            (
                [8., 1., 1., 0., 0.],
                [0.2, 0.3, 1., 0., 0.],
                [0.2, 0.3, 0.5, 0., 0.],
            ),
            ([0.; 5], [1., 0., 3., 0., 0.], [0.25, 0., 0.75, 0., 0.]),
            (
                [1., 0., 0., 0., 0.],
                [0.25, 0.25, 0.5, 0., 0.],
                [0.25, 0.25, 0.5, 0., 0.],
            ),
        ] {
            for target in [1., 1e-35] {
                let caps = capacity.map(|v| target * v);
                let actual = allocate_classes(target, weights, caps).unwrap();
                for i in 0..5 {
                    assert!((actual[i] - expected[i]).abs() <= f64::EPSILON);
                    assert!(actual[i] >= 0. && actual[i] * target <= caps[i] * (1. + f64::EPSILON));
                }
            }
        }
        let smallest = f64::from_bits(1);
        assert_eq!(
            allocate_classes(smallest, [1., 1., 0., 0., 0.], [smallest; 5]).unwrap(),
            [0.5, 0.5, 0., 0., 0.]
        );
        assert_eq!(allocate_classes(0., [1.; 5], [0.; 5]).unwrap(), [0.; 5]);
        assert!(allocate_classes(1e-35, [1.; 5], [0.; 5]).is_err());
        assert!(allocate_classes(1., [1.; 5], [0.1; 5]).is_err());
        assert!(allocate_classes(1., [1.; 5], [1. - f64::EPSILON, 0., 0., 0., 0.]).is_ok());
    }
}
