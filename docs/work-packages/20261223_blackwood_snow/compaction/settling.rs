// Essery (2015), Eq. 19 and Table 2. Density in kg/m³, time in hours.
// Each experiment fixes one asymptote for the entire history.
const RELAXATION_H: Depth = 200.;

fn settlement_ratio(density: Depth, limit: Depth, hours: Depth) -> Depth {
    if density == 0. {
        return 1.;
    }
    // Exact constant-limit relaxation. Compaction cannot dilate a pack.
    let relaxed = -(-hours / RELAXATION_H).exp_m1();
    1. + (limit - density).max(0.) * relaxed / density
}
