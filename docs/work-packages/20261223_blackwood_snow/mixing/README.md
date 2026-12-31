# Blackwood fresh snow and uninterrupted settling

25 December 2026 · Forest `f0766a25` with experimental compaction archived at `7fae5eef` · CLIGEN `b63800b`

[Interactive storm comparison and CSV export](mixing.html) · [Full histories and viscosity law](../load/README.md) · [Blackwood work package](../package.md)

**Test a separate fresh surface in scratch before changing a settling
coefficient.** At measured water mass, the single layer gained too much
depth during storms and lost too little during subsequent dry weather.
Keeping the new snow above the old snow helped in 486 of 673 sequences
and hurt in 187. The benefit was much smaller when the temperature and
gauge both supported interpreting the SWE gain as snowfall. The data
support investigating the mechanism. They do not establish a new
fresh density, a wet-snow law or a correction to melt.

## What survived the dry spell?

Start both calculations at measured depth and snow water equivalent
(SWE) just before a run of accumulation days. Carry each calculation
through the immediately following run of dry days. Impose the same
observed daily SWE endpoints and estimated hourly loads. Compare depth
against independent subsequent depth readings. The linked sample covers
4,078 station-days across 23 water years, with one vote per sequence.

| Paired mean absolute error (cm) | One layer | Separate | Separate minus one, 95% interval |
|---|---:|---:|---:|
| Last accumulation day | 13.73 | 10.18 | −3.55 [−4.66, −2.57] |
| Depth change during the dry spell | 6.23 | 5.57 | −0.66 [−1.02, −0.36] |
| Last dry day | 14.68 | 10.15 | −4.53 [−5.69, −3.47] |

Most of the improvement is already present when accumulation ends.
Final mean signed error falls from +13.34 to +8.49 cm. Absolute errors
of increments and endpoints are different quantities and do not add.
The experiment uses measured SWE, so these are conditional errors.
It cannot establish a benefit to predicted SWE, melt, discharge or sediment.

| Last dry day | Sequences | One layer MAE (cm) | Separate MAE (cm) | Improved |
|---|---:|---:|---:|---:|
| Ward Creek #3 | 176 | 17.11 | 11.49 | 135 |
| Tahoe City Cross | 137 | 8.20 | 7.07 | 90 |
| Rubicon #2 | 167 | 8.81 | 6.88 | 100 |
| Palisades Tahoe | 193 | 22.15 | 13.95 | 161 |
| All accumulation days at maximum ≤ 0 °C | 140 | 10.49 | 7.15 | 97 |
| All daily gains within gauge precipitation | 415 | 9.29 | 7.42 | 272 |
| Both checks | 85 | 6.34 | 5.47 | 57 |

The last three rows overlap. In the 85 sequences satisfying both
checks, the difference at the end of accumulation was +0.02 cm
[−0.39, +0.35]. At the end of the dry spell it was −0.86 cm
[−1.49, −0.35]. The temperature and precipitation screens select a
different set of storms. They cannot tell how much liquid was present.

[Event records](events.csv) have opening, transition and closing values
in metres and mm SWE. [Paired contrasts](contrasts.csv) give cm, station
counts, water years and intervals for all filters. [Timing and removal
checks](assumptions.csv) move each day's entire gain to the first or
last hour, or distribute it evenly. The final MAE reduction remains
4.41–4.60 cm. Removing losses first from the upper parcel instead of
proportionally from both gives a 5.22 cm reduction. This sensitivity
alone is comparable to the benefit in the most restricted sample.

### Why the archived depth can look better

At Palisades on March 30–April 6, 2025, three accumulation days led to
five dry days. On April 6 the observed pack held 1,092.20 mm SWE at
2.261 m depth. The archived distributed run had 691.17 mm at 2.233 m.
A 401.03 mm water deficit coincided with only 2.8 cm of depth error.
Using the observed mass trajectory, closing depths were 3.047 m in one
layer and 2.500 m in two. This is a deliberately revealing example.
Two daily gains exceeded the gauge and one maximum exceeded freezing.
The report opens here and includes the full sample and counterexamples.

## Restart each day at the observed depth

The larger daily sample allows either kind of interval without requiring
the other. Negative changes mean shortening. Bias is the matched one-layer
change minus the observed change. All depths below are cm per day.

