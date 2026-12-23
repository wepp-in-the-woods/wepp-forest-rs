# Dynamic surface resistance on Blackwood hillslopes

[Interactive comparison](../resistance.html) · [Outlet scores](outlet.csv) · [Hillslope and channel results](comparison.csv) · [Fixed-depth probes](depths.csv)

**Keep Forest resistance in S7.** All eight complete treatments
increase the outlet peak and shorten equivalent duration. None
recovers the missing water in January 1997 or April 2018. The
[storm timing experiment](../storm/README.md) changes the overnight
hydrograph substantially with the existing resistance calculation.

## Results

The original controls reproduce all 12,621 archived HBP hill-days
exactly, including stored states. Reconstructed channel sources match
the original network at every interval in each week. The three
600 s control outlet curves and daily budget files reproduce the
original MC4 replay byte for byte. The [held branch](holds.csv)
excludes the 10% December treatment. All other hills in that treatment
finished. The [timing log](runtimes.csv) contains 7,211 completed
hill-weeks including controls.

| Center of week | USGS peak | Control | 10% | 20% | 60% | Dynamic cost / control |
|---|---:|---:|---:|---:|---:|---:|
| January 1, 1997 | 83.25 | 147.17 | 147.75 | 147.79 | 147.80 | 53–87× |
| December 31, 2005 | 64.00 | 221.93 | held | 222.25 | 222.35 | 56–86× |
| April 7, 2018 | 32.85 | 12.65 | 13.21 | 13.18 | 13.07 | 6.7–8.9× |

Peaks are the maximum m³/s in each centered week. Use observed samples
and ten-minute modeled endpoints. The April modeled maximum occurs on
April 8. Cost divides the sum of elapsed times for the 601 wet-week
hillslope branches by the equivalent control sum. It includes the
diagnostic checks and excludes the common lead-in and channel routing.
These ratios do not estimate annual or end-to-end production overhead.

* January peaks advance 10–20 minutes. Week volume changes by at most
  0.073%. Equivalent duration (week volume / peak) changes from
  13.70 h to 13.65–13.66 h. The observed equivalent is 43.59 h.
* December peaks advance ten minutes and volume changes by less
  than 0.04%. In both winter storms all completed treatments
  increase the seven-day gauge RMS error.
* In April, peak surface delivery before channel routing rises from
  40.33 to 49.74–55.43 m³/s. The outlet peak rises 3.3–4.5%.
  Total volume changes by at most 0.21% and remains about 86% low.

The tested resistance is expensive and numerically ambiguous at the
regime change. A separately validated representation of vegetation or
litter could yield different behavior. The three concentrations and
one set of element properties leave many possible surfaces untested.

## Scope

[DH-02](../../../../requirements/distributed-hydrology.md#dh-02--local-forcing-and-geometry)
requires Forest's original surface calculation in S7. The [constant
factor experiment](../mc4/hillslopes/README.md) kept that calculation
and scaled the wave coefficient. This experiment replaces the
hydraulic resistance in **a private build**. The shipped model and
input formats remain unchanged. It tests a component of Enhanced WEPP
inside S7. It does not reproduce the complete openWEPP solver.

For each hill, replay S7 from January 1980 with +20% precipitation,
−1.5 °C and Kcb 0.95. Immediately before each seven-day window fork
four single-threaded Linux processes in sequence from the original
state. The parent continues the original history between windows.
The control uses Forest resistance. In the other three branches use
the four additive resistance terms, the implicit discharge solve and
the local celerity from openWEPP. Only the wave flux and its step
selection change. Green–Ampt, depression storage, soil, snow,
management, detachment, transport and channel equations remain on the
same code paths. Different hydraulic states can change the inputs they
receive. The downstream calculation here is water-only. Keep requested
channel exchanges fixed and route all tributaries at n = 0.040 with
the [600 s MC4 replay](../mc4/README.md).

### Parameters

The 601 hillslope management files contain **zero** records marked
`routing_coefficients` or `routing_coefficients_v1`. The five
additional input values in openWEPP's management parser have no
directly supplied equivalents. Forest random roughness, canopy cover
and rill width are not measurements of isolated obstacle packing.

