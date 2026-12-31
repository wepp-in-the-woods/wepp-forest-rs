# Replaying the Blackwood checks on Forest

30 December 2026 · [Findings](README.md) · [Approved protection protocol](plan.md) · [Private runtime](../r12_refresh/README.md)

These commands reproduce the historical failures. Use the [correction replay](corrections/README.md#reproduction) for the later builds.

## Inputs

This manual replay uses the Forest development archives. Run from the repository root with Git LFS content, the [project Python](../../../python.md) and the verified [R12 private runtime](../r12_refresh/methods.md). The installation and survey cache stay fixed. The application operates on prepared weather. The tests exercise its generator and recharge publisher directly in isolated containers. They do not test an interactive Builder session. The worker receives only the soil job in a new private staging directory. Use a fresh scratch output directory.

```bash
set -euo pipefail
export J="$PWD/docs/work-packages/20261229_rock_outcrop/r13"
export PY="$PWD/.venv/bin/python" X=$(mktemp -d /workdir/scratch/r13.XXXXXXXX)
export G=/workdir/scratch/forest-gw8.cUfVUdSA/formal/full
export U=/workdir/scratch/rs5.e7245846 L=/workdir/scratch/r12-refresh.yNrAriwe
export LIB=/workdir/scratch/cedar-r0.sXcnIQKv/lib
export GRID=/workdir/blackwood-gridmet-4hUo3FUp
export PRISM=/workdir/scratch/forest-d7a.ice44/weather/inputs
export D25=/workdir/scratch/forest-d7a.ice44/D25/blackwood/D-both
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
sha256sum --quiet -c tests/fixtures/snow.sha256
sha256sum --quiet -c "$J/results/aso.sha256"
"$PY" -B "$J/reference.py"
PYTHONPATH="$LIB" "$PY" -B "$J/observations.py"
bash "$J/rebuild.sh"
"$PY" -B "$J/histories.py" stage
```

[Reference audit](reference.py) verifies the GW8 Rule manifest, recharge receipt, network control and every HBP hash. It recomputes the archived f100 groundwater, water and R3 checks against the [published GW8 ledger](../../20261228_groundwater/gw8/results/closure.csv). [Observations](observations.py) reuses D7a and N5 masks. The five half-hour panels use three consecutive gauge volumes divided by 1,800 seconds. The historical D25 outputs provide an independent check of ASO, SNODAS and SNOTEL extraction. SNODAS needs the S13 cache at `/tmp/blackwood-check-1vK10b`. Keep all original S13 station distances, water years and missing melt-out dates. Only four proxies represent five stations. Do not count two proxies for the same site as independent observations.

[Rebuild](rebuild.sh) repeats [RS5](../../20261229_rock_soil_builder/rs5/README.md) with both input orders using the frozen survey response. [Deck preparation](histories.py) changes only the soil file reference in C and F hill controls. Controls A keep the 7778 inputs. Apply 25 only to source layers marked 10, preserving 1 on the others. A generic 500 mm override acts after the 200 mm split and would turn some inherited 1s into 25s. The [read-only probe](profiles.rs) uses the pinned Forest library to check every resolved ratio and depth. The [profile audit](profiles.py) compares every C and F input field and tests the calibration transformation against the raw RS5 artifacts. [Conductivity](results/conductivity.csv) includes the resolved first-layer K and legacy footer from the probe. The revised YAML holds a lower boundary per OFE. Read its enabled K after verifying that neither preparation nor specialization overrides it. Equality at relative precision 10⁻¹² groups decimal conversions of survey values. Area weighting uses the whole OFE without multiplying the mineral conductivity by the rock fraction. The F substitution uses the archived three erosion fields on each matching OFE, including the eight profiles with no specialization. Byte-identical control inputs need only one history. Do not use an F result as an independent realization where the decks agree.

## Reference runs

```bash
"$PY" -B "$J/observe.py"
bash "$J/profiles.sh"
"$PY" -B "$J/profiles.py"
"$PY" -B "$J/histories.py" 24 A
"$PY" -B "$J/check.py" A
"$PY" -B "$J/signed.py"
"$PY" -B "$J/freeze.py"
"$PY" -B "$J/archive_passes.py"
bash "$J/publish.sh" archive
"$PY" -B "$J/projections.py"
"$PY" -B "$J/route.py" archive
```

The [reference summary](freeze.py) records soil, run-file and HBP identities as SHA-256 of lowercase hex file hashes in hill order, each followed by LF. The inputs hash covers the sorted manifest from [reference.py](reference.py). The [ET check](signed.py) compares all negative rows to archived GW8 Parquet values and checks raw atmospheric demand.

The 601 jobs are independent. For a split schedule append disjoint lists of hill IDs. Completed hills are checked by SHA-256 on resume. [Observer](observe.py) unpacks Forest revision 5c7f9717 in scratch and instruments just the winter state and single-layer pack energy and mass checks. It records sparse daily snow depth and hourly conservation maxima. The heat residual uses equivalent melt depth. The instantaneous tolerance uses 32 times machine epsilon times the active water or heat scale, following the pack tests. This checks accepted pack calls only. The [hill audit](check.py) reads the five daily transfer bounds, class sums, dated OFE and recharge records, and compares each pass to GW8. Only the last delivery from each hill counts toward the stream. Rebuild daily bottom recharge at each of 315 receiving channels. Check all 5,292,630 values against the routed ledger within 10⁻⁹ m³.

[Router check](route.py) uses scratch copies of the archived passes so the watershed run can overlap the hill replays. [Publication](publish.sh) adapts the R12 manual publisher to 601 hills and 46 years and uses the installed pair. It issues a new publication receipt under the current writer identity. [Projection check](projections.py) compares every decoded column including the five sediment classes. Compare physical Parquet outputs separately from the receipt and restart provenance. Use ten workers and 4,096 MiB pass memory. These overlapping jobs establish reproducibility. Their costs are unsuitable for a performance gate.

## Independent climate matrix

```bash
uv pip install --python "$PY" --target "$X/lib" --no-deps scipy==1.18.1 pyyaml==6.0.5
PYTHONPATH=/workdir/wepppy-r7 "$PY" -B "$J/air.py" "$X"
PYTHONPATH="$X/lib" "$PY" -B "$J/sources.py"
bash "$J/diagnostic.sh"
bash "$J/private.sh" climate
"$PY" -B "$J/width.py"
"$PY" -B "$J/consume.py" A
"$PY" -B "$J/verify_climate.py"
```

[Sources](sources.py) samples four project centroids. Use original Daymet v4 single-pixel VP and daylight × shortwave / 41,840 for langleys/day. Daymet's 365-day calendar repeats the last record for Gregorian day 366 and marks it unobserved. Keep those days for continuity. Use the nearest gridMET pixel with packed scale and offset, converting K to °C and daily mean W/m² to langleys/day. Use the D7a interpolated PRISM input from 1981 including its wind donor, solar in MJ/m²/day and VPD in hPa. Assert that PRISM precipitation already includes ×1.20. Apply ×1.20 once to the other two sources. All use Tahoe station ca048758 and burn 17. This new Daymet series differs from the historical text forcing. Do not attribute the difference between those runs to temperature timing alone.

[ERA5-Land](air.py) uses the WEPPpy client at d84c01172, native elevation, nearest node 39.1° N 120.2° W and a fixed UTC−08:00 local day. All four centroids round to this node. Use the next UTC day for trailing padding. Retain all 47 cached JSON blocks. Provider revisions and generation timestamps may change raw hashes on reacquisition. The local original run is `/workdir/scratch/r13.QzeE0dVK`. Preserve its `air/` and `weather/*.csv` for offline reuse. [Source identities](results/sources.sha256) include raw, prepared and diagnostic inputs. The [weather manifest](results/weather.csv) gives the two generated hashes per series.

[Generation](climate.py) calls WEPPpy with both registered profiles. A dedicated [scratch CLI](diagnostic.sh) widens only the legacy daily solar field after an exact field 9 overflow is reproduced. No quality checks are disabled. [Width control](width.py) regenerates hill 381 under both modes. [Readback](verify_climate.py) verifies the complete fixed-offset hourly slice against the cached observations, the daily typed inputs, extrema and shared columns and each full Forest history. Only the run ID and profile differ among shared columns. The extra column is hourly air. No equivalent claim is made about the validity of the source data, flood scores or whole-watershed climate performance.

## Revised basin and four-hill comparison

The [limits](plan.md) were approved and committed at `04f17e32` before starting the revised histories. Continue in the same scratch directory after the reference and climate checks above. The recorded run overlapped hill batches, sentinel repeats and the two network jobs. This sequential recipe uses the same decks. The publisher script was prepared during the archive run.

```bash
"$PY" -Bu "$J/histories.py" 42 C,F
"$PY" -Bu "$J/consume.py" C
"$PY" -Bu "$J/repeat.py" verify
"$PY" -B "$J/links.py"
for case in C F; do
    bash "$J/private.sh" publish "$case"
    "$PY" -Bu "$J/route.py" "$case"
    # Strict verification must still expose the negative stock on hill 333.
    if "$PY" -Bu "$J/check.py" "$case" >"$X/$case.strict" 2>&1; then
        echo "Unexpected strict pass. Review the input revision."
        exit 1
    fi
    grep -F "/333'), 'frozwt', np.float64(-7.275957614183426e-09)" "$X/$case.strict"
    "$PY" -Bu "$J/check.py" --record-negative-ice "$case"
done
export PYTHONPATH="$LIB"
"$PY" -Bu "$J/cross.py"
"$PY" -Bu "$J/protect.py"
"$PY" -Bu "$J/proof.py"
"$PY" -Bu "$J/signed.py" C
"$PY" -Bu "$J/ice.py"
```

[Repeat](repeat.py) uses the installed executable without the observer on the four reference hills and the hill 333 exception. Compare the entire output file set including HBP. The 570 F links refer to identical C inputs and results. The two mounts of the same scratch root inside the private container initially caused a cross-device hard-link error at F hill 1. [Create these links on the host](links.py) so the publisher can verify both digests without crossing mounts. The failed attempt wrote no projection and required no change to the files. Run the remaining 31 F histories independently. Check each F water Parquet against C byte for byte, every ten-minute routed and gauge volume, the complete reach groundwater table, hill water ledger and daily gauge peaks before using the C pack trace for both. The table of [hill totals](assessment/hills.csv) identifies the independent pairs and retains all HBP digests.

[Water and sediment checks](proof.py) retain the GW8 and R3 per-reach, class, storage and source audits in [network results](assessment/routes.csv). Independently subtract bed and suspended changes and outlet export from hill supply plus new channel detachment. For a daily screen on subtraction of two network stock sums, bound roundoff by twice the standard summation factor nε/(1 − nε) times the sum of absolute opening and closing stocks and gross transfers. Here n is 315 and ε is double precision machine epsilon. Report the actual residuals. Full-record source totals track origin through deposition and release. For each continuous window add bed and suspended mass at opening to all hill input and fresh detachment. This upper bound on delivery assumes zero closing stock. It excludes pickup from the bed since counting that again would duplicate previously supplied mass. A change in stored mass over a storm window includes legacy material and cannot establish its residence time.

### Negative ice exception

The default checker rejects any negative frozen stock. Both revised checks failed at the same OFE. The explicit recording mode logs every negative value, counts affected cells and retains the minimum without adjusting the water series. Verify the [closure table](assessment/closure.csv) and [ice trace](assessment/ice.csv). The [snapshot check](ice.py) reads the April 1997 window directly from HBP 3.0 using the R8 decoder layout. Compare WAT frozen water against the sum of field 901, with fields 101 and 102 for ice and frost thickness. Their quantum is 10⁻⁹ m. The [reporting calculation](../../../../src/continuous/parquet.rs) sums [layer water stores](../../../../src/continuous/hbp.rs) before HBP quantization. Exact repeat agreement establishes reproducibility. Resolving the first negative internal update would require a separate frost trace.

### Comparing the observations

[Scoring](protect.py) reads the [frozen observation panels](observations.py). Score complete daily series on the seven original masks. Monthly scores use calendar means. Daily volume uses 86,400 seconds and the fixed modeled area. Sum fluxes over all selected months and divide by 46, including both ends of the record. Stocks are daily means. Spring timing is measured from 1 April through 31 July each year. Compare mean absolute error of the flow centroid and half-volume day. Apply both the three-day R13 and two-day D7a timing screens. Low flow uses the August–October 10th percentile.

Use only the 50 all-season observation-centered weeks for individual event flags. The spring and winter rankings overlap and are additional summaries. For the daily peak use the observation date and largest modeled daily mean within one day. Arrival is the corresponding signed day offset. The seven-day total includes three days on either side. Recession spans the three following days. Reconstruct 30-minute means from three consecutive ten-minute volumes and compare peaks and arrival in the five fixed panels. Check the daily sum of all 144 interval volumes against each gauge day. No peak alignment or forcing shift enters the fit.

For [ASO and SNODAS](assessment/grids.csv), preserve the [S13 masks and elevation bands](../../20261223_blackwood_snow/spatial/coverage.csv). Review ASO basin SWE and depth at the end of each flight window. Other closes describe date sensitivity. For each station–hill pair compare peak SWE, peak date and disappearance date by mean absolute error using the [D7a protocol](../../20261227_subsurface_hydrology/d7a/plan.md). Keep the matched melt years. Station elevation, distance and canopy limit interpretation. A gridded reanalysis has different support from the airborne surveys or a snow pillow.

Use the [daily loads](assessment/loads.csv) and the existing event identifiers. Compare each storm and the aggregate mass inside and outside the 36 windows. Recompute empirical daily percentiles separately by model. For frequency count contiguous runs strictly above each observed percentile, including runs at the ends of the available record. The USGS suspended series omits some transported material. Very small storms can exceed a relative limit for a small absolute change. All [review flags](assessment/screens.csv) use unrounded quantities. Target zero in a timing or MAE row means perfect agreement. Blank targets are internal comparisons.

### Climate contrasts

[Cross](cross.py) verifies the exact file hashes against [the manifest](results/weather.csv) and repeats daily hill checks. [Weather effects](assessment/weather_effects.csv) include each full source record, its observed-day subset, calendar 1981–2025 in common, and each fully covered seven-day flood window. The daily and hourly files have identical dates. Daymet excludes day 366 only in the observed subset. The archived text run is a separate reference, with no source mask. Each history retains all earlier states. PRISM begins one year later. Do not treat between-source differences as pure changes in timing.

For multi-year rows divide flux sums by calendar years. For events report totals. Soil water and SWE are daily means in either case. Express water over total hill area in mm, sediment as kg at the toe. [Temperature effects](assessment/temperature.csv) give hourly minus daily under each soil set. The interaction subtracts the archived-soil effect from the revised-soil effect. Keep the diagnostic flag when grouping Daymet results.

### Report and evidence

The assessment folder preserves the CSVs from these scripts. The larger daily intermediate `water.csv.gz` stays in scratch. [Differences](assessment/differences.csv) gives the largest absolute daily differences with their signs, dates and full-record sums or means. Use [the report builder](report.py) to reproduce the standalone file from the retained tables. For the site preview stage the report, template and evidence before building. The [browser checks](browser.py) require Playwright and a local Chromium headless shell.

```bash
"$PY" -B "$J/report.py"
preview=$(mktemp -d)
"$PY" -B tools/pages/build.py "$preview/wepp-forest-rs"
"$PY" -B tools/pages/check.py "$preview/wepp-forest-rs"
PYTHONPATH="$LIB" "$PY" -B "$J/browser.py" "$preview"
```
