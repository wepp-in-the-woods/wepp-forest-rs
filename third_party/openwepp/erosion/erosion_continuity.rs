// Modified by Roger Lew for WEPP-Forest, December 2026. Derived from openWEPP ce22bcd (Apache-2.0).
//! Wave-1 hillslope sediment-continuity spatial solver (single OFE).
//!
//! Source-intent port (ADR-0024, baseline `dac3c950`) of the legacy
//! normalized-space steady-state sediment-continuity solve:
//! `route.for` -> `erod.for`/`runge.for` (RK4 detachment march) +
//! `xcrit.for`/`root.for` (shear-regime classification) +
//! `depc.for`/`depeqs.for`/`depend.for`/`depos.for` (analytic deposition),
//! with the `param.for`/`xinflo.for` normalization and the `sloss.for`
//! denormalization identity. Governing contract: `SC-SED-001`
//! (INV-SED-001..003, -006, -007, -010). Legacy is source-intent authority,
//! never a magnitude oracle (ADR-0017).
//!
//! The whole solve runs in the legacy nondimensional space: `x in [0,1]`
//! over 101 grid points `x_i = i * 0.01`, sediment load `G` normalized by
//! `tcend`, drivers `eta/tauc/theta/phi`, shear polynomial
//! `tau_f = (a x^2 + b x + c)^(2/3)` and transport polynomial
//! `(atc x^2 + btc x + ctc) * ktrato`. Dimensional sediment is recovered at
//! the OFE exit via `tcend` (`sloss.for`).
//!
//! Grid indexing: legacy point `i` (1-based, `xinput(i) = (i-1)*0.01`)
//! maps to 0-based index `i - 1` here; legacy bound `i < 102` therefore
//! reads `index < 101` (`DIRECT_WAVE1_GRID_POINTS`).

use super::WB11_ZERO_THRESHOLD;

use super::{DirectRuntimeError, validate_finite, validate_nonnegative_direct_m};

/// Number of nondimensional grid points per OFE (`xinput(101)` in legacy).
pub const DIRECT_WAVE1_GRID_POINTS: usize = 101;
/// Default nondimensional march step (`runge.for` interior step).
const WAVE1_GRID_DX: f64 = 0.01;
/// Normalized-position tolerance used only to decide whether a numerical
/// sub-march begins exactly on the preceding diagnostic grid point.
const WAVE1_GRID_ALIGNMENT_ABS_TOL: f64 = 32.0 * f64::EPSILON;
/// Shear exponent used by the RK4 march (`runge.for`/`erod.for`
/// `exp(0.666667*log(xterm))`).
const WAVE1_MARCH_SHEAR_EXPONENT: f64 = 0.666_667;
/// Shear exponent used by the regime classifier (`shear.for` `0.66666667`).
const WAVE1_CLASSIFIER_SHEAR_EXPONENT: f64 = 0.666_666_67;
/// Classifier shear floor (`shear.for`: `if (shear.le.0.0) shear = 0.0001`).
const WAVE1_CLASSIFIER_SHEAR_FLOOR: f64 = 0.0001;
/// Uniform-segment critical-crossing sentinel (`xcrit.for:95`).
const WAVE1_XCRIT_UNIFORM_SENTINEL: f64 = 1000.0;
/// `depend.for` Newton iteration cap.
const WAVE1_DEPEND_MAX_ITERS: usize = 10;
/// `depend.for:197` residual acceptance (`abs(f) <= 0.001`).
const WAVE1_DEPEND_RESIDUAL_TOL: f64 = 0.001;
/// `depend.for:114` decreasing-flow initial trial step.
const WAVE1_DEPEND_STEP_NEGATIVE: f64 = 0.0001;
/// `depend.for:108` flow-end proximity guard on `xu + qostar`.
const WAVE1_DEPEND_XU_QOSTAR_NEAR_ZERO: f64 = 0.0001;
/// `undflo.for` power-underflow guard (`abs(expon*log10(factor)) > 30`).
const WAVE1_UNDFLO_POWER: f64 = 30.0;
/// `param.for:234` transport-capacity normalization floor.
pub(super) const WAVE1_TCEND_FLOOR: f64 = 1.0e-10;
/// `param.for:608` `pkro` near-zero threshold for the `phi` branch.
const WAVE1_PKRO_ZERO_THRESHOLD: f64 = 1.0e-15;
/// `param.for:624` deposition-parameter cap (`abs(phi) <= 100000`).
const WAVE1_MAX_PHI: f64 = 100_000.0;
/// `xinflo.for:154` discharge-delta threshold for `qostar`.
const WAVE1_QOSTAR_DELTA_THRESHOLD: f64 = 1.0e-10;
/// `xinflo.for:175` `qostar == -1` displacement.
const WAVE1_QOSTAR_MINUS_ONE_SHIFT: f64 = -1.001;
/// `xinflo.for:195` decreasing-flow `qostar` floor magnitude.
const WAVE1_QOSTAR_DECREASING_FLOOR: f64 = 0.000_01;
/// `contin.for:977` event-size bypass: runoff depth bound (m).
const WAVE1_PASSBY_RUNOFF_M: f64 = 0.010;
/// `contin.for:977` event-size bypass: peak runoff rate bound (m/s).
const WAVE1_PASSBY_PEAKRO_M_S: f64 = 2.78e-6;
/// SC-SED-001 sandy transport adjustment floor (INV-SED-006).
const WAVE1_MIN_TCADJF: f64 = 0.30;
/// Exact telescoping publication-closure tolerance (relative). The two
/// sides of the gate are the same telescoped sum evaluated two ways, so
/// this bound only absorbs floating-point accumulation order.
const WAVE1_PUBLICATION_CLOSURE_REL_TOL: f64 = 1.0e-9;
/// Continuity flux-closure tolerance (relative to total |dG|): bounds the
/// matched-order quadrature-vs-solution gap on contiguous, unclamped,
/// same-region blocks (SC-SED-001 TOL-SED-008). This is a
/// **discretization-consistency** bound, NOT the mass-balance law — that is
/// the separate `WAVE1_PUBLICATION_CLOSURE_REL_TOL` (TOL-SED-007).
const WAVE1_FLUX_CLOSURE_REL_TOL: f64 = 5.0e-3;
/// Absolute floor for both closure gates in nondimensional load units.
const WAVE1_CLOSURE_ABS_FLOOR: f64 = 1.0e-9;

/// Static normalized slope-segment fit (`profil.for`): within segment `k`,
/// the local slope normalized by `avgslp` is `s*(x) = a*x + b` on
/// `x in [xu, xl]` (nondimensional distances).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct DirectWave1SlopeSegment {
    pub xu: f64,
    pub xl: f64,
    pub a: f64,
    pub b: f64,
}

/// Inter-OFE shear/transport continuity operands (`param.for:184-196` +
/// `:249-390`, the `INV-SED-008` Eq. [11.4.x] family): the receiving OFE's
/// coefficient polynomials are re-derived so shear and transport capacity
/// are continuous across the OFE boundary. `shrspv`/`tcprev`/`ktrprv` are
/// receiver-side derivations from `qin` + the PRIOR lane's static slopes;
/// the `*lst` coefficient sets are the prior lane's solve-final values
/// (the legacy Fortran-`save` state).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Wave1InterOfeContinuity {
    /// Shear at the inflow discharge on the prior OFE's AVERAGE slope
    /// (`sheart(qin·rspace, cnslp_{i-1})`, floored 1e-6 Pa).
    pub shrspv_pa: f64,
    /// Prior-boundary transport capacity `trcoef(shrtp1)·shrspv^1.5`.
    pub tcprev_kg_s_m: f64,
    /// Prior-boundary transport-coefficient ratio
    /// `trcoef((shrtp1+shrspv)/2) / trcoef(shrtp1)`.
    pub ktrprv: f64,
    /// Prior lane's final shear coefficients (`anflst`, `bnflst`, `cnflst`).
    pub prior_shear_last: (f64, f64, f64),
    /// Prior lane's final transport coefficients
    /// (`atclst`, `btclst`, `ctclst`).
    pub prior_transport_last: (f64, f64, f64),
}

/// Typed operand payload for the Wave-1 continuity solve. Every field is a
/// required operand with a legacy lineage (`param.for`/`xinflo.for`); absent
/// or invalid operands are typed hard errors (no defaults, no proxies).
#[derive(Debug, Clone, PartialEq)]
pub struct DirectWave1ContinuityInputs {
    pub enabled: bool,
    /// Upstream continuity operands. Absent on OFE 1 and for clean
    /// distributed return flow with no upstream surface discharge.
    pub inter_ofe: Option<Wave1InterOfeContinuity>,
    /// E.4 enrichment operands; `None` skips the class-composition state
    /// entirely (crafted/legacy-instrument quanta) — the production
    /// assembly always supplies them.
    pub enrichment: Option<Box<super::Wave1EnrichmentInputs>>,
    /// Normalized slope segments from the slope profile (`profil.for` fit).
    pub segments: Vec<DirectWave1SlopeSegment>,
    /// Peak runoff rate (m/s) — legacy `peakro(iplane)`.
    pub peakro_m_s: f64,
    /// Event runoff depth (m) — legacy `runoff(iplane)`; activation gate.
    pub runoff_depth_m: f64,
    /// Unit inflow discharge from the upstream OFE (m^2/s); 0 for OFE-1.
    pub qin_m2_s: f64,
    /// Effective flow-path length (m) — legacy `efflen(iplane)`.
    pub efflen_m: f64,
    /// OFE slope length (m) — legacy `slplen(iplane)`.
    pub slplen_m: f64,
    /// Contouring length (m) — legacy `cntlen(iplane)`; equals `slplen`
    /// without contours (`xinflo.for:147`).
    pub cntlen_m: f64,
    /// Rill spacing (m) — legacy `rspace(iplane)`.
    pub rspace_m: f64,
    /// Rill width (m) — legacy `width(iplane)`.
    pub width_m: f64,
    /// Hillslope field width (m) — legacy `fwidth`; publication area scale.
    pub field_width_m: f64,
    /// Effective runoff duration (s) — legacy `effdrn = runoff/peakro`
    /// (`irs.for:725`); the WB16 `runoff_duration_s` surface.
    pub effdrn_s: f64,
    /// Duration of rainfall excess (s) — legacy `effdrr`.
    pub effdrr_s: f64,
    /// Rill erodibility (s/m) — soil file `kr`.
    pub kr_s_m: f64,
    /// Daily rill-erodibility adjustment factor — legacy `kradjf`.
    pub kradjf: f64,
    /// Critical shear (Pa) — soil file `shcrit`.
    pub shcrit_pa: f64,
    /// Daily critical-shear adjustment factor — legacy `tcadjf`
    /// (INV-SED-006: `>= 0.30`).
    pub tcadjf: f64,
    /// Interrill detachment rate (kg s^-1 m^-2) — legacy `detinr`
    /// (`param.for:482`, delivery-ratio and rill-spacing folded upstream).
    pub detinr_kg_s_m2: f64,
    /// Flow shear at the end of the average slope (Pa) — legacy `shrsol`.
    pub shrsol_pa: f64,
    /// Transport capacity at the end of the average slope (kg s^-1 m^-1)
    /// — legacy `tcend = kt * shrsol**1.5`.
    pub tcend_kg_s_m: f64,
    /// Normalized transport coefficient — legacy `ktrato = kt2/kt`.
    pub ktrato: f64,
    /// Effective particle fall velocity (m/s) — legacy `veleff`.
    pub veleff_m_s: f64,
    /// Rainfall-turbulence factor — legacy `beta` (0.5 rain / 1.0 dry).
    pub beta: f64,
    /// Nondimensional inflow sediment load — legacy `strldn`; 0 for OFE-1.
    pub strldn: f64,
    /// Legacy `param.for:396`: surface frozen to the top -> `eata = 0`.
    pub surface_frozen: bool,
    /// Legacy `param.for:530`: snow cover / melt-only / furrow-only day
    /// -> `theta = 0`.
    pub theta_suppressed: bool,
}

impl DirectWave1ContinuityInputs {
    #[must_use]
    pub fn zero() -> Self {
        Self {
            enabled: false,
            inter_ofe: None,
            enrichment: None,
            segments: Vec::new(),
            peakro_m_s: 0.0,
            runoff_depth_m: 0.0,
            qin_m2_s: 0.0,
            efflen_m: 0.0,
            slplen_m: 0.0,
            cntlen_m: 0.0,
            rspace_m: 0.0,
            width_m: 0.0,
            field_width_m: 0.0,
            effdrn_s: 0.0,
            effdrr_s: 0.0,
            kr_s_m: 0.0,
            kradjf: 0.0,
            shcrit_pa: 0.0,
            tcadjf: 0.0,
            detinr_kg_s_m2: 0.0,
            shrsol_pa: 0.0,
            tcend_kg_s_m: 0.0,
            ktrato: 0.0,
            veleff_m_s: 0.0,
            beta: 0.0,
            strldn: 0.0,
            surface_frozen: false,
            theta_suppressed: false,
        }
    }
}

/// Per-point region provenance for the continuity residual accounting.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Wave1PointRegion {
    Untouched,
    Detachment,
    Deposition,
    FlowEnd,
}

/// Wave-1 continuity solve state: normalized drivers, the 101-point grid
/// trajectories, and the denormalized event totals (INV-SED-010 payload
/// operands).
#[derive(Debug, Clone, PartialEq)]
pub struct DirectWave1ContinuityState {
    pub regions: Vec<super::DepositRegion>,
    pub active: bool,
    /// E.4: the ENRICHED exit flow composition (`enrich.for` lineage);
    /// `None` when the quantum ran without enrichment operands.
    pub exit_class_fractions: Option<[f64; 5]>,
    /// E.4: the specific-surface-area enrichment ratio (diagnostic).
    pub enrichment_ratio: Option<f64>,
    /// Hour quanta refused by the FLUX-consistency diagnostic gate
    /// (`erosion.wave1.flux_closure`, the matched-order quadrature
    /// discretization check — NOT the 1e-9 mass-balance law, which stays hard). Refused
    /// quanta contribute zero sediment (a surfaced under-estimate, the
    /// GAP-SED-THAW pattern), never fabricated values.
    pub flux_refused_quanta: u32,
    /// The solve-final shear/transport coefficient sets (the legacy
    /// Fortran-`save` `anflst`/`atclst` families) — the inter-OFE carry
    /// the NEXT lane's continuity rewrite consumes (`param.for:368-390`).
    pub end_shear_coefficients: (f64, f64, f64),
    pub end_transport_coefficients: (f64, f64, f64),
    pub eta: f64,
    pub taucn: f64,
    pub theta: f64,
    pub phi: f64,
    pub qostar: f64,
    pub qout_m2_s: f64,
    pub load: Vec<f64>,
    pub tcap: Vec<f64>,
    pub detach: Vec<f64>,
    /// Exported sediment at the OFE toe (kg per m of hillslope width).
    pub exported_sediment_kg_m: f64,
    /// Inflow sediment at the OFE top (kg per m of hillslope width).
    pub inflow_sediment_kg_m: f64,
    /// Event total detachment for the OFE (kg).
    pub total_detachment_kg: f64,
    /// Event total deposition for the OFE (kg).
    pub total_deposition_kg: f64,
    /// Sediment concentration at the toe (kg/m^3) — `sloss.for:314` form.
    pub sediment_concentration_kg_m3: f64,
    /// Interrill contribution rate surface — legacy `irdgdx` (kg/m^2).
    pub interrill_contribution_kg_m2: f64,
    /// `exported - inflow - (detach - deposition)` residual (kg per m
    /// of width); exact telescoping identity, hard-gated.
    pub publication_closure_residual_kg_m: f64,
    /// Nondimensional continuity flux residual (INV-SED-001 reporting).
    pub flux_closure_residual: f64,
    /// Total |dG| over eligible diagnostic blocks backing the relative gate.
    pub flux_closure_scale: f64,
}

impl DirectWave1ContinuityState {
    #[must_use]
    pub fn inactive() -> Self {
        Self {
            regions: vec![],
            active: false,
            exit_class_fractions: None,
            enrichment_ratio: None,
            flux_refused_quanta: 0,
            end_shear_coefficients: (0.0, 0.0, 0.0),
            end_transport_coefficients: (0.0, 0.0, 0.0),
            eta: 0.0,
            taucn: 0.0,
            theta: 0.0,
            phi: 0.0,
            qostar: 0.0,
            qout_m2_s: 0.0,
            load: Vec::new(),
            tcap: Vec::new(),
            detach: Vec::new(),
            exported_sediment_kg_m: 0.0,
            inflow_sediment_kg_m: 0.0,
            total_detachment_kg: 0.0,
            total_deposition_kg: 0.0,
            sediment_concentration_kg_m3: 0.0,
            interrill_contribution_kg_m2: 0.0,
            publication_closure_residual_kg_m: 0.0,
            flux_closure_residual: 0.0,
            flux_closure_scale: 0.0,
        }
    }
}

/// Shear-regime classification (`xcrit.for` `mshear` 1..5).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Wave1ShearRegime {
    BelowCritical,
    AboveCritical,
    RisingCross,
    FallingCross,
    DoubleCross,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Wave1ShearClassification {
    pub regime: Wave1ShearRegime,
    pub xc1: f64,
    pub xc2: f64,
}

/// Normalized per-segment polynomial coefficients (`xinflo.for`):
/// shear `(a, b, c)` and transport `(atc, btc, ctc)`.
#[derive(Debug, Clone, Copy, PartialEq)]
struct Wave1SegmentCoefficients {
    xu: f64,
    xl: f64,
    a: f64,
    b: f64,
    c: f64,
    atc: f64,
    btc: f64,
    ctc: f64,
}

/// Normalized drivers shared across the OFE solve.
#[derive(Debug, Clone, Copy, PartialEq)]
struct Wave1Drivers {
    eta: f64,
    taucn: f64,
    theta: f64,
    phi: f64,
    ktrato: f64,
    qostar: f64,
    qout_m2_s: f64,
    /// E.4: the deposition driver `(qout − qin)/slplen` retained for the
    /// per-class `φ_i = β·fall_i/pkro` (`enrich.for` do-30).
    pkro: f64,
    /// E.4: the rainfall-presence factor for the per-class `φ_i`.
    beta: f64,
}

/// Mutable 101-point grid state for one OFE solve.
#[derive(Debug, Clone)]
struct Wave1RouteGrid {
    distributed: bool,
    dx: f64,
    load: Vec<f64>,
    tcap: Vec<f64>,
    detach: Vec<f64>,
    region: Vec<Wave1PointRegion>,
    /// Point where a load clamp or floor fired (excluded from the
    /// trapezoid flux-residual accounting; the exact telescoping gate
    /// still covers them).
    clamped: Vec<bool>,
    /// Provenance of the numerical sub-march that committed each interval
    /// ending at this point. Zero means no eligible numerical step. Distinct
    /// zones prevent diagnostic quadrature from spanning coefficient,
    /// critical-shear, or analytic/RK4 branch boundaries.
    diagnostic_zone: Vec<u32>,
    // Independent integral of DEPEQS + interrill supply over each full
    // deposition cell. A steep analytic boundary layer can be sub-grid.
    deposition_integral: Vec<f64>,
    detachment_midpoint_rate: Vec<f64>,
    next_diagnostic_zone: u32,
    /// Index of the last grid point with a committed load (0-based).
    ilast: usize,
}

impl Wave1RouteGrid {
    fn x(&self, index: usize) -> f64 {
        index as f64 * self.dx
    }

    fn new(subdivision: usize) -> Self {
        let points = (DIRECT_WAVE1_GRID_POINTS - 1) * subdivision + 1;
        Self {
            distributed: false,
            dx: WAVE1_GRID_DX / subdivision as f64,
            load: vec![0.0; points],
            tcap: vec![0.0; points],
            detach: vec![0.0; points],
            region: vec![Wave1PointRegion::Untouched; points],
            clamped: vec![false; points],
            diagnostic_zone: vec![0; points],
            deposition_integral: vec![0.; points],
            detachment_midpoint_rate: vec![0.; points],
            next_diagnostic_zone: 1,
            ilast: 0,
        }
    }

    fn begin_diagnostic_zone(&mut self) -> u32 {
        let zone = self.next_diagnostic_zone;
        self.next_diagnostic_zone = self.next_diagnostic_zone.saturating_add(1);
        zone
    }
}

/// Integrate point rates on a uniform Wave-1 grid block using quadrature
/// commensurate with the RK4 detachment march. Even interval counts use
/// Simpson 1/3 pairs; odd counts of at least three reserve the final three
/// intervals for Simpson 3/8. Single detachment intervals use the
/// midpoint reconstructed during the march.
fn wave1_integrate_rate_block(rates: &[f64], dx: f64) -> f64 {
    let intervals = rates.len().saturating_sub(1);
    if intervals == 0 {
        return 0.0;
    }
    if intervals == 1 {
        return 0.5 * dx * (rates[0] + rates[1]);
    }

    let simpson_intervals = if intervals % 2 == 0 {
        intervals
    } else {
        intervals - 3
    };
    let mut integral = 0.0;
    let mut start = 0;
    while start < simpson_intervals {
        integral += dx / 3.0 * (rates[start] + 4.0 * rates[start + 1] + rates[start + 2]);
        start += 2;
    }
    if simpson_intervals < intervals {
        integral += 3.0 * dx / 8.0
            * (rates[start] + 3.0 * rates[start + 1] + 3.0 * rates[start + 2] + rates[start + 3]);
    }
    integral
}

