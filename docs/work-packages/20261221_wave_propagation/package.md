# Smooth-wave propagation and dry-front transfer

Started 21 December 2026 on feature/distributed-hillslope-hydrology at
2a89bd309d9d307ebd8609ec7be6068785485fe8. Follow the
[admission handoff](../20261221_boundary_admission/decision.md#next-decision).
Manual scratch fixture with W06 water code. Keep production, hourly toe
posting, 2A.4, A06 and solver selection outside this test.

## Frozen comparisons

1. Use the short 1641 plateau depth as a positive uniform base on the
   previous impermeable plane. Use 20, 40, 80, 160, 320 and 640 cells,
   20 fixed physical stations and plateau Courant numbers 0.375 and
   0.750. Retain the nonlinear wave and the model's CFL check. Require
   water closure within 10⁻⁷ of the larger side, no unplanned splits,
   no rain, losses, clipping or negative depths.
2. On a periodic plane launch one, two and four sinusoidal cycles per
   reach. Even the shortest has five cells per wavelength on the coarsest
   grid. Use paired cosine and sine perturbations of both signs,
   relative amplitudes 2⁻⁶, 2⁻⁸, 2⁻¹⁰ and 2⁻¹² to resolve the small-signal
   limit. Measure gain and phase against nondispersive linear transport
   and the exact discrete upwind amplification factor. Compare at equal
   elapsed times. Check the sign of phase error and successive changes.
3. Independently drive the wet inlet at the corresponding frequencies
   from uniform stock. Check the downstream amplitude and phase against
   the discrete harmonic transfer after transient decay. Derive the
   run length from the linear tail and machine precision.
4. Test transfer to the preceding dry rectangles without fitting any
   coefficients. Apply the wet linear delay distribution at each
   distance to the analytical dry discharge, removing the mean delay
   already present in the analytical solution. Use the same faces and
   time intervals. Compare predicted exposure, unrestricted potential
   and section switches with both exact-face sampling and actual upwind
   routing. Include the long subcritical control. Check clock direction
   and misses by physical section. This is a diagnostic prediction only.
5. A wet gain match cannot qualify a dry threshold prediction. Report
   residuals and retain the hold on unresolved switches, timing or
   material losses. Publish reproducible evidence and one offline viewer.
