# Does a persistent surface improve snow depth at Blackwood?

25 December 2026 · Forest `f0766a25` with scratch compaction · CLIGEN `b63800b` · Water years 1983–2025

[Interactive storms and full histories](surface.html) · [Previous experiment at measured SWE](../mixing/README.md) · [Blackwood work package](../package.md)

**Keep the one-layer control. Investigate the dry-spell water loss next.**
Keeping a surface parcel improved modeled depth changes through storms.
It left the error in daily depth practically unchanged. An additional
burial term made depth worse with Harder–Pomeroy (H–P). Neither treatment
changed hourly snow water equivalent (SWE), melt or liquid release.

## What changed after removing the station resets?

Use the same [673 sequences](events.csv) as the earlier diagnostic.
Select dates with the measurements, then read predictions directly
from uninterrupted 1980–2025 station runs. Each sequence begins with
one or more accumulation days followed by one or more dry days.
Opening means the preceding day's closing stocks. The observations
never initialize or update the continuous calculations.

| Depth MAE, cm | One layer | Strain transfer | Additional burial | Strain minus one, 95% interval |
|---|---:|---:|---:|---:|
| Change during accumulation | 12.27 | 11.36 | 12.46 | −0.91 [−1.31, −0.53] |
| Change during dry spell | 9.55 | 8.92 | 9.72 | −0.63 [−0.84, −0.41] |
| Net change over sequence | 11.88 | 11.32 | 12.22 | −0.55 [−0.83, −0.27] |
| Last dry day depth | 42.83 | 43.00 | 43.75 | +0.17 [−0.17, +0.54] |

Depth change subtracts each series' own opening depth. Closing error
also includes the entire preceding winter. The strain treatment
improved 359 net changes and worsened 314. It improved only 317 closing
depths and worsened 356. Changes in absolute error are paired before
rounding. The small improvement in net change also appears in the 85
sequences where every gain day had maximum temperature ≤ 0 °C and
SWE gain within gauge precipitation. Net change MAE fell from 7.31
to 6.80 cm while closing MAE went from 34.61 to 35.02 cm.

[Paired contrasts](contrasts.csv) include all four stations and each
temperature and gauge screen. Each sequence counts once. Draw 23
complete water years with replacement 10,000 times, keeping all sites
and treatments paired, seed 20261225. Report the 2.5 and 97.5 percentiles
of the pooled difference for nonempty draws. The screens alter which
storms enter the sample. These intervals describe sampling variability
and omit observational and structural uncertainty.

### Where the earlier benefit went

In the [matched study](../mixing/README.md), holding the measured opening
depth and daily water trajectory fixed reduced closing MAE by 4.53 cm
when fresh snow stayed separate. That result used a new base at every
sequence and no transfer into it. Three offline controls in
[contrast.py](contrast.py) start with the **simulated** one-layer opening
pack and put all of it into the base. They hold the original modeled
hourly snowfall, melt and one-layer ice temperature fixed.

| Treatment during the selected sequence | Closing MAE (cm) | Net change MAE (cm) |
|---|---:|---:|
| Reconstructed one layer | 42.83 | 11.88 |
| Fresh snow isolated throughout | 41.88 | 10.79 |
| Transfer with strain | 42.75 | 11.55 |
| Transfer with strain and burial | 43.42 | 12.31 |

Even perfect separation during the known sequence recovers only
0.95 cm of closing MAE with the model's own opening state and water
trajectory. Strain transfer gives back most of that gain. In the
continuous runs, the surface also contained older snow when the next
storm arrived. Median opening surface shares were 28.6% under strain
and 4.6% with additional burial. These diagnostics change several
conditions relative to the measured experiment. They cannot attribute
the entire difference to any one of them. The event boundaries use
observations and would be unavailable to an operational rule.

### The larger discrepancy is the water trajectory

[Stage averages](budget.csv) for the same sequences. The modeled SWE
changes are identical across the three treatments.

| Stage | Observed SWE (mm) | Modeled SWE (mm) | Observed depth (cm) | Strain depth (cm) |
|---|---:|---:|---:|---:|
| Accumulation change | +39.79 | +45.07 | +17.61 | +25.48 |
| Dry change | −11.65 | −22.31 | −11.70 | −19.14 |
| Net change | +28.14 | +22.76 | +5.91 | +6.34 |

