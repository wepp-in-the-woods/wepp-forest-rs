//! Hourly Harder–Pomeroy (2013), doi:10.1002/hyp.9799.
//! Adapted from openWEPP 9a640496, openwepp-meteorology/src/{phase,psychrometrics}.rs
//! and openwepp-hillslope-orchestrator/src/runtime_inputs/06_simimpl28_hourly_forcing.rs.
//! Keep the donor's f64 psychrometrics for both Forest water precisions.

const KELVIN: f64 = 273.15;
const WATER_MOLAR_MASS: f64 = 0.018_015_28; // kg/mol
const GAS_CONSTANT: f64 = 8.314_41; // J/(mol K)
// openWEPP hydrometeor solver defaults and lower bracket in degrees Celsius.
const TOLERANCE_C: f64 = 1e-8;
const ITERATIONS: usize = 200;
const BRACKET_STEP_C: f64 = 40.;
const LOWER_C: f64 = -120.;

pub(super) fn water_kpa(t: f64) -> f64 {
    0.611 * (17.3 * t / (237.3 + t)).exp()
}

/// Daily humidity endpoints from cligen-rs climate v2. The scalar dew
/// point remains on the original weather record for other processes.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Humidity {
    RelativePct { min: f64, max: f64 },
    DeficitPa { min: f64, max: f64 },
}

impl Humidity {
    // cligen-rs SPEC-OBSERVED-PARQUET, hourly reconstruction. Interpolate
    // at the final receiving-hour temperature, which smoothing may move
    // outside the daily range. Only the interpolation weight is bounded.
    pub(super) fn dew_point(self, air: f64, low: f64, high: f64) -> Option<f64> {
        let f = if low == high {
            0.5
        } else {
            ((air - low) / (high - low)).clamp(0., 1.)
        };
        let saturated = 611. * (17.3 * air / (237.3 + air)).exp(); // Pa
        let pressure = match self {
            // MELODIST H4, Förster et al. (2016), equation 9.
            Self::RelativePct { min, max } => saturated * (max + f * (min - max)) / 100.,
            Self::DeficitPa { min, max } => saturated - (min + f * (max - min)),
        };
        if !pressure.is_finite() || pressure <= 0. {
            return None;
        }
        // Invert the liquid-water curve. The phase solver still applies
        // its ice saturation rule at and below freezing.
        let log_ratio = (pressure / 611.).ln();
        let dew = 237.3 * log_ratio / (17.3 - log_ratio);
        (log_ratio < 17.3 && dew.is_finite()).then_some(dew)
    }
}

fn saturation_kpa(t: f64) -> f64 {
    if t <= 0. {
        0.611_15 * (22.452 * t / (272.55 + t)).exp()
    } else {
        water_kpa(t)
    }
}

fn vapor_density(kpa: f64, t: f64) -> f64 {
    WATER_MOLAR_MASS * (1000. * kpa) / (GAS_CONSTANT * (t + KELVIN))
}

fn hydrometeor_c(air: f64, dew: f64) -> Option<f64> {
    // Dew point is relative to liquid water. A daily value can exceed
    // the hourly air temperature, in which case use saturation.
    let kelvin = air + KELVIN;
    if kelvin <= 0. || dew <= -KELVIN {
        return None;
    }
    let ratio = water_kpa(dew) / water_kpa(air);
    if !ratio.is_finite() {
        return None;
    }
    let vapor = vapor_density(saturation_kpa(air) * ratio.min(1.), air); // kg/m³
    let diffusivity = 2.06e-5 * (kelvin / KELVIN).powf(1.75); // m²/s
    let conductivity = 0.000_063 * kelvin + 0.006_73; // W/(m K)
    let next = |t: f64| {
        // Latent heat in J/kg. The donor switches to vaporization at zero,
        // while saturation pressure still uses ice at exactly zero.
        let latent = 1000.
            * if t < 0. {
                2834.1 - 0.29 * t - 0.004 * t.powi(2)
            } else {
                2501.0 - 2.361 * t
            };
        kelvin + diffusivity / conductivity * latent * (vapor - vapor_density(saturation_kpa(t), t))
            - KELVIN
    };

    let mut t = air;
    for _ in 0..ITERATIONS {
        let updated = next(t);
        if !updated.is_finite() || updated <= -KELVIN {
            break;
        }
        if (updated - t).abs() <= TOLERANCE_C {
            return Some(updated);
        }
        t = updated;
    }

    // Fixed-point iteration can oscillate in warm unsaturated air.
    // Bracket the root below air temperature using the donor's limits.
    let residual = |t| t - next(t);
    let mut hi = air;
    let upper = residual(hi);
    if upper.abs() <= TOLERANCE_C {
        return Some(hi);
    }
    let mut lo = (hi - BRACKET_STEP_C).max(LOWER_C);
    while residual(lo).is_sign_positive() == upper.is_sign_positive() {
        let lower = (lo - BRACKET_STEP_C).max(LOWER_C);
        if lower == lo {
            return None;
        }
        lo = lower;
    }
    for _ in 0..ITERATIONS {
        let mid = 0.5 * (lo + hi);
        let r = residual(mid);
        if r.abs() <= TOLERANCE_C || hi - lo <= TOLERANCE_C {
            return Some(mid);
        }
        if r.is_sign_positive() == upper.is_sign_positive() {
            hi = mid;
        } else {
            lo = mid;
        }
    }
    None
}

