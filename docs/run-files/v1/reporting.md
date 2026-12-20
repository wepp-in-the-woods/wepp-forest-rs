# Native hillslope reporting

A successful continuous batch always writes annual physical water and the daily source tables. TotalWatSed3 is optional. It summarizes hillslope deliveries before channel routing. Use the [batch admission checks](batch.md#admission-and-retry) before starting downstream work. Require the new capabilities from the actual binary. Earlier builds can share its package version.

## Run the connected example

Use a fresh directory for each example. Run from the repository root after `cargo build --release --locked`.

```sh
bin=target/release/wepp-forest-rs
case=examples/run-files
out=$(mktemp -d)
"$bin" hillslopes "$out" "$case/p1.run.toml" --threads 1
"$bin" totalwatsed3 "$out" --progress-json
"$bin" totalwatsed3 "$out" "$case/tributary.toml" "$out/tributary-1.parquet"
```

Here the one contributing hill also represents the whole outlet. To route the example too, use the [connected layout](README.md#run-the-included-storm) with the pass at the exact path named by the watershed. In a project pass `wepp/output` as the directory to both commands.

For inline reporting set `totalwatsed3 = true` in **each** hillslope's `[outputs]`. This example preserves the relative input paths.

```sh
bin=target/release/wepp-forest-rs
work=$(mktemp -d)
cp -R examples/run-files examples/delicate-game "$work/"
sed 's/^# totalwatsed3 = true/totalwatsed3 = true/' "$work/run-files/p1.run.toml" > "$work/run-files/inline.toml"
"$bin" hillslopes "$work/output" "$work/run-files/inline.toml" --threads 1 --progress-json
```

Omission and `false` agree. Mixed requests fail the batch. Inline calculation runs only after every simulation succeeds and all source tables close. Any reporting failure withholds the generation. Skip separate aggregation after inline success. The default leaves routing and standalone reporting independently eligible.

## Subsets

`totalwatsed3 OUTPUT_DIR [SELECTION.toml DEST.parquet] [--progress-json]` takes either both files or neither. Use a fresh destination in an existing directory outside interchange, for example a private export directory. This keeps channel exports out of canonical discovery. Use a distinct path for every attempt. The standalone caller supplies a strict selection file, so argument length is independent of contributor count.

```toml
schema = "wepp-forest-totalwatsed3-subset-v1"
wepp_ids = [3, 4, 5]
```

WEPPpy resolves local and upstream contributors for each Topaz channel. Supply positive native Int32 IDs. Repeats count once. Empty, unknown and incomplete selections fail. No channel control or routed file is read. Every source is filtered before accumulating. Select dates downstream after the full groundwater history. The unselected command writes only `OUTPUT_DIR/interchange/totalwatsed3.parquet`.

## Annual water

`H.wat.annual.parquet` uses `schema_version=1` and `hillslope_watbal_aggregation=mofe-water-v2`. Its ordered fields are `wepp_id` Int32, `water_year` Int16, then Float64 `Area` (m²), `P`, `Dp`, `Q`, `latqcc`, `ET` (mm). All are populated. One row per native ID and year ending September 30 includes leap days and partial first and last years. No mapping or averaging takes place.

Each footprint comes from the full modeled topology. The reducer observes the WAT rows as they enter consolidation. It sums daily precipitation, deep percolation and each of Ep, Es, Er weighted by represented area. ET sums those three evaporation and transpiration depths. Local missing flux contributes zero while retaining area. Native scalar rows can represent NaN but have no separate null flag. Infinite fluxes, overflow, invalid dates, duplicate planes and changing, nonpositive or nonfinite geometry fail.

Terminal WAT Q already covers the entire hillslope. Terminal latqcc is local and is multiplied by the terminal share of total area. Missing upstream planes cannot redefine either outlet or footprint. A missing terminal or nonfinite terminal Q or latqcc fails. Physical runoff includes small flows. Never use QOFE or a PASS threshold to reconstruct it.

## TotalWatSed3 fields

All paths use the [ordered definitions](../../../src/interchange/reporting/schema.rs), `schema_version=1` and `totalwatsed3_schema=wepp-forest-totalwatsed3-v1`. The first six columns identify one physical day for the selection. The remaining 73 columns are Float64. The Arrow schema allows nulls. With complete native inputs, only TSMF and event partitions can lack estimates. Numeric dry zeros remain observations.

| In file order | Meaning and units |
| --- | --- |
| year, sim_day_index, julian, month, day_of_month, water_year | Gregorian year Int16, one-based elapsed day Int32, day of year Int16, month and day Int8, September-ending year Int16. No HBP padding. |
| runvol, sbrunv, tdet, tdep | PASS surface and subsurface volumes (m³), detachment and deposition (kg) on the physical date. Preserve the PASS layout's sign. |
| seddep_1 through seddep_5, sed_del, sed_vol_conc | Delivered kg per class from each hill's concentration times its runvol, their sum (kg), solids volume divided by runvol (m³/m³, zero without runoff). The historical seddep names denote delivery. The reporting densities in kg/m³ are 2600, 2650, 1800, 1600, 2650. |
| Area | Selected daily modeled area in m². |
| P, RM, Q, Dp, latqcc, QOFE, Ep, Es, Er | Local mm times area divided by 1000, summed in m³. Use only each hill's terminal latqcc. Q and QOFE retain all-plane diagnostic sums. QOFE normalization depends on producer version. |
| UpStrmQ, SubRIn, Total-Soil Water, SoilWaterTotal, ProfileDepth, ProfilePorosityCap, ProfileFCStore, ProfileWPStore, InterceptionStorage | Area-weighted WAT depths and stocks (mm). |
| TSMF, frozwt, Snow-Water, QRain, QSnow, Tile, Irr | Area-weighted soil moisture fraction from SOIL, then mm. Rain and melt partitions use only matched ELEMENT observations. Each optional estimate uses its own non-null area, null if none. |
| Precipitation, Rain+Melt, Percolation, Lateral Flow, Runoff, Transpiration, Evaporation, ET, Interception | mm from P, RM, Dp, latqcc, **PASS runvol**, Ep, Es + Er, Ep + Es + Er over the selected area. Interception is a compatibility zero because WAT supplies storage only. |
| Baseflow, Aquifer losses, Reservoir Volume, Streamflow | mm. Streamflow sums Runoff, Lateral Flow and Baseflow once. PASS groundwater and tile volumes are excluded from this sum. |
| wind_transport, water_transport, ash_transport | Each group contains the base name, then suffixes _per_ha, _black, _black_per_ha, _white, _white_per_ha in that order. Compatibility zeros in tonnes and tonnes/ha. |
| transportable_ash, transportable_ash_per_ha, ash_vol_conc, sed+ash_vol_conc, ash_black_pct_by_vol | Zero tonnes, zero tonnes/ha, zero m³/m³, sediment-only m³/m³ and zero percent. No ash input is read. Keep the original summary after WaTAR. |

### Groundwater and dates

The hillslope reader captures admitted `inputs.gwcoeff` values once. Omission disables the reservoir and returns three zeros. An enabled reservoir uses the file's initial mm, baseflow fraction per day and deep-seepage fraction per day. The fourth record is a routing area threshold and has no role here. Require identical settings for selected hills, nonnegative values and total daily withdrawal fraction at most one. All contributors must cover the same dates. Missing settings in a receipt are an error.

Follow the TotalWatSed3 daily convention in binary64. Day one reports initial storage and zero baseflow. Each later storage equals previous storage less previous baseflow plus current Percolation less previous storage times dscoeff. Multiply new storage by bfcoeff for baseflow. Report current storage times dscoeff for losses except on the last date, which reports zero. The simulation separately initializes a single-precision volume, applies first-day recharge and sends its own baseflow to HBP. Adding `gwbfv` again would double count.

## Source binding and recovery

The immutable `H.reporting.json` receipt contains a version-1 generation with sorted native IDs, OFE and day counts, explicit groundwater state and SHA-256 of the closed WAT, PASS, SOIL, ELEMENT and annual files. The receipt digest covers the compact serialized generation. TotalWatSed3 metadata carries `generation_sha256` and `selection_sha256` (digest of the compact sorted unique JSON ID array). This identifies reporting dependencies. It cannot authenticate a malicious rewrite or replace job status. Keep sources stable and verify the supervisor's expected generation.

Native hillslopes always emit SOIL and ELEMENT, including an empty event table when applicable. All five bound files are mandatory. A partial copy or legacy interchange lacks a supported receipt. The scan checks ordered native schemas, a complete PASS date sequence and complete WAT and SOIL plane histories. Sparse ELEMENT joins by hill, plane and physical calendar date. No adjacent groundwater files, NoDb state, watershed control or routed outputs participate.

Each summary uses one CPU and one record batch at a time. Memory grows with the calendar, topology and Parquet metadata. The reader checks each complete schema before projecting the needed columns. It validates each date of the first selected PASS history and compares later dense rows with all six calendar fields. Sparse events still use physical dates. The order of contributions and the groundwater recurrence are unchanged.

Standalone opens all five sources and checks their SHA-256 values against the receipt. Aggregation reads those same open files. Just before publication on Unix, the reader checks that every path still names a regular file with the same device, inode, size, modification time and change time, including nanoseconds. A changed identity stops publication even if the replacement has identical bytes. This check assumes immutable generations on storage that reports Unix file changes reliably. Keep writers out of published generations.

If any initial change time has a zero fractional second or falls in or after the second when the command opened the inputs, the reader repeats the full content check instead. Other platforms also use this second pass. Neither path caches trust between invocations. The command rereads the receipt and manifest before linking. See the [performance study](../../work-packages/20261220_totalwatsed3/package.md).

Progress is quiet by default. With `--progress-json` drain flushed JSON Lines v1. Track `fingerprint` bytes on admission and `verify` bytes at publication. Each content pass reports cumulative bytes per file in chunks up to 1 MiB. An identity check reports one `verify` event per file with zero bytes read. Track `aggregate` rows per table every 4,096 rows and any remainder, and `finalize` on table close. Inline retains the [batch stream](batch.md). Standalone success requires exit zero and the fresh linked file. A finalize event alone cannot certify publication.

Stage beside the results on a filesystem supporting hard links. Existing files and links fail closed. The standalone commit point is one exclusive hard link. Earlier errors discard that private stage on normal return. Unix SIGINT and SIGTERM request cooperative cancellation between chunks. Forced termination or late signals can leave a private stage or a complete file without confirmed success. Inspect ambiguous attempts. Only retire verified, owned residue after the writer stops and retry with unchanged sources. Keep the original manifest, passes, WQ, annual table, unrelated stages and other branch results. Never rerun hydrology for a summary-only failure.

All tables retain interchange 1.2 and their own schema versions. Arrow metadata `field_definitions_version=1` identifies the complete field descriptions and applicable units. PASS particle fractions are fractions, groundwater volumes are m³, ELEMENT Ki and Kr use the printed scales of 10⁶ kg s/m⁴ and 10⁻³ s/m, and critical shear is Pa. LOSS outlet values use the unit column in the same row. See the [consumer qualification](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261218_native_reporting/package.md) before enabling shared catalog scans.