| Interval | Days | Observed | Archived | One layer | Separate | Bias [95% interval] |
|---|---:|---:|---:|---:|---:|---:|
| Accumulation | 3,967 | +8.78 | +12.69 | +16.20 | +15.28 | +7.41 [6.14, 8.73] |
| Cold and within gauge | 931 | +10.56 | +12.46 | +12.02 | +11.64 | +1.47 [0.43, 2.46] |
| Dry | 7,561 | −3.29 | −5.42 | −2.43 | −2.43 | +0.86 [0.70, 1.02] |
| March–April dry | 2,349 | −4.41 | −6.51 | −2.41 | −2.41 | +1.99 [1.58, 2.47] |
| Same, unchanged SWE | 779 | −4.44 | −6.45 | −0.85 | −0.85 | +3.60 [2.92, 4.29] |
| Same, also zero modeled melt | 279 | −4.74 | −6.39 | −1.34 | −1.34 | +3.40 [2.49, 4.19] |

The archive loses more depth than observed during dry spells. At
matched starting density and observed mass change, the error reverses.
A daily restart erases any earlier layering, so both dry trials agree.
Setting ice temperature to 0 °C in viscosity changes −0.85 to −1.06
cm/day for the unchanged-SWE spring group. That leaves most of the gap.

Across the same 383 multi-day dry spells entirely in March–April,
daily restart bias fell from +3.42 cm on day one to +1.88 cm on the
last day, a paired change of −1.54 [−2.19, −0.92] cm. For the 113 that
directly followed matched accumulation, the corresponding biases were
+5.04 and +2.47 cm. Start once at the **beginning of the dry spell**
and carry one-layer density instead, and the 383 spells finish +8.85
cm too deep on average. Some discrepancy persists beyond the first
day after precipitation. The archive has no colocated observations
of layer density, liquid water or ice temperature for these intervals.
A wet-snow mechanism remains unresolved.

[Daily evidence](days.csv) includes the archived depth budget and
matched alternatives. [By month](month.csv) and [by dry day in
March–April](day.csv) are descriptive, with changing samples.
[Spell endpoints](spells.csv) include the paired first and last
comparisons. These tables use cm, with changes per day for daily rows.
Columns `fixed` and `neutral` apply net mass change at the existing
density without and with compaction respectively. `warm` evaluates
viscosity at freezing. `early`, `late` and `even` change only the timing
of daily mass increments.

## Design and balances

