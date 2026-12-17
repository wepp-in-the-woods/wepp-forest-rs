# Validate absolute furrow sediment yields

**Promoted to [1.1.0 science review](../work-packages/20261216_science_110/package.md).**
The original question and proposed checks follow.

## Question and evidence

Can the transient furrow calculation predict measured sediment export during
advance, sustained supply and recession? In the [P2 sensitivity study](../work-packages/20261216_mr03_mr04_irrigation/package.md#sediment-sensitivity),
hourly export increased from 19.039405 to 112.141064 kg/m for the early
application and from 20.237666 to 111.875623 kg/m for the late one.
Refining the late calculation from 60 to 15 s changed export to
111.284627 kg/m. Using only toe discharge gave 56.767017 kg/m but removed
shear during advance. The balances constrain mass accounting. The field
magnitude remains uncertain.

The [post-winter experiments](../work-packages/20261216_midnight_acceptance/package.md#matched-furrow-experiments)
give 111.907556 kg/m late, 111.316002 kg/m at 15 s and 56.883973 kg/m
with toe discharge alone. The advance phase stores 58,078.778 kg
before the first outlet discharge on the 894 m wide plane. Obtain
advance observations as well as tailwater samples.

## Independent check

Obtain event records with inlet and toe discharge, advance and recession
times, slope, wetted geometry, furrow spacing, soil, cover and management.
Pair outlet flow with sediment samples or locally calibrated turbidity.
Include the dry tail and record incoming sediment, particle sizes and
surveyed erosion and deposition where available.

Integrate discharge in m³/s times concentration in kg/m³ over seconds
to recover kg at each boundary. State how many furrows each measurement
represents and divide total export by represented field width in metres
for comparison with kg/m. Compare timing and cumulative mass by phase.
Use [five-class conservation](../work-packages/20261216_mr09_sediment/package.md)
to reconcile incoming mass, detachment, deposition, export and mobile
storage. Check water arrival and volume before attributing a discrepancy
to [transport](../../src/continuous/furrow.rs).

## Promotion and open questions

Which sites resolve sediment during advance and late drainage? Can they
distinguish internal discharge estimates from uncertainty in erodibility
or load sampling? Promote when prioritized and a usable dataset, uncertainty
estimates and independent validation events are identified. Define tolerances
from those uncertainties before comparison. Test for systematic timing and
load bias on held-out events and repeat under grid refinement. Document
any proposed new hydraulics in a science contract and a dated work package
before changing defaults. Keep the release review of the P2 sensitivity
visible while field validation is deferred.
