# Reproducing the Cedar experiment

[Stage 4b findings](README.md) · [Interactive investigation](cedar.html) · [Campaign](../package.md)

Study date and report revision 1 · 31 December 2026. The scripts use operator-held Cedar data. Opening the standalone report requires no runtime, network or private files.

## Comparison design

Freeze the weather, treatment and hydraulic rules before examining discharge. Change the profile and upper-horizon anisotropy in a two-by-two comparison. The four experiments use WBT terrain with full soil depth. The archived [TOPAZ 30/1 run](../../20261229_rock_outcrop/r12b/anisotropy/README.md) used Forest 5c7f9717, 864 hills, 371 channels and 75% depth. Its combined differences preclude attributing a change from that history to width.

1. [Condition the DEM](terrain.py) from the archived Cedar project. Use WhiteboxTools FillDepressions with flat repair, D8, 3 ha initiation, 30 m minimum channel length and maximum junction count three. The archived outlet projects to column 911, row 160 and stays there. Regenerate distance to channel from conditioned relief and masked streams. [Audit](geometry.py) the D8 recurrence on all 192,672 hillslope pixels. Each step must end at a hill or stream pixel with lower distance. The largest discrepancy from a 10 m or diagonal step was 1.14 × 10⁻¹³ m. SSURGO and NLCD share the WBT grid. The older TOPAZ ASCII coordinates round the grid origin by less than 0.5 m, so pixel centers retain their row and column.
2. Run Peridot 5879f46 twice on the same basin, with target length 60 m, at most five OFEs, no forced buffer and no clipping. The rectangular profile uses the weighted flowpath. G2 uses distance bands along the longest path. Width equals band pixel area divided by band length. Slope files use 2023.3. The Bieger channel-width option is common to all four routed cases. Check that enabling it leaves every G2 hill profile byte identical. The rectangle’s formatted widths and lengths represent 19,267,064.317 m² versus 19,267,200 m² on the grid. The worst relative rounding is 3.32% on a short profile. Use the emitted areas for transfers.
3. [Stage the actual profiles](stage.py). Match projected climate by largest TOPAZ hill overlap with ties by lowest TOPAZ ID. This accounts for 172,279 pixels of 192,672. Hill 736 has only one pixel, no overlap and uses the nearest archived centroid. Keep the hill-wide modal cover, breaking ties by smallest code. Use count-matched historical management rotations, repeating the mixed forest record where needed. There are 830 evergreen, four mixed and six wetland hills. Use archived gridMET at ×1, hourly Harder–Pomeroy with offset zero, single-layer snowpack, albedo 0.5, Kcb 0.80 and frost. Compare equal dates through the full January 1980 to December 2003 history.
4. For each band, take the map unit with greatest estimated mineral area and weight the exposure fractions separately over all its pixels. Use the [R12 inputs](../../20261229_rock_outcrop/r12/README.md), including outcrop plus half rubble. Retain the [R12b lower conductivity](../../20261229_rock_outcrop/r12b/methods.md) of 0.059167984260658064 mm/h. All mineral depths stay at 100% with initial saturation 0.75. The 25/1 treatment changes only the source horizons tagged 10 to 25. The lower ratio remains one. Cell aggregation can mix horizons.
5. [Choose six controls](controls.py) from five-band evergreen G2 hills by geometry alone. For heads and sides separately take the smallest and largest ratios of the last two widths summed to the first two summed, and the lowest width coefficient of variation. Break ties by WBT ID. These hills span shapes and do not estimate population frequencies. Give all five bands the same width, total pixel area divided by total G2 length. Hold lengths, slopes, band boundaries, ordered properties, weather and rotations fixed. Changing area weights also changes the integrated mix of soil and exposed rock. Keep these 12 diagnostic histories out of the channel network.
6. [Build the channel graph](network.py) from the shared WBT network and Bieger profiles. Assign hill IDs by increasing WBT label and reach IDs by decreasing channel label. Check that every hill enters exactly once, each nonterminal reach drains exactly once and all links point downstream. Retain Peridot reach lengths, widths, aspect and dimensionless slope samples in the network reader’s 99.1 envelope. Repeat the archived identical channel soil and hydraulic records for 364 reaches. Resize the rotation and retain R3 sediment routing. Each shallow store starts empty with capacity 0.6 m times channel footprint plus its share of the remaining 100 mm basin allowance proportional to direct hill area. The daily withdrawal is the opening stock times 1 − exp(−1/30). Local springs receive 80%, the deep aquifer permanently receives 20%, and overflow enters the next day. MC4 uses 600 s intervals. Bind the actual hill files and their recharge projections with the WEPPpy HBP 3.0 receipt.

## Diagnostics and uncertainty

The [scratch patch](observe.patch) reads the accepted exchanges without changing model state. The original release and diagnostic build produced byte-identical files on both 24-year hill 1 pilots. Check every calendar day against its OFE order and every autumn lateral transfer against the receiving volume. Compare the last surface and lateral exports with the recharge projection. Never sum throughflow as new supply.