fn wave1_flux_run_residual(grid: &Wave1RouteGrid, theta: f64, start: usize, end: usize) -> f64 {
    if grid.region[end] == Wave1PointRegion::Deposition {
        return (start + 1..=end)
            .map(|i| ((grid.load[i] - grid.load[i - 1]) - grid.deposition_integral[i]).abs())
            .sum();
    }
    if end == start + 1 {
        let left_rate = grid.detach[start] + theta;
        let right_rate = grid.detach[end] + theta;
        let integrated =
            grid.dx / 6. * (left_rate + 4. * grid.detachment_midpoint_rate[end] + right_rate);
        return ((grid.load[end] - grid.load[start]) - integrated).abs();
    }
    let rates: Vec<f64> = (start..=end)
        .map(|index| grid.detach[index] + theta)
        .collect();
    let intervals = end - start;
    let mut offset = 0;
    let mut residual = 0.0;
    while offset < intervals {
        let remaining = intervals - offset;
        let block_intervals = if remaining == 3 {
            3
        } else if remaining >= 2 {
            2
        } else {
            1
        };
        let next = offset + block_intervals;
        let load_change = grid.load[start + next] - grid.load[start + offset];
        let quadrature = wave1_integrate_rate_block(&rates[offset..=next], grid.dx);
        residual += (load_change - quadrature).abs();
        offset = next;
    }
    residual
}

fn wave1_flux_closure(grid: &Wave1RouteGrid, theta: f64) -> (f64, f64) {
    let mut flux_scale = 0.0;
    let mut residual = 0.0;
    let mut interval = 1;
    while interval < grid.load.len() {
        let region = grid.region[interval];
        let zone = grid.diagnostic_zone[interval];
        let eligible = zone != 0
            && region == grid.region[interval - 1]
            && matches!(
                region,
                Wave1PointRegion::Detachment | Wave1PointRegion::Deposition
            )
            && !grid.clamped[interval - 1]
            && !grid.clamped[interval];
        if !eligible {
            interval += 1;
            continue;
        }

        let start = interval - 1;
        let mut end_interval = interval;
        while end_interval + 1 < grid.load.len()
            && grid.diagnostic_zone[end_interval + 1] == zone
            && grid.region[end_interval + 1] == region
            && grid.region[end_interval] == region
            && !grid.clamped[end_interval]
            && !grid.clamped[end_interval + 1]
        {
            end_interval += 1;
        }
        residual += wave1_flux_run_residual(grid, theta, start, end_interval);
        flux_scale += grid.load[start..=end_interval]
            .windows(2)
            .map(|pair| (pair[1] - pair[0]).abs())
            .sum::<f64>();
        interval = end_interval + 1;
    }
    (residual, flux_scale)
}

fn wave1_diagnostic_interval_zone(
    diagnostic_zone: u32,
    sub_march_start: f64,
    prior_grid_point: f64,
    first_interval: bool,
) -> u32 {
    if !first_interval || (sub_march_start - prior_grid_point).abs() <= WAVE1_GRID_ALIGNMENT_ABS_TOL
    {
        diagnostic_zone
    } else {
        0
    }
}

/// `shear.for`: classifier shear with the 0.0001 floor.
#[must_use]
pub fn wave1_classifier_shear(a: f64, b: f64, c: f64, x: f64) -> f64 {
    let mut value = a * x * x + b * x + c;
    if value < 0.0 {
        value = 0.0;
    }
    let shear = value.powf(WAVE1_CLASSIFIER_SHEAR_EXPONENT);
    if shear <= 0.0 {
        WAVE1_CLASSIFIER_SHEAR_FLOOR
    } else {
        shear
    }
}

/// `runge.for`/`erod.for` march shear: `exp(0.666667*log(xterm))`, zero when
/// the polynomial is non-positive (no floor — distinct from `shear.for`).
#[inline]
fn wave1_march_shear(xterm: f64) -> f64 {
    if xterm > 0.0 {
        xterm.powf(WAVE1_MARCH_SHEAR_EXPONENT)
    } else {
        0.0
    }
}

/// `runge.for`: detachment capacity `Dc = eata*(shr - tauc)` clamped `>= 0`
/// (INV-SED-002: no rill detachment when `tau_f <= tau_c`).
#[inline]
fn wave1_detachment_capacity(eata: f64, tauc: f64, shr: f64) -> f64 {
    let dcap = eata * (shr - tauc);
    if dcap < 0.0 { 0.0 } else { dcap }
}

/// Transport capacity at `x` (`erod.for` Equation 10.4.6), clamped `>= 0`
/// (INV-SED-006).
#[inline]
fn wave1_transport_capacity(atc: f64, btc: f64, ctc: f64, ktrato: f64, x: f64) -> f64 {
    let tcap = (atc * x * x + btc * x + ctc) * ktrato;
    if tcap < 0.0 { 0.0 } else { tcap }
}

/// `root.for`: roots of `a*x^2 + b*x - tauchk = 0`, ordered `x1 <= x2`.
/// Returns a typed error when the discriminant is negative (legacy would
/// produce a NaN; fail closed instead).
fn wave1_root(a: f64, b: f64, tauchk: f64) -> Result<(f64, f64), DirectRuntimeError> {
    let discriminant = b * b + 4.0 * a * tauchk;
    if discriminant < 0.0 || a == 0.0 {
        return Err(DirectRuntimeError::DirectDomainViolation {
            field: "erosion.wave1.xcrit_root_discriminant",
        });
    }
    let part = discriminant.sqrt();
    let two_a = 2.0 * a;
    let mut x1 = (-b - part) / two_a;
    let mut x2 = (-b + part) / two_a;
    if x1 > x2 {
        std::mem::swap(&mut x1, &mut x2);
    }
    Ok((x1, x2))
}

/// `undflo.for`: zero the base when `|expon * log10(factor)| > 30`.
pub(crate) fn wave1_undflo(factor: f64, expon: f64) -> (f64, f64) {
    if factor > 0.0 && (expon * factor.log10()).abs() > WAVE1_UNDFLO_POWER {
        (0.0, 1.0)
    } else {
        (factor, expon)
    }
}

/// `xcrit.for`: classify the shear regime on `[xb, xe]`.
///
/// `tauchk = tauc^1.5 - c` is deliberately **un-clamped**, matching the
/// pinned baseline where the `>= 0` clamp is commented out
/// (`xcrit.for:82`); the deleted `erod19` port added a clamp and is
/// reconciled back to the baseline here.
// Exact float comparisons and the branch length mirror `xcrit.for`
// one-for-one (legacy symbol/branch continuity per AGENTS.md).
#[allow(
    clippy::float_cmp,
    clippy::too_many_lines,
    clippy::similar_names,
    clippy::if_not_else
)]
pub fn wave1_xcrit(
    a: f64,
    b: f64,
    c: f64,
    tauc: f64,
    xb: f64,
    xe: f64,
) -> Result<Wave1ShearClassification, DirectRuntimeError> {
    let tauchk = tauc.powf(1.5) - c;
    let taub = wave1_classifier_shear(a, b, c, xb);
    let taue = wave1_classifier_shear(a, b, c, xe);

    if a == 0.0 {
        return Ok(wave1_xcrit_uniform(b, tauchk, taub, taue, xb, xe));
    }

    if a > 0.0 && taue > taub {
        return wave1_xcrit_convex_increasing(a, b, tauchk, taub, taue, tauc, xb, xe);
    }

    // Any other segment shape.
    if taue >= tauc && taub >= tauc {
        return Ok(Wave1ShearClassification {
            regime: Wave1ShearRegime::AboveCritical,
            xc1: xb,
            xc2: xe,
        });
    }
    let part = b * b + 4.0 * a * tauchk;
    if part <= 0.0 {
        return Ok(Wave1ShearClassification {
            regime: Wave1ShearRegime::BelowCritical,
            xc1: xb,
            xc2: xe,
        });
    }
    let (x1, x2) = wave1_root(a, b, tauchk)?;
    if taub <= tauc && taue >= tauc {
        let xc1 = if x1 <= xb || x1 >= xe { x2 } else { x1 };
        return Ok(Wave1ShearClassification {
            regime: Wave1ShearRegime::RisingCross,
            xc1,
            xc2: xe,
        });
    }
    if taub >= tauc && taue <= tauc {
        let xc1 = if x1 <= xb || x1 >= xe { x2 } else { x1 };
        return Ok(Wave1ShearClassification {
            regime: Wave1ShearRegime::FallingCross,
            xc1,
            xc2: xe,
        });
    }
    if taub <= tauc && taue <= tauc {
        let regime = if x1 < xb || x1 > xe || x2 < xb || x2 > xe || x1 == x2 {
            Wave1ShearRegime::BelowCritical
        } else {
            Wave1ShearRegime::DoubleCross
        };
        return Ok(Wave1ShearClassification {
            regime,
            xc1: x1,
            xc2: x2,
        });
    }
    Ok(Wave1ShearClassification {
        regime: Wave1ShearRegime::BelowCritical,
        xc1: xb,
        xc2: xe,
    })
}

#[allow(clippy::too_many_arguments, clippy::similar_names)]
fn wave1_xcrit_convex_increasing(
    a: f64,
    b: f64,
    tauchk: f64,
    taub: f64,
    taue: f64,
    tauc: f64,
    xb: f64,
    xe: f64,
) -> Result<Wave1ShearClassification, DirectRuntimeError> {
    if taub >= tauc {
        return Ok(Wave1ShearClassification {
            regime: Wave1ShearRegime::AboveCritical,
            xc1: xb,
            xc2: xe,
        });
    }
    if taue <= tauc {
        return Ok(Wave1ShearClassification {
            regime: Wave1ShearRegime::BelowCritical,
            xc1: xb,
            xc2: xe,
        });
    }
    let (x1, x2) = wave1_root(a, b, tauchk)?;
    let mut xc1 = xb;
    if x1 >= xb && x1 <= xe {
        xc1 = x1;
    } else if x2 >= xb && x2 <= xe {
        xc1 = x2;
    }
    Ok(Wave1ShearClassification {
        regime: Wave1ShearRegime::RisingCross,
        xc1,
        xc2: xe,
    })
}

#[allow(clippy::float_cmp, clippy::similar_names, clippy::if_not_else)]
fn wave1_xcrit_uniform(
    b: f64,
    tauchk: f64,
    taub: f64,
    taue: f64,
    xb: f64,
    xe: f64,
) -> Wave1ShearClassification {
    let xc1 = if b != 0.0 {
        tauchk / b
    } else {
        WAVE1_XCRIT_UNIFORM_SENTINEL
    };
    let regime = if taue > taub {
        if xc1 <= xb {
            Wave1ShearRegime::AboveCritical
        } else if xc1 >= xe {
            Wave1ShearRegime::BelowCritical
        } else {
            Wave1ShearRegime::RisingCross
        }
    } else if xc1 >= xe {
        Wave1ShearRegime::AboveCritical
    } else if xc1 <= xb {
        Wave1ShearRegime::BelowCritical
    } else {
        Wave1ShearRegime::FallingCross
    };
    Wave1ShearClassification {
        regime,
        xc1,
        xc2: xe,
    }
}

/// Continuity right-hand side `dG/dx = Dc*(1 - G/Tc) + theta` when
/// `Tc > 0`, else `theta` (`runge.for` `tmpvr`).
#[inline]
fn wave1_continuity_rate(dcap: f64, tcap: f64, theta: f64, load: f64) -> f64 {
    if tcap > 0.0 {
        dcap * ((tcap - load) / tcap) + theta
    } else {
        theta
    }
}

/// `runge.for` internals: returns the RK4 result and whether the interrill
/// floor (`runge.for:219`) fired.
#[allow(clippy::too_many_arguments)]
fn wave1_runge_step_traced(
    a: f64,
    b: f64,
    c: f64,
    atc: f64,
    btc: f64,
    ctc: f64,
    eata: f64,
    tauc: f64,
    theta: f64,
    ktrato: f64,
    dx: f64,
    x: f64,
    ldold: f64,
) -> (f64, bool) {
    // K1 at x.
    let shr1 = wave1_march_shear(a * x * x + b * x + c);
    let dcap1 = wave1_detachment_capacity(eata, tauc, shr1);
    let tcap1 = wave1_transport_capacity(atc, btc, ctc, ktrato, x);
    let k1 = dx * wave1_continuity_rate(dcap1, tcap1, theta, ldold);

    // K2 at x + dx/2.
    let xmid = x + dx / 2.0;
    let shr2 = wave1_march_shear(a * xmid * xmid + b * xmid + c);
    let dcap2 = wave1_detachment_capacity(eata, tauc, shr2);
    let tcap2 = wave1_transport_capacity(atc, btc, ctc, ktrato, xmid);
    let k2 = dx * wave1_continuity_rate(dcap2, tcap2, theta, ldold + 0.5 * k1);

    // K3 reuses K2's Dc/Tc (same midpoint); only the load changes.
    let k3 = dx * wave1_continuity_rate(dcap2, tcap2, theta, ldold + 0.5 * k2);

    // K4 at x + dx.
    let xend = x + dx;
    let shr4 = wave1_march_shear(a * xend * xend + b * xend + c);
    let dcap4 = wave1_detachment_capacity(eata, tauc, shr4);
    let tcap4 = wave1_transport_capacity(atc, btc, ctc, ktrato, xend);
    let k4 = dx * wave1_continuity_rate(dcap4, tcap4, theta, ldold + k3);

    let ldnew = ldold + (k1 + 2.0 * k2 + 2.0 * k3 + k4) / 6.0;

    // Interrill floor (`runge.for:219`).
    let ldtest = ldold + theta * dx;
    if ldnew < ldtest {
        (ldtest, true)
    } else {
        (ldnew, false)
    }
}

/// `runge.for`: one classic RK4 step of the detachment continuity ODE.
///
/// `k3` reuses `k2`'s shear/detachment/transport capacities (same
/// `x + dx/2` evaluation point) exactly as legacy; the `/detcom/` memo is
/// reproduced by stateless recomputation, which is numerically identical
/// because `shr` and `Dc` are pure functions of `(xterm, eata, tauc)`.
/// Ends with the mandatory interrill floor `ldnew >= ldold + theta*dx`.
#[allow(clippy::too_many_arguments)]
#[must_use]
pub fn wave1_runge_step(
    a: f64,
    b: f64,
    c: f64,
    atc: f64,
    btc: f64,
    ctc: f64,
    eata: f64,
    tauc: f64,
    theta: f64,
    ktrato: f64,
    dx: f64,
    x: f64,
    ldold: f64,
) -> f64 {
    wave1_runge_step_traced(
        a, b, c, atc, btc, ctc, eata, tauc, theta, ktrato, dx, x, ldold,
    )
    .0
}

// Forest src/route.for, upper boundary. Only zero inflow admits the
// limiting slope. A positive flow with zero incoming sediment can detach
// sediment, but cannot start in deposition solely because capacity falls.
fn inlet_rate(qostar: f64, phi: f64, capacity: f64, load: f64, gradient: f64) -> f64 {
    if qostar == 0.0 {
        phi / (phi + 1.0) * gradient
    } else {
        phi * (capacity - load) / qostar
    }
}

/// Anchor D(xu) at DU for every wet inlet, as in Forest depeqs.for:81ff.
#[allow(clippy::too_many_arguments)]
#[must_use]
pub fn wave1_depc(
    xu: f64,
    a: f64,
    b: f64,
    phi: f64,
    theta: f64,
    du: f64,
    ktrato: f64,
    qostar: f64,
) -> f64 {
    if qostar + xu != 0.0 {
        du - (a * ktrato * phi * 2.0 * (qostar + xu) / (phi + 2.0))
            - ((b * ktrato - 2.0 * a * ktrato * qostar - theta) * phi / (phi + 1.0))
    } else {
        0.0
    }
}

/// `depeqs.for`: analytic deposition rate `D(x)`.
///
/// Forest depeqs.for:54-80 keeps the actual wet coordinate. A small
/// positive inflow is regular. Moving x across the origin would give
/// a negative base for the fractional power. DEPOS owns dry endpoints.
#[allow(clippy::too_many_arguments)]
#[must_use]
pub fn wave1_depeqs(
    xu: f64,
    cdep: f64,
    a: f64,
    b: f64,
    phi: f64,
    theta: f64,
    x: f64,
    ktrato: f64,
    qostar: f64,
) -> f64 {
    if qostar == 0. && x == 0. {
        return phi * (ktrato * b - theta) / (1. + phi);
    }
    let mut ratio = (xu + qostar) / (x + qostar);
    if qostar >= 0.0 && ratio > 1.0 {
        ratio = 1.0;
    }
    let (ratio, expon) = wave1_undflo(ratio, 1.0 + phi);
    let tmpvr1 = 2.0 * a * ktrato;
    (tmpvr1 * phi * (x + qostar) / (2.0 + phi))
        + (phi / (1.0 + phi)) * (b * ktrato - theta - (tmpvr1 * qostar))
        + cdep * ratio.powf(expon)
}

// The bracket runs from negative deposition rate to nonnegative rate.
// Return the first representable coordinate on the recovered side.
fn deposition_exit(mut lo: f64, mut hi: f64, rate: impl Fn(f64) -> f64) -> f64 {
    loop {
        let mid = f64::midpoint(lo, hi);
        if mid <= lo || mid >= hi {
            return hi;
        }
        if rate(mid) < 0.0 {
            lo = mid;
        } else {
            hi = mid;
        }
    }
}

/// Forest DEPEND / DEPBIS. A wet distributed segment can bracket the
/// rate zero for either direction of discharge change. Stopping Newton
/// on a small negative rate leaves load above capacity at the handoff
/// (H352). Retain the Forest dry-end search and standard-model behavior.
#[allow(clippy::too_many_arguments)]
#[must_use]
pub fn wave1_depend(
    distributed: bool,
    xu: f64,
    xl: f64,
    a: f64,
    b: f64,
    cdep: f64,
    phi: f64,
    theta: f64,
    ktrato: f64,
    qostar: f64,
) -> f64 {
    let tmpvr1 = 2.0 * a * ktrato;
    let r1 = (phi / (1.0 + phi)) * (b * ktrato - theta - (tmpvr1 * qostar));
    let r2 = tmpvr1 * phi / (2.0 + phi);

    let rate = |x: f64| {
        let ratio = (xu + qostar) / (x + qostar);
        let (ratio, expon) = wave1_undflo(ratio, 1.0 + phi);
        r1 + r2 * (x + qostar) + cdep * ratio.powf(expon)
    };
    let mut xdend;
    if qostar >= 0.0 || (distributed && xl < -qostar) {
        if rate(xl) < 0.0 {
            // The integrating-factor-weighted rate has its maximum where
            // the transport-capacity gradient equals the interrill input.
            if tmpvr1 < 0.0 && (phi > 0.0 || (distributed && phi < 0.0)) {
                let turn = (theta - b * ktrato) / tmpvr1;
                if xu < turn && turn < xl && rate(turn) >= 0.0 {
                    return deposition_exit(xu, turn, rate);
                }
            }
            return xl;
        }
        // A small positive residual can extend deposition past the
        // crossing and create load beyond supply (Cedar 298, 1993).
        // A negative one leaves load above capacity at the handoff.
        // Use the existing wet bracket on either side of the zero.
        return deposition_exit(xu, xl, rate);
    } else {
        if (xu + qostar).abs() <= WAVE1_DEPEND_XU_QOSTAR_NEAR_ZERO {
            return -qostar;
        }
        xdend = xu + WAVE1_DEPEND_STEP_NEGATIVE;
        if xdend > xl {
            xdend = f64::midpoint(xu, xl);
        }
        if rate(xdend) >= 0.0 {
            return deposition_exit(xu, xdend, rate);
        }
    }

    let mut converged = false;
    let mut xmin = xl;
    let mut positive_count = 0_u32;
    for _ in 0..WAVE1_DEPEND_MAX_ITERS {
        let denominator = xdend + qostar;
        let denominator_nonzero = denominator.abs() > 0.0;
        let mut ratio = if denominator_nonzero {
            (xu + qostar) / denominator
        } else {
            1.0
        };
        if ratio < 0.0 {
            ratio = 1.0;
        }
        let (ratio, expon) = wave1_undflo(ratio, 1.0 + phi);
        let ratio_pow = ratio.powf(expon);
        let f = r1 + r2 * (xdend + qostar) + cdep * ratio_pow;

        if f > 0.0 && qostar < 0.0 {
            positive_count += 1;
            if xdend < xmin {
                xmin = xdend;
            }
        }

        if f.abs() <= WAVE1_DEPEND_RESIDUAL_TOL {
            converged = true;
            break;
        }

        if denominator_nonzero {
            let df = r2 - (1.0 + phi) * cdep * ratio_pow / denominator;
            if df.abs() > 0.0 {
                xdend -= f / df;
                if xdend < xu {
                    xdend = xu + WAVE1_DEPEND_STEP_NEGATIVE;
                }
                if xdend > -qostar {
                    xdend = -qostar - WAVE1_DEPEND_STEP_NEGATIVE;
                }
                if xdend > xl {
                    xdend = xl;
                }
            } else {
                xdend = xu + WAVE1_DEPEND_STEP_NEGATIVE;
            }
        }
        if xdend < xu {
            xdend = xu + WAVE1_DEPEND_STEP_NEGATIVE;
        }
    }

    if !converged {
        if positive_count == 0 {
            // Forest DEPEND. A stalled Newton search can miss a wet
            // crossing. Never evaluate this rate at or past flow end.
            if xl < -qostar && rate(xl) >= 0.0 {
                return deposition_exit(xu, xl, rate);
            }
            xdend = xl;
        } else {
            xdend = xmin;
        }
    }
    xdend
}

