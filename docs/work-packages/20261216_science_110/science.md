# Science contract for 1.1.0

## MC4

The [review probe](../20261216_midnight_review/package.md#a-future-pulse-changes-earlier-discharge)
requires identical output through any common prefix of supplied water
and geometry. Hold infiltration and other lateral exchanges fixed in
this test. Use only known boundary ordinates through the step. Keep the
Forest WSHCHR half-peak reference, lateral half weight and one-day
window. Move the window forward by one interval, retaining the reference
through unforced drainage. Start a new peak history after drainage.
Use the Manning wave speed and re-evaluate spacing and coefficients when
the reference changes. Project the physical inventory onto the revised
grid once per change. Preserve the accepted opening ordinate.

For each step, closing volume equals opening plus net supply less 300 s
times the sum of endpoint rates. Reserve the closing half for the next
step. Require nonnegative inventory, unchanged preceding outflow and
storage for head and lateral perturbations, continuity across midnight,
and no release from a dry reach without input. Check both one-cell and
multi-cell profiles and retain the parabolic trace and confluence tests.
Review all changed dated results. These checks cannot establish field
travel times.

## Furrow transport

The [P2 study](../20261216_midnight_acceptance/package.md#matched-furrow-experiments)
mixes an entire varying-slope plane. A load crossing a flat toe must
interact with its local flow and transport capacity. Keep FURRUN's head,
infiltration, runoff, timing and terminal stock fixed. Divide the wetted
length among the existing erosion strips using advance and recession
times. As a closure in the absence of measured local water depths,
allocate net withdrawal and retained volume by wet length, preserving
nonnegative downstream flux. At each face integrate continuity in m³.
The final flux must equal prescribed toe water. Use local slope and the
mean of the two bounding fluxes for shear, with no rain splash.
Mix retained suspension with incoming sediment locally. Apply existing
shear, Yalin capacity and settling laws before withdrawing the outgoing
water fraction. Carry the unmoved load by source and class through the
next interval. A dry strip deposits stranded load.

Test constant and contrasting slopes, no delivery before advance,
uninterrupted versus split recession, dry terminal stocks, refinement,
five-class and source conservation, and identical hydraulics on the
18 P2 histories. Compare the parent and revised outputs with measured
loads separately from routing tests. Never choose a coefficient or
grid by proximity to a reported yield.

## Field evidence

Use the [Kimberly archive](https://catalog.data.gov/dataset/usda-ars-kimberly-id-furrow-infiltration-and-erosion-data-1998-to-2016)
without PAM (code zero), separating bottom stations from paired upstream
stations. Keep study and date keys. For reported loss L in kg/ha at
distance x in m, mass per width is L x / 10000 kg/m. Flow-weighted
concentration is L / (10 D) g/L for runoff depth D in mm. Exclude zero
runoff from concentration ratios. Require matching water, geometry,
soil, management, sampling uncertainty and withheld events before
claiming absolute predictive skill. Distinguish observed spatial
attenuation from a site-specific validation.

## Conditional test with independent inputs

Before running the two kernels, select every untreated corn silage
outlet with a set of at most 24 h (283 rows). The simulator requires
one supply within a day. Use the independently published [Portneuf
parameters](https://eprints.nwisrl.ars.usda.gov/717/1/997.pdf) of
Kr = 0.0003 s/m and critical shear 1.2 Pa, with 1.5 m irrigation
spacing. Also run the paper's default pair 0.02 s/m and 3.5 Pa.
Use the [nearby texture](https://eprints.nwisrl.ars.usda.gov/id/eprint/643/1/868.pdf)
of 15% sand, 20% clay, 65% silt and 1.7% organic matter. These are
scenario inputs for both models. Do not estimate parameters from the
outlet loads or transfer them to P2.

Hold out 2005 onward. Compare median absolute error, means and direction
of bias for the two implementations against the reported kg/m. Prescribe
the observed total water depths, slope, length, advance time and set
duration. Approximate advance as linear and uniform outlet flow from
arrival to cutoff. Use the same uncovered temporary rill assumptions
and hourly width clock for both. The field summary lacks the recession
hydrograph, initial soil states and operation-specific adjustments.
This exercise tests conditional transport skill only. Discuss whether
the two parameter sets give the same recommendation before selecting
a default.