| Quantity | Input in the experiment |
|---|---|
| Slope, LAI, plant height | Each OFE's S7 state at its daily hydraulic solve |
| Skin coefficient k₀ | 500 |
| Form drag coefficient | 1 |
| Isolated element height | 0.06 m |
| Roughness concentration | 0.10, 0.20 or 0.60 of area |
| Vegetation drag coefficient | 1 |
| Intensity in the skin term | S7 local liquid source rate in m/s during the wave advance |

The center values come from separate validation examples in Table 1 of
[Papanicolaou et al. (2018)](https://doi.org/10.1002/2017WR021109).
Check the equation and table in the local reference
`/workdir/openWEPP/references/copyrighted/Papanicolaou2018.pdf`.
The form equation discussion covers packing from 10% to 100%.
Combining the examples and testing a denser 60% surface are diagnostic
choices. Directly using the forest crop's canopy height and LAI also
requires scrutiny for an understory flow problem. Effective liquid
includes melt and throughfall when present. It is only a proxy for
raindrop impact. The experiment cannot identify site values or bound
all possible settings of these terms.

### Numerical coupling

The [extractor](extract.py) reads `friction.rs` and the
`CellParameters` methods through `LocalHydraulics` from
`crates/openwepp-hillslope-orchestrator/src/ofe_routing/` at
`ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`. The same files in
the local openWEPP checkout at `6a5da664` have identical bytes.
The imported gravity and kinematic viscosity are 9.81 m/s² and
1.14 × 10⁻⁶ m²/s. The control retains Forest's 9.807 m/s².
Use the arithmetic mean of a strip's mobile depth immediately before
and after the local source update to evaluate the variable coefficient.
Multiply by S7's exact mean of h³ᐟ² over that update. This freezes α
within one accepted substep. Keep S7's available-water bound, face
transfer, reporting clock and hourly soil updates.

The [adapter](adapter.rs) limits each step using an upper bound on
local celerity in the accessible depth range. For positive depth the
implicit derivative divided by velocity is

```text
(3f − h ∂f/∂h) / (2f + q ∂f/∂q).
```

Within each smooth branch all four terms satisfy
3f + h ∂f/∂h + 3q ∂f/∂q ≥ 0, and the denominator is positive.
Hence three times velocity bounds this derivative and the solver's
frozen-coefficient floor. Form drag alone gives a depth-independent
velocity ceiling since its resistance increases in proportion to
depth. Skin alone gives increasing velocity ceilings in each regime.
Use the smaller of the form ceiling and the larger applicable skin
ceiling at the upper depth, with openWEPP's 0.9 Courant target.
Check the returned celerity against actual step and spacing at every
evaluation. These bounds on smooth branches do not resolve jumps at
a regime change.

### Startup and discontinuity checks

Use each strip's prior local equilibrium discharge as the initial
estimate, resetting at each new OFE workspace. Five of six initial
pilot hills had at least one failed child. H195 at 10% packing,
slope 0.3260345757, LAI 11.87484455 and canopy height 7.78919458 m,
reproduces the problem. At mobile depth 1.0760235743 × 10⁻⁷ m,
prior discharge 7.2852995582 × 10⁻¹⁰ m²/s and skin rain term
26.76822019, the eight allowed log-Newton iterations leave a residual
of about 1.60 × 10⁻¹⁷ m²/s. This fails the inherited convergence test.

Retry once using the imported routine's own cold start. Preserve both
tolerances and iteration limit and fail the branch on a second error.
The [bounded check](probe.rs) independently brackets the local root by
bisection between zero and the laminar skin-only discharge. It agrees
with the retry at 5.30839944 × 10⁻¹⁷ m²/s. [Check output](kernel-check.txt)
also shows a skin resistance jump from 0.527 to 0.142 immediately
above Re = 1000 for this rain term. The Froude ramp is continuous at
0.5. A retry resolves a numerical start problem. The jump and possible
dependence on the starting branch remain scientific and numerical
limitations. All nine imported resistance unit tests passed.

### Two discharges at one depth

On H1 OFE 2 use the January 1, 1997 control slope (0.09378848),
LAI (11.874845) and canopy height (7.7891946 m). Set mobile depth to
5 mm, concentration to 0.10 and the skin intensity to 20 mm/h. These
last three are test inputs. The same local equation admits two roots.

| Initial discharge (m²/s) | Converged discharge (m²/s) | Reynolds number |
|---:|---:|---:|
| Cold start | 0.000941649 | 826 |
| 0.001140 | 0.001403455 | 1,231 |

The difference is 49%. The [probe](probe.rs) brackets the positive
root on each side of the resistance jump and bisects to adjacent
floating-point values. Both Newton solutions agree with the respective
brackets to the solver tolerance. A smaller time step or tighter
residual alone cannot select a unique branch.

For [the area comparison](depths.csv), hold each center day's control
slope, LAI, height and reference α fixed. Evaluate the imported
equations at 20 mm/h, four prescribed depths and all three
concentrations. Use the cold start for the component values and
compare to a second start at the transition discharge. Report the
fraction of modeled hillslope area ending on different branches.
This measures sensitivity on fixed states. It does not estimate the
frequency of transitions during a flood.

### Shallow and deep flow respond differently

On the January 1 control states the area-weighted median S7 friction
factor is 31.82. Under the 20% treatment at 20 mm/h, the median ratio
of dynamic to original discharge at a **fixed depth** is 0.044 at
0.1 mm, 1.34 at 1 mm, 6.66 at 5 mm and 6.42 at 10 mm. Skin drag
dominates thin films. At 5 mm all three treatments conduct more water
than Forest at equal depth across the hillslope area. The median
vegetation term is of order 10⁻⁴⁶ for the simulated tall canopy.
This input mapping supplies virtually no vegetation resistance near
the ground. These probes say little about separately measured litter,
stems or understory vegetation.

At 5 mm the two initial guesses lead to different regimes over 5.27%,
6.94% and 12.38% of the January control area at 10%, 20% and 60%
concentration. Apparent velocity gains at fixed depth do not predict
the whole hydrograph. Mobile depths, local travel times and soil entry
also respond in the coupled runs.

## Sediment hold

The [H180 trace and independent check](h180.md) isolate numerical
cancellation in deposition during the 10% December 2005 branch.
A diagnostic regrouping completes that hill in a separate tree.
The original comparison excludes the incomplete case.

## Manual reproduction

Run on Linux from the repository root, with a local openWEPP repository
containing the pinned revision. The [calibration capture](../design.md#reproduction)
includes the complete S7 inputs, controls, continuous gauge data and
the MC4 study. The [runner](run.py) exits with an error after processing
all hills if any child fails. Inspect the logs before using the
[measurement script](measure.py). It requires a complete control and
omits any treatment with a failed child for that entire event. The
offline report is written next to the results directory.

```bash
study=docs/work-packages/20261222_s8_blackwood/calibration
ed="$study/enhanced"
capture=/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration
work=$(mktemp -d)
root="$work/enhanced"
mkdir -p "$root/tree" "$work/results"
ln -s "$capture/final" "$work/final"
p=.venv/bin/python
git archive 260dc20c | tar xf - -C "$root/tree"
"$p" -B "$ed/patch.py" /workdir/openWEPP "$root/tree"
(cd "$root/tree" && cargo build --locked --release)
cp "$root/tree/target/release/wepp-forest-rs" "$root/probe"
cp "$ed/probe.rs" "$root/tree/src/continuous/"
rustc --edition=2024 -O "$root/tree/src/continuous/probe.rs" -o "$work/curve"
"$work/curve"
rustc --edition=2024 --test "$root/tree/src/continuous/friction.rs" -o "$work/tests"
"$work/tests"
"$p" -B "$ed/run.py" "$work" --workers 18
```

After reviewing any failed branches, summarize the complete comparisons.

```bash
"$p" -B "$ed/measure.py" "$capture" "$root" "$work/results"
"$p" -B "$ed/report.py" "$capture" "$root" "$work/results"
"$p" -B "$ed/curves.py" "$root" "$work/curve" "$work/results"
```
