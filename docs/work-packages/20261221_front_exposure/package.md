# Analytical front and return timing

Started 21 December 2026 on feature/distributed-hillslope-hydrology at
1aa3635bd8780eca2536f4f2bd6b069e17426252. Follow the
[boundary decision](../20261221_boundary_experiment/decision.md#next-decision)
and [DH-04](../../requirements/distributed-hydrology.md#dh-04--soil-exchange-and-return).
Scratch only. Keep the W06 model, clock ownership, products and toe posting
unchanged. No 2A.4, A06 or mesh adoption.

## Protocol

1. Rebuild the two day-one histories and validate contacts, consumer bytes
   and dry controls against the boundary experiment. Track 20 fixed
   sections on the 1641 dry receiver with the same step in sampled
   slope at 1/20 of the length. Use the short rectangle D/8 loaded and
   clear, the D/4 threshold challenge and the D subcritical control.
   Double receiver count from 20 through 640. Compare 32 and 64 Hz.
2. Integrate area × time above critical and unlimited rill potential
   on the analytical dry-front solution. Independently invert the shear
   relation. Split the plateau, shock, recession and fixed slope break.
   Test analytical and numerical section budgets at 600 s, accounting
   for suspended material still on the plane. Compare the potential
   deficit from hydraulics with actual suppression by load and capacity.
   Check source, class and water transfers to 10⁻⁷ relative with exact
   zero on empty paths. Report successive changes and threshold switches.
   There is no calibrated tolerance for field prediction.
3. Trace the first hour of 1617 day 714 OFE 2 through soil inflows,
   drainage and overflow. Check deck provenance, time resolution,
   observations and independent constraints on emergence. Test whether
   the known observations uniquely determine delivery. Do not infer
   duration from a reporting bin or use a fit to erosion.
4. Hold mesh selection if positive erosion or export remains unresolved
   or if toe timing lacks physical support. Report next action and limits.

## Additional diagnostic

The first reduction found a missed ninth section even at 640 strips.
Before attributing this to wave spreading, evaluate the exact wave at
the numerical right faces, average discharge over the same clock edges
and apply the independently inverted rill law. This separates spatial
sampling and time averaging from differences in the simulated discharge.
Preserve the continuous integral as the reference.

## Complete locally

[Decision and next action](decision.md) · [Methods](methods.md) ·
[Interactive section comparison](explore.html). Open the HTML locally
with chart.js beside it. **Mesh selection and A06 remain held.**

The manifest matched. Both pinned histories completed with unchanged
reports, including the 1617 quality budget. Clean mesh SHA-256 was
`158201aea075e9c8795007f3afb8e863f67cb4a02d1bb44e3f06f8077a26cffb`.
Final observer SHA-256 was
`8200a9df307b3c01afee1176c7543d783d844e88ad7ed7282614a3f19d980ee3`.
Peak observer memory was 34,644 KiB on 1641 and 81,560 KiB on 1617.

The first soil observer used calendar year 2001 where the driver counts
simulation years. Corrected it to year 2 and repeated both histories.
The 1641 trial, section, law and root records matched exactly after
sorting the concurrent output. One last-place difference between
sequential and compensated class sums led to checking the original
class records directly and repeating the same compensated sum.
All prior loaded D/8 and D outlet classes matched exactly.

48 controlled runs covered 960 sections. Maximum relative section errors
were 4.35e−14 or less for water and 6.72e−14 or less by origin and class.
Separate 1617 column checks closed within 1.57e−16. Repeated reduction
matched all seven CSVs and the chart data byte for byte. Ruff checks,
formatting and rustfmt passed. Chrome exercised all 96 view combinations.
See b5b1f94d for the protocol, fa3a42fb for the observer and integrals
and 506e5850 for the face comparison and data. Keep the next direct
experiment independent of toe timing and production changes.