// Simpson refinement of the analytic *rate*, independent of the committed
// point loads. Endpoints matter for steep deposition near a flow-end front.
fn deposition_rate_integral(rate: impl Fn(f64) -> f64, left: f64, right: f64) -> f64 {
    fn refine(
        rate: &impl Fn(f64) -> f64,
        left: f64,
        right: f64,
        samples: [f64; 3],
        depth: u8,
    ) -> f64 {
        let mid = f64::midpoint(left, right);
        let quarter = rate(f64::midpoint(left, mid));
        let three_quarter = rate(f64::midpoint(mid, right));
        let [a, b, c] = samples;
        let width = right - left;
        let coarse = width / 6. * (a + 4. * b + c);
        let fine = width / 12. * (a + 4. * quarter + 2. * b + 4. * three_quarter + c);
        if !fine.is_finite() {
            return fine;
        }
        if depth == 0 || (fine - coarse).abs() <= 1e-8 * fine.abs().max(1e-12) {
            return fine + (fine - coarse) / 15.;
        }
        refine(rate, left, mid, [a, quarter, b], depth - 1)
            + refine(rate, mid, right, [b, three_quarter, c], depth - 1)
    }
    let samples = [rate(left), rate(f64::midpoint(left, right)), rate(right)];
    refine(&rate, left, right, samples, 16)
}

/// `depos.for`: write the analytic deposition profile
/// `G = Tc - D(x)*(x + qostar)/phi` over grid points in `[xb, xe]`, with
/// the monotonic guard for `theta <= 0` and the `G >= 0` clamp; leaves
/// the deposition rate `dl` and load `ldlast` at `x = xe`.
#[allow(clippy::too_many_arguments)]
fn wave1_depos(
    grid: &mut Wave1RouteGrid,
    xb: f64,
    xe: f64,
    cdep: f64,
    seg: &Wave1SegmentCoefficients,
    drivers: &Wave1Drivers,
    dl: &mut f64,
    ldlast: &mut f64,
) {
    let diagnostic_zone = grid.begin_diagnostic_zone();
    let phi = drivers.phi;
    let theta = drivers.theta;
    let ktrato = drivers.ktrato;
    let qostar = drivers.qostar;
    let (atc, btc, ctc) = (seg.atc, seg.btc, seg.ctc);
    // Forest depos.for:77,99,144-156. Flow stops AT -qostar, including
    // the toe when qostar == -1. Evaluating the capacity polynomial
    // there can leave a positive roundoff residue without carrier water.
    let flowing = |x: f64| qostar < -1.0 || qostar >= 0.0 || x < -qostar;
    let ibeg = grid.ilast + 1;
    // Legacy `depos.for:70` `if (ibeg.lt.102)`.
    if ibeg >= grid.load.len() {
        return;
    }

    let end_rate_and_load = |dl_out: &mut f64, ldlast_out: &mut f64| {
        let rate = wave1_depeqs(xb, cdep, atc, btc, phi, theta, xe, ktrato, qostar);
        let xterm = atc * xe * xe + btc * xe + ctc;
        let mut tclast = xterm * ktrato;
        if tclast <= 0.0 {
            tclast = 0.0;
        }
        *dl_out = rate;
        *ldlast_out = tclast - rate * (xe + qostar) / phi;
    };

    if grid.x(ibeg) > xe {
        // Deposition region ends before the next grid point
        // (`depos.for:73`).
        if flowing(xe) {
            end_rate_and_load(dl, ldlast);
        } else {
            *ldlast = 0.0;
            *dl = 0.0;
        }
    } else {
        let mut i = grid.ilast;
        loop {
            i += 1;
            if i >= grid.load.len() {
                break;
            }
            let x = grid.x(i);
            if x > xe {
                break;
            }
            if flowing(x) {
                let rate = wave1_depeqs(xb, cdep, atc, btc, phi, theta, x, ktrato, qostar);
                grid.detach[i] = rate;
                let xterm = atc * x * x + btc * x + ctc;
                let mut tcap = xterm * ktrato;
                if tcap < 0.0 {
                    tcap = 0.0;
                }
                grid.tcap[i] = tcap;
                grid.load[i] = tcap - rate * (x + qostar) / phi;
                // `depos.for:116`: prevent erroneous detachment from the
                // deposition equation when there is no interrill source.
                // A sub-station onset can follow detachment in the
                // same cell. Bound deposition by its actual inlet (H45).
                let previous = if grid.distributed && i == ibeg && xb > grid.x(i - 1) {
                    *ldlast
                } else {
                    grid.load[i - 1]
                };
                if theta <= 0.0 && grid.load[i] > previous {
                    grid.load[i] = previous;
                    grid.clamped[i] = true;
                }
                grid.region[i] = Wave1PointRegion::Deposition;
                grid.diagnostic_zone[i] =
                    wave1_diagnostic_interval_zone(diagnostic_zone, xb, grid.x(i - 1), i == ibeg);
                if grid.diagnostic_zone[i] != 0 && !grid.clamped[i] {
                    grid.deposition_integral[i] = deposition_rate_integral(
                        |xi| {
                            wave1_depeqs(xb, cdep, atc, btc, phi, theta, xi, ktrato, qostar) + theta
                        },
                        grid.x(i - 1),
                        x,
                    );
                }
            } else {
                grid.load[i] = 0.0;
                grid.tcap[i] = 0.0;
                grid.region[i] = Wave1PointRegion::FlowEnd;
            }
            if grid.load[i] < 0.0 {
                grid.load[i] = 0.0;
                grid.clamped[i] = true;
            }
            grid.ilast = i;
            if x >= 1.0 {
                break;
            }
        }

        // `depos.for:143-173` end-of-region rate and load with the
        // case-4 flow-end guards.
        if flowing(xe) {
            end_rate_and_load(dl, ldlast);
        } else {
            *ldlast = 0.0;
            *dl = 0.0;
        }
        if *ldlast < 0.0 {
            *ldlast = 0.0;
        }
        // Forest DEPOS. At a shared endpoint use the already bounded grid
        // load, including its no-source constraint. Keep the analytic rate.
        if grid.x(grid.ilast) == xe {
            *ldlast = grid.load[grid.ilast];
        }
    }
}

/// Outcome of one `erod.for` detachment march over `[xb, xe]`.
struct Wave1ErodOutcome {
    /// Deposition detected (`ndep = 1`): `xdbeg` holds the onset point.
    ndep: bool,
    xdbeg: f64,
}

struct Wave1ErodStep {
    load: f64,
    clamped: bool,
    onset: Option<f64>,
}

#[allow(clippy::too_many_arguments)]
fn wave1_erod_march(
    grid: &mut Wave1RouteGrid,
    seg: &Wave1SegmentCoefficients,
    eata: f64,
    drivers: &Wave1Drivers,
    xb: f64,
    xe: f64,
    ibeg: usize,
    ldlast: f64,
    diagnostic_zone: u32,
) -> Option<(f64, f64)> {
    for i in ibeg..grid.load.len() {
        let x = grid.x(i);
        if x > xe {
            break;
        }
        let (x_from, ld_from) = if i == ibeg {
            (xb, ldlast)
        } else {
            (grid.x(i - 1), grid.load[i - 1])
        };
        let shr = wave1_march_shear(seg.a * x * x + seg.b * x + seg.c);
        let dcap = wave1_detachment_capacity(eata, drivers.taucn, shr);
        let tcap = wave1_transport_capacity(seg.atc, seg.btc, seg.ctc, drivers.ktrato, x);
        grid.tcap[i] = tcap;
        if drivers.qostar > -1.0 && drivers.qostar < 0.0 && x > -drivers.qostar {
            grid.load[i] = 0.0;
            grid.region[i] = Wave1PointRegion::FlowEnd;
            grid.detach[i] = 0.;
        } else {
            let step = grid.erod_step(seg, eata, drivers, x_from, x, ld_from);
            if let Some(x) = step.onset {
                return Some((x, step.load));
            }
            let ldnew = step.load;
            grid.load[i] = ldnew;
            grid.clamped[i] = step.clamped;
            grid.region[i] = Wave1PointRegion::Detachment;
            grid.diagnostic_zone[i] =
                wave1_diagnostic_interval_zone(diagnostic_zone, xb, grid.x(i - 1), i == ibeg);
            // An isolated full cell has no stored midpoint for the Simpson
            // check. Cubic Hermite interpolation reconstructs its midpoint
            // load independently of the RK4 stage loads.
            if grid.diagnostic_zone[i] != 0 {
                let dx = x - x_from;
                let xmid = x_from + 0.5 * dx;
                let start_rate = grid.detach[i - 1] + drivers.theta;
                let end_rate = wave1_continuity_rate(dcap, tcap, drivers.theta, ldnew);
                let mid_load = 0.5 * (ld_from + ldnew) + dx / 8. * (start_rate - end_rate);
                let mid_shear = wave1_march_shear(seg.a * xmid * xmid + seg.b * xmid + seg.c);
                let mid_dcap = wave1_detachment_capacity(eata, drivers.taucn, mid_shear);
                let mid_tcap =
                    wave1_transport_capacity(seg.atc, seg.btc, seg.ctc, drivers.ktrato, xmid);
                grid.detachment_midpoint_rate[i] =
                    wave1_continuity_rate(mid_dcap, mid_tcap, drivers.theta, mid_load);
            }
            grid.detach[i] = if tcap > 0. {
                dcap * (1. - ldnew / tcap)
            } else {
                0.
            };
        }
        grid.ilast = i;
    }
    None
}

impl Wave1RouteGrid {
    fn erod_step(
        &self,
        seg: &Wave1SegmentCoefficients,
        eata: f64,
        drivers: &Wave1Drivers,
        mut x: f64,
        end: f64,
        mut load: f64,
    ) -> Wave1ErodStep {
        if !self.distributed
            || eata == 0.
            || drivers.theta != 0.
            || drivers.qostar >= -1.
            || 2. * seg.atc * x + seg.btc >= 0.
            || 2. * seg.atc * end + seg.btc >= 0.
        {
            return wave1_erod_interval(seg, eata, drivers, x, end, load);
        }
        // H45. On wet recession with falling capacity the RK4 floor
        // hid an unstable step. Resolve dG/dx = Dc (1 - G/Tc) on
        // its relaxation length Tc/Dc until EROCROSS finds deposition.
        loop {
            let tc = wave1_transport_capacity(seg.atc, seg.btc, seg.ctc, drivers.ktrato, x);
            let shear = wave1_march_shear(seg.a * x * x + seg.b * x + seg.c);
            let dc = wave1_detachment_capacity(eata, drivers.taucn, shear);
            let next = if dc > 0. && tc > load {
                (x + tc / dc).min(end)
            } else {
                end
            };
            if next <= x {
                // The relaxation length is below coordinate resolution.
                // The limiting load at the crossing is capacity.
                return Wave1ErodStep {
                    load: tc,
                    clamped: false,
                    onset: Some(x),
                };
            }
            let step = wave1_erod_interval(seg, eata, drivers, x, next, load);
            if next == end || step.onset.is_some() {
                return step;
            }
            x = next;
            load = step.load;
        }
    }
}

/// Forest erod.for, EROSTEP and EROCROSS. Use the same inlet for
/// every trial, whether the interval ends at a station or a slope break.
fn wave1_erod_interval(
    seg: &Wave1SegmentCoefficients,
    eata: f64,
    drivers: &Wave1Drivers,
    xb: f64,
    xe: f64,
    incoming: f64,
) -> Wave1ErodStep {
    let mut step = Wave1ErodStep {
        load: incoming,
        clamped: false,
        onset: None,
    };
    if xe <= xb || (eata == 0. && incoming == 0. && drivers.theta == 0.) {
        return step;
    }
    let load = |x| {
        if eata == 0. {
            (incoming + drivers.theta * (x - xb), false)
        } else {
            wave1_runge_step_traced(
                seg.a,
                seg.b,
                seg.c,
                seg.atc,
                seg.btc,
                seg.ctc,
                eata,
                drivers.taucn,
                drivers.theta,
                drivers.ktrato,
                x - xb,
                xb,
                incoming,
            )
        }
    };
    let capacity = |x| {
        // At the flow end the discharge factor is exactly zero. A
        // positive polynomial residue can hide the last crossing (H65)
        // and bypass DEPOS even though no carrier remains.
        if drivers.qout_m2_s == 0. && x == -drivers.qostar {
            0.
        } else {
            ((seg.atc * x + seg.btc) * x + seg.ctc) * drivers.ktrato
        }
    };
    // EROSTEP tests the downstream trial before EROCROSS checks its
    // anchor. DEPEND can leave a small inlet excess on a rising capacity
    // curve. That residual alone does not start a new deposition reach.
    // Preserve immediate deposition where the raw capacity starts
    // below zero, even if it recovers before the first trial.
    // The anchor can be the load just returned by DEPOS. Use its
    // evaluation order here. Horner rounding on a steep rising limb
    // can falsely restart deposition before the next crossing (H562).
    let inlet_capacity = (seg.atc * xb * xb + seg.btc * xb + seg.ctc) * drivers.ktrato;
    if inlet_capacity < 0.0 {
        step.onset = Some(xb);
        return step;
    }
    // At a crossing the rill term vanishes, so the slope of load
    // minus capacity is theta - C'. Check where this changes sign
    // before a rising capacity can hide an earlier crossing.
    let curvature = drivers.ktrato * seg.atc;
    let maximum = if curvature > 0.0 {
        ((drivers.theta - drivers.ktrato * seg.btc) / (2.0 * curvature)).clamp(xb, xe)
    } else {
        xb
    };
    let mut lower = xb;
    for upper in [maximum, xe] {
        if upper <= lower {
            continue;
        }
        let (trial, clamped) = load(upper);
        if trial > capacity(upper) {
            if incoming > inlet_capacity {
                step.onset = Some(xb);
                return step;
            }
            let mut high = upper;
            loop {
                let mid = lower + 0.5 * (high - lower);
                if mid <= lower || mid >= high {
                    break;
                }
                if load(mid).0 > capacity(mid) {
                    high = mid;
                } else {
                    lower = mid;
                }
            }
            (step.load, step.clamped) = load(lower);
            step.onset = Some(lower);
            return step;
        }
        lower = upper;
        if upper == xe {
            step.load = trial;
            step.clamped = clamped;
        }
    }
    step
}

/// March to the last supported station. Continue from its position
/// and load through the unsampled remainder of the reach.
#[allow(clippy::too_many_arguments)]
fn wave1_erod(
    grid: &mut Wave1RouteGrid,
    seg: &Wave1SegmentCoefficients,
    eata: f64,
    drivers: &Wave1Drivers,
    xb: f64,
    xe: f64,
    dl: &mut f64,
    ldlast: &mut f64,
) -> Wave1ErodOutcome {
    let outcome = Wave1ErodOutcome {
        ndep: false,
        xdbeg: 0.0,
    };

    // A shear crossing can split the reach before the next output point.
    let ibeg = grid.ilast + 1;
    if xe <= xb || ibeg >= grid.load.len() {
        return outcome;
    }
    let mut anchor = xb;
    *dl = 0.;
    if grid.x(ibeg) <= xe {
        let zone = grid.begin_diagnostic_zone();
        if let Some((xdbeg, load)) =
            wave1_erod_march(grid, seg, eata, drivers, xb, xe, ibeg, *ldlast, zone)
        {
            *ldlast = load;
            return Wave1ErodOutcome { ndep: true, xdbeg };
        }
        anchor = grid.x(grid.ilast);
        *ldlast = grid.load[grid.ilast];
    }
    if drivers.qostar > -1.0 && drivers.qostar < 0.0 && xe > -drivers.qostar {
        *ldlast = 0.;
        return outcome;
    }
    if anchor < xe {
        let step = grid.erod_step(seg, eata, drivers, anchor, xe, *ldlast);
        *ldlast = step.load;
        if let Some(xdbeg) = step.onset {
            return Wave1ErodOutcome { ndep: true, xdbeg };
        }
    }
    let capacity = wave1_transport_capacity(seg.atc, seg.btc, seg.ctc, drivers.ktrato, xe);
    if capacity > 0. {
        let shear = wave1_march_shear(seg.a * xe * xe + seg.b * xe + seg.c);
        *dl = wave1_detachment_capacity(eata, drivers.taucn, shear) * (1. - *ldlast / capacity);
    }
    outcome
}

/// `route.for` mshear dispatch: pass rill erodibility `eata` only on
/// above-critical sub-intervals and `0.0` on below-critical ones.
#[allow(clippy::too_many_arguments)]
fn wave1_dispatch_detachment(
    grid: &mut Wave1RouteGrid,
    seg: &Wave1SegmentCoefficients,
    classification: &Wave1ShearClassification,
    eata: f64,
    drivers: &Wave1Drivers,
    start_x: f64,
    dl: &mut f64,
    ldlast: &mut f64,
) -> Wave1ErodOutcome {
    let xl = seg.xl;
    let xc1 = classification.xc1;
    let xc2 = classification.xc2;
    match classification.regime {
        Wave1ShearRegime::BelowCritical => {
            wave1_erod(grid, seg, 0.0, drivers, start_x, xl, dl, ldlast)
        }
        Wave1ShearRegime::AboveCritical => {
            wave1_erod(grid, seg, eata, drivers, start_x, xl, dl, ldlast)
        }
        Wave1ShearRegime::RisingCross => {
            if start_x <= xc1 {
                let outcome = wave1_erod(grid, seg, 0.0, drivers, start_x, xc1, dl, ldlast);
                if outcome.ndep {
                    return outcome;
                }
                wave1_erod(grid, seg, eata, drivers, xc1, xl, dl, ldlast)
            } else {
                wave1_erod(grid, seg, eata, drivers, start_x, xl, dl, ldlast)
            }
        }
        Wave1ShearRegime::FallingCross => {
            if start_x <= xc1 {
                let outcome = wave1_erod(grid, seg, eata, drivers, start_x, xc1, dl, ldlast);
                if outcome.ndep {
                    return outcome;
                }
                wave1_erod(grid, seg, 0.0, drivers, xc1, xl, dl, ldlast)
            } else {
                wave1_erod(grid, seg, 0.0, drivers, start_x, xl, dl, ldlast)
            }
        }
        Wave1ShearRegime::DoubleCross => {
            if start_x <= xc1 {
                let outcome = wave1_erod(grid, seg, 0.0, drivers, start_x, xc1, dl, ldlast);
                if outcome.ndep {
                    return outcome;
                }
                let outcome = wave1_erod(grid, seg, eata, drivers, xc1, xc2, dl, ldlast);
                if outcome.ndep {
                    return outcome;
                }
                wave1_erod(grid, seg, 0.0, drivers, xc2, xl, dl, ldlast)
            } else if start_x > xc2 {
                wave1_erod(grid, seg, 0.0, drivers, start_x, xl, dl, ldlast)
            } else {
                let outcome = wave1_erod(grid, seg, eata, drivers, start_x, xc2, dl, ldlast);
                if outcome.ndep {
                    return outcome;
                }
                wave1_erod(grid, seg, 0.0, drivers, xc2, xl, dl, ldlast)
            }
        }
    }
}

