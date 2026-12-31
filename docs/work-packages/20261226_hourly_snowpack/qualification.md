# Does the same snowpack work across sites and watersheds?

26 December 2026 · [Implementation package](package.md) · [Frozen controls](controls.md)

**Hold additional physics until both panels have results.** Freeze
the candidate before evaluating transfer. A strong Col de Porte result
or better local fit alone cannot answer how generally it works.

## Common comparison

Keep the weather, terrain, cover, initial conditions, management, soil,
routing and precipitation scaling of each control. Do not transfer the
Blackwood precipitation multiplier or hydrologic calibration to another
location. Hold the four candidate controls at the [reference values](controls.md).
Run smoothed daily air for matched daily files. Keep embedded hourly
air as a separate forcing comparison. Start each stateful run from
the beginning, retaining spin-up. No site-specific snow fitting during
this evaluation.

| Comparison | Phase | Pack | Purpose |
|---|---|---|---|
| Baseline | Local legacy RST | Legacy | Preserve the established local control |
| Phase only | H–P, zero offset | Legacy | Measure the phase effect |
| Pack only | Same local RST | Single layer | Measure the pack effect at fixed phase |
| Candidate | H–P, zero offset | Single layer | Measure both changes and their interaction |

Use distributed hydrology as primary, standard for paired verification.
Keep archived historical model results under their own settings and
revisions. Include a current legacy run for matched attribution where
temperature defaults, pass generation or forcing differ historically.
Compare the pack effect under both phase rules. Check actual hourly
arrival and phase totals separately because surviving snow can change
winter dispatch. Use archived outputs first where inputs and histories
match exactly. Generate fresh passes for changed settings.

Before running, publish the site and basin roster, input hashes, model
revision, observation masks, spin-up and evaluation dates, station day
conventions, missing-data rules and metrics. Preserve the first results
before any subsequent sensitivity analysis. The broader sites have
historical model studies. Keep their results separate from the four
development sites and disclose any prior use during model design.

## Evaluation freeze