For days 240–350, the hourly return ledger contains net local supply to exposed rock plus excess liquid from mineral soil. All study OFEs contain mineral soil. Subtract the exposed fraction times net supply, using the daily return volume in m³. Roundoff can leave a small signed remainder. The analysis checks that each remainder is either consistent with the relative f32 conversion bound or greater than the existing 10⁻⁶ m mineral release criterion within rounding. The two intervals must be disjoint. This classification changes no model flux. The area of OFEs releasing any mineral excess is a diagnostic footprint. It does not measure saturated pixels. An internal release can subsequently reinfiltrate or return again.

For the two highlighted floods record end-of-day layer thickness, pore space and capacity to 0.1 mm over mineral area. The figures use 1 − space/capacity to describe filling. The weekly inventory uses full-precision area-weighted WAT storage including ice. The opening state is the close before day −3. Model-derived return, wetness and pathways have no local observational validation here. The detailed flux table gives actual m³. Incoming liquid, rock return, mineral release, runon and throughflow occupy different places in the ledger and cannot be added as independent water sources.

Use [the fixed Cedar observations](../../20261229_rock_outcrop/r0/README.md) and [R4 scoring code](../../20261229_rock_outcrop/r4/observations.py). Two initial years precede 7,942 paired daily means through 29 September 2003. Retain all 304 estimated days and report an additional unflagged sample. In each of 1982–94 and 1995 onward, select the 50 largest observed daily means at least seven days apart with complete windows. Of 23 October–November events, one has seven estimated days. Volumes are discharge times 86,400 s summed over days −3 through +3. The recession sums days +1 through +3. Compute group biases from sums. The restricted peak search uses days −1 to +1, preferring the center on ties. Count a miss below half the observed central mean. Shape error is half the L1 distance between unit-volume daily hydrographs. Compare daily series with the original KGE, NSE and summer observed minimum-week timing. Annual budget means use the 22 complete post-initialization simulation years including late 2003. Monthly plots use paired dates.

[Analysis](analysis.py) reuses GW8 channel stock, class, sediment source and reach checks. Reconcile every day’s gauge volume and mass to 144 intervals. Verify that cumulative deep loss never decreases and that ending shallow plus queued overflow equals previous stock plus hill and channel recharge minus spring, seepage and admitted overflow. Recheck hill sediment mass against routed network input. For [each paired contrast](results/interactions.csv) compute G2 minus rectangular with upper/lower ratio fixed. The interaction subtracts the 10/1 contrast from the 25/1 contrast.

## Replay on the study host

Use an empty experiment directory with capacity for the 3,372 accepted hillslope histories, failed diagnostics, time logs and routed histories. The environment names below are inputs to the study scripts. The shipped Forest CLI gets scientific settings only from the run files. Scripts expect the existing R11 disturbed lookup and R12 component cache identified in [stage.py](stage.py). Use a Python installation with NumPy, pandas, pyarrow, rasterio, Playwright and the isolated WEPPpy environment for the receipt builder. The analysis uses the archived Cedar observation tables in this repository.

```bash
export F=/workdir/wepp-forest-rs W=/workdir/wepppy-topaz-order N=/workdir/wepppyo3-topaz-order
export X=$(mktemp -d /tmp/cedar-4b.XXXXXXXX)
export C=/wc1/runs/wa/warming-championship
export H=/workdir/scratch/cedar-anis-basin.45e406fc/30_1
export M=/workdir/scratch/cedar-mean.094a9d30
export BOX=/workdir/weppcloud-wbt/target/release/whitebox_tools
export BIN=$W/wepppy/topo/peridot/bin/wbt_abstract_watershed
export R=$F/target/release/wepp-forest-rs PY=/workdir/wepppy/.venv/bin/python
export PYTHONPATH=$N/release/linux/py312 PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export D=$F/docs/work-packages/20261231_wbt_variable_width_mofe/stage4b
cd "$F"
mkdir "$X/src"
git archive 39382397689108e288342207c39ab581db890d2d Cargo.toml Cargo.lock src third_party examples | tar xf - -C "$X/src"
patch -d "$X/src" -p1 < "$D/observe.patch"
(cd "$X/src" && cargo build --locked --release -j12)
cd "$D"
"$PY" terrain.py
"$PY" stage.py
"$PY" pilots.py
PYTHONPATH="$W:$PYTHONPATH" "$PY" network.py pilot g210
"$PY" controls.py > "$X/controls.log" 2>&1 &
controls=$!
"$PY" run.py 44 > "$X/progress" 2>&1
wait "$controls"
"$PY" geometry.py
grep 'failed ' "$X/progress"
```

Inspect the failing records before any retry. The only contrast below restores the two historical erosion settings on every member of a flagged hill’s comparison, plus the independent shear-only repeat on an originally rejected history. No water or supply check is relaxed. For the reported run these repeat jobs overlapped other active hills. The two pilots used normal hillslope commands with a single thread on the same inputs. The 44-worker queue starts with the largest length times OFE count. Rectangular and G2 queues therefore finish at different times.