/// `route.for`: route sediment through the OFE profile.
// The segment control flow mirrors `route.for`'s big do-loop one-for-one.
#[allow(clippy::too_many_lines)]
fn wave1_route(
    subdivision: usize,
    distributed: bool,
    segments: &[Wave1SegmentCoefficients],
    drivers: &Wave1Drivers,
    strldn: f64,
    mut enrichment: Option<(
        &super::Wave1EnrichmentInputs,
        &mut super::Wave1EnrichmentState,
    )>,
) -> Result<Wave1RouteGrid, DirectRuntimeError> {
    let mut grid = Wave1RouteGrid::new(subdivision);
    grid.distributed = distributed;
    let first = segments
        .first()
        .ok_or(DirectRuntimeError::DirectDomainViolation {
            field: "erosion.wave1.segments",
        })?;

    let mut ldlast = strldn;
    // Transport capacity and load at the first point on the OFE
    // (`route.for:136-137`). The first point carries no detach rate in
    // legacy (detach(1) never written), so it stays region-untagged for
    // the flux accounting.
    grid.tcap[0] = wave1_transport_capacity(first.atc, first.btc, first.ctc, drivers.ktrato, 0.);
    grid.load[0] = strldn;

    let mut dl = inlet_rate(
        drivers.qostar,
        drivers.phi,
        grid.tcap[0],
        ldlast,
        drivers.ktrato * first.btc - drivers.theta,
    );
    validate_finite("erosion.wave1.route_dl", dl)?;

    let qout_positive = drivers.qout_m2_s > 0.0;

    for seg in segments {
        // Case-4 bypass: flow has ended before this segment
        // (`route.for:188`).
        if !(qout_positive || seg.xu < -drivers.qostar) {
            continue;
        }
        let xcrit_end = if qout_positive || seg.xl < -drivers.qostar {
            seg.xl
        } else {
            -drivers.qostar
        };
        let classification = wave1_xcrit(seg.a, seg.b, seg.c, drivers.taucn, seg.xu, xcrit_end)?;

        let mut ndep = false;
        let mut xdbeg = 0.0;
        // Forest ROUTE. The two capacity polynomials need not agree
        // at a segment join. Preserve the incoming sediment load.
        let flow = seg.xu + drivers.qostar;
        let du = if seg.xu > 0.0 && dl < 0.0 && flow != 0.0 {
            let capacity =
                wave1_transport_capacity(seg.atc, seg.btc, seg.ctc, drivers.ktrato, seg.xu);
            drivers.phi * (capacity - ldlast) / flow
        } else {
            dl
        };
        validate_finite("erosion.wave1.route_du", du)?;
        // EROSTEP returns the unchanged inlet before any capacity crossing
        // test if all three sources are zero. Stay on the normal path for
        // partial flow support or a change from a depositing reach.
        if distributed
            && du >= 0.
            && ldlast == 0.
            && drivers.theta == 0.
            && classification.regime == Wave1ShearRegime::BelowCritical
            && (drivers.qostar >= 0. || drivers.qostar <= -1.)
        {
            dl = 0.;
            // Stations are initialized to zero. Only their capacity and
            // provenance need writing. Retain the normal quadrature check.
            let first = grid.ilast + 1;
            if first < grid.load.len() && grid.x(first) <= seg.xl {
                let zone = grid.begin_diagnostic_zone();
                let mut end = first;
                while end < grid.load.len() && grid.x(end) <= seg.xl {
                    end += 1;
                }
                for j in first..end {
                    grid.tcap[j] = wave1_transport_capacity(
                        seg.atc,
                        seg.btc,
                        seg.ctc,
                        drivers.ktrato,
                        grid.x(j),
                    );
                }
                grid.region[first..end].fill(Wave1PointRegion::Detachment);
                grid.diagnostic_zone[first..end].fill(zone);
                grid.diagnostic_zone[first] =
                    wave1_diagnostic_interval_zone(zone, seg.xu, grid.x(first - 1), true);
                grid.ilast = end - 1;
            }
            continue;
        }

        if du < 0.0 {
            // Deposition at the upper end of the segment (`route.for:212`).
            let cdep = wave1_depc(
                seg.xu,
                seg.atc,
                seg.btc,
                drivers.phi,
                drivers.theta,
                du,
                drivers.ktrato,
                drivers.qostar,
            );
            let mut xdend = wave1_depend(
                distributed,
                seg.xu,
                seg.xl,
                seg.atc,
                seg.btc,
                cdep,
                drivers.phi,
                drivers.theta,
                drivers.ktrato,
                drivers.qostar,
            );
            validate_finite("erosion.wave1.route_xdend", xdend)?;
            if xdend >= seg.xl {
                // Deposition does not end within the segment.
                xdend = seg.xl;
                let loadup = ldlast;
                wave1_depos(
                    &mut grid,
                    seg.xu,
                    xdend,
                    cdep,
                    seg,
                    drivers,
                    &mut dl,
                    &mut ldlast,
                );
                // `route.for:235-238`: enrichment at the region end.
                if let Some((enrichment_inputs, state)) = enrichment.as_mut() {
                    if ldlast > 0.0 && drivers.qout_m2_s > 0.0 {
                        state.deposition_region(
                            enrichment_inputs,
                            &wave1_enrichment_region_operands(seg, drivers),
                            seg.xu,
                            xdend,
                            loadup,
                            ldlast,
                        )?;
                        state.lddend = ldlast;
                        state.xdetst = xdend;
                    }
                }
            } else {
                // Deposition ends inside the segment; detachment follows.
                let loadup = ldlast;
                wave1_depos(
                    &mut grid,
                    seg.xu,
                    xdend,
                    cdep,
                    seg,
                    drivers,
                    &mut dl,
                    &mut ldlast,
                );
                // H186: at a steep capacity join, a sub-station exit can
                // lose the entire deposition increment to cancellation in
                // Tc - D*(x+qostar)/phi. If this exceeds available load,
                // integrate the same WEPP rate from the known inlet.
                if distributed
                    && grid.x(grid.ilast) <= seg.xu
                    && ldlast > loadup + drivers.theta * (xdend - seg.xu)
                {
                    ldlast = loadup
                        + deposition_rate_integral(
                            |x| {
                                wave1_depeqs(
                                    seg.xu,
                                    cdep,
                                    seg.atc,
                                    seg.btc,
                                    drivers.phi,
                                    drivers.theta,
                                    x,
                                    drivers.ktrato,
                                    drivers.qostar,
                                ) + drivers.theta
                            },
                            seg.xu,
                            xdend,
                        );
                }
                // `route.for:250-253`.
                if let Some((enrichment_inputs, state)) = enrichment.as_mut() {
                    if ldlast > 0.0 && drivers.qout_m2_s > 0.0 {
                        state.deposition_region(
                            enrichment_inputs,
                            &wave1_enrichment_region_operands(seg, drivers),
                            seg.xu,
                            xdend,
                            loadup,
                            ldlast,
                        )?;
                        state.lddend = ldlast;
                        state.xdetst = xdend;
                    }
                }
                let outcome = wave1_dispatch_detachment(
                    &mut grid,
                    seg,
                    &classification,
                    drivers.eta,
                    drivers,
                    xdend,
                    &mut dl,
                    &mut ldlast,
                );
                ndep = outcome.ndep;
                xdbeg = outcome.xdbeg;
            }
        } else {
            // Detachment at the upper end of the segment (`route.for:356`).
            dl = 0.0;
            let outcome = wave1_dispatch_detachment(
                &mut grid,
                seg,
                &classification,
                drivers.eta,
                drivers,
                seg.xu,
                &mut dl,
                &mut ldlast,
            );
            ndep = outcome.ndep;
            xdbeg = outcome.xdbeg;
        }

        wave1_route_deposition_tail(
            &mut grid,
            seg,
            &classification,
            drivers,
            ndep,
            xdbeg,
            &mut dl,
            &mut ldlast,
            &mut enrichment,
        )?;
    }

    if drivers.qout_m2_s == 0.0 {
        for index in grid.ilast + 1..grid.load.len() {
            if index as f64 * grid.dx >= -drivers.qostar {
                grid.region[index] = Wave1PointRegion::FlowEnd;
                grid.load[index] = 0.0;
            }
        }
    }
    wave1_finalize_route(&grid, drivers, ldlast, &mut enrichment)?;
    Ok(grid)
}

#[allow(clippy::too_many_arguments)]
fn wave1_route_deposition_tail(
    grid: &mut Wave1RouteGrid,
    seg: &Wave1SegmentCoefficients,
    classification: &Wave1ShearClassification,
    drivers: &Wave1Drivers,
    ndep: bool,
    xdbeg: f64,
    dl: &mut f64,
    ldlast: &mut f64,
    enrichment: &mut Option<(
        &super::Wave1EnrichmentInputs,
        &mut super::Wave1EnrichmentState,
    )>,
) -> Result<(), DirectRuntimeError> {
    if !ndep {
        return Ok(());
    }
    *dl = 0.0;
    let cdep = wave1_depc(
        xdbeg,
        seg.atc,
        seg.btc,
        drivers.phi,
        drivers.theta,
        0.0,
        drivers.ktrato,
        drivers.qostar,
    );
    let loadup = match enrichment.as_ref() {
        Some((_, state)) => ldlast.max(state.lddend),
        None => *ldlast,
    };
    // Forest ROUTE label 160 sends the entire remaining segment to DEPOS.
    // On a convex capacity curve C, deposition can also END here. At
    // load = C the derivative of load - C is theta - C'. Only a wet
    // interval where C' overtakes theta can have a second crossing.
    // Bracket the exit beyond that turn, excluding the zero at onset.
    let mut end = seg.xl;
    let curvature = 2. * seg.atc * drivers.ktrato;
    let q = drivers.qostar;
    if curvature > 0. && (q >= 0. || seg.xl < -q) {
        let turn = (drivers.theta - seg.btc * drivers.ktrato) / curvature;
        if xdbeg < turn && turn < seg.xl {
            let rate = |x| {
                wave1_depeqs(
                    xdbeg,
                    cdep,
                    seg.atc,
                    seg.btc,
                    drivers.phi,
                    drivers.theta,
                    x,
                    drivers.ktrato,
                    q,
                )
            };
            if rate(seg.xl) > 0. {
                end = deposition_exit(turn, seg.xl, rate);
            }
        }
    }
    wave1_depos(grid, xdbeg, end, cdep, seg, drivers, dl, ldlast);
    if let Some((enrichment_inputs, state)) = enrichment.as_mut() {
        if *ldlast > 0.0 && drivers.qout_m2_s > 0.0 {
            state.deposition_region(
                enrichment_inputs,
                &wave1_enrichment_region_operands(seg, drivers),
                xdbeg,
                end,
                loadup,
                *ldlast,
            )?;
            state.lddend = *ldlast;
            state.xdetst = end;
        }
    }
    if end < seg.xl {
        let rest = wave1_dispatch_detachment(
            grid,
            seg,
            classification,
            drivers.eta,
            drivers,
            end,
            dl,
            ldlast,
        );
        // C' remains above theta. A further onset here would abandon
        // the rest of the segment with stale load and grid entries.
        if rest.ndep {
            return Err(DirectRuntimeError::DirectDomainViolation {
                field: "erosion.wave1.deposition_after_capacity_recovery",
            });
        }
    }
    Ok(())
}

fn wave1_finalize_route(
    grid: &Wave1RouteGrid,
    drivers: &Wave1Drivers,
    ldlast: f64,
    enrichment: &mut Option<(
        &super::Wave1EnrichmentInputs,
        &mut super::Wave1EnrichmentState,
    )>,
) -> Result<(), DirectRuntimeError> {
    let toe = grid.load.len() - 1;
    if grid.region[toe] == Wave1PointRegion::Untouched {
        return Err(DirectRuntimeError::DirectDomainViolation {
            field: "erosion.wave1.route_toe_uncomputed",
        });
    }
    if let Some((enrichment_inputs, state)) = enrichment.as_mut() {
        state.terminal(
            enrichment_inputs,
            drivers.theta,
            ldlast,
            drivers.qout_m2_s > 0.0,
        )?;
    }
    Ok(())
}

/// The per-region operand bundle at an enrichment call point.
fn wave1_enrichment_region_operands(
    seg: &Wave1SegmentCoefficients,
    drivers: &Wave1Drivers,
) -> super::Wave1EnrichmentRegionOperands {
    super::Wave1EnrichmentRegionOperands {
        atc: seg.atc,
        btc: seg.btc,
        ctc: seg.ctc,
        ktrato: drivers.ktrato,
        qostar: drivers.qostar,
        theta: drivers.theta,
        beta: drivers.beta,
        pkro: drivers.pkro,
        qout_m2_s: drivers.qout_m2_s,
    }
}

/// Validate the **routed-event** Wave-1 operand payload (fail-closed;
/// INV-SED-004 hydrology surfaces, INV-SED-006 `tcadjf`, INV-SED-007
/// denominators). Called only after the runoff-day/`passby` activation
/// gates: on non-routed days the sediment operands are legitimately
/// zeroed and never inspected (legacy `contin.for` ordering).
fn validate_wave1_inputs(inputs: &DirectWave1ContinuityInputs) -> Result<(), DirectRuntimeError> {
    validate_wave1_segments(&inputs.segments)?;
    validate_wave1_scalar_inputs(inputs)
}

fn validate_wave1_segments(segments: &[DirectWave1SlopeSegment]) -> Result<(), DirectRuntimeError> {
    if segments.is_empty() {
        return Err(DirectRuntimeError::DirectDomainViolation {
            field: "erosion.wave1.segments",
        });
    }
    let mut previous_xl = 0.0;
    for segment in segments {
        validate_finite("erosion.wave1.segment_a", segment.a)?;
        validate_finite("erosion.wave1.segment_b", segment.b)?;
        validate_nonnegative_direct_m("erosion.wave1.segment_xu", segment.xu)?;
        validate_nonnegative_direct_m("erosion.wave1.segment_xl", segment.xl)?;
        if segment.xl <= segment.xu || (segment.xu - previous_xl).abs() > WB11_ZERO_THRESHOLD {
            return Err(DirectRuntimeError::DirectDomainViolation {
                field: "erosion.wave1.segment_bounds",
            });
        }
        previous_xl = segment.xl;
    }
    if (previous_xl - 1.0).abs() > WB11_ZERO_THRESHOLD {
        return Err(DirectRuntimeError::DirectDomainViolation {
            field: "erosion.wave1.segment_toe",
        });
    }
    Ok(())
}

fn validate_wave1_scalar_inputs(
    inputs: &DirectWave1ContinuityInputs,
) -> Result<(), DirectRuntimeError> {
    validate_wave1_hydraulic_scalars(inputs)?;
    validate_wave1_geometry_scalars(inputs)?;
    validate_wave1_sediment_scalars(inputs)
}

fn validate_wave1_hydraulic_scalars(
    inputs: &DirectWave1ContinuityInputs,
) -> Result<(), DirectRuntimeError> {
    wave1_validate_min("erosion.wave1.peakro_m_s", inputs.peakro_m_s, 0.0)?;
    wave1_validate_min("erosion.wave1.runoff_depth_m", inputs.runoff_depth_m, 0.0)?;
    wave1_validate_min("erosion.wave1.qin_m2_s", inputs.qin_m2_s, 0.0)?;
    wave1_validate_min(
        "erosion.wave1.effdrn_s",
        inputs.effdrn_s,
        WB11_ZERO_THRESHOLD,
    )?;
    let theta_suppressed_quantum =
        inputs.theta_suppressed || inputs.peakro_m_s * inputs.efflen_m <= inputs.qin_m2_s;
    if theta_suppressed_quantum {
        wave1_validate_min("erosion.wave1.effdrr_s", inputs.effdrr_s, 0.0)?;
    } else {
        wave1_validate_min(
            "erosion.wave1.effdrr_s",
            inputs.effdrr_s,
            WB11_ZERO_THRESHOLD,
        )?;
    }
    Ok(())
}

fn validate_wave1_geometry_scalars(
    inputs: &DirectWave1ContinuityInputs,
) -> Result<(), DirectRuntimeError> {
    wave1_validate_min(
        "erosion.wave1.efflen_m",
        inputs.efflen_m,
        WB11_ZERO_THRESHOLD,
    )?;
    wave1_validate_min(
        "erosion.wave1.slplen_m",
        inputs.slplen_m,
        WB11_ZERO_THRESHOLD,
    )?;
    wave1_validate_min(
        "erosion.wave1.cntlen_m",
        inputs.cntlen_m,
        WB11_ZERO_THRESHOLD,
    )?;
    wave1_validate_min(
        "erosion.wave1.rspace_m",
        inputs.rspace_m,
        WB11_ZERO_THRESHOLD,
    )?;
    // SHEARS applies its 1e-12 m guard to wetted perimeter when forming
    // hydraulic radius. PARAM only requires a positive rill width for
    // load normalization. A Gilley width can be smaller on receding flow.
    if !inputs.width_m.is_finite() || inputs.width_m <= 0. {
        return Err(DirectRuntimeError::DirectDomainViolation {
            field: "erosion.wave1.width_m",
        });
    }
    wave1_validate_min(
        "erosion.wave1.field_width_m",
        inputs.field_width_m,
        WB11_ZERO_THRESHOLD,
    )?;
    Ok(())
}

fn validate_wave1_sediment_scalars(
    inputs: &DirectWave1ContinuityInputs,
) -> Result<(), DirectRuntimeError> {
    // PARAM suppresses rill production on an intact, non-eroding
    // surface. An explicit zero there still permits incoming transport.
    if !(inputs.surface_frozen && inputs.kr_s_m == 0.) {
        wave1_validate_min("erosion.wave1.kr_s_m", inputs.kr_s_m, WB11_ZERO_THRESHOLD)?;
    }
    wave1_validate_min("erosion.wave1.kradjf", inputs.kradjf, WB11_ZERO_THRESHOLD)?;
    wave1_validate_min("erosion.wave1.shcrit_pa", inputs.shcrit_pa, 0.0)?;
    wave1_validate_min("erosion.wave1.tcadjf", inputs.tcadjf, WAVE1_MIN_TCADJF)?;
    wave1_validate_min("erosion.wave1.detinr_kg_s_m2", inputs.detinr_kg_s_m2, 0.0)?;
    wave1_validate_min(
        "erosion.wave1.shrsol_pa",
        inputs.shrsol_pa,
        WB11_ZERO_THRESHOLD,
    )?;
    wave1_validate_min(
        "erosion.wave1.tcend_kg_s_m",
        inputs.tcend_kg_s_m,
        WAVE1_TCEND_FLOOR,
    )?;
    // PARAM normalizes two positive TRCOEF values (kt2 / kt). As the
    // end reach approaches incipient motion, kt2 can be arbitrarily
    // small. Keep the actual ratio in the capacity and class equations.
    if !inputs.ktrato.is_finite() || inputs.ktrato <= 0.0 {
        return Err(DirectRuntimeError::DirectDomainViolation {
            field: "erosion.wave1.ktrato",
        });
    }
    wave1_validate_min("erosion.wave1.veleff_m_s", inputs.veleff_m_s, 0.0)?;
    wave1_validate_min("erosion.wave1.beta", inputs.beta, 0.0)?;
    wave1_validate_min("erosion.wave1.strldn", inputs.strldn, 0.0)?;
    Ok(())
}

fn wave1_validate_min(
    field: &'static str,
    value: f64,
    minimum: f64,
) -> Result<(), DirectRuntimeError> {
    validate_finite(field, value)?;
    // Positive minimums are strict (a zeroed operand is a missing operand,
    // fail-closed); zero minimums keep the workspace float-noise slack.
    if minimum > 0.0 {
        if value < minimum {
            return Err(DirectRuntimeError::DirectDomainViolation { field });
        }
    } else if value < minimum - WB11_ZERO_THRESHOLD {
        return Err(DirectRuntimeError::DirectDomainViolation { field });
    }
    Ok(())
}

// The exact qostar == -1 displacement is legacy branch semantics
// (xinflo.for:175) for positive outlet flow.
#[allow(clippy::float_cmp)]
fn flowing_ratio(qout: f64, qin: f64) -> f64 {
    let del = qout - qin;
    let qostar = if del.abs() > WAVE1_QOSTAR_DELTA_THRESHOLD {
        if qin <= 0.0 { 0.0 } else { qin / del }
    } else if del >= 0.0 {
        qin / WAVE1_QOSTAR_DELTA_THRESHOLD
    } else {
        -qin / WAVE1_QOSTAR_DELTA_THRESHOLD
    };

    if qostar == -1. {
        WAVE1_QOSTAR_MINUS_ONE_SHIFT
    } else {
        qostar
    }
}

/// `xinflo.for` (no-contours branch): `qostar` and the normalized
/// per-segment shear/transport coefficients.
fn wave1_xinflo(
    segments: &[DirectWave1SlopeSegment],
    qout: f64,
    qin: f64,
    efflen_m: f64,
    slplen_m: f64,
) -> (f64, Vec<Wave1SegmentCoefficients>) {
    let mut qostar = if qout <= 0. {
        -efflen_m / slplen_m
    } else {
        flowing_ratio(qout, qin)
    };
    let coefficients = if qout > 0.0 {
        segments
            .iter()
            .map(|segment| {
                let denom = qostar + 1.0;
                let a = segment.a / denom;
                let b = (segment.a * qostar + segment.b) / denom;
                let c = segment.b * qostar / denom;
                Wave1SegmentCoefficients {
                    xu: segment.xu,
                    xl: segment.xl,
                    a,
                    b,
                    c,
                    atc: a,
                    btc: b,
                    ctc: c,
                }
            })
            .collect()
    } else {
        if qostar.abs() < WAVE1_QOSTAR_DECREASING_FLOOR {
            qostar = -WAVE1_QOSTAR_DECREASING_FLOOR;
        }
        segments
            .iter()
            .map(|segment| {
                let a = segment.a / qostar;
                let b = (segment.a * qostar + segment.b) / qostar;
                let c = segment.b;
                Wave1SegmentCoefficients {
                    xu: segment.xu,
                    xl: segment.xl,
                    a,
                    b,
                    c,
                    atc: a,
                    btc: b,
                    ctc: c,
                }
            })
            .collect()
    };
    (qostar, coefficients)
}