Set before scoring N4 or N5 on 26 December 2026. Use Forest `3fe2067c`
and the four comparisons above with [these settings](controls.md#run-file-contract).
The independent reflectivity fit supplies no inputs. Preserve every
site and failed comparison in the record. Do not select years by model
performance.

* At the four development sites repeat the [station plots and masks](../20261223_blackwood_snow/air/README.md)
  with [frozen inputs](../20261223_blackwood_snow/air/snapshot.sha256).
  Run 1980–2025. Score WY 1983–2025. Use smoothed v2 as primary and
  v3 as a paired sensitivity. Retain the local RST of −1.5 °C and
  original daily precipitation. Keep calibrated basin forcing separate.
* At the five expansion sites use the [pinned inputs](../../../tests/fixtures/snow.sha256)
  and [observation inventory](stations.csv). Run the complete local
  histories, starting in 1986 for Snowbird and Mica Creek, 1980 for
  the other three, through 2024. As for the development sites, leave
  out the first two calendar years and the following January–September.
  Score from WY 1989 or 1983 through WY 2024 where observed. Use the
  original station RST or the Forest default if omitted. Preserve local
  vegetation and frost. Keep the unadjusted Snowbird weather.
* Use same-date closing stocks, zero values and provider-edited values.
  Report flags. Exclude missing observations separately per quantity.
  Use the same eligible dates for all treatments and show sensitivity
  to shifting observations one day each way. For annual timing require
  a complete observed SWE year. Report partial years for daily errors
  separately. Use the first annual maximum and first subsequent zero.
  Exclude all-zero years from timing. Report years with no observed
  zero as censored. Use errors in mm SWE, m depth and days. Average
  daily absolute errors within water year, then average years within
  site and give each site equal weight. Report daily SWE MAE first,
  retaining the diagnostics below. Resample whole paired water years
  within station 10,000 times with seed 20261226 for percentile
  intervals. Report the two forcing groups separately.
* For N5 retain the two specified watershed controls, scoring periods
  and metrics below. Recheck raw and staged input digests and publish
  exact eligible date lists and exclusion counts for each panel before
  inspecting its scores. Preserve the original masks and explain
  deviations if unavailable records or an invalid deck require changes.

## Station panel

Retain the four [Blackwood-area station plots](../20261223_blackwood_snow/air/README.md)
at Ward Creek #3, Tahoe City Cross, Rubicon #2 and Palisades Tahoe.
Add the five [NRCS SNOTEL fixtures](../../../tests/fixtures/snotel_observed/README.md)
below. These nine locations are the starting panel. Expand geographic
coverage where snow climate, forest exposure or elevation is poorly
represented. Keep distinct weather products visible in every comparison.

| Additional station | Station ID | SWE days | Depth days | Reported density days | Water years with a positive pair |
|---|---|---:|---:|---:|---:|
| Mica Creek, Idaho | 623:ID:SNTL | 6,352 | 4,408 | 2,540 | 23 |
| Paradise, Washington | 679:WA:SNTL | 10,289 | 3,564 | 3,170 | 19 |
| CSS Lab, California | 428:CA:SNTL | 7,047 | 3,934 | 1,744 | 20 |
| Snowbird, Utah | 766:UT:SNTL | 6,470 | 4,803 | 2,754 | 22 |
| Niwot, Colorado | 663:CO:SNTL | 10,421 | 5,943 | 3,382 | 20 |

[Inventory](stations.csv) · [Reproduction](controls.md#reproduction) · [Source and units](../../../tests/fixtures/snow.md#independent-field-controls)

These counts precede warmup, quality exclusions and time matching.
The 13,590 populated density values are derived from SWE and depth,
with provider processing. The number of positive SWE/depth pairs is
larger. Keep the flags and report both sample sizes. A water year with
one pair can be incomplete. Preserve missing values and observed zeros.

* Convert the original decks in scratch. Preserve documented frost
  settings and use the original Snowbird climate. Exclude precipitation
  adjustments derived from the same SWE observations. Check elevation,
  winter temperature, humidity, gauge accumulation, vegetation and
  storm timing. Separate DAYMET with PRISM revision from nearest-pixel
  gridMET. Where practical add a common forcing product over the same
  sites and years as a separate comparison before blaming climate region.
* Compare daily SWE, depth, apparent density on common positive pairs,
  observed and modeled peak amount and date, April 1 SWE where relevant,
  snow disappearance, cold accumulation, dry losses, rain-on-snow and
  soil temperature where observed. Include timing uncertainty and
  censor snow disappearance at gaps or record ends. Separate the
  depth error caused by mass from that caused by density.
* Give each station equal weight in the cross-site summary. Show
  individual sites, years, snow climates and worst regressions. Use
  paired whole-water-year resampling for uncertainty and check the
  influence of removing each site. Report the number of sites behind
  every regional conclusion. A single site cannot represent an entire
  snow climate.

## Watershed panel

Run complete hillslope and local channel histories with matched
observed discharge in **at least two distinct watersheds**. The first
pair is proposed from existing gauged projects.

| Basin | Fixed control | Field evidence |
|---|---|---|
| Blackwood Creek, California | [S12](../20261223_blackwood_diagnosis/calibrated/methods.md), 1980–2025, precipitation ×1.20 | USGS 10336660, ASO SWE and depth, SNOTEL, flood and sediment windows. Retain `wepp_260430` as the historical reference. |
| Cedar Creek, Oregon | [Calibrated frost-on base0.12](../20261214_cedar_calibration/frost/README.md), 1980–2003, local forcing and parameters | USGS 14139700. Keep 1980–81 warmup and separate 1982–94 from January 1995 through 29 September 2003. Preserve estimate flags. |

The original Cedar snapshot at `/workdir/warming-rrinit-20261006/snapshot`
matched the [recorded input digest](../20261214_cedar_calibration/frost/README.md)
on 26 December. Recheck the original, staged frost inputs and discharge
hashes before replay. The [archived daily series](../20261214_cedar_calibration/frost/daily.csv)
supplies the observation calendar. Check the fraction of precipitation
falling as snow and duration of cover in each basin. Add a contrasting
gauged snow-dominated basin if a process of interest has little support.
The [network inventory](../20261212_watershed_validation/networks.csv)
can identify candidate decks. Require gauge, area and forcing checks
before counting any as observational tests. More variants of the same
basin cannot establish transfer.

Use daily and monthly discharge NSE, original KGE and its components,
signed and absolute volume errors, spring timing, floods, observed
sediment where available, water and sediment balances and execution
cost. Separate hillslope snow delivery, frozen soil, soil storage,
groundwater and routing. Compare peak magnitude, time and recession,
including missed floods. Keep the [Blackwood scoring windows](../20261223_blackwood_snow/package.md#s16-qualification)
and local observation precision. Mark unavailable measurements.
Do not interpret an ungauged network replay as measured outlet skill.

## Decision after both panels

Publish observed and simulated series, changes for every site and
basin, uncertainty, physical balances, forcing limitations and a record
of excluded cases. Check whether better spring timing costs winter
flood skill or whether credible depth hides a mass deficit. Keep
qualification, calibration and adoption separate.

Consider extra physics only for a repeatable failure that survives
the forcing and observation checks, has an independent measurement
that can distinguish explanations, and matters at the relevant scale.
State which outcome the added process should improve and how to test
for regressions on other climates. If the pattern is local or ambiguous,
investigate inputs and coverage first. Preserve additional sites or
years for independent evaluation of any later fit. Stop for operator
review before another process, calibration or default change.

## Shared melt physics and Blackwood protection

**On hold for operator review after N5.** Evaluate any correction or
parameter change with the same snow equations and candidate parameters
at Cedar and Blackwood. Keep each basin's archived forcing and frozen
hydrologic settings, including Blackwood S12 precipitation ×1.20.
Keep experimental alternatives in scratch. Do not expose a process
switch or select a different formulation per basin to improve NSE or
KGE. If a parameter needs to vary in space, specify a common relationship
to an independently observed property and test it outside the development
sites before proposing it for use.

The [hourly pack](../../../src/continuous/winter.rs) already includes
wind-driven exchange. Compare the joint distribution of wind, air and
dew point temperatures, canopy cover and snow state during rain on snow
in both basins. Check wind height, exposure and storm timing first.
Similar wind speeds alone cannot establish similar heat inputs. Under
matched conditions the same equation must give the same response.
Distinguish heat used to warm the snow from melt, refreezing and release.

Use the [N5 combined run](n5/README.md) as the reference for changes to
the candidate. Legacy remains a separate control. Before seeing new
scores, define what would constitute a meaningful Blackwood regression
in physical units for each priority outcome, using observation uncertainty,
year-to-year variability and the consequences of error. Keep the same
histories, masks and event windows. Check the following separately.

* Compare ASO SWE and depth at each flight, station accumulation, depletion
  and disappearance, and the timing and amount of liquid release. The
  existing April SWE deficit makes further loss especially consequential.
* Compare seasonal discharge volumes and timing, individual flood peaks,
  arrival times and recessions. Trace changes through soil storage and
  routing. Require water and energy closure independently of fit.

NSE and KGE summarize agreement with a series. They cannot establish
which process is correct. A Cedar gain or an improved pooled score cannot
offset a meaningful Blackwood regression. If the mechanism lacks support
or the evidence cannot rule out material harm, retain the frozen candidate
and report the uncertainty. The [airport phase analysis](phase/README.md)
does not establish a melt error at Cedar.
