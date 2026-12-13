# Tile drainage and watershed inputs

**Closed for Forest hydraulic parity on the tested hillslopes.** The
five-year daily, hourly and rotating schedules matched every Forest tile
volume in the hillslope passes. The disabled control produced zero flow.
With identical inputs, all 45,650 baseline drainage steps matched Forest
at single precision, including the eight closing stocks and saturated
thickness. Retain the [integration replay](#run-the-integration-checks)
as a regression. The [hourly sensitivity exceptions](geometry.md#numerical-checks-and-exceptions)
limit claims about independent histories on other inputs.

Rust tile chemistry passed mass and treatment checks. The Forest host
does not supply a comparable tile chemistry history. Field calibration,
runon bypasses and outlet controls are outside the parity assignment.

Implemented and replayed in Rust 6a8d0f2ded54ac81f2d5caf063dca79c2b95358e,
starting from 0c08ae5. Continuous cropland hillslopes now run scheduled
drains, including nutrient and pesticide export. The physical watershed
inlet accepts tile water. Watershed chemistry and channel reactions remain
outside this implementation.

## Verified in isolation

The pinned openWEPP tree ce22bcd has tile output fields. The water calculations
in [tile.rs](../../../src/continuous/tile.rs) follow Forest 86924d1f
`src/drain.for` and the initial saturated depth scan from `src/watbal.for`.
For a selected pipe, the routine returns withdrawn depth, remaining saturated
thickness and donor order. The connected branch preserves the native first-layer
COCA rule. The perched branch limits withdrawal to overlapping excess above the
pipe. Each step is capped by the daily capacity scaled by hours.

[Inputs](input.txt) give hours, pipe depth, daily capacity, saturated thickness
and four entering liquid stocks, in metres except hours. [Native outputs](expected.txt)
give drainage, saturated thickness and four closing stocks. All seven single-step
cases agree exactly at single precision, including the hourly step, supply limit,
perched overlap, pipe at a boundary and disconnected profile. Donors sum to the
outlet within 1e-8 m. Run from the repository root with Forest at 86924d1f.

```sh
p=docs/work-packages/20261212_tile_inlet
gfortran -mcmodel=medium -std=legacy -ffixed-line-length-none -I"$FOREST/src" "$FOREST/src/drain.for" "$p/reference.for" -o "$TMP/drain"
"$TMP/drain" < "$p/input.txt" > "$TMP/result"
diff "$p/expected.txt" "$TMP/result"
cargo test --locked --lib tile::
```

## Daily inlet accounting

Run after the [six baseline histories](../20261212_wq_baseline/package.md).
The integer identifies the hillslope in the receiving watershed. Each output row
is a calendar day and species. Use the same pesticide ID mapping across hillslopes.
The tool checks adjacent transfers in kg, including unequal local areas, then
exports only terminal runoff, sediment-associated and lateral mass. It excludes
bottom leaching and tile export. It assumes the ledger covers the desired period.

```sh
python3 -m unittest discover -s tools -p test_wq_inlet.py
python3 tools/wq_inlet.py 2 "$TMP/ag/indian_spray/ledger.csv" "$TMP/p2.csv"
python3 tools/wq_inlet.py 11 "$TMP/ag/multi/ledger.csv" "$TMP/p11.csv"
```

All six profile ledgers matched the baseline and passed extraction. Indian Head
2017 delivered 1.069182e-6 kg of pesticide in runoff. Across 2000–02 the third
OFE in multi delivered 4.148841e-6 kg N in runoff and 0.665830 kg N in lateral
flow. Both cases had zero sediment-associated N export. The synthetic regression
includes nonzero sediment, bottom loss and unequal areas.

## Run the integration checks

Use Forest 86924d1f7728f2d5676e8e0584d0e38326ce1508 with the B2 ablation
fixture and history containing 4c46152ccd91a7de8a55fc417b9dbc20814c527e.
The local native hillslope executable had SHA-256
`d55325c65a7c5cae452c5cbf967bae5ca3ddf7c4839229b67bd87637dc782fbc`.
The scripts create fresh directories. The main [replay](../../../tools/replay_tile.py)
also runs the [pass reader test](../../../tests/tile_pass.rs).

```sh
export TMPDIR=$(mktemp -d /home/workdir/wq-tile-XXXXXX)
export TMP="$TMPDIR"
prev=/home/workdir/wq-fix-nXKkN8
export FOREST="$prev/winter/forest" NATIVE="$prev/wetfix/fixed/wepp_hill"
git -C "$FOREST" rev-parse HEAD
sha256sum "$NATIVE"
cargo test --workspace --locked
cargo build --release --locked
python3 tools/replay_tile.py "$FOREST" "$NATIVE" "$TMP/tile"
python3 docs/work-packages/20261212_tile_inlet/field.py "$FOREST" "$TMP/tile"
python3 tools/wq_inlet.py 11 "$TMP/tile/multi/ledger.csv" "$TMP/loads.csv"
WEPP_AG_PAIRED="$prev/rootcheck/paired" cargo test --release --locked --test ag_sediment -- --ignored
python3 tools/replay_surface.py "$FOREST" "$TMP/ag" --washington
python3 tools/replay_wq.py "$FOREST" "$TMP/legacy" --native "$NATIVE" --washington
```

Workspace tests passed (287), as did both separately staged tests and the
three Python inlet checks. Daily, ledger, carbon and surface CSVs matched
the saved `$prev/consolidate/final` files byte for byte on annual, silage,
Indian Head indian_spray, multi, Pullman and Wilke. Legacy histories and
invalid-input checks passed. Forest was unchanged.

## Water and schedule

Use all five years of `docs/ablation/20261207_tile_drain_hydraulics/artifacts/repro/inputs/p2.run`
from January 2014. B2 is one 300 × 300 m OFE, Hoytville 2006.2, ksflag 1,
1.4 m modeled depth, restrictive footer `1 1 0.01`, no irrigation, overrides
or sidecars. Only hourly adds empty `wepp_ui.txt`. WQ is off for native
comparisons. INFILE reads 1 m pipe depth, 0.02 m/day capacity, 0.10 m
diameter and 10 m spacing directly. TILAGE selects the phase’s one-based
drseq. The vendored compatibility reader now permits zero even with a
declared system. The disabled control sets all ten phases to zero. Rotation
sets phases 3–4 (2015) to zero and 5–6 (2016) to system 2, identical except
for the 0.0002 m/day capacity. It reaches 0.2 mm/day and resumes system 1.

Compare each of 1,826 days by OFE, calendar year and Julian day. WAT prints
tile to 0.01 mm. Rust emits round-trip f32 millimetres. Each pair below
gives Forest then Rust. The peak date is the last tied maximum absolute gap.
Both HBP files store volume in units of 1e-9 m³. Every decoded active
history matched exactly, including 604 hourly days with only tile among
surface, lateral and tile outlets.

| Mode | First unequal WAT day and mm | Peak day and mm | Peak gap mm | Sum of daily mm | HBP total m³ each |
| --- | --- | --- | ---: | --- | ---: |
| Daily | 2014/78 0.04 / 0.038173202 | 2018/365 0.45 / 0.4548369 | 0.0048369 | 394.73 / 395.952796 | 35635.751417 |
| Hourly | 2014/142 0.06 / 0.06317751 | 2017/189 1.41 / 1.4051383 | 0.0048617 | 295.73 / 296.579118 | 26692.121395 |
| Rotation | 2014/78 0.04 / 0.038173202 | 2018/365 0.45 / 0.4548369 | 0.0048369 | 245.01 / 245.689469 | 22112.052268 |
| Disabled | None | None | 0 | 0 / 0 | WAT only |

The initial daily integration used contiguous surface wetness. First beyond
print precision on 2018/162, WAT gave 0.45 versus 0.83073145 mm. On
2018/176 it gave 1.58 versus 0.83073145 mm, the largest gap. Rust summed
395.954891 mm. In a scratch replay with the 2006 branch disabled, day 162
had 6.401 mm precipitation and no ice. At DRAIN entry layer 4 held
0.038206004 m versus native 0.0381716825 m, enough to move the saturated
thickness from 0.8 to 1 m. Day 176 had 5.08 mm precipitation and layer 3
held 0.04005086 versus 0.0403867289 m. WATBAL for 2006 counts **all**
wet layers, applies footer anisotropy and uses SSC. The independent buried
wet-layer test checks its flux. Restoring that branch gave 0.03817152 and
0.040386572 m respectively and restored both table decisions.

[Native steps](b2_steps.txt) contain eight bottoms, thicknesses, FC, COCA
and SSC by row, then hours, discharge, remaining saturated thickness,
eight opening and eight closing liquid depths. All ice was zero. Reproduce
in fresh deck copies with GDB on `drain.for:94`, ignoring 1622 or 1636
daily calls or 3400 hourly calls before `run < p2.run`. Read solthk, dg,
st, frzw, fc, coca and ssc for (1:8,1), then finish and read drainq(1),
watbl and st. Same-input Rust matched both daily fluxes and 2014/142
hour 17 (first wet hour, 7.89718888e-6 m), all closing stocks and remaining
thickness at f32 precision. At that hour layer 6 held 0.0382089242 m
native and 0.03820897 Rust. The first pass difference was 5.685975552
versus 5.685976028 m³ that day, with peak 184.687850952 versus 184.687835693
on 2017/191 and totals 26692.121395 versus 26692.120706 m³.
Daily first differed on 2014/171 (40.935317993 versus 40.935321808 m³),
peaking on 2018/178 (198.837631226 versus 198.837615967 m³), with totals
35635.751417 versus 35635.752123 m³. Matching WSHPAS multiplication
order (depth × length × width) removed the differences. No chemistry was active in these probes.

For each OFE, subtract QOFE, lateral, tile, deep, transpiration, evaporation,
winter trace and storage change from precipitation plus both runons. Storage
includes soil liquid and ice, snow, canopy, ponded and bottom thaw water from
initialization. Winter trace reports the existing precipitation cutoff on
winter partition days (0.87 mm over B2, including 0.09 mm on 2014/4).
The replay reports this separately from modeled water. Daily and hourly
peak absolute residuals were 0.0001714 and 0.0001600 mm or less, with
signed drift −0.004962 and −0.042054 mm. All active replays passed
0.001 mm daily and 0.05 mm absolute signed drift over the run.

## Chemistry and boundary contract

The Forest build helper archives WEPP-WQ f2a99bf7906db066763f27a8f0bbb65ce84750c3
and applies its host patches. Inspect the assembled `SRC/computeSoluble*Transport.f90`
after `bash "$FOREST/tools/build_wepp_wq_library.sh" /workdir/WEPP-WQ "$TMP/lib"`.
Those tile equations sample the bottom layer. The host coupling initializes
tile water to zero and provides no layer withdrawal stream for this path.
Use native Forest for hydraulics. The chemistry checks here establish
mass accounting and treatment response in Rust.

Rust follows the actual donor, including perched water that never reaches
the bottom. Each tile withdrawal follows redistribution and precedes lateral
flow. Convert m to mm once and limit dissolved nitrate N, labile P and parent
compound to current mobile stock. Tile uses the subsurface concentration.
The top pesticide mixture counts tile with vertical water and applies the
horizontal factor only to runoff and top lateral flow. It allocates a single
mobile supply in withdrawal order. Ledger `tile` is a separate sink alongside
`lateral_out` and `bottom`. The checks reconstruct opening plus inputs minus
outputs and closing from 17-significant-digit kg/ha rows, require nonnegative
pools, match transfers in kg and require a carrier for every export.

* B2 spray retains both water decks and adds the staged indian_spray
  p2.wq, p2.chm, p2.chmmgt, crop, pest, fert and palouse.air. Shorten the
  buried fractions from ten to eight, all in layer 1. Map Corn, soybean2
  and WHEATSD to 19, 33 and 28. Field pea is a legume proxy for soybean
  in this subset. Retain the two 2017/125 fertilizers and the 2017/159
  spray (0.75 kg active/ha). This is a synthetic treatment. The strongly
  sorbed compound barely reaches the deep pipe.
* Multi starts from the [staged P11 control](../../../tools/replay_wq.py),
  hourly 9002 with ksflag 0, 2000–02, upstream length 7.2 m and two 3.6 m
  receivers, all 33.8 m wide. Retain its sidecars, management, persistent
  tracer and WQ defaults. Declare one pipe (0.35 m, 0.02 m/day, 0.10 m,
  5 m) on all three OFEs. Zero upstream initial foliage and all five
  soil pesticide stocks. The only source is the 2000/44 upstream spray
  of 1 kg active/ha. Daily, boundary and pass runs produced identical ledgers.

| History and OFE | Tile mm | N kg | P kg | Pesticide kg |
| --- | ---: | ---: | ---: | ---: |
| Daily B2 spray | 502.851165 | 69.498769 | 1.885963 | 1.68821e-15 |
| Hourly B2 spray | 437.657904 | 67.295073 | 1.641405 | 3.92166e-15 |
| Multi 1 | 1508.999051 | 0.014054 | 0.001845 | 0.001422412 |
| Multi 2 | 4353.961417 | 0.043181 | 0.002656 | 0.000112805 |
| Multi 3 | 3824.796619 | 0.012655 | 0.002331 | 0.000002747 |

No pesticide left before treatment. Over 20,820 species rows the largest
scaled residual was 4.45e-16 or less. Multiply tile kg/ha by each local
area and sum **all** OFEs. P11 exported 0.001537964 kg pesticide via tiles.
Only terminal runoff, sediment and lateral loads enter `wq_inlet.py`.
Bottom losses remain separate. Tile never becomes internal runon.

For water, boundary CSV `tile_m3` and HBP volume sum local depth × area.
HBP depth is the equivalent over the whole hillslope. P11's boundary
sum was 1362.4212 m³. This aggregation deliberately covers every local
pipe, whereas Forest WSHPAS references the terminal plane. P11 was checked
by independent area conversion. Both `pass_day.rs` and `pass_boundary.rs`
already add imported tile volume once to subsurface water. No sediment,
chemistry or surface peak is inferred from it.

## Field check

[Field check](field.py) joins the Forest regional Eastern Corn Belt
`daily-targets.csv` to OFE 1 after the full preceding history. Daily rain
agreed within 0.0051 mm. The model keeps free drainage throughout.
Reported structure states group the observations only. The eight change
days remain separate. The B1 surface gauge has a different area.

| Water years 2016–18 | Days | Observed B2 mm | Daily mm | Hourly mm | Positive observations | Daily within ±50% | Hourly within ±50% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Open | 642 | 301.650 | 231.931 | 190.560 | 368 | 43 | 58 |
| Closed | 446 | 237.813 | 60.158 | 50.772 | 302 | 7 | 5 |
| Change | 8 | 3.408 | 1.665 | 0.955 | 6 | 0 | 0 |
| All | 1096 | 542.871 | 293.753 | 242.288 | 676 | 50 | 63 |

On 2015-10-01 the observed 0.020 mm compares with 0.454837 daily and
0.189533 hourly. Both missed the 12.077 mm peak difference on 2015-12-29
and the open-period 10.703 mm on 2017-05-05, predicting zero. Of 676
positive days daily was below the band on 329 and above on 297. Hourly
counts were 380 and 233. Both miss large events and overpredict many
small flows. No parameters were fitted.

## Follow-up on B2 flow timing and sample windows

The [B2 audit](b2.md) verified the release, tested each drainage decision
against native Forest and bounded the possible discharge under the assumed
geometry. B2 exceeded the 2.604 mm/day matrix limit on 65 days. The
20 mm/day management cap never limited these rates. Keep the current
defaults and the field gap visible.

The [four-layout comparison](geometry.md) found that the regional geometry
reduced open-period drainage and left the peak unexplained. Identical-input
drainage matched for every step. Three hourly alternatives exceeded the
cumulative water tolerance and one also exceeded the WAT tolerance.
Keep these exceptions visible when checking precision changes.

The [Forest review and soil sensitivity](runon.md) distinguish rainfall
redistribution, runoff attribution and a direct connection from runon.
All 24 six-hour storm cases missed April 5–7. The prior soil and matrix
rate limit are conditional. The observational work
is archived. No further B2 fitting or new drainage pathways are planned
under this assignment. Watershed chemistry and channel routing remain
separate work.
