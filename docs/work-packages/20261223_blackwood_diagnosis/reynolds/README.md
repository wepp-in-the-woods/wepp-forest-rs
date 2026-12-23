# S10 · Two discharges at one flow depth

[Interactive depth sweep](reynolds.html) · [Starting values](seeds.csv) · [Threshold](threshold.csv) · [Independent roots](roots.csv) · [OFE coverage](area.csv)

**Keep Forest resistance in production.** The experimental Enhanced WEPP
equations allow two discharges and two local wave speeds on H1. Both
solutions survive independent checks. The original H195 failure has a
different cause and a unique solution. Neither case involves the Yalin
sediment calculation.

## H1 OFE 2 · January 1, 1997

Use the [S8 control state](../../20261222_s8_blackwood/calibration/enhanced/README.md#two-discharges-at-one-depth)
with slope 0.09378848225, LAI 11.87484455 and canopy height 7.78919458 m.
Prescribe mobile depth 5 mm, intensity 20 mm/h, packing 0.10, element
height 0.06 m, both drag coefficients 1 and skin coefficient 500. These
are fixed-depth tests. The intensity, depth and packing are experimental inputs.

| Starting condition | Discharge (L/s per m) | Re | Total friction | Celerity (m/s) |
|---|---:|---:|---:|---:|
| Cold start or rising depth | 0.941649 | 826.01 | 1.037626 | 0.418545 |
| Threshold product or falling depth | 1.403455 | 1,231.10 | 0.467113 | 0.438436 |

The 49.04% difference in discharge persists when the starting guess
comes from the previous solution. The [sweep](sweep.csv) uses 201
prescribed depths from 4 to 6 mm in increments of 0.01 mm, then
repeats in reverse. Each direction starts with one possible solution.
From 4.39 through 5.45 mm the two paths stay on opposite branches.
This is numerical dependence on history. The experiment supplies no
evidence of physical hysteresis.

## Why both answers satisfy the equations

[Papanicolaou et al. (2018)](https://doi.org/10.1002/2017WR021109),
page 364, equations 2–7 and Appendix A give the component laws and
depth–discharge relation. The paper specifies the regimes below and
above Re = 1,000. The pinned openWEPP
[skin calculation](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/ofe_routing/friction.rs#L40-L118)
uses the low branch at equality. Its
[local solver](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/ofe_routing/kinematic_wave.rs#L255-L527)
evaluates all terms at equilibrium discharge. This conclusion applies
to that coupling. The paper's predictor and corrector alone do not
establish how its implementation selected a branch.

For unit discharge q in m²/s, Re = q/ν with ν = 1.14 × 10⁻⁶ m²/s.
The skin terms are (500 + 3393 I^0.407)/Re and 3.19/Re^0.45, with
I in m/s. At Re = 1,000 they would meet only if the low numerator
were 142.492. Even at zero intensity the assumed 500 exceeds that.
The other terms are continuous in discharge here.

| Direct Re input | Skin friction | Total friction | Implied discharge at 5 mm (L/s per m) |
|---|---:|---:|---:|
| 999.9999999999999 | 0.524643 | 0.894297 | 1.014305 |
| 1,000 | 0.524643 | 0.894297 | 1.014305 |
| 1,000.0000000000001 | 0.142492 | 0.512146 | 1.340332 |

The last column is one evaluation of the right side of the discharge
equation at a trial discharge of 1.14 L/s per m. The [threshold probe](check.rs)
passes Re directly for this check. In binary64, (1,000 × ν)/ν is just
above 1,000. The next smaller representable discharge divides to just
below 1,000. Those adjacent initial values reach different equilibria.
Changing only the equality convention leaves the one-sided limits intact.

The [independent calculation](analysis.py) solves

```text
q² f(q,h) = 8 g S h³
```

for positive flow. At fixed depth h the left side strictly increases
within each regime. Its skin contribution scales as q or q^1.55, form
and vegetation as q², and wave as q³ or q^1.5, continuous through the
Froude ramp. Each regime therefore contains at most one root. The
downward jump at the split allows one in each. Test the two limits
separately and bisect each admissible interval to adjacent binary64
values. A single bracket crossing the discontinuity cannot count roots.

Bisection in depth at the split gives the [overlap boundaries](bounds.csv).
The high branch enters just above 4.380183 mm. The low branch remains
valid through 5.456985 mm. Choosing the low branch whenever possible
forces a jump from 1.140 to 1.608 L/s per m at the upper end. Preferring
the high branch moves the jump to the lower end, from 0.697 to 1.140.
An [earlier openWEPP recession study](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260706-laned-router-t3-hybrid-implicit-stepping-001/artifacts/i1-implicit-stepper-evidence.md)
recorded a low-first convention for its separate solver. Such a convention
makes a selection repeatable without identifying the physical branch.

On each smooth branch, implicit differentiation gives

```text
dq/dh = (q/h) (3 f − h ∂f/∂h) / (2 f + q ∂f/∂q).
```

The kernel uses the larger of this and 1.5 q/h. Independent centered
differences of the bracketed solutions agree with both H1 speeds above
and the H195 speed. Neither local derivative represents the finite jump.
Shrinking the timestep or tightening the residual cannot restore a unique
continuous relation. A new transition law would require separate evidence.

## H195 OFE 1 · January 1, 1997

The [S8 startup failure](../../20261222_s8_blackwood/calibration/enhanced/README.md#startup-and-discontinuity-checks)
used slope 0.3260345757 and the same canopy and 10% packing. At
h = 1.0760235743 × 10⁻⁷ m and rain term 26.76822019 the only admissible
root is 5.30839944 × 10⁻¹⁷ m²/s, far below the split. The prior
7.28529956 × 10⁻¹⁰ m²/s is about 13.7 million times larger.

Each Newton step can reduce log discharge by at most 2. Even eight
maximal reductions leave the prior times exp(−16), or 8.19852459 ×
10⁻¹⁷ m²/s. This is exactly the exhausted iterate. Its absolute residual
is 1.60148 × 10⁻¹⁷ m²/s, above the 10⁻¹⁸ tolerance. The existing cold
retry reaches the independent root with celerity 1.48 × 10⁻⁹ m/s.
The failure is fully explained by the starting value and step budget.

## How often can the two starting values miss a second root?

The [area replay](area.py) reproduced the original 84,060 S8 fixed-depth
rows byte for byte, then independently bracketed every admissible solution.
The counts were identical on January 1, 1997, December 31, 2005 and April
7, 2018. Each row below represents 2,335 OFEs on one date at 20 mm/h.
No ambiguity appeared at 0.1 or 1 mm.

| Depth (mm) | Packing | Two roots | Two starts disagree | OFEs missed | Area with two roots |
|---:|---:|---:|---:|---:|---:|
| 5 | 10% | 129 | 129 | 0 | 5.27% |
| 5 | 20% | 177 | 176 | 1 | 7.01% |
| 5 | 60% | 253 | 238 | 15 | 13.10% |
| 10 | 10% | 17 | 7 | 10 | 0.31% |
| 10 | 20% | 18 | 0 | 18 | 0.34% |
| 10 | 60% | 11 | 4 | 7 | 0.29% |

These fractions describe sensitivity at prescribed depth. Actual time
spent in the overlap during floods remains unknown. No new resistance
law or branch rule is proposed, so the [S8 flood and runtime results](../../20261222_s8_blackwood/calibration/enhanced/README.md)
stand. Any remedy must repeat those comparisons before adoption.

## Manual reproduction

From the Rust repository root use the [project Python](../../../python.md)
and Rust 1.92. The first two arguments alone reproduce both cases, all
nine imported friction tests, the original S8 probe, the two-direction
sweep and the standalone viewer. The optional third argument adds the
archived [S8 traces](../../20261222_s8_blackwood/calibration/enhanced/README.md#manual-reproduction)
and original raw depths.csv for the area comparison.

```sh
study=docs/work-packages/20261223_blackwood_diagnosis/reynolds
work=$(mktemp -d)/check
bash "$study/replay.sh" /workdir/openWEPP "$work" \
  /home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration/enhanced/revised/enhanced
for item in roots.csv bounds.csv seeds.csv threshold.csv sweep.csv area.csv reynolds.html
do
  cmp "$study/$item" "$work/$item"
done
```

The replay at Rust revision `6fd8b4e6` uses the S8 extraction of openWEPP
`ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`. Its raw fixed-depth CSV
has SHA-256 `b5baa3d3d37a864deb6e2225b2d66a69a01496370473acefe7a111e7888c12e8`.
The complete diagnostic took 5.17 s locally including compilation.