The small net depth bias hides two opposing errors. For opening and
closing masses S₀ and S₁ and depths D₀ and D₁, split depth change into
(S₁ − S₀) D₀/S₀ from mass at opening density and S₁(D₁/S₁ − D₀/S₀)
from changing specific volume. Average the terms over individual spells.
The dry depth loss of 19.14 cm under strain comprises 8.70 cm from
mass loss and 10.44 cm from density change. The observed counterparts
are 3.04 and 8.66 cm. This is an accounting identity. The mass term
depends on the starting density and the residual includes sensor error.

[Dry spell checks](dry.csv) give a mean SWE change error of −10.66 mm
[−13.88, −7.86]. The median is −3.29 mm. The model lost more water than
observed in 387 spells and matched the measured change in 220. All four
stations have negative mean errors. In the 360 spells starting at or
below observed SWE, mean error is still −9.42 mm [−12.20, −6.68].
Excess starting mass alone cannot account for the loss. The 85 cold,
gauge-consistent sequences have mean error −6.44 mm but median zero.
Within that subset the 52 starting at or below observed SWE give
−2.70 mm [−8.23, +3.06]. The strongest claim applies to the full sample.

At Palisades on April 6, 2025, measured depth was 2.261 m and simulated
depths were 2.233, 2.247 and 2.279 m respectively. Yet all had only
691.17 mm SWE against 1,092.20 mm observed. This example opens the
report because the depth agreement conceals a large water deficit.

## Whole winters

[Daily depth MAE](depth.csv) pools 32,684 available readings, including
zeros. Use 24 water years with measured depth for the paired bootstrap.
The two variants of the air input are smoothed daily and embedded
bounded hourly temperature. The hourly H–P offset is 0 °C and legacy RST
is −1.5 °C. Distributed hydrology is primary throughout.

| Forcing | One layer (m) | Strain (m) | Burial (m) | Strain minus one (mm) |
|---|---:|---:|---:|---:|
| H–P daily | 0.24033 | 0.24016 | 0.24545 | −0.17 [−1.92, +1.44] |
| H–P embedded | 0.24895 | 0.24855 | 0.25428 | −0.40 [−2.20, +1.25] |
| RST daily | 0.27689 | 0.27444 | 0.27282 | −2.45 [−3.03, −1.84] |
| RST embedded | 0.26537 | 0.26306 | 0.26168 | −2.32 [−2.83, −1.77] |

The earlier study averaged station MAEs equally. With that weighting
H–P daily gives 0.2409, 0.2407 and 0.2460 m. The [seasonal table](seasonal.csv)
shows the offset across months. Under strain, mean station MAE increased
from 0.394 to 0.408 m in January and decreased from 0.559 to 0.549 m
in March and 0.550 to 0.543 m in April. Mean station median April
density error remained near −129 kg/m³. At observed SWE, depth MAE
on shared snow days remained around 0.377 m. This calculation divides
observed SWE by modeled density without rerunning the pack.

[Full annual totals](annual.csv) include 62,824 paired SWE days for each
forcing and treatment. RST daily underestimated SWE by 143.16 mm on
average. H–P daily mean bias was +15.93 mm and MAE 99.37 mm. A smaller
RST depth error with burial cannot establish improved mass storage.

## Hourly experiment

Start from the [load study](../load/README.md) at `7fae5eef`. Use the
same four level one-OFE decks, gridMET precipitation ×1.20, H4, S12
settings, fresh snow density 100 kg/m³, immediate drainage, original
daily melt gate and one diagnostic bulk temperature. No parameters
were estimated. The pinned openWEPP `9a640496` routine
`hydrology/09_snow_density.rs` includes a larger multilayer design.
The [two-fraction operator](surface.rs) is an experimental simplification.

Keep two dimensionless fractions of the authoritative ice mass and
volume in the base. Let B and U be opening base and surface mass
per area (kg/m²), F incoming snow (kg/m²) and g = 9.80665 m/s².
Use the [same analytic hour](../load/creep.rs) at midpoint stresses
g(B/2 + U) and gU/2 in Pa. Both parcels use the same opening bulk
temperature. The pack depth feeds back into the next thermal step.

- **One layer** uses the original bulk stress g(B + U)/2.
- **Strain** retains a fraction q = h′/h of the old surface, where
  h and h′ are its thickness before and after compaction. This equals
  exp(−ε) for compressive log strain ε = log(h/h′).
- **Burial** multiplies q by U/(U + F) when snow arrives. This displaces
  old surface material in proportion to the incoming share of surface
  mass. Both transfer rules are hypotheses. Neither is implied by
  the viscosity law.

