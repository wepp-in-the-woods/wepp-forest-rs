# Does the same snowpack work across sites and watersheds?

26 December 2026 · [Implementation package](package.md) · [Proposed controls](controls.md)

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
