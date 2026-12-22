# Analytical front test

## Manual reproduction

From the repository root, with the [project Python environment](../../python.md),
the archived A05 decks and the W06 model object available locally, run

```sh
set -eu
p=.venv/bin/python
a=docs/work-packages/20261221_hydrology_architecture
e=docs/work-packages/20261221_front_exposure
work=$(mktemp -d)
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
"$p" -B "$e/run.py" "$work"
"$p" -B "$e/reduce.py" "$work/runs" "$work/results"
for file in "$work"/results/*; do diff -u "$e/${file##*/}" "$file"; done
```

[run.py](run.py) calls the [boundary builder](../20261221_boundary_experiment/replay.py)
and replaces the fixture after the two contact checks. It uses Cargo
release builds of 716195208cb3180badb45b9b36b46099d9d30dee with and
without observers. Replay both histories from day one and compare all
consumer reports and the P11 quality budget byte for byte. For 1617
capture simulation year 2, day 348, OFE 2, hour 1 in the soil closure.
Recover the exact model area from its f32 display before converting depth
to volume. For 1641 launch [48 independent trials](sections.rs) in scratch
threads. The observer can occupy 48 cores. Keep this manual.

Use the [dry fixture](../20261221_boundary_experiment/methods.md)
with zero infiltration and storage at opening. Fix particle properties,
rill widths, friction and the two sampled slopes. Use 20 equal physical
sections, each 1/20 of the receiver. Section 1 has slope 0.28 and the
others have slope 0.50. These affect erosion. The wave uses one alpha.
Replicate each section into 1, 2, 4, 8, 16 and 32 strips. The 64 Hz and
32 Hz clocks split at the previous study's six release endpoints. Check
for unintended CFL splits. Admit each installment at the right endpoint
before the next advance. Keep the same clock through 600 s. The exact
reference starts continuous release at contact.

## Analytical solution

[front.py](front.py) uses the conservation law for an impermeable dry
plane with unit-width flux αh^(3/2). Let V be volume, T the duration,
A the model area, L the promoted hydraulic length, W = A/L and Q = V/T.
Use W in conservation. As in the model, use the input file width for
the conversion to per-rill discharge. The two differ slightly due to
geometry precision.

The plateau depth is (Q/(αW))^(2/3) and the dry shock speed v is
(α²Q/W)^(1/3). Characteristics at plateau depth travel at 3v/2.
The fan released at T catches the shock at 3T, at distance X = 3vT.
At a point x, set z = x/X. The first wet time is x/v up to X and
T + 2T z^(3/2) beyond it, from integrating the fan's depth over the
occupied length to recover V. Behind the fan edge the flow is Q/u³,
where u = 3v(t − T)/(2x). All fronts pass the toe within 600 s.

### Critical discharge and area

Invert the fixed-width Chezy law independently of the iterative depth
solve in third_party/openwepp/erosion/erosion_operands.rs. For slope S,
width w, soil friction fₛ and total friction f, hydraulic radius R and
per-rill discharge q satisfy

```text
τ = 9807 sin(atan S) R fₛ/f
q = sqrt(8 × 9.807 × S/f) w² R^(3/2)/(w − 2R)
```

Use the model's water weight (N/m³), acceleration (m/s²), [cover and
friction inputs](law.csv) and spacing to obtain the full-width critical
discharge Qc. Independently bracket the same threshold with the production
SHEARS routine at adjacent representable discharges in [root.csv](root.csv).

If Q ≤ Qc, exposure is zero on the segment. Otherwise let r = (Q/Qc)^(1/3).
The last above-critical time is T + 2Trz. Subtract the arrival time,
clamp at zero and multiply by wetted width Ww/spacing. Use the following
dimensionless primitive, evaluated at section endpoints with z capped at r².
Multiply its difference by TX and the wetted width.

```text
0 ≤ z ≤ 1      z + (r − 3/2) z²
1 < z ≤ r²     r z² − (4/5) z^(5/2) + 3/10
```

### Rill potential and the face comparison

For the continuum upper limit on detachment at zero load, integrate
Kr times positive excess shear over wetted area and time. This is a
potential. It omits transport inhibition and provides no analytical
solution for suspended mass. Evaluate the plateau for duration
max(0, T − x/(3v)). In the fan change variables to u and integrate
x first over each section from a to min(b, Xu²), skipping empty overlaps.
The time Jacobian gives a weight equal to the difference of the squared
endpoints divided by 3v. Split the u integral at each crossing of a or b
and at critical shear. Use composite Simpson with 32, 64 and 128 panels
per smooth piece. Invert the monotone radius relation at each node by
bisection to adjacent doubles. Reintegrate with a unit indicator for a
second area check. See [reference.csv](reference.csv).

For the sampled comparator, calculate exact discharge averaged over every
clock interval touching the above-critical part of the wave at each strip's
right face. Integrate the dry, plateau and inverse-cube portions separately
and apply shear to the mean. Use the model's strip area and widths. This
retains face and clock sampling. Differences from the numerical wave
include upwinding, discrete admission and the small SHEARS iteration
effect. They do not identify those contributions individually.

## Audits

[reduce.py](reduce.py) writes [whole trials](total.csv),
[sections](zone.csv), [successive changes](changes.csv) and the
[return ledger](return.csv). Each section receives the previous outlet.
Only section 1 receives external input. The repeated input columns
describe the single source packet. Out, deposit and mobile column suffixes
give generating OFE then class 1–5. Both sources have day 1328. New mass
originates on OFE 2. Compare incoming plus generated with outgoing plus
deposited plus suspended, and check water with remaining storage. Require
10⁻⁷ relative to the larger side and exact zero for an empty side.
Check the full outlet, controls, historical classes and invariance of the
hydraulic inputs to sediment. Compare the two clocks separately. Changes
are finer minus coarser. Count each section's zero/positive change.

The [interactive view](explore.html) loads the adjacent generated chart.js
from disk. Each profile contains 20 rows in physical order rounded to
nine significant digits for display. Use the CSVs for calculations.
