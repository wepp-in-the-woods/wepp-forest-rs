//! IDAT and WATBAL use the expansion in Forest src/interception_budget.f90.
//! Keep canopy, residue and carry as independent depths until the water
//! balance consumes them. A rounded sum can erase an entire day's infiltration.
fn sum(terms: &[f64]) -> f64 {
    let mut expansion = [0.; 6];
    let mut count = 0;
    for &term in terms {
        let mut q = term;
        let mut next = 0;
        for i in 0..count {
            let a = expansion[i];
            let combined = q + a;
            let bv = combined - q;
            let residual = (q - (combined - bv)) + (a - bv);
            if residual != 0. {
                expansion[next] = residual;
                next += 1;
            }
            q = combined;
        }
        expansion[next] = q;
        count = next + 1;
    }
    expansion[..count].iter().sum()
}

pub(super) fn remaining(supply: f32, carry: f32, plant: f32, residue: f32) -> f64 {
    sum(&[
        supply.into(),
        carry.into(),
        -f64::from(plant),
        -f64::from(residue),
    ])
}

fn bounded(supply: f32, carry: f32, prior: f32, request: f32) -> f32 {
    if remaining(supply, carry, prior, request) >= 0. {
        return request;
    }
    let mut accepted = remaining(supply, carry, prior, 0.) as f32;
    if remaining(supply, carry, prior, accepted) < 0. {
        accepted = f32::from_bits(accepted.to_bits() - 1);
    }
    accepted
}

pub(super) fn allocate(supply: f32, carry: f32, plant: f32, residue: f32) -> (f32, f32) {
    let plant = bounded(supply, carry, 0., plant);
    (plant, bounded(supply, carry, plant, residue))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn palouse_2012_165_preserves_positive_infiltration() {
        let rain = 0.000500000024;
        let (canopy, residue) = allocate(rain, 0., 5.43455542e-7, 0.001);
        assert_eq!(residue, 0.000499456539);
        assert_eq!(remaining(rain, 0., canopy, residue) as f32, 2.93880476e-11);
        assert!(remaining(rain, 0., canopy, f32::from_bits(residue.to_bits() + 1)) < 0.);
    }

    #[test]
    fn tiny_carry_survives_full_canopy_allocation() {
        let carry = 1e-32f32;
        let (plant, residue) = allocate(0.01, carry, 0.02, 0.);
        assert_eq!(plant, 0.01);
        assert_eq!(remaining(0.01, carry, plant, residue), f64::from(carry));
    }
}
