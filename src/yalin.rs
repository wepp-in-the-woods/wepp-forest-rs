//! Forest src/shield.for, yalin.for and trncap.for. Dimensionless terms
//! shared by hillslope and channel transport. Adapted from openWEPP ce22bcd.
use std::sync::LazyLock;

const REYNOLDS: [f64; 8] = [1., 2., 4., 8., 12., 100., 400., 1000.];
const SHIELDS: [f64; 8] = [0.0772, 0.0579, 0.04, 0.035, 0.034, 0.045, 0.055, 0.057];

/// First ordinate used by the channel's near-zero Reynolds guard.
pub const FIRST_SHIELD: f64 = SHIELDS[0];

/// Critical Shields parameter at a positive particle Reynolds number.
#[inline]
pub fn shield(reyn: f64) -> f64 {
    // Only the table is constant. Interpolate afresh at each particle's speed.
    static LOGS: LazyLock<([f64; 8], [f64; 8])> =
        LazyLock::new(|| (REYNOLDS.map(f64::ln), SHIELDS.map(f64::ln)));
    let (x, y) = &*LOGS;
    let last = REYNOLDS.len() - 1;
    let mut i = 1;
    while i < last && reyn > REYNOLDS[i] {
        i += 1;
    }
    let slope = (y[i] - y[i - 1]) / (x[i] - x[i - 1]);
    let ycr = if reyn < REYNOLDS[0] {
        y[0] - slope * (x[0] - reyn.ln())
    } else if reyn > REYNOLDS[last] {
        // SHIELD uses the linear ordinate here even though it exponentiates
        // the result. This produces a jump just above the last knot.
        SHIELDS[last] + slope * (reyn.ln() - x[last])
    } else {
        y[i - 1] + slope * (reyn.ln() - x[i - 1])
    };
    ycr.exp()
}

/// Dimensionless transport contribution for positive excess shear.
#[inline]
pub fn transport_term(delta: f64, spg: f64, ycrit: f64) -> f64 {
    let sigma = delta * 2.45 * spg.powf(-0.4) * ycrit.sqrt();
    0.635 * delta * crate::yalin_factor(sigma)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn shield_uses_the_lower_segment_at_each_knot() {
        // Direct interpolation without the cached log table. At 1000 the
        // next representable value switches to Forest's mixed extrapolation.
        for (i, knot) in REYNOLDS.into_iter().enumerate() {
            for r in [knot.next_down(), knot, knot.next_up()] {
                let right = (i + usize::from(r > knot)).clamp(1, REYNOLDS.len() - 1);
                let left = right - 1;
                let slope = (SHIELDS[right].ln() - SHIELDS[left].ln())
                    / (REYNOLDS[right].ln() - REYNOLDS[left].ln());
                let expected = if r > REYNOLDS[right] {
                    SHIELDS[right] + slope * (r.ln() - REYNOLDS[right].ln())
                } else {
                    SHIELDS[left].ln() + slope * (r.ln() - REYNOLDS[left].ln())
                };
                assert_eq!(shield(r), expected.exp(), "Re = {r}");
            }
        }
    }
}
