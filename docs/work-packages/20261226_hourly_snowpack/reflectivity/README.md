# Does aging add predictive value beyond a higher fixed albedo?

26 December 2026 · [Interactive report](radiation.html) · [N2 forcing](../n2/README.md) · [Package](../package.md)

**Keep the optional adjustment experimental.** Snowfall history helped
predict spring reflectivity at Col de Porte. Much of the improvement over
0.50 came from a higher mean. The same aging calculation left too much
absorbed energy over deep Swiss snow, even when it beat both fixed
controls. Keep the current reference for N3–N5. No production option,
new snow state or change to SWE, phase, drainage or routing was made.

## Observed pattern

[Elapsed-time groups and paired observations](age.csv) use all 18
Col de Porte winters. With positive observed depth, no precipitation
in the sample hour and incoming sunlight above 20 W/m², solar-weighted
albedo fell from 0.741 in the first 24 hours after recorded snowfall
to 0.619 at 3–7 days and 0.568 beyond two weeks. For 195 of 214
episodes with samples in both the first and 3–7 day groups, the later
value was lower. The average paired drop was 0.105.

Use the last positive snowfall hour within an uninterrupted observed
snow cover spell, restarting at gaps or absent depth. Pair groups after
the same snowfall hour. Each bin excludes its lower bound and includes
its upper bound. Weather, season, snowfall amount and survival of cover
can all affect these differences. The descriptive grouping informed
this study, so the later winters are a chronological check with prior
exposure to their aggregate pattern.

## Calculation

The isolated experiment updates one dimensionless freshness fraction f.
It consumes snowfall S in mm SWE at the beginning of an hour. For a
time constant τ in hours and refresh scale L in mm SWE, use

```text
fresh after snowfall = 1 − (1 − f) exp(−S / L)
next f               = fresh after snowfall × exp(−1 / τ)
mean f over the hour = fresh after snowfall × τ × (1 − exp(−1 / τ))
hourly albedo        = 0.50 + 0.30 × mean f
```

Use the exact mean for uniform irradiance through the hour. No refresh
threshold is necessary. Zero snowfall gives exponential decay, while
S = L restores about 63% of the remaining gap. Start aged at each
forcing gap. Continue through hours without observed snow. Only scoring
uses observed snow depth. Any future coupled test should clear the
state when **modeled** ice vanishes and check new arrivals on bare
ground. This offline calculation cannot establish that behavior.

Fix the proposed endpoints at 0.50 and 0.80. Estimate the two scales
using only archived snowfall and reflectivity from winters ending
1994–2002 at Col de Porte, 10,809 daylight hours. Minimize root mean
squared albedo error weighted by incident sunlight. The optimal fixed
control for this same objective is the training solar-weighted mean,
0.63408. Neither treatment uses SWE or drainage scores.

[Grid and refinements](search.csv) cover 6 hours to 60 days and
0.05–100 mm SWE. These broad exploratory ranges span subdaily to
multimonth fading and small snowfall to heavy accumulation. No physical
or parser limits are inferred. Search a 61 × 61 logarithmic grid then
three 21 × 21 grids within one preceding spacing of the best point on
each axis. The best pair moved from 176.18 h and 11.61 mm to **181.95 h
(7.58 days) and 12.06 mm**. Weighted RMSE changed from 0.092593 to
0.092580. The final solution is interior. Numerical refinement of this
grid establishes neither a global proof nor transferable coefficients.
The Python recurrence independently reproduces the Rust fitting loss.

## Transfer

[Comparisons by site, winter, precipitation and depth](comparison.csv) ·
[Paired year intervals](paired.csv)

Use observed incident sunlight for every treatment, separating albedo
from the N2 solar reconstruction. Score hours with measured depth
above zero, sunlight above 20 W/m² and reflectivity in [0, 1].
Use the archived hourly reflectivity at Col de Porte and the ratio
of paired mean reflected and incoming sunlight at Weissfluhjoch.
No parameters change after the first nine winters. The last three
columns show absorbed sunlight MAE in W/m².

