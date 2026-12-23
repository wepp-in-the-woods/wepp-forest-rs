# Three calibrated Blackwood runs

[Findings](README.md) · [Offline comparison](three.html) · [Calibration inputs](../lateral/availability/calibration.md) · [Run protocol](replay.sh)

## Scope

The project is `graceful-ratification`. Each model regenerates all
601 hillslope passes from January 1, 1980 through December 31, 2025,
then routes those passes through 315 corrected-width channels to outlet
916. No holdout, refitting, uncalibrated run or solver substitution enters
this comparison. All three use the same selected Blackwood calibration.

| Key | Model | Code |
|---|---|---|
| F | WEPP Forest 260430 | Fortran `dac3c950d8b16cc73774bf5ce2e7e11f80baac70` |
| S | Rust standard | `fd74808543b620dd1bed8b90b78678e1c182919e`, distributed hydrology omitted |
| D | Rust distributed | Same release executable with `distributed_hydrology = true` |

For a fresh checkout, use the [equivalent source commit](../package.md#reproducing-the-model-revisions) pinned by the replay script.

The Rust modes include the [midnight storm correction](../winter-placement/README.md)
and [hourly interior percolation correction](../lateral/availability/adoption.md).
Fortran retains its historical calculations. F to S includes all port and
correction differences. S to D isolates the distributed switch including
its transfer and erosion coupling. The two contrasts use full histories,
so the antecedent states can differ.

### Matched inputs

- Multiply positive CLIGEN precipitation depths by 1.20. Retain recorded
  temperatures. Set the rain–snow threshold to −1.5 °C, new snow density
  to 100 kg/m³ and settled snow density to 250 kg/m³. All 40 Kcb values are 0.95.
- Set the 6,901 version-7778 soil horizons originally at anisotropy 10
  to 25. Leave 3,085 horizons at 1. Use the selected
  [ratio-25 soils and deck checks](../lateral/availability/methods.md).
- Use hourly water balance, Forest surface resistance, MC4 at 600 s
  and channel Manning’s n = 0.040. Keep the S9 and S10 experiments out
  of the runs. No change to snow or erosion equations in this replay.

[Verification](verify.py) checks the 3,615 shared files per Rust–Fortran
pair plus snow settings and compares the pair digest with the existing
[matched calibration digest](../lateral/availability/calibrated-inputs.csv).
It compares all 3,015 files across Rust modes, allowing only the run-file
switch. It checks pass and executable hashes and uses the
[existing outlet audit](../spring/audit.py) to compare dates, exports
and budgets. Native event volumes must match the channel water file.
The archived F25 and R25 series serve as repeatability checks only.

## Reporting

[Scores](compare.py) use daily volume divided by 86,400 s at USGS 10336660.
The first two years initialize the models. Score all 16,071 daily means
from 1982 through 2025 and 528 monthly means, equally weighting each
month. Original KGE combines Pearson correlation, standard deviation
ratio and mean ratio. Percent bias is 100 × (modeled / observed − 1)
using sums over the selected dates. No catchment area adjustment is
applied. The modeled drainage area is 8.12% smaller than the gauge area.

Native volumes are printed to 0.01 m³. Rust values come from Parquet.
Fortran instantaneous peaks have [known reporting limitations](../../20261222_s8_blackwood/paired.md#fortran-outlet-peak-warning).
The main scores retain every date. Sensitivity scores remove flagged
dates or USGS estimates consistently across all series. Floods use the
[established ranking](../../20261222_s8_blackwood/calibration/floods.py)
of observed daily means separated by at least seven days. Compare each
with the largest modeled daily mean within one day and compare seven-day
volumes centered on the observed day. Aggregate bias uses sums across
the events. Require seven complete days before ranking. This excludes December 29, 2025
from the November–December top 50 and leaves the top 20 unchanged.
Seasonal filters apply to center dates only.

[Water accounting](water.py) checks every OFE, year and Julian day. It
normalizes spatial totals to millimetres over 26.579 km² of hillslopes.
The WAT record supplies area-weighted precipitation, liquid input, soil
and snow stocks. PASS supplies surface, lateral, tile and groundwater
volumes at the hill outlet. These quantities precede channel exchange
and routing. Native WAT depths generally have two decimals and the
native pass uses five significant digits. The three seasonal summaries
average 44 periods. The nine example weeks include three days on each
side of the indicated date. Opening stocks use the preceding day's close.

The [seasonal split](season.csv) assigns November–December days to disjoint
groups inside or outside the 20 or 50 largest observed seasonal event
weeks. It clips the windows to the two months so the two groups sum
to the exact seasonal volume. Net excess includes both positive and
negative daily errors. Hillslope component depths are sums divided
by 44 years. Timing across channel boundaries can shift water between
groups. Large modeled events can still occur outside gauge-selected weeks.

Sediment export is a secondary diagnostic. Use the [same 36 event windows](../../20261222_s8_blackwood/calibration/design.md)
and January 1, 1982 through September 29, 1992 record. Observed suspended
load and total simulated export differ in scope. No sediment parameter
was adjusted.

## Reproduction on forest

Use the [project Python environment](../../../python.md) and a checkout
with the recorded Rust source. The native runner needs the archived
260430 binaries, calibrated inputs and native harness. The script checks
the Rust sources and builds the release CLI with Cargo. Supply a fresh
scratch folder. This is a manual replay only.

```sh
root=$(git rev-parse --show-toplevel)
study=$root/docs/work-packages/20261223_blackwood_diagnosis/calibrated
cal=/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration
base=/home/workdir/blackwood-hourly-SEHELZS5/P25/base
work=$(mktemp -d /home/workdir/three-XXXXXXXX)/trial
bash "$study/replay.sh" "$cal" "$base" "$work"
```

To recheck and render completed histories, run
`bash "$study/finish.sh" "$root" "$work"`. The optional offline browser
test runs from the scratch directory using Python Playwright and Chromium
with `python -B "$study/browser.py"`. An optional argument supplies the
Chromium executable. [The viewer](three.html) itself needs only a browser.
