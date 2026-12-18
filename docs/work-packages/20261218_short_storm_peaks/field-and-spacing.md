# Short-storm channel spacing and measured plot runoff

18 December 2026 · [Package](package.md) · [Run the diagnostic](../../short-storms.md) · [Daily extremes and period totals](spacing-balances.csv)

Use **10 s for short-storm comparisons** and check the cell limit on
the intended reaches. Keep production at 600 s. The connected tests
show that a smaller time step can make the cell limit more important.
On wet plots, finer export improved the magnitude and distribution of
runoff. Peak timing depended strongly on how long the crest persisted.

The model revision was 52313835a679d771accaf5dee5877b4519953d2b.
The diagnostic changes are in 71f2fe0abff138d949322fe4933305e9b92b51ca.
The production executable retained the [previous digest](package.md#verification).
The model and observer are unchanged between these revisions.
This tests the Rust routing decision on the same inputs, with no native
Forest substitution or new coefficient fitting to outlet results.

## Hold the clock and arrivals fixed

Replay the full 365 days of the [Grand Lake setup](package.md#connected-grand-lake).
In each pair change only the MC4 limit from 101 to 202 cells. The solver
still chooses the number from travel time and applies its coefficient
constraint when the limit binds. A doubled limit gives no assurance that
the solver reached the ideal count. Both runs start cold and regenerate
passes. The decoded arrivals match byte for byte within every pair.

The reach is 894 m unless stated otherwise. The single pulses supply
20 mm in 120 s. The two pulses each deliver 10 mm in 60 s, starting at
60 and 1620 s. The longer reach changes only the length entry on the
slope file for the 540 s case. This is a sensitivity test with synthetic
rain and geometry. Times are seconds since midnight on the peak day.

| Case | Step s | Day | 101 cells max, m³/s | 202 cells max, m³/s | Peak time (s), 101 cells max | Peak time (s), 202 cells max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Start 420 s | 10 | 1 | 0.7387767 | 0.7387767 | 1130 | 1130 |
| Start 480 s | 10 | 1 | 0.7388467 | 0.7388467 | 1190 | 1190 |
| Start 540 s | 10 | 1 | 0.7389175 | 0.7389175 | 1250 | 1250 |
| Start 86280 s | 10 | 2 | 0.7213453 | 0.7213451 | 590 | 590 |
| Two pulses | 10 | 1 | 0.2569925 | 0.2569925 | 2450 | 2450 |
| Reach 1788 m | 10 | 1 | 0.6931881 | 0.6948884 | 1830 | 1830 |
| Two pulses | 5 | 1 | 0.2495337 | 0.2575296 | 2460 | 2455 |

The 5 s two-pulse peak rose 3.20% with the higher limit, to within
0.21% of the 10 s result. The longer reach gained 0.25% at 10 s.
Even with an unchanged flood crest, slow flow can change. In the 540 s
case the day 263 peak rose from 0.001195230 to 0.001218652 m³/s.
The [recession reset](package.md#connected-grand-lake) persisted at both
limits. The 480 s start closed day one at 1.832375 m³ instead of
0.717416 m³ at the adjacent starts. The extra water emerged on day two.
Changing the cap alone cannot resolve this sensitivity.

The [ledger](spacing-balances.csv) gives the day of largest absolute
change for each quantity and pair, its signed change and both period
totals. For peak discharge the period columns give maxima. Storage
change starts at zero opening stock. Peak, volume, net loss and signed
balance use REAL Parquet values summed or compared in binary64.
Storage uses the observer and class budgets use the bed ledger.
Labels end in the step in seconds.

- The largest daily volume change was on day 4 of the two pulses at
  10 s, from 187.696030 to 187.599243 m³. Year export changed from
  3251.575239 to 3251.575212 m³. No pair changed daily net loss.
  Absolute daily water residuals were below 0.000046 m³.
- The largest sediment change was on day one of the longer reach,
  from 645.781545 to 645.846556 kg, also the annual totals to that
  precision. For the 5 s two-pulse year the extra 0.027459 kg follows
  from 0.010222 kg more release, 0.017901 kg less deposition and
  0.000664 kg less fresh detachment.
- Across all pairs the seven hill tables matched byte for byte across
  the three builds. Maximum ten-minute delivery differences were below
  4 × 10⁻¹³ m³ and 5.7 × 10⁻¹⁴ kg per class. Daily class arrivals
  agreed with the bed ledger within 4.6 × 10⁻¹³ kg. Class and source
  residuals were below 1.02 × 10⁻¹¹ kg. For the six cases with prior
  results the control and standard refined output trees matched the
  earlier runs byte for byte.

## Hold out the final increase in measured rainfall

Use the corrected November 2017 [USDA Walnut Gulch simulator data and protocol](https://agdatacommons.nal.usda.gov/articles/dataset/Rainfall_simulation_experiments_in_the_Southwestern_USA_using_the_Walnut_Gulch_Rainfall_Simulator/24852309).
The 2 m by 6.1 m plots have irregular measurements of runoff at a flume
and tracer velocities. The measured mean velocity uses the final 3.2 m.
There is no downstream channel gauge in this experiment.

Group WET records by site, condition, plot and calendar date. Of 272
groups, 118 at 18 sites supplied a final positive increase followed by
shutoff, a sampled rise and recession, and valid antecedent measurements.
The first exclusion reason was missing prior velocity in 82, nonzero or
unknown run-on in 55, inadequate rise or recession in nine, clock or
forcing problems in four and invalid prior flow in four. Some plots
were remeasured. Final rainfall segments lasted 360–1200 s, median
660 s. Only two records had even one gap of 10 s or less after the rise.

**Prediction.** Take the last positive mean tracer velocity and
concurrent runoff on the immediately preceding rain plateau. Assume
steady uniform excess equal to that runoff rate r in m/s. Hold intake
capacity at the difference between rain and runoff. For discharge per
unit width q = α h³ᐟ² = r x, speed is α²ᐟ³ (r x)¹ᐟ³. Integrate the
reciprocal over x from 2.9 to 6.1 m and equate the time to 3.2 m divided
by the measured velocity. This determines α independently of the
held-out response. Initialize each strip from its right-face flow.
Assume filled depressions, zero suction and drainage equal to capacity.
Apply the recorded final rain and then zero rain to the production
[32-strip wave](../../../src/continuous/wave.rs) in a scratch build.
Check opening water plus rainfall against intake, runoff and closing
water. This is a conditional wet-plot prediction. It omits the earlier
soil history and uses an estimated initial state.

**Scoring.** Treat a changed rain row as effective at that timestamp.
Start bins at the final increase and clip the last one to the record.
Both exports integrate the same accepted wave flux. Reaverage those
bin means over the actual intervals between samples. Estimate observed
interval means by trapezoids. Pick the earliest maximum interval and
use its right edge. Compute the runoff centroid with interval midpoints
weighted by depth. The profile error weights absolute rate errors by
interval length. Each record contributes once to the medians below.

| Median error across records | 600 s | 10 s |
| --- | ---: | ---: |
| Signed peak, model minus observed, mm/h | −5.37 | −0.60 |
| Absolute peak, mm/h | 7.03 | 6.21 |
| Profile mean absolute error, mm/h | 18.60 | 7.67 |
| Absolute centroid time, s | 19.76 | 9.70 |
| Absolute first peak time, s | 180 | 420 |
| Absolute first peak time after rounding, s | 180 | 360 |
| Absolute depth, mm | 1.417 | 1.417 |

Peak magnitude improved in 76 of 118 records. The largest 10 s miss
was YG2, natural plot 5, 20 June 2011. At minute 58 runoff was 84 mm/h
under 158 mm/h rain. Runoff had already risen to 109 by minute 60.5
before the increase to 170 at minute 66. Constant intake missed this
evolution. The observed peak was 166 mm/h versus 93.25 at 600 s and
96.36 at 10 s.

**Timing limitation.** In 88 records multiple measured intervals shared
the maximum. The 600 s export often assigns one rate to several intervals.
The 10 s prediction peaked at shutoff in 117 records, versus ten observed
first peaks there. Rounding modeled means to the nearest 0.5 mm/h
(the increment of trapezoids from whole mm/h samples) reduced this
count to 69. For K2, natural plot 1, 7 August 2007, the first observed
peak ended at 120 s versus 900 s and 1200 s at the two resolutions.
A separate look at the 30 records with a unique measured crest gave
median absolute timing errors of 292.5 and 180 s. This subset and the
centroid are secondary checks. They cannot establish ten-second accuracy.

## Replay

Run from the repository root with Cargo, rustc, curl, tar, Python 3.10+
and NumPy, pandas and PyArrow. The seven connected comparisons are manual.
Use a fresh directory. The scripts leave downloaded observations and
individual scores there.

```bash
set -euo pipefail
q=docs/work-packages/20261218_short_storm_peaks
py=../wepppy/.venv/bin/python
mkdir -p target
s=$(mktemp -d "$PWD/target/spacing.XXXXXXXX")
curl -fsSL https://ndownloader.figshare.com/files/43727238 -o "$s/43727238.csv"
"$py" -B "$q/test_plots.py"
"$py" -B "$q/plots.py" "$s/43727238.csv" "$s/plots.csv"
"$py" -B "$q/spacing.py" "$s"
"$py" -B "$q/spacing.py" "$s" --audit-only
```

[Plot scoring](plots.py) checks the file digest and compiles a [probe](plot.rs)
beside temporary copies of the production sources. [Spacing replay](spacing.py)
writes balances.csv and per-case results with the build keys in run.txt.
The [workspace checks](package.md#verification) passed with 572 Rust tests,
four ignored and 45 Python tool tests. Three additional plot tests passed.
The original 600 and 10 s step audit reproduced changes.csv byte for byte.
The large peakflow campaigns were excluded.

**Next action.** Obtain matched high-frequency rain and discharge on a
mapped watershed with surveyed reaches, synchronized clocks, management
and enough history to initialize soil and channel storage. Reserve events
with distinct crests as well as sustained plateaus. Compare at the gauge
sampling intervals and trace the recession reset on the measured geometry
before proposing any change to production routing.
