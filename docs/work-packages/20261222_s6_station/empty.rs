// EROSTEP returns the unchanged inlet before any capacity crossing
// test if all three sources are zero. Stay on the normal path for
// partial flow support or a change from a depositing reach.
if du >= 0.
    && ldlast == 0.
    && drivers.theta == 0.
    && classification.regime == Wave1ShearRegime::BelowCritical
    && (drivers.qostar >= 0. || drivers.qostar <= -1.)
{
    dl = 0.;
    // Stations are initialized to zero. Only their capacity and
    // provenance need writing. Retain the normal quadrature check.
    let first = grid.ilast + 1;
    if first < points() && wave1_grid_x(first) <= seg.xl {
        let zone = grid.begin_diagnostic_zone();
        let mut end = first;
        while end < points() && wave1_grid_x(end) <= seg.xl {
            end += 1;
        }
        for (j, tc) in grid.tcap[first..end].iter_mut().enumerate() {
            *tc = wave1_transport_capacity(seg.atc, seg.btc, seg.ctc, drivers.ktrato, wave1_grid_x(first + j));
        }
        grid.region[first..end].fill(Wave1PointRegion::Detachment);
        grid.diagnostic_zone[first..end].fill(zone);
        grid.diagnostic_zone[first] =
            wave1_diagnostic_interval_zone(zone, seg.xu, wave1_grid_x(first - 1), true);
        grid.ilast = end - 1;
    }
    continue;
}
