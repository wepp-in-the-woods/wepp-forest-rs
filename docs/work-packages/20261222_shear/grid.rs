// Scratch comparison only. Build with grid.sh after the locked release build.
#![allow(dead_code)]
use wepp_forest_rs::{yalin, yalin_factor};
include!("errors.rs");
mod channel_capacity;
mod erosion_operands;
mod old_channel_capacity;
mod old_erosion_operands;

fn main() {
    let mut count = 0;
    let mut check = |reyn: f64| {
        assert_eq!(
            old_erosion_operands::erosion_shield(reyn),
            yalin::shield(reyn),
            "Re={reyn}"
        );
        // MR09 particle diameters, specific gravity and fractions.
        let diam = [2e-6, 3e-5, 7e-5, 3e-4, 5e-4];
        let spg = [2.6, 2.65, 1.8, 1.6, 2.65];
        let vstar = reyn * 1e-6 / diam[4];
        let shear = vstar * vstar * 1000.;
        macro_rules! hill {
            ($module:ident, $sand:expr) => {{
                use $module::*;
                let particles = std::array::from_fn(|k| ErosionParticleClass {
                    dia_m: diam[k],
                    spg: spg[k],
                    frac: [0.05, 0.10, 0.15, 0.20, 0.50][k],
                    fall_m_s: 0.,
                    frcly: 0.,
                    frslt: 0.,
                    frsnd: 0.,
                    frorg: 0.,
                });
                erosion_yalin_with_class_shares(shear, &particles, $sand).unwrap()
            }};
        }
        for sand in [0.4, 0.5_f64.next_down(), 0.5, 0.5_f64.next_up(), 0.8] {
            let before = hill!(old_erosion_operands, sand);
            let after = hill!(erosion_operands, sand);
            assert_eq!(before, after, "Re={reyn} sand={sand}");
        }
        let feet = diam.map(|d| d / 0.3048);
        let channel_shear = 1.94 * (reyn * 1.05e-5 / feet[4]).powi(2);
        for loads in [[0.; 5], [0.001, 1., 0.003, 0.25, 0.5]] {
            let old = old_channel_capacity::ws18_trncap(channel_shear, &loads, &feet, &spg);
            let new = channel_capacity::ws18_trncap(channel_shear, &loads, &feet, &spg);
            assert_eq!(old, new, "Re={reyn} loads={loads:?}");
        }
        count += 1;
    };
    for knot in [1e-12_f64, 1., 2., 4., 8., 12., 100., 400., 1000.] {
        for r in [knot.next_down(), knot, knot.next_up()] {
            check(r);
        }
    }
    for i in -13000..=4000 {
        check(10f64.powf(i as f64 / 1000.));
    }
    println!("{count} Reynolds inputs matched");
    for r in [1000_f64.next_down(), 1000., 1000_f64.next_up()] {
        println!("{r} {}", yalin::shield(r));
    }
}
