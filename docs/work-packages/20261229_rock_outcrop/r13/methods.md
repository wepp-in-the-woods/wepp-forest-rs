# Replaying the Blackwood checks on Forest

30 December 2026 · [Findings](README.md) · [Proposed protection protocol](plan.md) · [Private runtime](../r12_refresh/README.md)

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

[Rebuild](rebuild.sh) repeats [RS5](../../20261229_rock_soil_builder/rs5/README.md) with both input orders using the frozen survey response. [Deck preparation](histories.py) changes only the soil file reference in hypothetical C and F hill controls. Controls A keep the 7778 inputs. Apply 25 only to source layers marked 10, preserving 1 on the others. A generic 500 mm override acts after the 200 mm split and would turn some inherited 1s into 25s. The [read-only probe](profiles.rs) uses the pinned Forest library to check every resolved ratio and depth. The [profile audit](profiles.py) compares every C and F input field and tests the calibration transformation against the raw RS5 artifacts. The F substitution uses the archived three erosion fields on each matching OFE, including the eight profiles with no specialization. Byte-identical control inputs need only one history. Do not use an F result as an independent realization where the decks agree.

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
