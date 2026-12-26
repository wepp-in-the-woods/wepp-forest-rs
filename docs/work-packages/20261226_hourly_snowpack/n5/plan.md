# N5 · Two gauged watersheds

26 December 2026 · [Package](../package.md) · [Predeclared comparisons](../qualification.md#evaluation-freeze) · [N4 repeat](../frost/repair.md)

**Before scoring.** Use Rust `69ba651b` for all runs (unchanged at
`3d6f490b`). Keep the [four station treatments](../qualification.md#common-comparison),
smoothed daily air, 100 kg/m³ new snow, single-layer albedo 0.5,
unit compaction multiplier and zero H–P offset. Each watershed has a
local RST and legacy settling density 250 kg/m³. Apply each selected
treatment to hillslopes and local channels. D is distributed hillslope
hydrology, S is the standard paired check. Preserve the original
`wepp_260430` Blackwood outlet series as a historical comparison.
No fitting or weather adjustments.

[Input digests](inputs.csv) · [Inverted extrema](inversions.csv) · [Observation digests](observations.csv) · [Inclusive date lists](masks.csv) · [Peak centers](centers.csv) · [48-hour gauge blocks](blocks.csv) · [Sediment windows](load_windows.csv) · [Grid samples](surveys.csv)

* Blackwood, 1980–2025. Keep the [S12 control](../../20261223_blackwood_diagnosis/calibrated/methods.md),
  including ×1.20 precipitation, −1.5 °C RST and corrected channel widths.
  Check the S12 base against the published RD digest by applying the
  former fitted RST string in memory only. Use USGS 10336660 from
  1982–2025 (16,071 days, 528 months). Retain the 2,021 estimates
  in the main sample. The clean sensitivity also drops the eight
  native flags. Use the USGS load record through 29 September 1992,
  including 36 archived event windows. Use the [S13 grid support](../../20261223_blackwood_snow/spatial/README.md)
  and dates, with the last ASO flight day primary and SNODAS separate.
* Cedar Creek, 1980–2003. Use [frost-on base0.12](../../20261214_cedar_calibration/frost/README.md),
  −2 °C RST, Kcb 1.1, bedrock ×0.25, recession 0.12/day and the
  archived weather. Verify raw and enabled snapshot hashes, compare
  all staged calibration files and check the USGS 14139700 gauge
  digest, values and flags. Convert the offline calibrated legacy
  controls to current TOML for both mechanisms. Keep 1980–81 as
  warmup, 1982–94 for training and 1995 through 29 September 2003
  for validation. Exclude 93 dates after gauge coverage from skill.
  Keep partial September for monthly means. No measured loads or
  snow surveys are supplied for this basin.
* Hold the paired histories to the same masks, including zeros.
  Score unscaled daily discharge and equally weighted monthly means
  by NSE, original KGE and its components, signed and absolute
  volume error and RMSE. Assess seasonal bias, April–July centroid
  and half-volume date by year. Bootstrap paired annual blocks
  within each scoring period 10,000 times with seed 20261226.
  Preserve the partial validation year. Avoid interpreting Cedar
  training or the already studied Blackwood years as independent.
* Keep Blackwood S12 top 20/50 daily peaks from each pool, with the
  [five S9 events](../../20261223_blackwood_diagnosis/storm/methods.md)
  at aligned half-hour support. For Cedar select the largest eligible
  observed means at least seven days apart within each period with
  all seven days present. Compare same-day and best ±1 day means,
  time of maximum, centered seven-day volume and subsequent three-day
  volume. Report counts below half the observed peak as a descriptive
  missed-peak screen. Use daily means for these rankings.
* Keep all simulated dates for water, snow and sediment accounting,
  execution cost and failure reporting. Compare local supply, snow
  fraction, cover, soil ice, storage, groundwater, delivery, channel
  routing and export. Do not splice truncated runs or disable audits.
  Use [N4](../frost/repair.md) for separate station evidence. Hold
  any process additions and calibration for operator review.

[Stage](stage.py) · [Observation calendar](freeze.py) · [Scratch diagnostics](instrument.py) · [Replay](replay.py). Each deck digest uses sorted filenames,
a zero byte and the raw SHA-256 digest per file. No input inversions
were found. All 16 manifests passed before the first batch. Hillslope
1 of each combined D treatment matched the uninstrumented release
byte for byte on every published file. No scores were examined before
recording these choices.
