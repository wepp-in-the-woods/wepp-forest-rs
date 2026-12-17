# Runoff, peak flow and recalibration in the 1.0.0 report

The [report](../../README.md) uses three comparisons. The [development replay](../../../../work-packages/20261213_archive_parity/package.md) tests the original port. The [release comparison](../pre-draft/methods.md) keeps basin settings fixed. The trials here ask how well the **original Rust 1.0.0 executable** can fit daily streamflow when two inputs vary together. No model defaults changed. [Routing performance](benchmark.md) uses a separate network.

## Why hourly runoff was revisited

The [historical investigation](../../../../work-packages/20261214_disturbed_hourly_peak/package.md) examined simulated peak flows above peak rain. The 2,007 cases share weather across 60 distinct slopes. They do not represent 2,007 independent storms. Stored water can return to the surface during rain. The decisive evidence on hillside 93 was the time assigned to 58.518 mm of return. Dividing by the 379.256 seconds of rainfall excess gave 555.47 mm/h. The [archived row](../../../../work-packages/20261214_disturbed_hourly_peak/largest.csv) also supplies the April program’s printed runoff and peak.

[Three storm replays](storms.csv) compare the actual WQbeta6 and Rust programs over 2000–2099. The development versions in the historical investigation differed from these builds. For example, the working Forest result of 4.969 mm/h and final WQbeta6 result of 4.992 mm/h on February 10, 2088 belong to different runs. We kept the date, hillside number, output units and hash of the complete output used for each observation. Forest prints event rows to 0.001. Rust writes daily values. Hourly and within-storm rates have different averaging periods. Neither run supplies an observed peak.

[Five additional hillsides](hillsides.csv) use the final section of the release comparison and the [selected dates](peak_days.csv) include both peak days, each maximum sediment export and the largest absolute difference on common reported dates. Runoff depth comes from all daily water records. Peak and sediment use the Forest element report and daily Rust export. Forest omits some days from this event report. We include Rust mass on those days. Each model’s maximum is the largest reported rate, independent of the other model’s date.

## Fixed settings and local fits

The [original matched runs](../pre-draft/data/routes.csv) identify Forest hillsides and Forest routing as `BB` and Rust hillsides and Rust routing with Forest transfers as `RR`. Blackwood also has a Rust `paired` run with hourly water and sediment, settling factor 0.1 and remobilization share 0.5. Its daily scores round to the same values as `RR`, despite different peaks and sediment loads. Differences between transfer layouts include differences in channel bed exchange.

The [trial inputs](inputs.csv) include the two original Rust profiles. We checked their complete outlet series against the archived runs, then held the transfer layout constant within each search. Both searches use the weather and management history from January 1, 1980. No event starts from a reset soil or channel state.

| Basin | Original Rust run | Trial values | Earlier dates used to select | Later scoring dates |
| --- | --- | --- | --- | --- |
| Blackwood | Paired, 115% precipitation, 0 °C | 110, 115 or 120% precipitation crossed with 0, −1, −1.5 or −2 °C for rain and snow | 1982–85 | January 1, 1986 to September 29, 1992 |
| Cedar | Forest transfers, ¼ conductivity, crop coefficient 1.10 | ¼, ⅛ or 1/16 of original bedrock conductivity crossed with crop coefficient 1.10, 1.05 or 1.00 | 1982–94 | January 1, 1995 to September 29, 2003 |

The Blackwood precipitation change applies to the underlying weather file, including the watershed. A move from 115% to 120% adds about 4.35% relative to the original fitted run. Cedar applies the crop value to all five basal coefficients. The [basin study](../../../../work-packages/20261216_blackwood_cedar_110/replay.md) describes the remaining inputs. Its later software results did not enter the scores.

We chose the largest daily Kling–Gupta efficiency (KGE) on the earlier dates. The two initial years establish snow and water storage. Daily discharge is outlet volume divided by 86,400 s. We used unscaled gauge flows including estimated dates. The main scores use daily means. Peak rates and sediment played no part in selection. Prior work on these same gauge records informed the ranges. Both choices reached a search boundary. These are local, retrospective fits.