/// Fraction of incoming water equivalent falling as snow. The two
/// coefficients are the hourly fit, with hydrometeor temperature in °C.
pub(super) fn snow_fraction(air: f64, dew: f64, offset_c: f64) -> Option<f64> {
    let t = hydrometeor_c(air, dew)? + offset_c;
    let rain = 1. / (1. + 2.502_86 * 0.125_006_f64.powf(t));
    Some(1. - rain)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn hourly_humidity_matches_cligen_v2_reference_pressures() {
        // Decimal reference values from the cligen-rs A3 preflight (Pa).
        let rh = Humidity::RelativePct { min: 30., max: 90. };
        let vpd = Humidity::DeficitPa {
            min: 150.,
            max: 400.,
        };
        for (pair, air, low, high, expected) in [
            (rh, -1., 0., 10., 511.0791266520),
            (rh, 0., 0., 10., 549.9),
            (rh, 5., 0., 10., 523.8821715488),
            (rh, 11., 0., 10., 394.4671053705),
            (vpd, 5., 0., 10., 598.1369525813),
            (vpd, 0., 0., 0., 336.),
        ] {
            let dew = pair.dew_point(air, low, high).unwrap();
            assert!((1000. * water_kpa(dew) - expected).abs() < 5e-11);
        }
        let dry = Humidity::DeficitPa {
            min: 111.,
            max: water_kpa(30.) * 1000. - 500.,
        };
        assert!(dry.dew_point(15., 0., 30.).is_none());
    }

    #[test]
    fn warm_unsaturated_air_uses_the_bracketed_solution() {
        // Invert the liquid-water saturation curve for 80% RH at 20 °C.
        let log_ratio = (0.8 * water_kpa(20.) / 0.611).ln();
        let dew = 237.3 * log_ratio / (17.3 - log_ratio);
        assert!((hydrometeor_c(20., dew).unwrap() - 17.512_407_020_910_7).abs() <= TOLERANCE_C);
    }

    #[test]
    fn offset_shifts_only_the_hourly_partition_curve() {
        // A one-degree shift multiplies rain/snow odds even in unsaturated air.
        let f = |offset| snow_fraction(2., -5., offset).unwrap();
        let odds = |p: f64| (1. - p) / p;
        for offset in [-1., 0., 1.] {
            let ratio = odds(f(offset)) / odds(f(0.));
            assert!((ratio - 0.125_006_f64.powf(-offset)).abs() < 1e-12);
        }
        let half = -2.502_86_f64.ln() / 0.125_006_f64.ln();
        let at = |x| snow_fraction(0., 0., x).unwrap();
        assert!(at(half - 0.01) > 0.5);
        assert!((at(half) - 0.5).abs() < 1e-12);
        assert!(at(half + 0.01) < 0.5);
    }

    #[test]
    fn hourly_donor_fractions_and_saturation() {
        // Saturated reference cases in phase.rs and direct calls to the
        // pinned openWEPP hourly solver with liquid-water dew points.
        for (air, dew, expected) in [
            (-2., -2., 0.993_795_281_397_864_7),
            (0., 0., 0.714_518_993_051_392_3),
            (2., 2., 0.037_638_850_967_48),
            (-1., -8., 0.999_726_258_297_004),
            (0., -3., 0.970_728_921_999_146_8),
            (2., -5., 0.944_911_591_640_371_4),
            (5., 2., 0.001_595_706_751_626_457_8),
        ] {
            let actual = snow_fraction(air, dew, 0.).unwrap();
            assert!((actual - expected).abs() < 1e-12, "{air} {dew} {actual}");
        }
        for air in [-0.01, 0., 0.01] {
            assert_eq!(
                snow_fraction(air, air + 1., 0.),
                snow_fraction(air, air, 0.)
            );
            assert!(
                snow_fraction(air, air - 1., 0.).unwrap() > snow_fraction(air, air, 0.).unwrap()
            );
        }
        assert!(snow_fraction(0., -273.15, 0.).is_none());
    }
}
