# Smooth-wave propagation and dry-front transfer

**Completed 21 December 2026. Mesh selection held.** The wet upwind
prediction matches the small disturbances. It misses 14 dry section
decisions and overstates early water at every fine-grid station.
[Decision and next experiment](decision.md) · [Methods](methods.md) ·
[Single-file offline viewer](propagation.html) · [Proposed study path](study-arc.md)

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

## Verification

The [manual recipe](methods.md) ran twice from empty directories using
Python 3.12.3, Cargo 1.92.0 and rustc 1.92.0. Both builds and all raw
and reduced CSVs and the viewer matched byte for byte. The executable
SHA-256 was
`b83d9505c28b44c866ca189200339c9e3025915339108eab9121b88a3e8a6539`.
The build and probe took 29.74 and 30.01 s with peak RSS 150912 and
151680 KiB. These are scratch costs only.

- The 288 paired experiments used 1,152 wet histories. Maximum relative
  water error was 9.40 × 10⁻¹⁵ or less. All smallest-amplitude phase
  signs matched and all complex discrepancies were within the nonlinear
  envelope.
- The 36 dry runs closed water within 1.28 × 10⁻¹⁴. Integrated analytical
  and predicted volume with remaining tail closed within 2.47 × 10⁻¹⁴.
  The maximum mass, moment or complex response discrepancy in the delay
  checks was 2.56 × 10⁻¹³ or less. No unexpected CFL splits occurred.
- All 720 routed section exposures, potentials and outlet peaks matched
  the prior flux run exactly. Analytical sampling changed the order of
  summation. The largest differences from the prior imposed-face run
  were 7.64 × 10⁻¹⁴ m² s and 3.06 × 10⁻¹⁶ kg or less, with identical
  switch decisions.
- Opened a renamed copy of the HTML alone in an empty folder in offline
  Chrome. Checked all 480 wet combinations and 432 dry displays across
  releases, clocks, grids, metrics and sections 1, 8, 9 and 20. Chart
  selection worked, the 390 px viewport fit, and only the HTML was
  requested. Rust formatting and Python lint passed.

This manual experiment added no production code or CI checks. Leave
the eight-deck history, native timing and consumer gates at the
[spatial decision](../20261221_spatial_convergence/decision.md).
