# First release feature audit

The [later hillslope comparison](../20261213_hillslope_support/package.md#corrected-initial-frost)
covers initial frost, thaw and daily conductivity support. The results
below retain the audited revisions.

**Feature inventory complete.** The current
CLI can run continuous rainfed cropland, disturbed land represented with
cropland inputs, hillslope chemistry and selected channel networks. It
rejects established irrigation, tillage, yield and contour inputs that
activate real calculations in Forest. The [hillslope chemistry audit](../20261212_fresh_mineralization/package.md)
is closed with known nitrogen differences. [Watershed parity and validation](../20261212_watershed_validation/package.md)
now cover 11 networks. [Channel losses and sediment delivery](../20261212_dry_channel_runon/package.md)
remain open. Watershed chemistry and WEPPpy cutover remain deferred.

Agricultural work is queued for the Rust port only. Limit it to mature
features already implemented and exercised in the WEPP Forest fork.
The upstream manual, openWEPP or a WEPPpy template can help identify
an input, but cannot qualify a feature by itself. Do not add features
to Forest to fill a gap. The [order below](#implementation-order)
applies within that deferred agricultural scope.

I counted a feature as mature when a documented user input drives a live
Forest calculation and a reproducible case demonstrates its effect.
The WEPP 2024 User Summary, tables 16, 18 and 19, in pinned openWEPP
(`references/vendorable/usersum2024.pdf`) and the pinned Forest call
sites establish the input contracts. A parser, an unused common block or
a CLI success code alone cannot establish coverage. This is a feature
audit. Historical parity measurements retain their own revisions.

## Confirmed gaps outside the WEPPpy templates

[Management probes](management.csv) run both executables from day one on
copies of the [agricultural inputs](../20261211_agricultural_management/package.md).
All 14 completed in Forest. Rust completed the three controls and rejected
the other 11. Each row records Forest observations and the Rust outcome.
A rejection produces no comparable physical value. These are controlled
changes to real decks. They do not estimate field accuracy or prevalence.

| Feature | Evidence from Forest, OFE 1, year 1 | Rust boundary |
| --- | --- | --- |
| Sprinklers | Fixed date added 25.00 mm on day 180. Depletion applied 302.56 mm over 11 days. Combined scheduling applied 297.56 mm over 11 days, including the fixed dose. | `continuous/mod.rs` requires option 0. The vendored fixed-date and depletion readers have no continuous driver. |
| Furrows | Fixed date gave 22.08 mm on day 180. Depletion applied 328.70 mm over 8 days and combined applied 304.22 mm over 8 days. | Same rejection for options 4–6. The advance, infiltration and runoff calculations need a separate implementation from sprinklers. |
| Ridge tillage | Changing the first field cultivator's ridge to 0.12 m high at 0.90 m intervals changed the day 91 interrill erodibility adjustment from 0.21 to 0.25. | `tillage::check_sequence` rejects the operation. Forest `input.for` sets a sequence flag and `soil.for` maintains a ridge height floor. Ordinary tillage and contour ridges do not cover this case. |
| User optimum yield | Setting `yld` to 0.300 kg/m² changed day 227 grain from 0.769 to 0.064 kg/m². `tilage.for` calls `yldopt.for` to adjust the growth coefficient using unstressed yield. The supplied value is not a harvest guarantee. | The annual guard rejects positive `terminal_line[2]`. Perennial admission has an exception for zero canopy and residue parameters. Check those branches before advertising support. |
| Dated contour rows | On tilled fallow with unchanged row geometry, a 2016.3 record enabled routing on day 60 and disabled it on day 180. See `infile.for` and `contin.for`. | The management reader rejects six fields. The executable also restricts contours to undated 95.7 or 98.4 single-OFE schedules. |
| Initial frost and thaw | Specifying 0.15 m frost and 0.02 m thaw changed day 1 frozen water from 0.17 to 52.56 mm. | Nonzero initial depths are rejected before winter processing. Seasonal freezing and snow carryover already run. |
| Daily conductivity adjustment | Removing `wepp_ui.txt` selects daily balance. Forest completed with V7778 and `ksflag=1`. Changing only that flag to zero changed day 227 yield from 0.769 to 0.801 kg/m². | The original hourly case and the daily fixed-conductivity control run. `soil::Column::build` rejects daily adjustment for this profile. Preserve the original soil when closing the gap. |

The barley deck uses station 454338, soil 68497, initial saturation 0.75,
management 98.4 and hourly balance except for the two daily probes. The
contour pair uses the companion fallow rotation. The tests retain the
original slope, climate, soil layers and support files. WQ is off.
[Exact changes and records](management.py) include the fixed-date event,
depletion window (days 150–210), continuation records and both schedules.
Forest WAT irrigation and frozen water are printed to 0.01 mm, SOIL Ki
adjustment to 0.01 and harvest to 0.001 kg/m². Annual irrigation is the
sum of printed daily depths. No soil or management parameter was fit.

## What runs today

| Path | Evidence and limits |
| --- | --- |
| Production hillslopes | [Archive](archive.csv) covers all 22 available manifest-verified inputs from `tools/replay_local.py`. Rust returned 485,413 finite, ordered OFE-days, including leap days, 1–5 OFEs and histories up to 120 years. The entire `incorporate-cerebrum/wepp/runs` directory was unavailable. All 22 use hourly balance, 98.4 management and V7778 (9), V9002 (9) or V9003 (4). WQ was off even where sidecars existed. This check establishes calendar coverage only. |
| Growth and residue | All 25 agricultural files passed 19,349 OFE-days and the dated checks for 34 grain harvests and 49 forage cuts. They include annual/perennial transitions, multiple phases, fallow and same-day implements. The [controlled contour replay](../20261211_agricultural_management/contour.md) passed. Runtime branches also cover annual herbicide and silage, burning, cutting standing residue, operations 10–13 for residue addition/removal and [cropland perennial grazing](../20261212_grazing_cycle_area/package.md). These branches have different evidence from the 25-file check. |
| Hydrology and sediment | Continuous no-breakpoint CLIGEN, infiltration, evapotranspiration, snow and frost, runon, lateral flow, drainage, percolation, erosion, deposition and class delivery reach the CLI. Keep the [daily balance](../20261212_daily_balance/package.md), [class delivery](../20261212_sediment_delivery/package.md) and [tile](../20261212_tile_inlet/package.md) checks. Tile scheduling and hydraulic parity are established on the tested histories. Rapid runon bypass to drains and site soil accuracy remain unverified. |
| Soils and forcing | V2006.2 and measured hourly V7777 have conditional paths. Daily adjustment and channel rules differ by soil version. V9005 conductivity and RAP cover remain outside the supported set. See the historical `mipa-rap` probe in the root README. Confirm actual overrides, restrictive layers, `pmetpara.txt`, `snow.txt`, `frost.txt`, `gwcoeff.txt` and hourly mode per deck. Breakpoint climate and the full single-storm run protocol are missing. The `event` command exercises a diagnostic case. |
| Hillslope chemistry | `run` and `write-pass` accept `WEPP_WQ_CONFIG`. N, P, pesticide, crop stress and tile exports have [22 paired histories](../20261212_wq_rotation/package.md). Whole histories differ, particularly where surface residue, roots and immobilization carry over. Retain existing checks. Further field calibration follows a viable release. |
| Watershed | HBP generation, import, channel water, groundwater, routing, sediment and confluences are connected. The P1/P2/P23 sediment replay generated all three passes and 1,095 daily channel balances. `channel.rs` requires parabolic MC4, 600 s, zero `cbase`, output 1 or 3. `continuous/channel_water.rs` requires stable unmanaged fallow. Pond inlet and bookkeeping routines exist in `impoundment.rs`. The executable rejects connected impoundments. None of the archived controls here exercise ponds. |

### Boundaries that need separate evidence

- Keep the abandoned native rangeland and forest management branches out
  of the release count. Preserve cropland-based forest cover, burned and
  disturbed sites, perennial grazing and residue management.
- The 2024 manual and input parser include options outside this Forest
  revision. Forest `infile.for` admits operation codes through 13 and
  annual residue choices through 6. Annual choice 5 reads its removal
  fields only before 98.3. Keep legacy removal, annual choice 7 and
  operation codes 14–19 outside the confirmed gap count. Require a
  working reference before porting them.
- Multi-OFE contours, persistent breaches, level rows, more channel
  geometries, ponds, breakpoint storms and RAP deserve targeted datasets
  before expanding the supported release matrix. The single-OFE graded
  row test covers event overtopping and field scaling only.

## Watershed and WEPPpy cutover

The [watershed inventory](networks.csv) is separate from the hillslope
inventory. All 22 available networks declare zero ponds. Twenty controls
name an ASCII master pass on line 5. Rust expects a hill count there and
rejects them before opening any pass. Only the control, channel and pond
headers/files were staged for those rejections. Regenerate HBP from the
original hillslopes or add a legacy reader if direct archive replay is a
release requirement.

Both HBP networks completed with archived passes and `--forest-sources`.
The audit verified dates and finite values in `chan.out`, `chanwb.out`
and `water_events.csv`. These are routing checks using existing passes.
Only the smaller three-hill replay above exercised both Rust production
and consumption of all passes. The archive does not pin the binary that
produced each HBP. The CSV pins the manifests of the staged files.

| Project | Hills | Channels | Calendar | Outlet days |
| --- | ---: | ---: | --- | ---: |
| subtle-shipowner | 37 | 15 | 1986–2000 | 5,479 |
| mdobre-foursquare-fovea | 587 | 238 | 2020–2025 | 2,192 |

WEPPpy integration still needs the following work at cutover.

1. Adapt invocation and success handling. `wepp_runner/wepp_runner.py`
   passes a run file on stdin and checks a role-specific Forest banner.
   The unmodified hillslope smoke fixture gave exit 1 and usage with that
   invocation. Explicit `run` gave 1,095 daily rows and `write-pass` produced
   106,811 bytes. Rust writes to stdout and ignores the legacy requests
   for individual output files.
2. Negotiate binary roles and capabilities in `wepp_binary_capabilities.py`
   and the runner. Test paired metadata, hashes, HBP support, multi-OFE,
   single-user inputs and soil layer capacity against actual adapters.
3. Exercise WEPPpy interchange on the resulting files. Hillslope pass,
   EBE, element, requested LOSS, SOIL and WAT, plus optional plot and
   graph outputs need mappings. Check watershed loss, EBE, soil, channel
   water and peaks separately. Shared filenames alone give no guarantee
   of schema compatibility. Validate the WQ manifest, selected hills and
   Rust ledger against `hill_chemistry.py` and its
   `*.wq.dailyChemicals.txt` consumer.
4. Preserve the current routing choice until cutover. Forest reads
   `tc.txt` in `wshdrv.for` and legacy concentration inputs from
   `phosphorus.txt` in `main.for`. Staging these files does not activate
   those features in Rust. Treat watershed chemistry separately from
   hillslope N and P accounting. `chntyp.txt` is written by Forest.

## Implementation order

1. **Fixed-date sprinklers in Rust.** Use the 25 mm event and its
   dryland control. Inspect the vendored irrigation readers, then follow
   Forest `infile → irinpt → irrig` and the downstream water and erosion
   updates. Preserve rainfall separately, debit and credit water once,
   check nozzle energy, storm timing, runoff, percolation, storage, tile
   and pass export. Test zero inputs, rain on the application day,
   multiple OFEs and rollover. Add depletion and combined scheduling
   with `deplet.for` after the fixed event closes.
2. Port ridge maintenance, dated contour activation and `yldopt` in
   focused changes. Retain the day 91, day 60/180 and day 227 controls.
   Test the ridge floor after subsequent operations, row activation at
   both endpoints and yield response under stress. Keep all 25 original
   rotations and the sediment checks.
3. Close initial frost/thaw and daily adjusted V7778. Trace layer water,
   ice and temperature from initialization. Keep measured inputs fixed,
   test both balance modes and verify water closure throughout thaw.
4. Complete furrow scheduling and hydraulics with independent checks on
   supply, advance, infiltration, tailwater, sediment and combined-day
   precedence. Retain the native low-supply skip as a negative control
   by reducing the depletion supply to 0.001 m³/s and setting fill ratio
   to 1. Test cutback and surge separately before claiming those modes.

Before declaring broad agricultural support, rerun the [probes](management.py)
and replace each rejection with operation and mass-balance checks. Keep
the explicitly unsupported modes visible to CLI users.

## Reproduce

- Rust `913125ed0c4a181dfa9e8fd9a31b1ee97d1d3bfb`, release SHA-256
  `d4780f5a2d7a70901be18ea5819059274aea75b4ede5c2d6022d70918d412008`.
- Forest `86924d1f7728f2d5676e8e0584d0e38326ce1508` with patched WEPP-WQ
  `f2a99bf7906db066763f27a8f0bbb65ce84750c3`, chemistry off. Follow the
  [native build](../20261212_wq_parity/package.md#reproduce) through
  `build_wepp_wq_pair.sh` to obtain `wepp_hill`. Audited binary SHA-256
  `b24f740faab5bc5fc021427f837959d5838ae3c34e04dcd26ab94f25e4c5b45f`.
  M4 uses fixtures from `b96bfced25b7388e930100693f5549df93375a99`.
- openWEPP `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2` and WEPPpy
  `06a458221f97fb424d6a84ff7024969c3c7a83d3`.
- Workspace tests passed (292). The two ignored integrations also
  passed separately with the [paired agricultural](../20261212_sediment_delivery/package.md)
  and [tile histories](../20261212_tile_inlet/package.md#run-the-integration-checks).

Run in a clean shell from the Rust root. Set `NATIVE` to the pinned
`wepp_hill`. The two archive checks read `/wc1/runs` or a supplied
`--archive`. Use a fresh directory with space for the pass files.

```sh
set -eu
export TMPDIR=$(mktemp -d /workdir/release-audit-XXXXXXXX)
d=$TMPDIR
p=docs/work-packages/20261212_release_audit
ag=docs/work-packages/20261211_agricultural_management
b=$PWD/target/release/wepp-forest-rs
cargo test --workspace --locked
cargo build --release --locked
python3 "$ag/replay.py" "$d/ag" --check-harvest
python3 "$ag/check_contour.py" "$d/ag"
python3 "$p/management.py" "$d/ag" "$d/probes" "$NATIVE"
python3 "$p/archive.py" "$d/cloud"
python3 "$p/networks.py" "$d/net"
python3 tools/run_m4.py --case sediment ../wepp-forest "$d/network"
diff "$p/management.csv" "$d/probes/management.csv"
diff "$p/archive.csv" "$d/cloud/archive.csv"
diff "$p/networks.csv" "$d/net/networks.csv"
cp -r ../wepppy/tests/wepp_runner/fixtures/hillslope_smoke/runs "$d/runner"
(
  cd "$d/runner"
  "$b" < p1.run > ../stdin 2>&1 && exit 1
  "$b" run p1.run > ../smoke.csv
  "$b" write-pass p1.run 1 > ../smoke.hbp
  wc -l ../smoke.csv
  wc -c ../smoke.hbp
)
```
