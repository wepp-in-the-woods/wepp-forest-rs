# Matched boundary and spatial refinement test

Run manually with the [repository Python environment](../../python.md),
the A05 inputs and a fresh local build volume. Allow 48 cores for the
largest trial batch. No release or CI changes.

```sh
set -eu
p=.venv/bin/python
a=docs/work-packages/20261221_hydrology_architecture
f=docs/work-packages/20261221_boundary_admission
work=$(mktemp -d)
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
"$p" -B "$f/study.py" "$work"
"$p" -B "$f/analyze.py" "$work/runs" "$work/results"
"$p" -B "$f/render.py" "$work/results"
for output in "$work"/results/*.csv "$work/results/admission.html"; do
    diff -q "$f/${output##*/}" "$output"
done
```

[study.py](study.py) reuses the [previous observer](../20261221_front_exposure/run.py)
and the two day-one captures. It patches only a Git archive of W06
716195208cb3180badb45b9b36b46099d9d30dee. It runs the locked release
mesh and observer on 1641 profile and 1617 fixed. Keep all consumer
reports and the P11 budget byte-identical. The 1617 return is an unchanged
control. Only the captured 1641 dry receiving plane enters the experiment.

## Time and boundary conditions

Use the [original analytical solution](../20261221_front_exposure/methods.md)
and identical physical geometry. A 35.9631859 L volume arrives over
duration T. The loaded and clear runs use D/8, quarter uses D/4 and long
uses D, with D = 29.30675417834724 s. The loaded cases carry 0.658902 kg
with the original five particle fractions and OFE-day identity. The
receiver starts empty and has zero rain, infiltration and depression
storage. Slopes are fixed at 0.28 in the first twentieth and 0.50 elsewhere.
These affect erosion only.

The plateau front speed v is (α²V/(WT))^(1/3), W = A/L. Its characteristic
speed is 1.5v. Set the nominal step to C × L/(1.5vN) and use exact edges
at T and 600 s. N varies from 20 to 640 by doubling. Each doubling halves
the step. Codes 750 and 375 indicate C = 0.750 and 0.375. These are
Courant numbers at plateau depth. Local speeds decrease on recession.
[admit.rs](admit.rs) checks every step for additional CFL splits.

Clock code 64 separately reproduces the six historical cutoff splits
and 64 Hz stepping at 20 through 160 strips. These 16 rectangular and
four instantaneous controls use the previous packet arithmetic. The
single pulse puts V in the first strip at the opening. It is a separate
physical input, excluded from rectangular refinement comparisons.

### Five matched treatments

1. **point** computes the cumulative delivered volume V min(t/T,1).
   Give each increment as a packet at its right endpoint before the next
   wave and mineral advances. Until that instant it is pending.
2. **flux** puts the same increment through the left face in the
   finite-volume update. The first strip sends its old-state flux before
   accepting the increment in its closing storage. Add mineral classes to
   closing suspension in the same order. No early erosion or precipitation
   credit. On the dry fixture both treatments therefore start the next
   advance with identical water and mass. The equivalence depends on
   this explicit flux and clock.
3. **first** also prescribes integrated analytical outflow from strip 1.
4. **section** prescribes outflow from every strip through the first
   1/20 of the length. The last two treatments coincide at N = 20.
5. **all** prescribes every strip's analytical outflow. Keep the model's
   width, shear, Yalin capacity, deposition, source mixing and stock
   updates. This tests the mineral calculation given known water fluxes.
   It supplies no independent analytical sediment solution.

For an imposed face at x set b = 2x/(3v). The front arrives at x/v when
b ≤ 2T and T + sqrt(b³/(2T)) otherwise. After arrival, integrate Q = V/T
until T+b, then Q[b/(t−T)]³. Use a factored inverse-square difference
to avoid cancellation. Require each crossing to be funded by the
donor's opening inventory. Never clip or balance the analytical fluxes.

## Checks and interpretation

Each scratch run writes an unrounded binary record per accepted interval
under `runs/1641/observer/runs`. Each record is 21 little-endian doubles,
the end time in seconds and the 20 section outlet volumes in m³. The
observer log also holds all section stock and class ledgers. Files stay
in scratch. [history.py](history.py) evaluates an independent cumulative
solution. At each section, cumulative outflow is zero up to the front,
then Q times wet duration on the plateau. In the fan it is

```text
V − 4 W x³ / (27 α² (t − T)²).
```

For the pulse use T = 0 and start when the fan expression first reaches
zero. Difference consecutive values for the exact crossing on each step.
Sum the absolute differences between model and exact crossings, then
divide by V. This normalized L1 distance measures the full hydrograph.
Both an early surplus and a later shortfall contribute. It is distinct
from a volume balance residual. The mean weights all 20 section outlets
equally. Count prefront volume only on intervals ending at or before
the analytical arrival. Report the first peak's interval end for ties.
Require L1/V ≤ 10⁻⁷ on imposed section faces. No such tolerance is
assumed for the quality of simulated discharge.

[analyze.py](analyze.py) reuses the previous full-section audit with
opening, closing, production, deposition and outgoing mass per generating
OFE, source day and particle class. Require closure at 10⁻⁷ relative to
the larger physical side, exact on empty paths. Compare all point and
flux histories byte for byte and all corresponding ledger fields for
equality. On 20 strips the first and section results must also coincide.
Check clear and loaded flow histories for identical bytes. Compare
historical rectangular controls against the previous [totals](../20261221_front_exposure/total.csv)
and [section classes](../20261221_front_exposure/zone.csv). Check pulse
totals against the [earlier dry trials](../20261221_boundary_experiment/trial.csv).

- [Totals](totals.csv) include all 260 runs. Reference fields are empty
  where a rectangular comparison does not apply. Local export includes
  only material generated on OFE 2.
- [Sections](sections.csv) keep all outlet comparisons except the verified
  duplicate point rows at matched Courant numbers. Use flux for those.
- [Outlet classes](outlet.csv) separate original source 1 and receiver
  source 2 on day 1328. The last digit identifies particle class 1–5.
- [Differences](changes.csv) give finer minus coarser for space and time,
  and the indicated treatment minus flux for substitutions. Switches
  count individual sections with a change in positive exposure or
  detachment. Columns without a switch prefix are signed differences.
- [render.py](render.py) combines the [template](view.in), the numerical
  tables and the generated plot data in [one HTML file](admission.html).
  It uses volume-preserving rebinning of step means on 0.5 s intervals
  through 120 s, then 5 s intervals through 600 s, rounded to µL/s for
  display. The plot shows outlets 1, 8, 9 and 20. Section shear is the
  maximum over all strips in that section on the original clock. Its
  location can differ from the outlet. All tabulated scores precede
  display binning.