/// `param.for` normalized drivers from the raw operand payload
/// (INV-SED-007: finite denominators, adjusted Chapter-7 operands).
fn wave1_param_drivers(
    inputs: &DirectWave1ContinuityInputs,
    qout: f64,
    qostar: f64,
) -> Result<Wave1Drivers, DirectRuntimeError> {
    let tcend = inputs.tcend_kg_s_m.max(WAVE1_TCEND_FLOOR);

    // Rill drivers (`param.for:396-410`).
    let eta = if inputs.surface_frozen {
        0.0
    } else {
        inputs.cntlen_m * inputs.kr_s_m * inputs.kradjf * inputs.shrsol_pa / tcend
    };
    validate_wave1_nonnegative("erosion.wave1.eta", eta)?;
    let taucn = inputs.tcadjf * inputs.shcrit_pa / inputs.shrsol_pa;
    validate_wave1_nonnegative("erosion.wave1.taucn", taucn)?;

    // Interrill driver (`param.for:540-551`).
    let theta = if inputs.theta_suppressed || qout <= inputs.qin_m2_s {
        0.0
    } else {
        (inputs.cntlen_m * inputs.detinr_kg_s_m2 / tcend) * (inputs.effdrr_s / inputs.effdrn_s)
    };
    validate_wave1_nonnegative("erosion.wave1.theta", theta)?;

    // Forest PARAM and ENRICH use unit discharge over XINFLO's
    // routed length. A held row can be shorter than the field.
    let mut pkro = -1.0e-10;
    if qout > 0.0 {
        pkro = (qout - inputs.qin_m2_s) / inputs.cntlen_m;
    } else if inputs.qin_m2_s > 0.0 {
        if inputs.efflen_m > 1.0e-10 {
            pkro = -inputs.qin_m2_s / inputs.efflen_m;
        } else {
            pkro = -1.0e-10;
        }
    }
    let mut phi = if pkro.abs() >= WAVE1_PKRO_ZERO_THRESHOLD {
        inputs.beta * inputs.veleff_m_s / pkro
    } else if qostar >= 0.0 {
        WAVE1_MAX_PHI
    } else {
        -WAVE1_MAX_PHI
    };
    phi = phi.clamp(-WAVE1_MAX_PHI, WAVE1_MAX_PHI);
    validate_finite("erosion.wave1.phi", phi)?;

    Ok(Wave1Drivers {
        eta,
        taucn,
        theta,
        phi,
        ktrato: inputs.ktrato,
        qostar,
        qout_m2_s: qout,
        pkro,
        beta: inputs.beta,
    })
}

fn validate_wave1_nonnegative(field: &'static str, value: f64) -> Result<(), DirectRuntimeError> {
    validate_finite(field, value)?;
    if value < -WB11_ZERO_THRESHOLD {
        return Err(DirectRuntimeError::NegativeDirectValue { field });
    }
    Ok(())
}

enum StationRoute {
    Full(Wave1RouteGrid),
    Zero(Vec<f64>),
}

// Specialize only the existing distributed BelowCritical branch in
// wave1_route. The first du is dl. Each accepted segment writes +0 to dl,
// leaving ldlast at +0. With theta zero the independent quadrature, station
// differences and eligible block scales all vanish identically.
fn zero_load_capacities(
    segments: &[Wave1SegmentCoefficients],
    d: &Wave1Drivers,
    load: f64,
) -> Option<Vec<f64>> {
    if load.to_bits() != 0
        || d.theta != 0.
        || d.qout_m2_s <= 0.
        || !(d.qostar >= 0. || d.qostar <= -1.)
    {
        return None;
    }
    let first = segments.first()?;
    let inlet = wave1_transport_capacity(first.atc, first.btc, first.ctc, d.ktrato, 0.);
    let dl = inlet_rate(d.qostar, d.phi, inlet, load, d.ktrato * first.btc - d.theta);
    if !dl.is_finite() || dl < 0. {
        return None;
    }
    let mut capacity = Vec::with_capacity(DIRECT_WAVE1_GRID_POINTS);
    capacity.push(inlet);
    for seg in segments {
        // A failed classification must go through normal error handling.
        let regime = wave1_xcrit(seg.a, seg.b, seg.c, d.taucn, seg.xu, seg.xl)
            .ok()?
            .regime;
        if regime != Wave1ShearRegime::BelowCritical {
            return None;
        }
        while capacity.len() < DIRECT_WAVE1_GRID_POINTS {
            let x = capacity.len() as f64 * WAVE1_GRID_DX;
            if x > seg.xl {
                break;
            }
            capacity.push(wave1_transport_capacity(
                seg.atc, seg.btc, seg.ctc, d.ktrato, x,
            ));
        }
    }
    // The final station must have been written before terminal enrichment.
    (capacity.len() == DIRECT_WAVE1_GRID_POINTS).then_some(capacity)
}

/// `sloss.for` denormalization + conservation gates.
fn wave1_totals(
    inputs: &DirectWave1ContinuityInputs,
    drivers: &Wave1Drivers,
    route: StationRoute,
    coefficients: &[Wave1SegmentCoefficients],
    enrichment: Option<&super::Wave1EnrichmentState>,
) -> Result<DirectWave1ContinuityState, DirectRuntimeError> {
    // Dimensional per-point load scale (kg per m of hillslope width):
    // `dslod = load * effdrn * tcend * width / rspace` (`sloss.for:166`).
    let tcend = inputs.tcend_kg_s_m.max(WAVE1_TCEND_FLOOR);
    let denorm = inputs.effdrn_s * tcend * inputs.width_m / inputs.rspace_m;
    validate_finite("erosion.wave1.denorm_scale", denorm)?;

    let (inflow_kg_m, exported_kg_m, total_detach_kg_m, total_depos_kg_m) = match &route {
        StationRoute::Zero(_) => (0., 0., 0., 0.),
        StationRoute::Full(grid) => {
            let inflow_kg_m = grid.load[0] * denorm;
            let exported_kg_m = grid.load[grid.load.len() - 1] * denorm;
            let mut total_detach_kg_m = 0.0;
            let mut total_depos_kg_m = 0.0;
            for j in 1..grid.load.len() {
                let delta = (grid.load[j] - grid.load[j - 1]) * denorm;
                if delta >= 0.0 {
                    total_detach_kg_m += delta;
                } else {
                    total_depos_kg_m -= delta;
                }
            }

            (
                inflow_kg_m,
                exported_kg_m,
                total_detach_kg_m,
                total_depos_kg_m,
            )
        }
    };

    // Hard publication-closure gate: telescoping identity between the
    // signed per-cell sums and the boundary loads (INV-SED-010 payload
    // consistency).
    let closure_residual = (exported_kg_m - inflow_kg_m) - (total_detach_kg_m - total_depos_kg_m);
    // The identity's scale must span EVERY operand in it: a pure-deposition
    // quantum (ADR-0036 full-reinfiltration hour: exported = detach = 0,
    // inflow = deposition > 0) would otherwise degenerate the relative gate
    // to an absolute 1e-18 and reject f64 accumulation noise on a closed
    // balance (latent pre-E.2: single-OFE zero-qin days always detached).
    let closure_scale = exported_kg_m
        .abs()
        .max(inflow_kg_m.abs())
        .max(total_detach_kg_m.abs())
        .max(total_depos_kg_m.abs())
        .max(WAVE1_CLOSURE_ABS_FLOOR);
    if closure_residual.abs() > WAVE1_PUBLICATION_CLOSURE_REL_TOL * closure_scale {
        return Err(DirectRuntimeError::DirectClosureToleranceExceeded {
            field: "erosion.wave1.publication_closure",
        });
    }

    // Independent matched-order discretization diagnostic (TOL-SED-008).
    // This remains separate from the exact publication mass identity above.
    let (flux_residual, flux_scale) = match &route {
        StationRoute::Zero(_) => (0., 0.),
        StationRoute::Full(grid) => wave1_flux_closure(grid, drivers.theta),
    };
    validate_finite("erosion.wave1.flux_closure", flux_residual)?;
    let flux_gate_scale = flux_scale.max(WAVE1_CLOSURE_ABS_FLOOR);
    if flux_residual > WAVE1_FLUX_CLOSURE_REL_TOL * flux_gate_scale {
        return Err(DirectRuntimeError::DirectClosureToleranceExceeded {
            field: "erosion.wave1.flux_closure",
        });
    }

    // Interrill contribution surface (`sloss.for:229`).
    let interrill_kg_m2 = (drivers.theta * tcend * inputs.effdrn_s * inputs.width_m)
        / (inputs.rspace_m * inputs.slplen_m);

    // Toe concentration (`sloss.for:314` form): avsole / (runoff * efflen).
    let concentration = if inputs.peakro_m_s <= 0.0 {
        0.0
    } else {
        exported_kg_m / (inputs.runoff_depth_m * inputs.efflen_m)
    };
    validate_wave1_nonnegative("erosion.wave1.sediment_concentration", concentration)?;

    validate_wave1_nonnegative("erosion.wave1.exported_sediment", exported_kg_m)?;
    validate_wave1_nonnegative("erosion.wave1.total_detachment", total_detach_kg_m)?;
    validate_wave1_nonnegative("erosion.wave1.total_deposition", total_depos_kg_m)?;

    // The legacy Fortran-`save` end state (`param.for:368-390`): the LAST
    // segment's final coefficient values; with no inflow the transport set
    // mirrors the shear set (the `qin <= 0` do-20 reset).
    let (end_shear_coefficients, end_transport_coefficients) =
        coefficients
            .last()
            .map_or(((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)), |last| {
                let shear = (last.a, last.b, last.c);
                let transport = if inputs.qin_m2_s > 0.0 {
                    (last.atc, last.btc, last.ctc)
                } else {
                    shear
                };
                (shear, transport)
            });

    let (load, tcap, detach) = match route {
        StationRoute::Zero(capacity) => (
            vec![0.; capacity.len()],
            capacity,
            vec![0.; DIRECT_WAVE1_GRID_POINTS],
        ),
        StationRoute::Full(grid) => (grid.load, grid.tcap, grid.detach),
    };
    Ok(DirectWave1ContinuityState {
        regions: Vec::new(),
        active: true,
        exit_class_fractions: enrichment.as_ref().map(|state| state.frcflw),
        enrichment_ratio: enrichment.as_ref().and_then(|state| state.enrichment_ratio),
        flux_refused_quanta: 0,
        end_shear_coefficients,
        end_transport_coefficients,
        eta: drivers.eta,
        taucn: drivers.taucn,
        theta: drivers.theta,
        phi: drivers.phi,
        qostar: drivers.qostar,
        qout_m2_s: drivers.qout_m2_s,
        load,
        tcap,
        detach,
        exported_sediment_kg_m: exported_kg_m,
        inflow_sediment_kg_m: inflow_kg_m,
        total_detachment_kg: total_detach_kg_m * inputs.field_width_m,
        total_deposition_kg: total_depos_kg_m * inputs.field_width_m,
        sediment_concentration_kg_m3: concentration,
        interrill_contribution_kg_m2: interrill_kg_m2,
        publication_closure_residual_kg_m: closure_residual,
        flux_closure_residual: flux_residual,
        flux_closure_scale: flux_scale,
    })
}

/// Whether a day routes sediment (`contin.for` `norun == 1` above the
/// `passby` event-size bypass): `false` on non-runoff and sub-gate days.
/// Single-sources the legacy activation gate so operand assembly can gate
/// **before** computing routed operands (matching the legacy
/// gate-before-`frcfac`/`param` call order). `runoff_depth_m`/`peakro_m_s`
/// are assumed already finite-validated by the caller.
#[must_use]
pub fn wave1_day_routes_sediment(runoff_depth_m: f64, peakro_m_s: f64) -> bool {
    if runoff_depth_m <= 0.0 || peakro_m_s <= 0.0 {
        return false;
    }
    !(runoff_depth_m <= WAVE1_PASSBY_RUNOFF_M && peakro_m_s <= WAVE1_PASSBY_PEAKRO_M_S)
}

/// ADR-0036 D1 / `INV-SED-013`: whether a solve quantum is hydraulically
/// active — local outflow routes sediment OR upstream inflow is positive.
/// The `qin > 0` limb covers the full-reinfiltration case (`qout <= 0`
/// with incoming load that must deposit — the legacy `xinflo.for:206`
/// `qshear = qin·rspace` branch); excess-only activation would skip it.
#[must_use]
pub fn wave1_quantum_is_hydraulically_active(
    runoff_depth_m: f64,
    peakro_m_s: f64,
    qin_m2_s: f64,
) -> bool {
    wave1_day_routes_sediment(runoff_depth_m, peakro_m_s) || qin_m2_s > 0.0
}

/// Compute the Wave-1 single-OFE sediment-continuity solve for one runoff
/// day. Returns the inactive state on non-runoff days and on events below
/// the legacy sediment-routing size gate (`contin.for:977` `passby`).
///
/// Validation is split to match the legacy call order: `contin.for` gates
/// on `norun`/`passby` BEFORE `frcfac`/`xinflo`/`param` ever run, so the
/// routed-event operand payload (`effdrn`, `shrsol`, `tcend`, ...) is
/// only required on days the event actually routes. On non-routed days
/// the runtime legitimately supplies zeroed sediment operands (WB16
/// publishes `runoff_duration_s = 0` without runoff), and this function
/// must return the inactive state, not a typed operand error.
pub fn compute_direct_wave1_continuity(
    inputs: &DirectWave1ContinuityInputs,
) -> Result<DirectWave1ContinuityState, DirectRuntimeError> {
    compute_direct_wave1_continuity_quantum(inputs, false)
}

/// The passby-exempt solve entry (ADR-0036 D1 / `INV-SED-013`): hour
/// quanta of a day that already passed the day-level `passby` event-size
/// gate must NOT re-apply that event-scale bound at hour scale (a routed
/// 12 mm day spread over hours would otherwise never route an hour).
/// `passby_exempt = false` preserves the legacy day/event semantics for
/// the daily form and every existing caller.
pub fn compute_direct_wave1_continuity_quantum(
    inputs: &DirectWave1ContinuityInputs,
    passby_exempt: bool,
) -> Result<DirectWave1ContinuityState, DirectRuntimeError> {
    station_trial(inputs, passby_exempt, false, 1)
}

/// Retry an unclosed rate integral or an infeasible particle balance.
/// On rising capacity a stiff RK4 trial can falsely enter deposition
/// and ask ENRICH to export more material than exists (Cedar 741).
/// Discard the trial. Never adjust class supply or its tolerance. Keep
/// S2's four halvings and the coarsest solution confirmed by every finer
/// trial in the sweep. Only a failed final trial can open another sweep.
/// The second covers steep inlet gradients (H202). Cedar 822 still fails
/// at 25,600 intervals. One last sweep checks the converged load through
/// 409,600 intervals. Each trial starts with fresh loads and enrichment.
pub(super) fn distributed_quantum(
    inputs: &DirectWave1ContinuityInputs,
) -> Result<DirectWave1ContinuityState, DirectRuntimeError> {
    const SWEEP_HALVINGS: u32 = 4;
    const MAX_HALVINGS: u32 = 3 * SWEEP_HALVINGS;
    let mut accepted = None;
    for level in 0..=MAX_HALVINGS {
        match station_trial(inputs, true, true, 1 << level) {
            Ok(result) if level == 0 => return Ok(result),
            Ok(result) => {
                accepted.get_or_insert(result);
                if level % SWEEP_HALVINGS == 0 {
                    break;
                }
            }
            Err(
                DirectRuntimeError::DirectClosureToleranceExceeded {
                    field: "erosion.wave1.flux_closure",
                }
                | DirectRuntimeError::ClassSupplyDeficit { .. },
            ) if level < MAX_HALVINGS => accepted = None,
            Err(error) => return Err(error),
        }
    }
    Ok(accepted.expect("finest trial succeeded"))
}

fn station_trial(
    inputs: &DirectWave1ContinuityInputs,
    passby_exempt: bool,
    distributed: bool,
    subdivision: usize,
) -> Result<DirectWave1ContinuityState, DirectRuntimeError> {
    if !inputs.enabled {
        return Ok(DirectWave1ContinuityState::inactive());
    }

    // Activation operands are validated fail-closed even on inert days (a
    // NaN runoff must never silently pass the `<= 0` activation branch).
    wave1_validate_min("erosion.wave1.peakro_m_s", inputs.peakro_m_s, 0.0)?;
    wave1_validate_min("erosion.wave1.runoff_depth_m", inputs.runoff_depth_m, 0.0)?;
    wave1_validate_min("erosion.wave1.qin_m2_s", inputs.qin_m2_s, 0.0)?;

    // Activation (ADR-0036 D1 / INV-SED-013): local runoff above the
    // legacy event-size bypass (`contin.for` `norun == 1`), OR positive
    // upstream inflow — the full-reinfiltration quantum (`qout <= 0`,
    // `qin > 0`) must still solve so the incoming load deposits
    // (`xinflo.for:206` `qshear = qin·rspace` branch). Passby-exempt
    // quanta still require positive flow or inflow.
    let active = if passby_exempt {
        (inputs.runoff_depth_m > 0.0 && inputs.peakro_m_s > 0.0) || inputs.qin_m2_s > 0.0
    } else {
        wave1_quantum_is_hydraulically_active(
            inputs.runoff_depth_m,
            inputs.peakro_m_s,
            inputs.qin_m2_s,
        )
    };
    if !active {
        return Ok(DirectWave1ContinuityState::inactive());
    }

    // Routed event: the full sediment operand payload is now required.
    validate_wave1_inputs(inputs)?;

    // `xinflo.for:150`: unit outflow discharge.
    let qout = inputs.peakro_m_s * inputs.efflen_m;
    let (qostar, coefficients) = wave1_xinflo(
        &inputs.segments,
        qout,
        inputs.qin_m2_s,
        inputs.efflen_m,
        inputs.slplen_m,
    );
    validate_finite("erosion.wave1.qostar", qostar)?;

    // Inter-OFE continuity rewrite (`param.for:249-390`, INV-SED-008):
    // applied only for a downstream OFE with positive local outflow AND
    // positive inflow — the legacy `iplane > 1 ∧ qout > 0 ∧ qin > 0` guard.
    let mut coefficients = coefficients;
    if qout > 0.0 && inputs.qin_m2_s > 0.0 {
        if let Some(inter_ofe) = &inputs.inter_ofe {
            wave1_apply_inter_ofe_continuity(&mut coefficients, inputs, inter_ofe, qostar)?;
        } else if distributed {
            // Clean return water has no donor shear or transport profile.
            // Use PARAM's zero-capacity branch (param.for:308-365). Raw
            // XINFLO alone divides by 1 + qostar even when the toe flow
            // is just one rounding step from zero (H565).
            wave1_rewrite_inter_ofe_coefficients(&mut coefficients, inputs, qostar, qostar)?;
        }
    }

    let drivers = wave1_param_drivers(inputs, qout, qostar)?;
    // E.4: initialize the per-quantum class-composition state
    // (`route.for:117-160`) when the enrichment operands are supplied.
    let mut enrichment_state = inputs.enrichment.as_deref().map(|enrichment_inputs| {
        super::Wave1EnrichmentState::initialize(
            enrichment_inputs,
            qout > 0.0,
            inputs.qin_m2_s > 0.0,
            inputs.strldn,
        )
    });
    if distributed && let Some(state) = &mut enrichment_state {
        state.regions = Some(Vec::new());
    }
    let route = if distributed
        && subdivision == 1
        && let Some(capacity) = zero_load_capacities(&coefficients, &drivers, inputs.strldn)
    {
        if let Some((args, state)) = inputs.enrichment.as_deref().zip(enrichment_state.as_mut()) {
            state.terminal(args, drivers.theta, inputs.strldn, true)?;
        }
        StationRoute::Zero(capacity)
    } else {
        StationRoute::Full(wave1_route(
            subdivision,
            distributed,
            &coefficients,
            &drivers,
            inputs.strldn,
            inputs.enrichment.as_deref().zip(enrichment_state.as_mut()),
        )?)
    };
    if let Some(state) = &enrichment_state {
        state.validate_unit_sum(qout > 0.0)?;
    }
    let mut result = wave1_totals(
        inputs,
        &drivers,
        route,
        &coefficients,
        enrichment_state.as_ref(),
    )?;
    if let Some(regions) = enrichment_state.and_then(|s| s.regions) {
        result.regions = regions;
    }
    Ok(result)
}

