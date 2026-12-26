// Vionnet et al. (2012), Crocus, section 3.4, equations 5–8.
// Single horizontal layer. No grain descriptor, so f2 = 1.
const G_M_S2: f64 = 9.80665;
const ETA0_PA_S: f64 = 7.62237e6;
const A_K_INV: f64 = 0.1;
const B_M3_KG: f64 = 0.023;
const C_KG_M3: f64 = 250.;
const LIQUID_COEFF: f64 = 60.;

fn creep_ratio(rho: f64, stress_pa: f64, ice_c: f64, water_fraction: f64, seconds: f64) -> f64 {
    // The transformed variable exp(b*rho) grows linearly when load,
    // temperature and liquid volume fraction are frozen within the step.
    let rate = C_KG_M3 * stress_pa / ETA0_PA_S * (1. + LIQUID_COEFF * water_fraction);
    let gain = (B_M3_KG * rate * seconds * (A_K_INV * ice_c - B_M3_KG * rho).exp()).ln_1p();
    1. + gain / (B_M3_KG * rho)
}

fn loading(pack: Inventory, ice_c: f64) -> Depth {
    if pack.ice == 0. {
        return 1.;
    }
    let mass = WATER_KG_M3 * (pack.ice as f64 + pack.liquid as f64);
    let depth = pack.depth as f64;
    creep_ratio(
        mass / depth,
        0.5 * G_M_S2 * mass,
        ice_c,
        pack.liquid as f64 / depth,
        SECONDS_H,
    ) as Depth
}