Move (1 − q)U and (1 − q)h′ to the base, preserving the compacted
volume and mass. Add fresh snow to the surface. Preserve Forest's
opening-ice melt limit and the previous proportional geometry update.
Proportional removal leaves both fractions unchanged. Clear both
fractions on exhaustion. First snowfall on bare ground is all surface.
There is no storm detector or new density or temperature cutoff.
Under immediate drainage the snow water balance is opening ice plus
precipitation minus released water equals closing ice. No energy credit
is given to diagnostic ice temperature.

### Verification and cost

- All 96 histories ran three times with rotating treatment order.
  The rebuilt 32 one-layer controls match archived HBP and WAT
  byte for byte. The [64 instrumented candidate runs](audit.csv)
  match the uninterrupted runs after 616,748 winter midnight restores,
  including 58,724 with pending precipitation tails.
- Independently reconstruct parcel mass and volume in exponential
  density coordinates for 14,801,952 candidate hours. The maximum
  surface SWE residual was below 5.69 × 10⁻¹³ mm distributed and
  0.000028 mm standard. Total depth residuals were below 3.56 × 10⁻¹²
  and 0.00117 mm. Hourly water residuals were below 5.35 × 10⁻¹³ and
  0.000233 mm. Sensible heat residuals stayed below 2.80 × 10⁻⁹ and
  1.54 J/m². All 24,092 exhaustion hours cleared both fractions.
- [Daily closure](balance.csv) includes all five distributed checks
  per run. Hourly precipitation, rain, melt, liquid outflow, ice and
  pending-tail flags were identical between treatments within mode.
  [Paired maxima](pairs.csv) include dates, both values and sums of
  daily differences. Depth is in m, SWE and release in mm. Maximum
  differences across modes were below 0.023 mm for depth and 0.00562 mm
  for SWE. The largest one-layer versus strain depth gap in the full
  runs was 0.356 m at Palisades on March 31, 1982, before scoring.
- [CPU seconds](timing.csv) sum the median of three measurements for
  each of 16 histories per mode with 20 concurrent single-thread
  workers. Distributed totals were 134.41, 135.15 and 133.98 seconds.
  Standard totals were 24.25, 24.90 and 25.09 seconds. The full-run
  timings do not resolve a reliable speed advantage.

## Decision and next test

**Follow-up completed.** The [single-layer hourly analysis](../melt/README.md)
traces the same dry spells and tests a temperature-dependent melt calculation.
See the [hourly report](../melt/melt.html) for the observed and modeled changes.

Retain one layer as the experimental control. Hold both transfers.
Trace the largest dry SWE losses in the archived hourly records.
Separate incoming water and phase history from potential melt,
opening-ice limits and immediate release. Check the timing of SNOTEL
mass changes, station air and independent outflow evidence where
available. Gauge, pillow and depth footprints differ. SWE resolution
is 2.54 mm and depth resolution 2.54 cm. The study cannot distinguish
melt from all other causes of measured SWE change. Keep precipitation,
calibration, production physics and basin runs fixed pending review.

## Offline reproduction

Use the `stations` and `dir` paths from the [load study](../load/README.md#offline-reproduction).
The archive must contain the one-layer `creep` controls and audit
ledgers, plain or zstd. Keep the fresh build and outputs in scratch.

```sh
b=docs/work-packages/20261223_blackwood_snow
p="$b/surface"
work=$(mktemp -d)
sha256sum --quiet -c tests/fixtures/snow.sha256
sha256sum --quiet -c "$b/air/snapshot.sha256"
.venv/bin/python -B "$b/baseline.py"
rustc --edition=2024 --test "$p/checks.rs" -o "$work/checks"
"$work/checks"
.venv/bin/python -B "$p/build_surface.py" "$work"
.venv/bin/python -B "$p/run_surface.py" "$work" "$stations" "$dir"
.venv/bin/python -B "$p/run_surface.py" "$work" "$stations" "$dir" audit
.venv/bin/python -B "$p/measure_surface.py" "$work" "$stations" "$dir"
.venv/bin/python -B "$p/contrast.py" "$work" "$dir"
.venv/bin/python -B "$p/render_surface.py" "$work"
uv run --no-project --with playwright python -B "$p/browser.py"
```

The [builder](build_surface.py) modifies a pinned Git archive only.
The [runner](run_surface.py) verifies station deck identity and repeats.
The [measurement script](measure_surface.py) writes daily supporting
Parquet files in scratch. [Contrasts](contrast.py) reuse the frozen
sequence list. The [report](render_surface.py) embeds H–P daily series
rounded to five decimal places. Pass the served report URL to the
[browser test](browser.py) after the [site build](../../20261223_pages_viewer/package.md#local-verification).