Use the four level one-OFE plots and unmodified S12 settings of the
[load experiment](../load/README.md#offline-reproduction). The archived
runs cover 1980–2025, with scoring in water years 1983–2025. Positive
paired depth intervals start in water year 2003. Primary forcing uses
gridMET precipitation ×1.20, H4 humidity, smoothed daily air, hourly
Harder–Pomeroy at zero offset, immediate drainage and tracked bulk ice
temperature. Distributed is primary. Standard verifies the calculation
at its own precision. RST at −1.5 °C and embedded hourly temperatures
are checks on the sample and forcing. This study makes no changes to
the original inputs, executable or daily melt decision.

1. Read [station endpoints and QC](../snow/methods.md) on the original
   dates. Require positive depth and SWE at both ends, nonnegative
   gauge increment and positive simulated ice throughout. The primary
   sample has 14,910 such paired intervals. Classify an accumulation
   day when gauge precipitation, observed SWE change and simulated
   snowfall are all positive. A dry day has zero received precipitation
   in both gauge and model. Leave 3,382 other intervals unclassified.
   Keep the 141 dry days with reported SWE gains in the main sample.
   Start a new spell at a change of class, gap or water year.
2. Close the archive hour by hour. In mm water equivalent, opening ice
   plus precipitation equals closing ice plus outflow. Both liquid
   stocks are zero. In metres, opening depth minus mechanical shortening
   plus fresh volume gives the depth before melt. Multiply that depth
   by melted ice divided by opening ice plus new snow to obtain melt
   shortening, zero if bare. On accumulation days average daily depth
   addition, settling loss and melt shortening are 23.24, 9.94 and
   0.61 cm. They explain the archived +12.69 cm/day.
3. In the depth trials take each observed net accumulation as new
   snow. Allocate it by the modeled hourly snowfall fractions, with
   fresh volume equal to mass per area divided by 100 kg/m³. On dry
   days distribute net SWE change uniformly over 24 hours at unchanged
   parcel densities. Scale both masses in proportion to current mass.
   This enforces the daily endpoints without inferring an hourly water
   or energy flux. No observed temperatures or depth updates drive
   later states within a linked sequence.
4. Apply the [archived analytic hour](../load/creep.rs) before adding
   or removing mass. For density ρ in kg/m³, opening modeled ice
   temperature T in °C and midpoint overburden stress σ in Pa, use
   the liquid-free form of the earlier viscosity calculation.

   ```text
   ρ′ = ρ + log1p(0.023 × 250 × σ × 3600 / 7622370 × exp(0.1 T − 0.023 ρ)) / 0.023
   ```

   For old and new masses per area B and N in kg/m², a single layer
   uses σ = g(B + N)/2. Separate layers use g(B/2 + N) below and gN/2
   above, with g = 9.80665 m/s². Their mass-weighted stress is identical
   to the single-layer value. Add new snow volume to the upper layer.
   Both layers use the same archived bulk temperature. The viscosity
   depends nonlinearly on density, so the low-density surface can
   settle quickly even at low stress. No additional temperature state,
   fitted coefficient or switching density enters this test.
5. Resample 23 whole water years together across stations and treatments
   10,000 times with seed 20261225. Pool valid rows per draw and use the
   2.5th and 97.5th percentiles, skipping draws with no applicable rows.
   These intervals describe variation among sampled winters. They omit
   structural error, gauge bias and spatial mismatch. Depth resolution
   is 2.54 cm and SWE resolution is 2.54 mm. Treat sub-tick average
   differences cautiously.

### Sensitivity and independent checks

- Gauge and pillow footprints differ. Of the accumulation intervals,
  1,161 have SWE gain above gauge precipitation and +13.16 cm/day
  matched bias, against +5.04 for the others. Rain retained by snow,
  wind transport, mixed precipitation and measurement edits could
  affect these groups. No conversion from net SWE gain to snowfall
  is uniquely supported. Requiring V flags at both endpoints for
  precipitation, SWE and depth gives +6.85 cm/day on 808 accumulation
  days and +1.45 on 526 spring dry days.
- Pair the model date with the previous or next station interval.
  Accumulation bias is +7.49 or +8.34 cm/day and spring dry bias is
  +2.01 or +1.46. Embedded H–P gives +7.46 and +1.98. Daily-air RST
  gives +6.13 and +2.44 on only 2,400 and 1,864 days. These selections
  change which intervals qualify. They cannot rank phase rules.
- [Archive checks and uncompressed ledger hashes](archive.csv) cover
  32 histories and 7,400,976 hours. Maximum hourly water residuals
  are below 5.35 × 10⁻¹³ mm distributed and 0.000233 mm standard.
  Depth residuals are below 2.67 × 10⁻¹² and 0.00115 mm. Distributed
  daily closing depth and SWE match the existing HBP and WAT extracts
  at their reported precision.
- [Paired verification](paired.csv) found identical qualifying dates
  across modes in every case. Maximum absolute differences were below
  0.00402 mm for archived daily depth change, 0.00032 mm for matched
  daily changes and 0.00027 mm for linked H–P depths. The
  [independent volume calculation](check_mixing.py) uses scalar
  exponential coordinates and separate parcel volumes. Across all
  linked days it reproduced imposed mass within 1.37 × 10⁻¹¹ mm and
  the vectorized depths within 2.14 × 10⁻¹⁴ m.

## Recommended next test

The [subsequent continuous runs](../surface/README.md) completed this
test with the model's own water balance. [Compare the same sequences](../surface/surface.html)
without observed resets. The original proposal follows.

Compare one layer with one persistent fresh surface in a continuous
hourly **station-only** scratch replay. Keep one ice temperature and the
same analytic viscosity. Define conservative transfer from surface to
older snow without a storm-end switch or density threshold. Use the
model's own hourly snowfall and loss fluxes, with no station resets.
Check bare-pack recovery, midnight carries, parcel water and volume,
SWE and depth separately, and cost. Keep the cold, gauge-consistent
subset and the cases that got worse visible. Seek independent fresh
density and wetness observations before interpreting the remaining
spring signal. Hold adoption, changes to melt, basin runs, precipitation
adjustment and refitting for operator review.

## Offline reproduction

Use the existing `dir` from the [load workflow](../load/README.md#offline-reproduction)
with its daily Parquet files and `creep` audit ledgers. Both uncompressed
and zstd ledgers are supported. No model invocation is needed with those
files present. Use the repository Python environment.

```sh
b=docs/work-packages/20261223_blackwood_snow
j="$b/mixing"
out=$(mktemp -d)
sha256sum --quiet -c tests/fixtures/snow.sha256
sha256sum --quiet -c "$b/air/snapshot.sha256"
.venv/bin/python -B "$b/baseline.py"
.venv/bin/python -B "$j/mixing.py" "$dir" "$out"
.venv/bin/python -B "$j/check_mixing.py" "$dir" "$out"
.venv/bin/python -B "$j/summarize.py" "$out"
.venv/bin/python -B "$j/render_mixing.py" "$out"
uv run --no-project --with playwright python -B "$j/browser.py"
```

[Analysis](mixing.py) writes `pairs.parquet` in scratch with station,
date, daily operands in m and mm SWE, and linked histories. The
[summary](summarize.py) and [renderer](render_mixing.py) regenerate
the evidence here. The report embeds the daily event values to eight
decimal places. Pass the [browser test](browser.py) the served report
URL as a second target after the [Pages build](../../20261223_pages_viewer/package.md#local-verification).