/// `param.for:249-390`: re-derive the receiving OFE's normalized shear and
/// transport coefficient polynomials so both are continuous across the OFE
/// boundary, from the prior lane's end state. Every legacy singular guard
/// is preserved: the `spart1`/`shrspv` validity test (fall back to the
/// plain `xinflo` coefficients via the zero-slope `qostar` substitution),
/// the `sratio`/`tprod` 1e-5 floors, the 2012 `shrati <= 1e12` overflow
/// cap, and the ±0.001 denominator floors.
fn wave1_apply_inter_ofe_continuity(
    coefficients: &mut [Wave1SegmentCoefficients],
    inputs: &DirectWave1ContinuityInputs,
    inter_ofe: &Wave1InterOfeContinuity,
    qostar: f64,
) -> Result<(), DirectRuntimeError> {
    validate_finite("erosion.wave1.inter_ofe.shrspv", inter_ofe.shrspv_pa)?;
    validate_finite("erosion.wave1.inter_ofe.tcprev", inter_ofe.tcprev_kg_s_m)?;
    validate_finite("erosion.wave1.inter_ofe.ktrprv", inter_ofe.ktrprv)?;
    let (anflst, bnflst, cnflst) = inter_ofe.prior_shear_last;
    let (atclst, btclst, ctclst) = inter_ofe.prior_transport_last;
    validate_finite("erosion.wave1.inter_ofe.anflst", anflst)?;
    validate_finite("erosion.wave1.inter_ofe.bnflst", bnflst)?;
    validate_finite("erosion.wave1.inter_ofe.cnflst", cnflst)?;
    validate_finite("erosion.wave1.inter_ofe.atclst", atclst)?;
    validate_finite("erosion.wave1.inter_ofe.btclst", btclst)?;
    validate_finite("erosion.wave1.inter_ofe.ctclst", ctclst)?;

    // The receiver's shrsol/tcend/ktrato are the same operands the drivers
    // consume; the first segment's raw slope intercept `b(2)` comes from
    // the un-normalized profile segments.
    let first_segment_b = inputs
        .segments
        .first()
        .map(|segment| segment.a * segment.xu + segment.b)
        .ok_or(DirectRuntimeError::DirectDomainViolation {
            field: "erosion.wave1.inter_ofe.first_segment",
        })?;
    let (shrati, tcrati) = if let Some(ratio) = shear_ratio(
        first_segment_b,
        inter_ofe.prior_shear_last,
        inter_ofe.shrspv_pa,
        inputs.shrsol_pa,
    ) {
        (
            ratio,
            transport_ratio(
                first_segment_b,
                inter_ofe.prior_transport_last,
                inter_ofe.tcprev_kg_s_m,
                inter_ofe.ktrprv,
                inputs.tcend_kg_s_m,
                inputs.ktrato,
            ),
        )
    } else {
        // Zero transport capacity at the boundary (param.for:308-318).
        (qostar, qostar)
    };
    wave1_rewrite_inter_ofe_coefficients(coefficients, inputs, shrati, tcrati)
}

pub(super) type Polynomial = (f64, f64, f64);

fn shear_ratio(
    first_segment_b: f64,
    (a, b, c): Polynomial,
    average: f64,
    shrsol: f64,
) -> Option<f64> {
    let spart1 = a + b + c;
    if !(spart1 > 1.0e-5 && average > 0.) {
        return None;
    }
    // Shear continuity ratio (`param.for:260-282`).
    let sterm1 = first_segment_b / spart1;
    let sterm2 = (average / shrsol).powf(1.5);
    let sratio = if sterm2.abs() > 1.0e-10 {
        (sterm1 / sterm2) - 1.0
    } else if sterm1 >= 0.0 {
        1.0e-5
    } else {
        -1.0e-5
    };
    let shrati = if sratio.abs() > 1.0e-5 {
        1.0 / sratio
    } else if sratio >= 0.0 {
        1.0 / 1.0e-5
    } else {
        -1.0 / 1.0e-5
    };

    Some(shrati)
}

fn transport_ratio(
    first_segment_b: f64,
    (atclst, btclst, ctclst): Polynomial,
    tcprev_kg_s_m: f64,
    ktrprv: f64,
    tcend: f64,
    ktrato: f64,
) -> f64 {
    let tcend = tcend.max(WAVE1_TCEND_FLOOR);
    // Transport continuity ratio (`param.for:284-303`).
    let tpart1 = atclst + btclst + ctclst;
    let tterm1 = if tpart1 > 1.0e-5 {
        first_segment_b / tpart1
    } else {
        first_segment_b / 1.0e-5
    };
    let tcprev = if tcprev_kg_s_m.abs() > 1.0e-10 {
        tcprev_kg_s_m
    } else {
        1.0e-10
    };
    let ktrprv = if ktrprv.abs() > 1.0e-10 {
        ktrprv
    } else {
        1.0e-10
    };
    let tterm2 = (tcend / tcprev) * (ktrato / ktrprv);
    let tprod = (tterm1 * tterm2) - 1.0;
    if tprod.abs() > 1.0e-5 {
        1.0 / tprod
    } else if tprod >= 0.0 {
        1.0 / 1.0e-5
    } else {
        -1.0 / 1.0e-5
    }
}

// PARAM clamps the shear ratio only. Both rewrites protect the denominator.
fn shear_limit(ratio: f64) -> f64 {
    if ratio > 1.0e12 { 1.0e12 } else { ratio }
}
fn rewrite(a: f64, b: f64, ratio: f64) -> Polynomial {
    let mut denom = ratio + 1.;
    if denom.abs() < 1.0e-3 {
        denom = if denom >= 0. { 0.001 } else { -0.001 };
    }
    (a / denom, (a * ratio + b) / denom, b * ratio / denom)
}

fn wave1_rewrite_inter_ofe_coefficients(
    coefficients: &mut [Wave1SegmentCoefficients],
    inputs: &DirectWave1ContinuityInputs,
    shrati: f64,
    tcrati: f64,
) -> Result<(), DirectRuntimeError> {
    let shrati = shear_limit(shrati);
    for (segment, coefficient) in inputs.segments.iter().zip(coefficients.iter_mut()) {
        (coefficient.a, coefficient.b, coefficient.c) = rewrite(segment.a, segment.b, shrati);
        (coefficient.atc, coefficient.btc, coefficient.ctc) = rewrite(segment.a, segment.b, tcrati);
        validate_finite("erosion.wave1.inter_ofe.coefficient_a", coefficient.a)?;
        validate_finite("erosion.wave1.inter_ofe.coefficient_atc", coefficient.atc)?;
    }
    Ok(())
}

// Only the first slope and final segment enter the next transport
// boundary. Carry these operands until a downstream solve needs capacity.
#[derive(Debug, Clone, Copy, PartialEq)]
pub(super) struct TransportProfile {
    first: f64,
    last: (f64, f64),
}

impl TransportProfile {
    pub(super) fn finish(
        self,
        prior: Polynomial,
        tcprev: f64,
        ktrprv: f64,
        tcend: f64,
        ktrato: f64,
    ) -> Polynomial {
        let ratio = transport_ratio(self.first, prior, tcprev, ktrprv, tcend, ktrato);
        rewrite(self.last.0, self.last.1, ratio)
    }
}

pub(super) enum CleanTransport {
    Ready(Polynomial),
    Deferred(TransportProfile),
}

pub(super) struct CleanProfile {
    pub shear: Polynomial,
    pub transport: CleanTransport,
}

// Specialize zero_load_capacities before computing particle transport.
// With positive inflow the signs of phi and qostar agree. Capacity is
// nonnegative, hence the inlet rate cannot start deposition. At zero
// inflow use the sign of the initial capacity gradient instead.
pub(super) fn clean_profile(
    segments: &[DirectWave1SlopeSegment],
    qout: f64,
    qin: f64,
    critical: f64,
    shrsol: f64,
    donor: Option<(Polynomial, f64)>,
) -> Option<CleanProfile> {
    let tau = critical / shrsol;
    let qostar = flowing_ratio(qout, qin);
    if !tau.is_finite() || tau < 0. || !qostar.is_finite() || !(qostar >= 0. || qostar <= -1.) {
        return None;
    }
    let first = segments.first()?;
    let first_b = first.a * first.xu + first.b;
    let adjusted = donor.and_then(|(prior, average)| shear_ratio(first_b, prior, average, shrsol));
    if qostar == 0. && (qin > 0. || first.b < 0.) {
        return None;
    }
    let ratio = shear_limit(adjusted.unwrap_or(qostar));
    let mut shear = (0., 0., 0.);
    for s in segments {
        shear = rewrite(s.a, s.b, ratio);
        let (a, b, c) = shear;
        if wave1_xcrit(a, b, c, tau, s.xu, s.xl).ok()?.regime != Wave1ShearRegime::BelowCritical {
            return None;
        }
    }
    let last = segments.last()?;
    let transport = if adjusted.is_some() {
        CleanTransport::Deferred(TransportProfile {
            first: first_b,
            last: (last.a, last.b),
        })
    } else {
        CleanTransport::Ready(rewrite(last.a, last.b, qostar))
    };
    Some(CleanProfile { shear, transport })
}

/// `profil.for`: derive the normalized slope-segment fit from the slope
/// profile points `(x_m, slope)` (dimensional distance in meters, slope as
/// tangent). As in `profil.for`, the terminal input station is the `xstar`
/// normalization denominator; `slplen_m` remains the declared dimensional
/// hillslope length. Production seed derivation for the Wave-1 payload; also
/// used by contract tests.
pub fn derive_wave1_slope_segments(
    points: &[(f64, f64)],
    slplen_m: f64,
    avgslp: f64,
) -> Result<Vec<DirectWave1SlopeSegment>, DirectRuntimeError> {
    if points.len() < 2 {
        return Err(DirectRuntimeError::DirectDomainViolation {
            field: "erosion.wave1.slope_points",
        });
    }
    if !slplen_m.is_finite() || slplen_m <= 0.0 || !avgslp.is_finite() || avgslp <= 0.0 {
        return Err(DirectRuntimeError::DirectDomainViolation {
            field: "erosion.wave1.slope_geometry",
        });
    }
    let terminal_station_m = points[points.len() - 1].0;
    if !terminal_station_m.is_finite() || terminal_station_m <= 0.0 {
        return Err(DirectRuntimeError::DirectDomainViolation {
            field: "erosion.wave1.slope_geometry",
        });
    }
    let mut segments = Vec::with_capacity(points.len() - 1);
    for window in points.windows(2) {
        let (x0_m, s0) = window[0];
        let (x1_m, s1) = window[1];
        validate_finite("erosion.wave1.slope_point_x", x0_m)?;
        validate_finite("erosion.wave1.slope_point_x", x1_m)?;
        validate_finite("erosion.wave1.slope_point_s", s0)?;
        validate_finite("erosion.wave1.slope_point_s", s1)?;
        let xu = x0_m / terminal_station_m;
        let xl = x1_m / terminal_station_m;
        if xl <= xu {
            return Err(DirectRuntimeError::DirectDomainViolation {
                field: "erosion.wave1.slope_point_order",
            });
        }
        let sstar_u = s0 / avgslp;
        let sstar_l = s1 / avgslp;
        let a = (sstar_l - sstar_u) / (xl - xu);
        let b = sstar_u - a * xu;
        segments.push(DirectWave1SlopeSegment { xu, xl, a, b });
    }
    Ok(segments)
}

#[cfg(test)]
mod flux_tests {
    use super::*;

    #[test]
    fn h45_recession_reaches_capacity_before_the_first_station() {
        // Blackwood +10%, -1.5 C, OFE 10 on 2016/081, minute 0.
        let seg = Wave1SegmentCoefficients {
            xu: 0.,
            xl: 0.0871,
            a: 0.,
            b: -1366.6884856313984,
            c: 1367.3038290463262,
            atc: 0.,
            btc: -1366.6884856313984,
            ctc: 1366.6884856936038,
        };
        let drivers = Wave1Drivers {
            eta: 20923.053910769886,
            taucn: 117.48897427774023,
            theta: 0.,
            phi: -4.342750719919954,
            ktrato: 4.343567367504586e-5,
            qostar: -1.0002868736436978,
            qout_m2_s: 7.94593404407351e-7,
            pkro: -4.616395997933131e-5,
            beta: 1.,
        };
        let capacity = |x| wave1_transport_capacity(seg.atc, seg.btc, seg.ctc, drivers.ktrato, x);
        let mut grid = Wave1RouteGrid::new(1);
        grid.distributed = true;
        let mut load = 0.;
        let mut rate = 0.;
        let result = wave1_erod(
            &mut grid,
            &seg,
            drivers.eta,
            &drivers,
            0.,
            0.06864289171529027,
            &mut rate,
            &mut load,
        );
        assert!(result.ndep);
        let onset = result.xdbeg;
        // Integrating the capacity deficit by exponential midpoint
        // gives x = 7.2223381e-6. Require agreement within one local
        // step, independent of the station spacing (0.01).
        let inlet_dc = drivers.eta * (seg.c.powf(0.666667) - drivers.taucn);
        assert!(
            (onset - 7.2223381e-6).abs() < capacity(0.) / inlet_dc,
            "{onset}"
        );
        assert!((capacity(onset) - load).abs() <= f64::EPSILON * capacity(onset));
        let top = load;
        let cdep = wave1_depc(
            onset,
            seg.atc,
            seg.btc,
            drivers.phi,
            0.,
            0.,
            drivers.ktrato,
            drivers.qostar,
        );
        wave1_depos(
            &mut grid, onset, seg.xl, cdep, &seg, &drivers, &mut rate, &mut load,
        );
        assert!(capacity(seg.xl) < load && load < top);
        assert!(grid.load[1] < top && grid.load[1] >= load);
        assert!(grid.load[1..=grid.ilast].windows(2).all(|p| p[1] < p[0]));
    }

    #[test]
    fn blackwood_rising_capacity_handoff_precedes_a_second_crossing() {
        // H562 (2016/302) and H513 (2018/141). No interrill input or
        // excess shear. Each DEPOS exit is on the rising limb.
        for [xu, atc, btc, ctc, k, q, load] in [
            [
                0.9998430411163243,
                -3744312.1946969987,
                7488015.940453048,
                -3743701.956462988,
                2803.552530421024,
                -1.0066332497226467,
                5025.506157272617,
            ],
            [
                0.9998533294155918,
                -2212252.518209281,
                4424159.453944808,
                -2211906.2727227104,
                1.1747083117059267,
                -1.0332210770033121,
                0.7824838355355301,
            ],
        ] {
            let seg = Wave1SegmentCoefficients {
                xu,
                xl: 1.,
                a: 0.,
                b: 0.,
                c: 0.,
                atc,
                btc,
                ctc,
            };
            let drivers = Wave1Drivers {
                eta: 0.,
                taucn: 1.,
                theta: 0.,
                phi: -3.,
                ktrato: k,
                qostar: q,
                qout_m2_s: 1.,
                pkro: -1.,
                beta: 1.,
            };
            assert!(load <= wave1_transport_capacity(atc, btc, ctc, k, xu));
            let step = wave1_erod_interval(&seg, 0., &drivers, xu, 1., load);
            let turn = -btc / (2. * atc);
            let onset = step.onset.unwrap();
            assert!(
                xu < turn && turn < onset && onset < 1.,
                "{xu} {turn} {onset}"
            );
            assert_eq!(step.load, load);
        }
    }

    #[test]
    fn h65_erod_finds_deposition_before_a_dry_toe() {
        // Blackwood Kcb 0.65, OFE 11, 1993/146 minute 25. The residual
        // of the expanded capacity at x=1 is larger than the inlet load.
        let slopes = [
            (0., 0.1541, 0., 1.0800858733001202),
            (0.1541, 0.5765, -0.13110476901498505, 1.1002891182053294),
            (0.5765, 1., -0.5011038284846155, 1.3135935759895714),
        ]
        .map(|(xu, xl, a, b)| DirectWave1SlopeSegment { xu, xl, a, b });
        let qin = 0.00014244288516519378;
        let (qostar, segments) = wave1_xinflo(&slopes, 0., qin, 63.85, 63.85);
        let drivers = Wave1Drivers {
            eta: 0.07024744358108938,
            taucn: 2.7318662823972235,
            theta: 0.,
            phi: -44.9322432194629,
            ktrato: 1.0078015041284445,
            qostar,
            qout_m2_s: 0.,
            pkro: -qin / 63.85,
            beta: 0.5,
        };
        let inlet = 6.61721745379774e-17;
        let grid = wave1_route(1, true, &segments, &drivers, inlet, None).unwrap();
        assert_eq!(grid.load[99], inlet);
        assert_eq!(grid.load[100], 0.);
        assert_eq!(grid.tcap[100], 0.);
        assert_eq!(grid.region[100], Wave1PointRegion::FlowEnd);
    }

    #[test]
    fn h186_short_deposition_exit_preserves_interrill_supply() {
        // Blackwood +20%, -1.5 °C, OFE 1, 2002/312 minute 427.
        let slopes = [
            (0., 0.2001, 1.9940963723730665, 0.6279591915207068),
            (0.2001, 0.6, -0.11039446869066323, 1.0490678088175591),
            (0.6, 0.9999, 0.4925291680044976, 0.6873136268004626),
            (0.9999, 1., 5512.683664184189, -5510.952602275883),
        ]
        .map(|(xu, xl, a, b)| DirectWave1SlopeSegment { xu, xl, a, b });
        let pkro = 1.3748712168748511e-9 * 62.06999969482422 / 62.07;
        let qout = pkro * 62.07;
        let (_, segments) = wave1_xinflo(&slopes, qout, 0., 62.06999969482422, 62.07);
        let drivers = Wave1Drivers {
            eta: 0.,
            taucn: 4. / 0.01549811200645477,
            theta: 53.47632912475294,
            phi: 0.5 * 0.00021332420017713892 / pkro,
            ktrato: 31.57620230021252,
            qostar: 0.,
            qout_m2_s: qout,
            pkro,
            beta: 0.5,
        };
        let grid = wave1_route(1, true, &segments, &drivers, 0., None).unwrap();
        // The 55-digit analytic solution at the exit, then subcritical
        // flow with interrill input only to the toe.
        let expected = 37.24968288374757 + drivers.theta * (1. - 0.9999000000498168);
        let supply = 37.249682881100306 + drivers.theta * (1. - 0.9999);
        let toe = grid.load[100];
        assert!(toe < supply, "{toe} >= {supply}");
        assert!(
            (toe - expected).abs() <= f64::EPSILON * expected,
            "{toe} vs {expected}"
        );
    }

    #[test]
    fn h565_clean_return_recession_cannot_exceed_critical_shear() {
        // 2015/046, OFE 4. Clear return water only, with no donor
        // coefficients. The shear floor is 1e-6 Pa, critical shear
        // 2.47 Pa. Even at the PARAM limit the slope factor (<1.3)
        // times 1001 cannot sustain detachment.
        let mut inputs = DirectWave1ContinuityInputs {
            enabled: true,
            segments: [
                (0., 0.2669, 0., 0.857994354495563),
                (0.2669, 0.7331, 0.5308691162460901, 0.7163053873694816),
                (0.7331, 1., 0.5126656883484719, 0.7296503203612255),
            ]
            .map(|(xu, xl, a, b)| DirectWave1SlopeSegment { xu, xl, a, b })
            .to_vec(),
            qin_m2_s: 3.0165694293824605e-5,
            efflen_m: 61.040000915527344,
            slplen_m: 61.04,
            cntlen_m: 61.04,
            rspace_m: 1.,
            width_m: 0.15987183153629303,
            field_width_m: 143.2,
            effdrn_s: 300.,
            effdrr_s: 300.,
            kr_s_m: 1e-5,
            kradjf: 0.3906278258123955,
            shcrit_pa: 2.,
            tcadjf: 1.2339072593276632,
            shrsol_pa: 1e-6,
            tcend_kg_s_m: WAVE1_TCEND_FLOOR,
            ktrato: 1.,
            veleff_m_s: 0.00022188378929644835,
            beta: 0.5,
            ..DirectWave1ContinuityInputs::zero()
        };
        for scale in [0.5, 0.75, 1., 2., 4., 16.] {
            inputs.peakro_m_s = scale * 4.567288493341628e-23;
            inputs.runoff_depth_m = scale * 1.3701865568377305e-20;
            let result = distributed_quantum(&inputs).unwrap();
            assert_eq!(result.total_detachment_kg, 0., "scale {scale}");
            assert_eq!(result.total_deposition_kg, 0.);
            assert_eq!(result.exported_sediment_kg_m, 0.);
        }

        // Bracket the inherited PARAM denominator guard. Compare
        // the physical inlet shear against the unexpanded profile.
        inputs.segments = vec![DirectWave1SlopeSegment {
            xu: 0.,
            xl: 1.,
            a: 0.,
            b: 1.,
        }];
        let guard = WAVE1_QOSTAR_MINUS_ONE_SHIFT;
        for q in [guard.next_down(), guard, guard.next_up()] {
            inputs.peakro_m_s = inputs.qin_m2_s * (1. + 1. / q) / inputs.efflen_m;
            inputs.runoff_depth_m = inputs.peakro_m_s * inputs.effdrn_s;
            let result = distributed_quantum(&inputs).unwrap();
            assert_eq!(result.qostar, q);
            let expected = inputs.shrsol_pa * q.abs() / (1. + q).abs().max(0.001);
            let shear = inputs.shrsol_pa * result.end_shear_coefficients.2;
            assert!((shear - expected).abs() <= 4. * f64::EPSILON * expected);
            assert_eq!(result.total_detachment_kg, 0.);
        }
    }