- [Scores](scores.csv) retain every completed trial and the comparison programs. The `fit`, `test` and `unflagged` rows contain the earlier dates, later dates and later dates excluding estimated observations. A selected row identifies the earlier winner throughout. The highest later KGE at Cedar belonged to another setting. The report shows that distinction.
- [Year omissions](omit.csv) remove one year from the score without changing the history. [Flow series](discharge.csv) use calendar-month means and the two original flood windows. The [peak comparison](gauge_peaks.csv) takes the modeled rate on the day of each [instantaneous gauge maximum](../../../../work-packages/20261214_blackwood_hydrology/observed_peaks.csv). Dates refer to October–September water years. An instantaneous observation can exceed an interval mean.
- [Blackwood sediment](sediment.csv) separates the two largest observed event loads, the other 15 events and all other dates. Gauge estimates cover suspended material. The simulated outlet includes coarser particles. Cedar has no corresponding sediment record here.

The 20 complete Rust trials include 12 Blackwood and eight Cedar histories. The two reference runs reuse archived output. Eight new Blackwood routes restarted from day one after interruption. All 22,926 complete rows matched byte for byte. The two archived references added 11,132 matched rows. We checked full calendars, nonnegative finite quantities, the original scores, and independent implementations of KGE, NSE and bias.

### Stopped Cedar trial

The remaining Cedar combination, ⅛ conductivity and crop coefficient 1.00, stopped on hillside 298, section 3, day 341 of 1993 at hour 19. The 1.0.0 sediment routine reported an `ENRICH class supply deficit` at a routed load of 0.000570536836073365. Repeating `old write-pass p298.run.toml 298 --forest-sources` from that trial’s `runs` directory reproduced the diagnostic byte for byte. This date and calculation differ from the [1990 KTRATO case](../../../../work-packages/20261216_blackwood_cedar_110/replay.md#cedar-hillslope-298). No incomplete output entered the scores.

## Reproduce the evidence

The small tables ship with the report. Repeating the simulations requires the project host, authorized archived programs and the [comparison environment](../pre-draft/methods.md). Run the commands from this directory with assertions enabled. Set `BIN` to the absolute directory containing `beta_hill`, `beta` and `rust`, and `comparison` to the scratch root from the [complete release comparisons](../pre-draft/methods.md#watershed-comparisons). The scripts replace the corresponding evidence tables. Use a separate checkout for a new analysis.

```bash
set -eu
: "${BIN:?Need the original Linux programs}"
: "${comparison:?Need the release comparison scratch root}"
export OPENBLAS_NUM_THREADS=1
root=$(git rev-parse --show-toplevel)
pkg="$root/docs/work-packages"
py=/workdir/wepppy/.venv/bin/python
work=$(mktemp -d /home/workdir/refit100.XXXXXXXX)
ln -s "$BIN/rust" "$work/old"
forest="$pkg/20261215_blackwood_sources/forest"
"$py" -B "$forest/assign.py" /workdir/bwhydro.gH3C9m6C/full/rock25 "$work/forest"
cmp "$forest/assignment.csv" "$work/forest/assignment.csv"
ln -s /workdir/cedar-frost-buah7wjg/base0.12 "$work/cedar"
"$py" -B grid.py "$work" 8
mkdir "$work/audit"
ln -s "$work/forest" "$work/cedar" "$work/audit/"
"$py" -B grid.py "$work/audit" stage
"$py" -B evaluate.py "$work" --audit "$work/audit" --comparison "$comparison"
"$py" -B hillside_peaks.py "$comparison/hill"
storms="$pkg/20261214_disturbed_equifinality"
mkdir "$work/storms"
"$py" -B "$storms/stage.py" /workdir/wepppy "$work/storms"
cmp "$storms/cases.csv" "$work/storms/cases.csv"
"$py" -B peak_history.py "$work/storms/canonical/runs" "$BIN" "$work/replay"
```

[Staging](grid.py) checks the binary hash and the two reference input manifests. [Scoring](evaluate.py) checks the five original outlet hashes and compares all 21 input manifests to a second rendering. [Hillside extraction](hillside_peaks.py) checks export totals against the original element summaries. [Storm replay](peak_history.py) uses the same controls and sidecars as the three selected canonical cases.
