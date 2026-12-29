//! Numerical routines translated from WEPP Forest.
pub mod continuous;
pub mod event;
pub mod groundwater;
pub mod impoundment;
pub mod infiltration;
pub mod interchange;

pub mod pass_day;
pub mod runfile;
pub mod soil_input;
pub mod yalin;

/// Exact international avoirdupois pound, shared by channel and pond sediment.
pub const KG_PER_LB: f64 = 0.453_592_37;

/// Dimensionless Yalin transport factor for nonnegative excess-shear parameter
/// sigma. Forest src/shield.for, YALINF (ba9f2ad91), used by YALIN and TRNCAP.
pub fn yalin_factor(sigma: f64) -> f64 {
    if sigma < 0.01 {
        let mut term = sigma;
        let mut value = 0.;
        for n in 1..=12 {
            value += term / f64::from(n + 1);
            term *= -sigma;
        }
        value
    } else {
        1. - sigma.ln_1p() / sigma
    }
}

#[cfg(test)]
mod tests {
    use super::yalin_factor;

    #[test]
    fn yalin_factor_at_and_above_critical_shear() {
        // Hangman P181, 2009-03-31, OFE 5 class 1, plus closer approaches
        // to the threshold that also lose the sign in direct f64 arithmetic.
        for (sigma, expected) in [
            (0., 0.),
            (1e-12, 4.999999999996667e-13),
            (2.07994060e-4, 1.0398261173949593e-4),
            (0.01, 0.004966914683191715),
            (1., 1. - std::f64::consts::LN_2),
        ] {
            assert!((yalin_factor(sigma) - expected).abs() <= 3e-14 * expected);
        }
    }
}