    #[test]
    fn h565_trace_inflow_can_form_a_positive_rill_with_no_export() {
        // Blackwood +20% precipitation, −1.5 °C, OFE 5, 2005/004 minute 425.
        // Reduce the dry-toe case to one uniform reach below critical shear.
        let qin = 6.164565716344106e-90;
        let width = super::super::operands::gilley_width(qin, 0., 1., true);
        assert!(width > 0. && width < WB11_ZERO_THRESHOLD);
        let mut inputs = DirectWave1ContinuityInputs {
            enabled: true,
            segments: vec![DirectWave1SlopeSegment {
                xu: 0.,
                xl: 1.,
                a: 0.,
                b: 1.,
            }],
            qin_m2_s: qin,
            efflen_m: 61.04,
            slplen_m: 61.04,
            cntlen_m: 61.04,
            rspace_m: 1.,
            width_m: width,
            field_width_m: 143.2,
            effdrn_s: 300.,
            kr_s_m: 1e-5,
            kradjf: 1.,
            shcrit_pa: 2.,
            tcadjf: 1.,
            shrsol_pa: 1e-6,
            tcend_kg_s_m: WAVE1_TCEND_FLOOR,
            ktrato: 1.,
            veleff_m_s: 0.0002,
            beta: 1.,
            ..DirectWave1ContinuityInputs::zero()
        };
        let result = distributed_quantum(&inputs).unwrap();
        assert_eq!(result.total_detachment_kg, 0.);
        assert_eq!(result.total_deposition_kg, 0.);
        assert_eq!(result.exported_sediment_kg_m, 0.);
        for invalid in [0., -width, f64::INFINITY, f64::NAN] {
            inputs.width_m = invalid;
            assert!(validate_wave1_geometry_scalars(&inputs).is_err());
        }
    }

    #[test]
    fn h352_decreasing_flow_hands_off_at_capacity() {
        // Blackwood, 2016/290 minute 20, OFE 10. The first segment has
        // linear capacity and no interrill source. Solve D(x) = 0 directly.
        let (q, phi) = (-16.833035482695653, -85.13406223588396);
        let (b, c, k) = (0.02656620152246199, 0.9149859307196018, 1.0061975481994678);
        let inlet = 0.9518610090443809;
        let du = phi * (k * c - inlet) / q;
        let constant: f64 = phi * k * b / (1. + phi);
        let root = q * (-(constant / (constant - du)).ln() / (1. + phi)).exp_m1();
        let cdep = wave1_depc(0., 0., b, phi, 0., du, k, q);
        let x = wave1_depend(true, 0., 0.444, 0., b, cdep, phi, 0., k, q);
        let rate = |z| wave1_depeqs(0., cdep, 0., b, phi, 0., z, k, q);
        assert!(rate(x.next_down()) < 0. && rate(x) >= 0., "{x} {}", rate(x));
        // The rate uses x + q. Its representable spacing limits x.
        assert!((x - root).abs() <= 2. * q.abs() * f64::EPSILON);
        let capacity = k * (b * x + c);
        let load = capacity - rate(x) * (x + q) / phi;
        assert!(load > 0. && load <= capacity && capacity < inlet);
    }

    #[test]
    fn decreasing_flow_finds_the_first_exit_even_if_the_end_is_depositing() {
        // D(x) = -0.1 + 1.6x - 1.9x². Both ends are negative, but
        // capacity rises faster than supply over the first half.
        let (a, b, phi, q) = (-1., 1., -3., -2.);
        let cdep = wave1_depc(0., a, b, phi, 0., -0.1, 1., q);
        let end = |xl| wave1_depend(true, 0., xl, a, b, cdep, phi, 0., 1., q);
        let root = (1.6 - (1.6_f64.powi(2) - 4. * 1.9 * 0.1).sqrt()) / (2. * 1.9);
        assert_eq!(end(0.5 * root), 0.5 * root);
        assert!((end(1.) - root).abs() < 16. * f64::EPSILON);
    }

    #[test]
    fn decreasing_flow_checks_the_wet_end_after_newton_stalls() {
        // With phi=-3 and qostar=-2 the ODE reduces to
        // D(x) = 1.675 x² - 0.7 x - 0.05. Newton steps upstream of
        // the inlet from the first trial. There is one positive root.
        let (a, b, phi, q, du) = (1., -0.5, -3., -2., -0.05);
        let cdep = wave1_depc(0., a, b, phi, 0., du, 1., q);
        let exit = |xl| wave1_depend(false, 0., xl, a, b, cdep, phi, 0., 1., q);
        let root = (0.7 + (0.49_f64 + 4. * 1.675 * 0.05).sqrt()) / (2. * 1.675);
        assert_eq!(exit(0.25), 0.25);
        assert!((exit(1.) - root).abs() < 16. * f64::EPSILON);
    }

    #[test]
    fn cedar_p296_wet_exits_retain_the_incoming_sediment_bound() {
        // Forest REAL operands at the first failing event in each Cedar
        // replay. Native DEPBIS returns the first non-depositing REAL.
        for [a, b, c, du, phi, k, q, supply, native] in [
            [
                -15246.6523_f32,
                27523.3066,
                -12270.0371,
                -69.0448151,
                -74.5041504,
                0.272737145,
                -1.20548379,
                3.13814116,
                0.806844413,
            ],
            [
                -7057.09375,
                12757.5342,
                -5693.82227,
                -23.6027813,
                -852.942078,
                0.206425071,
                -3.06105232,
                1.04487097,
                0.806611300,
            ],
            [
                -33593.6367,
                60569.3398,
                -26975.7012,
                -531.881592,
                -174.622391,
                1.,
                -1.06805825,
                22.9096584,
                0.806519926,
            ],
            [
                -33593.6367,
                60593.9336,
                -26995.4492,
                -94.4580307,
                -137.553406,
                0.173707902,
                -1.31538033,
                4.20519447,
                0.806701601,
            ],
        ] {
            let [xu, xl, a, b, c, du, phi, k, q, supply] =
                [0.8064_f32, 0.871, a, b, c, du, phi, k, q, supply].map(f64::from);
            let cdep = wave1_depc(xu, a, b, phi, 0., du, k, q);
            let x = wave1_depend(false, xu, xl, a, b, cdep, phi, 0., k, q);
            let d = wave1_depeqs(xu, cdep, a, b, phi, 0., x, k, q);
            let load = wave1_transport_capacity(a, b, c, k, x) - d * (x + q) / phi;
            assert!(
                (f64::from(native.next_down())..=f64::from(native)).contains(&x),
                "{x} {native}"
            );
            assert!((0.0..=supply).contains(&load), "{load} {supply}");
        }
    }

    #[test]
    fn deposition_preserves_load_across_a_capacity_join() {
        // Constant capacities on either side of a join. With no source,
        // (L-C)*(x+qostar)^phi is constant on each segment.
        let first = Wave1SegmentCoefficients {
            xu: 0.,
            xl: 0.5,
            a: 0.,
            b: 0.,
            c: 1.,
            atc: 0.,
            btc: 0.,
            ctc: 0.25,
        };
        let drivers = Wave1Drivers {
            eta: 0.,
            taucn: 2.,
            theta: 0.,
            phi: -3.,
            ktrato: 1.,
            qostar: -2.,
            qout_m2_s: 1.,
            pkro: -1.,
            beta: 1.,
        };
        for capacity in [0.24, 0.25, 0.26] {
            let second = Wave1SegmentCoefficients {
                xu: 0.5,
                xl: 1.,
                ctc: capacity,
                ..first
            };
            let grid = wave1_route(1, false, &[first, second], &drivers, 0.5, None).unwrap();
            let join = 0.25 + 0.25 * (1.5_f64 / 2.).powi(3);
            let expected = capacity + (join - capacity) * (1.0_f64 / 1.5).powi(3);
            assert!((grid.load[50] - join).abs() <= f64::EPSILON);
            assert!(
                (grid.load[100] - expected).abs() <= f64::EPSILON,
                "{} {expected}",
                grid.load[100]
            );
        }
    }

    #[test]
    fn cedar_inflow_preserves_boundary_load_across_former_cutoff() {
        // P514, 1983 day 56, OFE 4. A positive initial capacity and no
        // incoming load previously produced a fictitious 1.58382 load.
        let capacity = 1.587521276116149;
        let gradient = -0.03918081367053043;
        let old = 0.0011_f64;
        let phi = 2.;
        for q in [0.0007854789069379387, old.next_down(), old, old.next_up()] {
            for load in [0., capacity, 2. * capacity] {
                let rate = inlet_rate(q, phi, capacity, load, gradient);
                let recovered = capacity - rate * q / phi;
                assert!((recovered - load).abs() <= 2. * f64::EPSILON * capacity);
                assert_eq!(rate.is_sign_negative(), load > capacity);
            }
        }
        assert_eq!(
            inlet_rate(0., phi, 0., 0., gradient),
            phi / (phi + 1.) * gradient
        );
    }

    #[test]
    fn falling_discharge_tail_stops_at_the_second_rate_zero() {
        // With C=12x² and subcritical shear the deposition rate is
        // 24(x-1/4)(x-3/4). Integrate it only on the negative interval.
        let drivers = Wave1Drivers {
            eta: 1.,
            taucn: 10.,
            theta: 13.,
            phi: -3.,
            ktrato: 1.,
            qostar: -2.,
            qout_m2_s: 1.,
            pkro: -1.,
            beta: 1.,
        };
        for xl in [0.625, 0.75, 0.875] {
            let seg = Wave1SegmentCoefficients {
                xu: 0.25,
                xl,
                a: 12.,
                b: 0.,
                c: 0.,
                atc: 12.,
                btc: 0.,
                ctc: 0.,
            };
            let shear = wave1_xcrit(seg.a, seg.b, seg.c, drivers.taucn, seg.xu, xl).unwrap();
            let mut grid = Wave1RouteGrid::new(1);
            grid.ilast = 25;
            let (mut rate, mut load) = (0., 0.75);
            grid.load[25] = load;
            wave1_route_deposition_tail(
                &mut grid, &seg, &shear, &drivers, true, seg.xu, &mut rate, &mut load, &mut None,
            )
            .unwrap();
            let distance = (xl - seg.xu).min(0.5);
            let supply = 0.75 + drivers.theta * (xl - seg.xu);
            let expected = supply + distance.powi(2) * (8. * distance - 6.);
            assert!((load - expected).abs() <= grid.ilast as f64 * f64::EPSILON * expected);
            assert!(load < supply);
            assert_eq!(rate < 0., xl < 0.75);
        }
    }

    #[test]
    fn palouse_p77_deposition_can_end_on_the_same_segment_where_it_began() {
        // 1995 day 12, hour 6, OFE 1. All three reaches are below critical
        // shear. After each exit the only source is interrill delivery.
        let segment = |xu, xl, a, b| Wave1SegmentCoefficients {
            xu,
            xl,
            a,
            b,
            c: 0.,
            atc: a,
            btc: b,
            ctc: 0.,
        };
        let first = segment(0., 0.4444, 1.5532320949472778, 0.3915300193039435);
        let second = segment(0.4444, 0.8888, 0.6680456435124407, 0.7849068783215851);
        let drivers = Wave1Drivers {
            eta: 1151172.5278388883,
            taucn: 973.1965072416125,
            theta: 1.5808133237099344,
            phi: 100000.,
            ktrato: 1.,
            qostar: 0.,
            qout_m2_s: 7.97651560227516e-9,
            pkro: 1.5115625549128595e-10,
            beta: 0.5,
        };
        // With zero inflow the particular solution has a linear rate.
        // On reach two the transient at the exit is smaller than one
        // rounding unit even with the full integration constant.
        let exit = |s: Wave1SegmentCoefficients| {
            (drivers.theta - s.btc) * (drivers.phi + 2.) / (2. * s.atc * (drivers.phi + 1.))
        };
        let delivered = |s: Wave1SegmentCoefficients, x: f64| {
            let root = exit(s);
            (s.atc * root + s.btc) * root + drivers.theta * (x - root)
        };
        let join = delivered(first, first.xl);
        let supply = |x: f64| join + drivers.theta * (x - second.xu);
        let third = segment(second.xl, 1., -4.430256237669971, 5.3162775903165125);
        let grid = wave1_route(1, false, &[first, second, third], &drivers, 0., None).unwrap();
        assert_eq!(grid.region[47], Wave1PointRegion::Detachment);
        assert_eq!(grid.region[48], Wave1PointRegion::Deposition);
        assert_eq!(grid.region[59], Wave1PointRegion::Deposition);
        assert_eq!(grid.region[60], Wave1PointRegion::Detachment);
        assert!((0.48 / exit(second)).powf(drivers.phi) < f64::EPSILON);
        for i in 60..=88 {
            let x = grid.x(i);
            let expected = delivered(second, x);
            assert!(grid.load[i] < supply(x));
            assert!((grid.load[i] - expected).abs() <= i as f64 * f64::EPSILON * expected);
        }
    }

    #[test]
    fn blackwood_zero_inflow_deposition_respects_interrill_supply() {
        // Native H535, OFE 1, 1989 day 294 hour 8, segment 2. Promote
        // Forest's REAL operands before evaluating the regular solution.
        let [xl, a, b, k, phi, theta] = [
            0.111100003_f32,
            14.0788488,
            0.286906987,
            0.00418127282,
            100000.,
            0.00284510013,
        ]
        .map(f64::from);
        let seg = Wave1SegmentCoefficients {
            xu: 0.,
            xl,
            a,
            b,
            c: 0.,
            atc: a,
            btc: b,
            ctc: 0.,
        };
        let drivers = Wave1Drivers {
            eta: f64::from(7250.604_f32),
            taucn: f64::from(157.218826_f32),
            theta,
            phi,
            ktrato: k,
            qostar: 0.,
            qout_m2_s: f64::from(9.77869661e-8_f32),
            pkro: f64::from(2.17691365e-10_f32),
            beta: 0.5,
        };
        let du = inlet_rate(0., phi, 0., 0., k * b - theta);
        let cdep = wave1_depc(0., a, b, phi, theta, du, k, 0.);
        let x = wave1_depend(false, 0., xl, a, b, cdep, phi, theta, k, 0.);
        let root = (theta - b * k) * (phi + 2.) / (2. * a * k * (phi + 1.));
        assert!((x - root).abs() <= 4. * f64::EPSILON * root);
        let mut grid = Wave1RouteGrid::new(1);
        let (mut rate, mut load) = (0., 0.);
        wave1_depos(&mut grid, 0., x, cdep, &seg, &drivers, &mut rate, &mut load);
        assert!(rate >= 0.);
        // Subcritical shear. Capacity grows faster than the only source.
        let shear = wave1_xcrit(a, b, 0., drivers.taucn, 0., xl).unwrap();
        assert!(matches!(shear.regime, Wave1ShearRegime::BelowCritical));
        assert!(k * (2. * a * x + b) > theta);
        let outcome = wave1_dispatch_detachment(
            &mut grid,
            &seg,
            &shear,
            drivers.eta,
            &drivers,
            x,
            &mut rate,
            &mut load,
        );
        assert!(!outcome.ndep);
        let capacity = |v| k * v * (a * v + b);
        let expected = capacity(root) + theta * (xl - root);
        // Allow one rounding per output station and the final partial step.
        assert!((load - expected).abs() <= (grid.ilast + 1) as f64 * f64::EPSILON * expected);
        assert!(load <= theta * xl && load < capacity(xl));
    }

    #[test]
    fn cedar_298_deposition_ends_at_the_rate_zero_even_for_small_positive_trials() {
        // 1993/341 hour 19, second segment. No rill source. The old
        // trial at 0.2099 has positive rate but passes the 0.001 test.
        let (xu, xl) = (0.1999, 0.3001);
        let (a, b, k) = (
            5.4129414383785175,
            -0.28680543359105826,
            0.0032008892103700276,
        );
        let (phi, theta) = (1448.219770225785, 0.005472332358138918);
        let load = 0.0005092451968985029;
        let capacity = |x| k * x * (a * x + b);
        let du = phi * (capacity(xu) - load) / xu;
        let cdep = wave1_depc(xu, a, b, phi, theta, du, k, 0.);
        let x = wave1_depend(false, xu, xl, a, b, cdep, phi, theta, k, 0.);
        let rate = |v| wave1_depeqs(xu, cdep, a, b, phi, theta, v, k, 0.);
        assert!(rate(x.next_down()) < 0. && rate(x) >= 0.);
        assert!(capacity(x) < load + theta * (x - xu));
        assert!(k * (2. * a * x + b) > theta);
    }

    #[test]
    fn cedar_deposition_exit_does_not_restart_on_a_rising_capacity() {
        // P321 with half the horizon ratios, 2002 day 70, OFE 1.
        // The old exit at 0.209997... left excess through the next
        // sample at 0.21. After the true exit C' exceeds theta, and
        // subcritical flow can add only interrill sediment.
        let (xu, xl) = (0.1667, 0.3333);
        let (a, b, k) = (8.661854632464067, -1.420780392123174, 0.46685275784099967);
        let (phi, theta) = (16.741215137489057, 0.9186234184361128);
        let cdep = -1.4701549960910911;
        let x = wave1_depend(false, xu, xl, a, b, cdep, phi, theta, k, 0.);
        let rate = wave1_depeqs(xu, cdep, a, b, phi, theta, x, k, 0.);
        assert!(x > 0.21 && x < xl);
        assert!(rate >= 0. && rate <= 4. * f64::EPSILON * phi);
        let capacity = |x| k * x * (a * x + b);
        assert!(k * (2. * a * x + b) > theta);
        let end_load = capacity(x) - rate * x / phi + theta * (xl - x);
        assert!(end_load < capacity(xl));
    }

    #[test]
    fn active_row_deposition_uses_unit_discharge_and_row_length() {
        // Forest contour_deposition/row.for, day 1 of the P2 storms.
        let peak = 4.14348506e-5;
        for (field, length, spacing) in [
            (20., 20., 1.),
            (40., 20., 1.),
            (135.9, 20., 1.),
            (20., 20., 0.75),
            (135.9, 20., 1.5),
            (40., 10., 0.75),
            (135.9, 135.9, 1.),
        ] {
            let inputs = DirectWave1ContinuityInputs {
                peakro_m_s: peak,
                efflen_m: length,
                slplen_m: field,
                cntlen_m: length,
                rspace_m: spacing,
                effdrn_s: 1354.95740,
                effdrr_s: 1800.,
                shrsol_pa: 1.51929784,
                tcend_kg_s_m: 0.0647758991,
                beta: 0.5,
                veleff_m_s: 2.07089455e-4,
                ..DirectWave1ContinuityInputs::zero()
            };
            let qout = inputs.peakro_m_s * inputs.efflen_m;
            let drivers = wave1_param_drivers(&inputs, qout, 0.).unwrap();
            assert!((drivers.pkro - peak).abs() < 1e-18);
            assert!((drivers.phi - 2.49897671).abs() < 3e-7);
        }
    }

    #[test]
    fn h202_steep_inlet_respects_param_normalization() {
        // Graceful-ratification, 1982/175 minute 0, OFE 11. No incoming
        // load or interrill source. Omit particle bookkeeping for this ODE.
        let inputs = DirectWave1ContinuityInputs {
            enabled: true,
            inter_ofe: None,
            enrichment: None,
            segments: vec![DirectWave1SlopeSegment {
                xu: 0.0,
                xl: 1.0,
                a: 0.0,
                b: 1.000000023460807,
            }],
            peakro_m_s: 1.58785995463262e-9,
            runoff_depth_m: 9.527159505751115e-8,
            qin_m2_s: 0.0023206869780191047,
            efflen_m: 60.93000030517578,
            slplen_m: 60.93,
            cntlen_m: 60.93,
            rspace_m: 1.0,
            width_m: 0.21215738356113434,
            field_width_m: 64.3,
            effdrn_s: 60.0,
            effdrr_s: 60.0,
            kr_s_m: 8e-5,
            kradjf: 0.13068048250402506,
            shcrit_pa: 2.0,
            tcadjf: 2.0,
            detinr_kg_s_m2: 0.0,
            shrsol_pa: 0.012626127240415837,
            tcend_kg_s_m: 1e-10,
            ktrato: 1.0,
            veleff_m_s: 0.00020047857043459702,
            beta: 0.5,
            strldn: 0.0,
            surface_frozen: false,
            theta_suppressed: false,
        };
        // Preserve the raw XINFLO control used for the historical
        // RUNGE comparison, with no distributed return-flow rewrite.
        assert!(matches!(
            station_trial(&inputs, true, false, 16),
            Err(DirectRuntimeError::DirectClosureToleranceExceeded {
                field: "erosion.wave1.flux_closure"
            })
        ));
        let raw = station_trial(&inputs, true, false, 32).unwrap();
        // Forest b03b7b64 RUNGE, first 1/3200 step with the same XINFLO
        // coefficients. The native calculation uses single precision.
        let native_first = 9991.99121;
        assert!((raw.load[1] - native_first).abs() <= 2. * f64::from(f32::EPSILON) * native_first);
        assert!(raw.flux_closure_residual <= WAVE1_FLUX_CLOSURE_REL_TOL * raw.flux_closure_scale);
        assert!(raw.total_detachment_kg > raw.total_deposition_kg);
        assert!(raw.total_deposition_kg > 0.);
        let net = raw.total_detachment_kg - raw.total_deposition_kg;
        let export = raw.exported_sediment_kg_m * inputs.field_width_m;
        assert!(
            (net - export).abs() <= WAVE1_PUBLICATION_CLOSURE_REL_TOL * raw.total_detachment_kg
        );

        // The clean-return solve now takes PARAM's bounded profile.
        // Verify the result independently at the finest retry spacing.
        let bounded = distributed_quantum(&inputs).unwrap();
        let fine = station_trial(&inputs, true, true, 256).unwrap();
        assert_eq!(bounded.total_detachment_kg, fine.total_detachment_kg);
        assert_eq!(bounded.total_deposition_kg, fine.total_deposition_kg);
        assert_eq!(bounded.exported_sediment_kg_m, fine.exported_sediment_kg_m);
        assert!(bounded.total_detachment_kg < raw.total_detachment_kg);
    }

