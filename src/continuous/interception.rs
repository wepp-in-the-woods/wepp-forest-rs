//! IDAT and WATBAL use the expansion in Forest src/interception_budget.f90.
//! Keep canopy, residue and carry as independent depths until the water
//! balance consumes them. A rounded sum can erase an entire day's infiltration.
use super::Depth;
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

pub(super) fn remaining(supply: Depth, carry: Depth, plant: Depth, residue: Depth) -> f64 {
    sum(&[
        supply.into(),
        carry.into(),
        -f64::from(plant),
        -f64::from(residue),
    ])
}

fn bounded(supply: Depth, carry: Depth, prior: Depth, request: Depth) -> Depth {
    if remaining(supply, carry, prior, request) >= 0. {
        return request;
    }
    let mut accepted = remaining(supply, carry, prior, 0.) as Depth;
    if remaining(supply, carry, prior, accepted) < 0. {
        accepted = accepted.next_down();
    }
    accepted
}

// Forest src/rochek.for takes the local remainder before WATBAL
// moves carried interception into today's stores. DISAG's connected
// melt profile controls storm timing and cannot fund this budget.
pub(super) fn allocate(
    supply: Depth,
    carry: Depth,
    plant: Depth,
    residue: Depth,
) -> (Depth, Depth, Depth) {
    let plant = bounded(supply, carry, 0., plant);
    let residue = bounded(supply, carry, plant, residue);
    (
        plant,
        residue,
        remaining(supply, carry, plant, residue) as Depth,
    )
}

control_tests! {
mod tests {
    use super::*;
    #[test]
    fn canopy_restoration_never_overdraws_the_residue_supply() {
        let rain = 0.0008_f32;
        let carry = 0.000012439676;
        for requested in [rain.next_down(), rain, rain.next_up(), rain + carry] {
            let (canopy, residue, net) = allocate(rain, carry, carry, requested);
            assert_eq!(canopy, carry);
            assert_eq!(residue, requested.min(rain));
            assert_eq!(net, rain - residue);
        }
    }
    #[test]
    fn p45_connected_melt_preserves_runon_when_local_melt_is_intercepted() {
        // Forest ROCHEK, OFE 12, year 100 day 96. The connected
        // profile contains 0.46182988 mm, the receiver 0.77718124 mm.
        let melt = 0.00077718124;
        let (plant, residue, net) = allocate(melt, 0., 0.0008372128, 0.);
        assert_eq!((plant, residue, net), (melt, 0., 0.));
        let incoming = 0.00017749146 * 62.5;
        let available = incoming + net * 62.5;
        assert_eq!(available, incoming);
        assert_eq!(62.5 * available / 10.129912, 0.06844343);
    }

    #[test]
    fn melt_throughfall_and_carry_are_local_to_the_receiver() {
        let (_, _, net) = allocate(0.0005, 0.0001, 0.0003, 0.0001);
        assert!((net - 0.0002).abs() < 1e-10);
        assert_eq!(allocate(0., 0.0001, 0., 0.), (0., 0., 0.0001));
    }

    #[test]
    fn palouse_2012_165_preserves_positive_infiltration() {
        let rain = 0.000500000024;
        let (canopy, residue, net) = allocate(rain, 0., 5.43455542e-7, 0.001);
        assert_eq!(residue, 0.000499456539);
        assert_eq!(net, 2.93880476e-11);
        assert!(remaining(rain, 0., canopy, f32::from_bits(residue.to_bits() + 1)) < 0.);
    }

    #[test]
    fn tiny_carry_survives_full_canopy_allocation() {
        let carry = 1e-32f32;
        let (plant, residue, net) = allocate(0.01, carry, 0.02, 0.);
        assert_eq!(plant, 0.01);
        assert_eq!(net, carry);
        assert_eq!(remaining(0.01, carry, plant, residue), f64::from(carry));
    }
}
}

pub(super) fn intercept(
    supply: Depth,
    irs_active: bool,
    carry: Depth,
    capacities: impl FnOnce() -> (f32, f32),
) -> (Depth, Depth, Depth) {
    if irs_active && supply > 0. {
        let (plant, residue) = capacities();
        allocate(supply, carry, plant.into(), residue.into())
    } else {
        // No IDAT stores. ROCHEK still sees local water and carry.
        (0., 0., supply + carry)
    }
}