| Evaluation | Hours | Observed albedo | Aging albedo | Fixed 0.50 | Fixed 0.634 | Aging |
|---|---:|---:|---:|---:|---:|---:|
| Col de Porte 2003–11, recorded phase | 10,751 | 0.659 | 0.624 | 36.25 | 19.38 | 17.83 |
| Same, December–February | 5,297 | 0.715 | 0.622 | 36.55 | 16.16 | 17.66 |
| Same, March–May | 4,621 | 0.618 | 0.620 | 36.74 | 22.85 | 18.61 |
| Col de Porte 2003–11, H–P | 10,751 | 0.659 | 0.628 | 36.25 | 19.38 | 17.94 |
| Weissfluhjoch 2000–17, H–P | 64,904 | 0.614 | 0.632 | 105.32 | 84.32 | 72.47 |
| Same, depth ≥10 cm | 46,637 | 0.776 | 0.654 | 98.71 | 54.27 | 46.32 |

* In the nine later French winters, aging beats 0.50 in all nine and
  the training constant in seven. The added MAE reduction against that
  constant is 1.55 W/m² (paired 95% interval 0.21–2.80). Bias increases
  from +5.30 to +7.45 W/m². With H–P the reduction is 1.43 W/m²
  (−0.01 to +2.75). Depth ≥10 cm also gives an interval crossing zero.
  Resample paired ending years 10,000 times with seed 20261226, pooling
  hourly errors. These intervals exclude sensor and phase uncertainty.
* Swiss precipitation is supplied as undercatch-corrected total.
  Apply [Forest H–P](../../../../src/continuous/phase.rs) at zero
  offset to wet hours using station air and RH-derived dew point.
  Repeat with French station temperatures and dew points to assess
  phase sensitivity. These diagnostic estimates omit production winter
  dispatch. Swiss phase and snowfall timing remain uncertain.
* The Swiss July–August screen includes 10,328 hours with weighted
  albedo 0.187. Positive automatic readings near 2 cm may include
  exposed ground. An all-season bias of −6.43 W/m² becomes **+43.53**
  for depth ≥10 cm and +44.62 at ≥30 cm. These are observation
  sensitivity checks only. The deeper sample improves over the
  training constant in all 18 Swiss years, yet December–February
  albedo averages 0.842, beyond the 0.80 endpoint.
* The `oracle_rmse` column gives the error of the best constant
  calculated directly on each evaluation sample. This retrospective
  benchmark would require knowing the answers. On Swiss snow ≥10 cm,
  it reaches 0.100 versus 0.152 for aging. A mismatch in mean
  reflectivity remains important even with a credible fading signal.

**Next decision.** Retain fixed 0.50 through generalization. If the
station and basin panels establish a persistent shortwave problem,
test the frozen aging calculation against both fixed controls in
coupled runs. Check mass, depth, melt timing and floods separately.
The current evidence does not justify exposing the fitted scales or
adding temperature dependence.

## Reproduction

Follow [N2 data and reproduction](../n2/README.md#data-and-reproduction)
first. The same terms and credits apply to adapted
[Col de Porte observations](https://doi.pangaea.de/10.1594/PANGAEA.774249)
(Morin et al., 2012, CC BY 3.0) and
[Weissfluhjoch measurements](https://doi.org/10.16904/1.7)
(WSL Institute for Snow and Avalanche Research SLF, 2017, ODbL and DbCL).
Forest `1d99fd99` supplies phase. The report uses the N2 fixed-albedo
histories with column `435a325b` for its separate SWE chart.

```sh
q="$n/reflectivity"
.venv/bin/python -B "$q/analyze.py" "$work"
.venv/bin/python -B "$q/report.py" "$work"
for f in age.csv comparison.csv paired.csv search.csv radiation.html
do
    cmp "$work/$f" "$q/$f"
done
```

[Standalone calculation](fit.rs) · [Scoring](analyze.py) · [Renderer](report.py).
Two local archive copies reproduced all four tables and the report
byte for byte. Analysis took about five seconds per copy. Keep it manual.