```bash
"$PY" paired.py 4
"$PY" acceptance.py
"$PY" analysis.py equal
for arm in rect10 rect25 g210 g225; do
  "$PY" analysis.py hills "$arm" > "$X/$arm-reduce.log" 2>&1 &
  PYTHONPATH="$W:$PYTHONPATH" "$PY" network.py run "$arm" > "$X/$arm-route.log" 2>&1 &
done
wait
for arm in rect10 rect25 g210 g225; do
  "$PY" analysis.py route "$arm"
  "$PY" exchange.py "$arm"
done
"$PY" summary.py
"$PY" report.py
```

[Acceptance checks](acceptance.py) compare WAT files byte for byte, the prepared shear and other soil fields separately, and all non-sediment daily recharge columns. Compare HBP 3.0 water, including each hourly and ten-minute row, and count differences in concentration-time and alpha metadata separately. The five-minute reporting estimate can change with critical shear. The reporting routine has its own shear-based step refinement. The checks preserve the failed input and compare every pre-failure autumn observation with the accepted replay. The manifest records hashes of each selected soil, slope, HBP pass and recharge projection. [Summary](summary.py) computes the tables, embeds the detailed observations and uses the reviewed interpretation from findings.json. Keep measured runtime and executable hashes tied to this replay. They will change with host, compiler or path. The saved data are sufficient to rebuild just the standalone HTML.

```bash
cd "$D"
"$PY" report.py "$X/cedar.html"
cmp "$X/cedar.html" cedar.html
cd "$F"
site="$X/preview4b/wepp-forest-rs"
.venv/bin/python -B tools/pages/build.py "$site"
.venv/bin/python -B tools/pages/check.py "$site"
"$PY" "$D/check.py" "$site" "$(find ~/.cache/ms-playwright/chromium_headless_shell-1217 -name chrome-headless-shell | head -1)"
```

The original router and both pilot controls used Forest 39382397689108e288342207c39ab581db890d2d. The Peridot release sidecar identifies 5879f46b6a5ec614f447e24eba44a8386ecc0515. WEPPpy f7d9088d5 staged the vendored executable. The [data download](data.json) includes binary digests, the archive fingerprint and terrain hashes. The six illustrated hills and their WBT labels belong to this delineation only.

## Erosion exceptions and transfer audit

The [24 comparisons](results/retries.csv) include seven rejected original histories. Five failed because routed sediment exceeded available particle supply. Hill 319 encountered a negative concentration. Hill 239 stopped on a Wave-1 balance difference of about 3.4 × 10⁻¹⁹ kg. The error records preserve hill, OFE, year, day, minute and the reported operands. No failed pass entered the network.

| WBT experiment hill | Original rejection |
| --- | --- |
| 57 | Rectangular 10/1 |
| 93 | G2 25/1 |
| 239 | G2 25/1 |
| 319 | G2 10/1 |
| 415 | Both rectangular runs |
| 442 | G2 25/1 |

The six footprints account for 1.289% of the mapped area. Following the [earlier Cedar sensitivity](../../20261229_rock_outcrop/r12a/methods.md), [paired.py](paired.py) applies critical shear 3.5 Pa and rill erodibility 0.00002 s/m to **all four** histories of each footprint. It leaves the soil, runoff, hourly controls and sediment checks intact. Compare the 17 successful original histories and seven independent shear-only replays with those 24 routed histories. The originally rejected runs have no complete baseline for direct comparison.

The WAT files matched byte for byte. All daily recharge columns except sediment and all water volumes in the hourly and ten-minute HBP records matched, including bottom recharge and the routed peak. Concentration time or alpha metadata differed on 324 hill-days. [Channel routing](../../../../src/channel.rs) uses concentration times for the optional timing report after routing. The [rolling five-minute direct-flow estimate](../../../../src/continuous/peakflow.rs) refines some steps based on critical shear. Rectangular hill 442 changed on 192 days at 10/1 and 55 at 25/1. The largest differences were 0.000919 and 0.000210 m³/s. The change in this reporting series does not enter the ten-minute gauge series.

Compare recharge in cubic metres across the hill and reach ledgers. The f32 pass geometry differs from the summed WAT area by −0.0290 m² for rectangular and +0.0071 m² for G2. The scripts use the WAT area consistently when reporting depths. Per-reach storage checks use the HBP area that sets the capacity.

[Surface exchange](exchange.py) sums over the hill and then across hills. The surface and in-transit storage change is net liquid + soil return − gross mineral intake − terminal surface export. Local rock supply appears in both the raw intake and return in the model’s ledger. Subtract it from both to identify the mineral terms. The displayed storage change is an accounting remainder. Separate solver checks on conserved volume use actual opening and closing storage. The [exchange table](results/exchange.csv) covers the 11 preceding days, the seven-day flood and four following days.


## Report verification

The offline and site checks use Chromium 147 at 390 px with an additional 1,366 px site view. They exercise the 23- and 100-event lists, map selectors, both floods at each upper ratio on all six hills, pointer and keyboard scrubbing, estimated-day filters, the annual selector and both data downloads. The browser compares displayed lateral volumes with the underlying records. The standalone report can be reopened directly from a local file.