    #[test]
    fn h2637_dry_toe_has_no_load_even_with_polynomial_roundoff() {
        // 1987/032 OFE 7, minute 361. The capacity polynomial at x=1
        // rounds positive. DEPOS must still stop at the water boundary.
        let seg = Wave1SegmentCoefficients {
            xu: 0.9787,
            xl: 1.,
            a: 0.,
            b: 0.,
            c: 0.,
            atc: -6.553379636033822,
            btc: 11.968658824563288,
            ctc: -5.415279188529466,
        };
        let drivers = Wave1Drivers {
            eta: 0.,
            taucn: 0.,
            theta: 0.,
            phi: -841.4700719516572,
            ktrato: 0.9995348577043892,
            qostar: -1.,
            qout_m2_s: 0.,
            pkro: 0.,
            beta: 0.,
        };
        let mut grid = Wave1RouteGrid::new(1);
        grid.ilast = 99;
        grid.load[99] = 0.0017677857740256173;
        let mut load = grid.load[99];
        let mut rate = -1.;
        wave1_depos(
            &mut grid, seg.xu, seg.xl, 0., &seg, &drivers, &mut rate, &mut load,
        );
        assert_eq!(
            (rate, load, grid.load[100], grid.tcap[100]),
            (0., 0., 0., 0.)
        );
    }

    #[test]
    fn h2637_small_wet_inflow_preserves_the_inlet_rate() {
        // 1988/040 OFE 9, minute 321. Normalize DU to -1 as in the
        // Forest DEPEQS probe. The solution must satisfy D(xu) = DU.
        let (b, phi, k) = (1.0396110407707932, 1496.7693956356743, 0.9642437810755464);
        let du = -1.;
        for q in [
            4.776914444193889e-8,
            1e-7_f64.next_down(),
            1e-7,
            1e-7_f64.next_up(),
        ] {
            let c = wave1_depc(0., 0., b, phi, 0., du, k, q);
            let rate = wave1_depeqs(0., c, 0., b, phi, 0., 0., k, q);
            assert!((rate - du).abs() <= 2. * f64::EPSILON, "{q}: {rate}");
        }
        let origin = wave1_depeqs(0., 0., 0., b, phi, 0., 0., k, 0.);
        assert_eq!(origin, phi * (k * b) / (1. + phi));
    }

    #[test]
    fn p45_deposition_reports_one_bounded_outlet_load() {
        // Forest P45 52/049, OFE 12, hour 21, segment 4. Only the
        // transport polynomial and normalized deposition drivers enter DEPOS.
        let seg = Wave1SegmentCoefficients {
            xu: 0.999927580,
            xl: 1.,
            a: 0.,
            b: 0.,
            c: 0.,
            atc: 0.105386533,
            btc: -0.475954473,
            ctc: 0.370567918,
        };
        let drivers = Wave1Drivers {
            eta: 0.,
            taucn: 0.,
            theta: 0.,
            phi: 101.862373,
            ktrato: 0.739216447,
            qostar: 3.06843233,
            qout_m2_s: 0.,
            pkro: 0.,
            beta: 0.,
        };
        let mut grid = Wave1RouteGrid::new(1);
        grid.ilast = 99;
        let entering = 1.41745495e-5;
        grid.load[99] = entering;
        let mut load = entering;
        let mut rate = 0.;
        let cdep = wave1_depc(
            seg.xu,
            seg.atc,
            seg.btc,
            drivers.phi,
            drivers.theta,
            1.37768509e-7,
            drivers.ktrato,
            drivers.qostar,
        );
        wave1_depos(
            &mut grid, seg.xu, seg.xl, cdep, &seg, &drivers, &mut rate, &mut load,
        );
        assert_eq!(grid.ilast, 100);
        assert_eq!(load, grid.load[100]);
        assert!(load <= entering);
    }

    #[test]
    fn p32_deposition_uses_the_load_at_the_last_sample() {
        // Mallorca P32, 18/269. EROD crosses x=0.81 then the
        // interrill supply reaches capacity before the slope break.
        let seg = Wave1SegmentCoefficients {
            xu: 0.8,
            xl: 0.8125,
            a: -59.4732666,
            b: 48.5078812,
            c: 0.,
            atc: -59.4732666,
            btc: 48.5078812,
            ctc: 0.,
        };
        let drivers = Wave1Drivers {
            eta: 2.47178769,
            taucn: 2.55065966,
            theta: 0.258643776,
            phi: 19.8152065,
            ktrato: 0.786391199,
            qostar: 0.,
            qout_m2_s: 0.00107206719,
            pkro: 6.44271176e-6,
            beta: 0.5,
        };
        let mut grid = Wave1RouteGrid::new(1);
        let mut dl = 0.;
        let initial = 0.165997386 - drivers.theta * (0.81 - seg.xu);
        for end in [seg.xl, 0.82] {
            // Same crossing inside the tail and inside a full grid cell.
            grid.ilast = 80;
            let mut load = initial;
            let result = wave1_erod(
                &mut grid, &seg, 0., &drivers, seg.xu, end, &mut dl, &mut load,
            );
            assert!(result.ndep);
            assert_eq!(grid.ilast, 81);
            assert_eq!(dl, 0.);
            let x = result.xdbeg;
            let supplied = initial + drivers.theta * (x - seg.xu);
            assert!((load - supplied).abs() < 1e-14, "{x} {load} {supplied}");
            let capacity = drivers.ktrato * (seg.atc * x + seg.btc) * x;
            assert!((load - capacity).abs() < 1e-13);
            // Forest REAL rounds to the supported side of the crossing.
            assert!((x - 0.811241329).abs() < f64::from(f32::EPSILON));
            assert!((load - 0.166318446).abs() < f64::from(f32::EPSILON));
        }
    }

    #[test]
    #[allow(clippy::excessive_precision)] // Matched Forest REAL operands.
    fn p56_active_detachment_between_output_points() {
        // Forest EROD, Mallorca year 18 day 269, upstream of x=0.34.
        let mut seg = Wave1SegmentCoefficients {
            xu: 0.330900013,
            xl: 0.338099986,
            a: -53.0400391,
            b: 19.4120293,
            c: 0.,
            atc: -53.0400391,
            btc: 19.4120293,
            ctc: 0.,
        };
        let mut drivers = Wave1Drivers {
            eta: 0.0108490884,
            taucn: 0.369251847,
            theta: 0.,
            phi: 38.7542686,
            ktrato: 0.910482407,
            qostar: 0.,
            qout_m2_s: 9.59595549e-4,
            pkro: 3.29418322e-6,
            beta: 0.5,
        };
        let mut grid = Wave1RouteGrid::new(1);
        grid.ilast = 33;
        let mut dl = 0.;
        let mut load = 3.59564001e-4;
        let result = wave1_erod(
            &mut grid,
            &seg,
            drivers.eta,
            &drivers,
            seg.xu,
            seg.xl,
            &mut dl,
            &mut load,
        );
        assert!(!result.ndep);
        assert_eq!(grid.ilast, 33);
        assert!((load - 3.83652718e-4).abs() < 1e-10, "{load}");
        assert!((dl - 2.82711326e-3).abs() < 1e-8, "{dl}");

        // Constant shear and capacity give an independent analytic check
        // with both interrill supply and rill detachment.
        seg.a = 0.;
        seg.b = 0.;
        seg.c = 1.;
        seg.atc = 0.;
        seg.btc = 0.;
        seg.ctc = 1.;
        drivers.ktrato = 1.;
        drivers.taucn = 0.;
        drivers.theta = 0.5;
        load = 0.25;
        let result = wave1_erod(
            &mut grid, &seg, 1., &drivers, 0.331, 0.339, &mut dl, &mut load,
        );
        assert!(!result.ndep);
        let exact = 1.5 - 1.25 * (-0.008_f64).exp();
        assert!((load - exact).abs() < 1e-12);

        // Falling capacity cuts the interval short. Return the load at
        // the first crossing so DEPOS can take over there.
        seg.btc = -100.;
        seg.ctc = 34.;
        drivers.theta = 0.;
        load = 0.5;
        let result = wave1_erod(
            &mut grid, &seg, 1., &drivers, 0.331, 0.339, &mut dl, &mut load,
        );
        assert!(result.ndep);
        assert!((0.331..0.335).contains(&result.xdbeg));
        assert!((load - (34. - 100. * result.xdbeg)).abs() < 1e-13);
        assert_eq!(dl, 0.);
        assert_eq!(grid.ilast, 33);

        // Flow terminates inside the short reach.
        drivers.qostar = -0.335;
        dl = 1.;
        let result = wave1_erod(
            &mut grid, &seg, 1., &drivers, 0.331, 0.339, &mut dl, &mut load,
        );
        assert!(!result.ndep);
        assert_eq!((load, dl, grid.ilast), (0., 0., 33));
    }

    #[test]
    fn below_critical_interval_before_the_first_output_point() {
        // P4, 2034/134. ROUTE's second EROD call receives the load from
        // the first reach. Forest 273fb50d0 prints 4.47099337e-5.
        let mut seg = Wave1SegmentCoefficients {
            xu: 0.,
            xl: 0.166700006,
            a: 0.931863368,
            b: 1.10191333,
            c: 0.,
            atc: 0.931863368,
            btc: 1.10191333,
            ctc: 0.,
        };
        let mut drivers = Wave1Drivers {
            eta: 0.00754474290,
            taucn: 0.0455979183,
            theta: 0.00509733567,
            phi: 7.43996000,
            ktrato: 0.989739954,
            qostar: 0.,
            qout_m2_s: 0.001812433,
            pkro: 2.061926e-5,
            beta: 0.5,
        };
        let mut grid = Wave1RouteGrid::new(1);
        let mut dl = 0.;
        let mut load = 0.;
        let result = wave1_erod(
            &mut grid,
            &seg,
            0.,
            &drivers,
            0.,
            0.00877123605,
            &mut dl,
            &mut load,
        );
        assert!(!result.ndep);
        assert!((load - 4.47099337e-5).abs() < 1e-11);
        assert_eq!(grid.ilast, 0);

        // Capacity recovers by the endpoint. The first internal crossing
        // is at .003, where L=.001003 and C-L=10*(x-.003)*(x-.007).
        drivers.theta = 0.001;
        drivers.ktrato = 1.;
        seg.atc = 10.;
        seg.btc = -0.099;
        seg.ctc = 0.00121;
        load = 0.001;
        let result = wave1_erod(&mut grid, &seg, 0., &drivers, 0., 0.009, &mut dl, &mut load);
        assert!(result.ndep);
        assert!((result.xdbeg - 0.003).abs() < 1e-12);
        assert!((load - 0.001003).abs() < 1e-12);
        assert_eq!(grid.ilast, 0);

        // An overloaded endpoint still requires an onset check at
        // the anchor. A negative raw capacity also starts there.
        for (c, b) in [(0.0009, 0.), (-0.0001, 1.)] {
            seg.atc = 0.;
            seg.btc = b;
            seg.ctc = c;
            let result = wave1_erod_interval(&seg, 0., &drivers, 0., 0.009, 0.001);
            assert_eq!(result.onset, Some(0.));
            assert_eq!(result.load, 0.001);
        }
    }

    #[test]
    #[allow(clippy::excessive_precision)] // Preserve printed Forest REAL operands.
    fn supply_at_increasing_flow_deposition_exit() {
        // Forest 81637c686 ROUTE -> DEPEND and DEPOS. Entries are REAL
        // operands, including the rate inherited from the last segment.
        // P41 17/68, broad site 2002/22, Denver open boundary 8/142.
        for row in [
            [
                0.222200006_f32,
                0.333299994,
                8.41448212,
                -0.902190447,
                0.,
                -0.0103926649,
                2942.16211,
                0.668587148,
                0.344155818,
                0.,
                0.0739874616,
                0.222202525,
                0.073989138,
            ],
            [
                0.,
                0.05,
                -19.5121956,
                1.95121956,
                4.43660462e-13,
                -0.0869941264,
                6495.7627,
                0.,
                0.975277364,
                0.0391175561,
                5.23880033e-7,
                2.69187979e-7,
                5.12258396e-7,
            ],
            [
                0.,
                0.05,
                18.8331623,
                0.0818833262,
                6.4005766e-11,
                -0.000341986364,
                90.2294846,
                0.,
                1.00445890,
                0.0112486454,
                4.26987299e-8,
                5.17225601e-7,
                4.26103455e-8,
            ],
        ] {
            let [
                xu,
                xl,
                a,
                b,
                c,
                du,
                phi,
                theta,
                k,
                q,
                incoming,
                end,
                expected,
            ] = row.map(f64::from);
            let cdep = wave1_depc(xu, a, b, phi, theta, du, k, q);
            let x = wave1_depend(false, xu, xl, a, b, cdep, phi, theta, k, q);
            let rate = wave1_depeqs(xu, cdep, a, b, phi, theta, x, k, q);
            let load = k * ((a * x + b) * x + c) - rate * (x + q) / phi;
            assert!(load <= incoming + theta * (x - xu), "{load} at {x}");
            assert!((x - end).abs() <= end * f64::from(f32::EPSILON), "{x}");
            assert!(
                (load - expected).abs() <= expected * 2. * f64::from(f32::EPSILON),
                "{load}"
            );
        }
    }

    #[test]
    #[allow(clippy::excessive_precision)] // Preserve printed Forest REAL operands.
    fn supply_after_deposition_on_a_short_below_critical_reach() {
        // Forest EROSTEP. P14 18/269, Charleston 9/143, Birmingham
        // 6/328. DEPEND accepts a small residual at the left boundary.
        for row in [
            [
                0.671208084_f32,
                0.676500022,
                27.719677,
                -18.391573,
                0.,
                0.925528944,
                0.223547325,
                0.133002341,
                0.134185344,
                0.,
            ],
            [
                0.0001,
                0.0022906072,
                0.711157203,
                18.1250973,
                0.0787913278,
                1.0009042,
                0.,
                0.0870125368,
                0.0870125368,
                -2.72376227,
            ],
            [
                0.000357340265,
                0.00878076442,
                2.51288557,
                16.3312035,
                0.0709577277,
                1.00076044,
                0.,
                0.076852262,
                0.076852262,
                -11.7604475,
            ],
        ] {
            let [
                xb,
                xe,
                atc,
                btc,
                ctc,
                ktrato,
                theta,
                entry,
                expected,
                qostar,
            ] = row.map(f64::from);
            let seg = Wave1SegmentCoefficients {
                xu: xb,
                xl: xe,
                a: 0.,
                b: 0.,
                c: 0.,
                atc,
                btc,
                ctc,
            };
            let drivers = Wave1Drivers {
                eta: 0.,
                taucn: 0.,
                theta,
                phi: 0.,
                ktrato,
                qostar,
                qout_m2_s: 1.,
                pkro: 0.,
                beta: 0.5,
            };
            let result = wave1_erod_interval(&seg, 0., &drivers, xb, xe, entry);
            assert_eq!(result.onset, None);
            let load = result.load;
            assert_eq!(load, entry + theta * (xe - xb));
            assert!((load - expected).abs() < 1e-8);
        }
    }

    #[test]
    fn roads_interior_crossing_ends_deposition_before_capacity_falls() {
        // Native OFE 3, segment 2, 2002 day 72, matched REAL inputs.
        let [a, b, c, du, phi, theta, k, q] = [
            -19.4513416_f32,
            1.88428104,
            0.00608531153,
            -6.09698391,
            634.658203,
            0.00290092267,
            0.992380381,
            0.0524467565,
        ]
        .map(f64::from);
        let cdep = wave1_depc(0., a, b, phi, theta, du, k, q);
        for xl in [0.05, 0.08] {
            let x = wave1_depend(false, 0., xl, a, b, cdep, phi, theta, k, q);
            let rate = wave1_depeqs(0., cdep, a, b, phi, theta, x, k, q);
            let load = k * ((a * x + b) * x + c) - rate * (x + q) / phi;
            assert!((x - 0.0001200181578).abs() < 1e-11, "{x}");
            assert!((load - 0.006263090298).abs() < 1e-9, "{load}");
        }
    }

    #[test]
    fn roads_decreasing_flow_first_trial_stays_inside_supply() {
        // Native REAL inputs on Roads year 8 day 352, OFE 2 segment 2.
        let [a, b, c, du, phi, k, q] = [
            8.71553707_f32,
            10.1555176,
            0.0439896733,
            -0.0440510437,
            -161.456863,
            1.0072217,
            -1.75287533,
        ]
        .map(f64::from);
        let cdep = wave1_depc(0., a, b, phi, 0., du, k, q);
        for xl in [0.05, 0.000099] {
            let x = wave1_depend(false, 0., xl, a, b, cdep, phi, 0., k, q);
            let rate = wave1_depeqs(0., cdep, a, b, phi, 0., x, k, q);
            let load = k * ((a * x + b) * x + c) - rate * (x + q) / phi;
            assert!((x - 4.66522652e-5).abs() < 4e-12, "{x}");
            assert!((load - 0.0447845720).abs() < 3e-9, "{load}");
        }
    }

    #[test]
    fn isolated_detachment_cell_preserves_flux_in_the_p68_spring_melt() {
        // The short above-critical section on 1993/065 contains a single
        // complete grid cell. No interrill source or sediment enters the OFE.
        let drivers = Wave1Drivers {
            eta: 1.8530247555642418,
            taucn: 0.683442998212362,
            theta: 0.,
            phi: 370.72814692045165,
            ktrato: 0.8909826512084158,
            qostar: 0.,
            qout_m2_s: 0.00018668136476662767,
            pkro: 6.222712158887589e-7,
            beta: 1.,
        };
        let seg = Wave1SegmentCoefficients {
            xu: 0.2857,
            xl: 0.6429,
            a: -1.0632152281495253,
            b: 1.5687507947714217,
            c: 0.,
            atc: -1.0632152281495253,
            btc: 1.5687507947714217,
            ctc: 0.,
        };
        let mut grid = Wave1RouteGrid::new(1);
        grid.ilast = 63;
        grid.load[63] = 5.551969841769462e-6;
        grid.detach[63] = 0.0019660338543161715;
        grid.region[63] = Wave1PointRegion::Detachment;
        let initial = grid.load[63];
        wave1_erod_march(
            &mut grid,
            &seg,
            drivers.eta,
            &drivers,
            0.63,
            0.64,
            64,
            initial,
            1,
        );
        let (residual, scale) = wave1_flux_closure(&grid, drivers.theta);
        assert!((grid.load[64] - 4.177844770843912e-5).abs() < 1e-15);
        assert!(scale > 3.6e-5 && residual < 1e-10);
        grid.load[64] *= 1.01;
        let (residual, scale) = wave1_flux_closure(&grid, drivers.theta);
        assert!(residual > WAVE1_FLUX_CLOSURE_REL_TOL * scale);
    }

    #[test]
    fn resolved_rate_tracks_the_steep_charleston_deposition_front() {
        // Year 1/day 297, OFE 3. The two full grid cells before surface flow ends.
        let mut grid = Wave1RouteGrid::new(1);
        let loads = [
            0.3808084608199621,
            0.19945240167622452,
            0.019164174969485585,
        ];
        let xb = 0.05;
        let phi = -151.7918774865256;
        let qostar = -0.07106297428953354;
        for (i, load) in (5..=7).zip(loads) {
            grid.load[i] = load;
            grid.region[i] = Wave1PointRegion::Deposition;
            if i > 5 {
                grid.diagnostic_zone[i] = 1;
                grid.deposition_integral[i] = deposition_rate_integral(
                    |x| {
                        wave1_depeqs(
                            xb,
                            -7.695413203521205,
                            0.,
                            -13.72880587316308,
                            phi,
                            0.,
                            x,
                            1.3045598818319963,
                            qostar,
                        )
                    },
                    grid.x(i - 1),
                    grid.x(i),
                );
            }
        }
        let (residual, scale) = wave1_flux_closure(&grid, 0.);
        assert!((scale - (loads[0] - loads[2])).abs() < 1e-14);
        assert!(residual < 1e-9);
        // Equal and opposite errors around an interior point still violate
        // this independent per-cell diagnostic while the boundary balance holds.
        grid.load[6] += 0.01;
        let (residual, scale) = wave1_flux_closure(&grid, 0.);
        assert!(residual > WAVE1_FLUX_CLOSURE_REL_TOL * scale);
    }
}
