# N4 · Station inputs and score definitions

26 December 2026 · [Implementation](../package.md) · [Evaluation freeze](../qualification.md#evaluation-freeze)

Recorded before running the station comparison. Forest `3fe2067c`,
cligen-rs `b63800b`. Use [these 112 histories](runs.csv) with
[forcing and deck hashes](inputs.sha256), the [observation day lists](masks.csv)
and [flag counts](flags.csv). Each inclusive range in a day list counts
from **0 on October 1**. Blank means no measurement. Subtract the
individual counts from n for exclusions. Use the [frozen masks and
aggregation](../qualification.md#evaluation-freeze) unchanged.

* Repeat the four development plots with their original gridMET ×1.20
  series, H4 humidity and archived corrections to Rubicon, including
  the embedded-air sensitivity. The v2 and v3 Parquet digests match
  the [prior experiment](../../20261223_blackwood_snow/air/climate.txt).
  These sites were used during model development. The legacy run files
  and model version from that study differ from this experiment.
* Convert five local DAYMET decks in scratch, retaining PRISM revision,
  forest management, soil, `ksflag=1`, station RST of 0 °C and their
  local precipitation, including unadjusted Snowbird. The offline
  converter produces daily soil balance. Set it to hourly in both
  modes for a paired distributed comparison. The independent full
  histories begin in the years in the manifest. Use all available
  same-date records in the specified water years, including zeros.
* The CSS Lab source has Tmax −0.1 °C and Tmin −0.0 °C on 28 November
  1982 with 27.9 mm precipitation. Smoothed air rejects inverted
  extrema. Set both to −0.05 °C only for this row in scratch and
  repeat all eight histories with swapped extrema as a sensitivity.
  No precipitation changes. Keep the original files.
* None of the five expansion records contains a complete SWE water year.
  Retain daily errors on their actual days and April 1 when observed.
  Exclude those records from annual peak and disappearance scores.
  Preserve flags as supplied. No assumption of bare ground during gaps.
  Estimate density as SWE in mm divided by depth in m on joint positive
  dates across all four treatments. Decompose depth bias using observed
  density for mass change and modeled SWE for the remaining volume change.
* For daily change checks require consecutive measured SWE days. Cold
  accumulation uses positive climate precipitation with Tmax ≤0 °C.
  Dry loss uses zero climate precipitation and positive prior observed
  SWE. Potential rain on snow uses positive precipitation, Tmin >0 °C
  and prior observed snow. These are shared weather screens.
  Record actual WINTER rainfall on opening ice separately. Compare
  observed soil temperatures by sensor depth with modeled frozen water
  occurrence as a sign diagnostic only. The model does not output
  matching sensor temperatures. Distinguish missing observations and
  absent model frost from unfrozen soil.
* The largest reduction in equal-station daily SWE MAE identifies the
  leading treatment within each forcing group. Examine changes against
  depth, timing, mass closure, phase, climate inputs, station exclusions
  and the paired precision check. Avoid claims of general predictive
  adequacy from these sites alone. Hold physical additions, fitting
  and promotion through the watershed comparison.
