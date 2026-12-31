# R8 · Receiving water and sediment on exposed rock

29 December 2026 · [Campaign](../package.md) · [Soil input and migration](../../../run-files/v1/soil.md) · [Recorded results](results.csv)

**The fractional D0 calculation reproduced every decoded flux on seven Cedar hills. Hold the fully exposed sediment comparison for review.** Two controls with no mineral receiver conserved water and sediment, but delivered different sediment loads from the R2 experiment. No watershed or soil calibration was changed.

Forest-RS revisions `4daec3a8` (baseline), `e0f24a78` (compact reader) and `0d130a8b` (v2 soil and distributed solver). The [R2 prototype](../r2/README.md) and [R3 intact-rock treatment](../r3/README.md) supplied the scientific controls. The full Cedar passes come from [R4](../r4/README.md). The Aschoff remainder used in those experiments is confined to their replay. R8 makes no survey selection or substitution. Keep the [R7 selection receipt](../r7/README.md#audit-a-staged-soil) for each staged input.

## What crosses an OFE boundary

The soil document supplies an exposed fraction and an independent lower boundary for each mineral profile. Forest resolves specialization and preparation on each load. The v2 reader retains a partial bottom, measured zero conductivity and the existing 1.8 m computational ceiling. It rejects a soil on full exposure, missing soil elsewhere and preparation that would extend a profile. The [R6 example](../r6/boundary.soil.yaml) and [R7 native selection](../r7/example/selection.soil.yaml) both load.

For mineral fraction *s*, use the following accounting.

1. Snow, canopy interception and residue interception span the footprint. The wave receives *s* times local net water, plus incoming surface water. Scale intake capacity, suction, depression storage and pore space to that footprint. Return the exposed share of local supply at hour close. Keep the same routing geometry and clock.
2. Advance soil water, root extraction, evaporation and soil thermal state per mineral area. Multiply their fluxes and stores by *s* once for the footprint. Neighboring columns exchange cubic metres. With 25% exposure, 10 mm on 100 m² supplies 0.75 m³ to the mineral surface and returns 0.25 m³. An additional 0.4 m³ of lateral water enters 75 m² of soil at the donor depth or the bottom cell. Excess remains eligible for return.
3. With no mineral cells, bypass depth overlap. The example returns 1.4 m³ once. No mineral frost front, root withdrawal, deep drainage or local detachment is possible. Wet foliage can still evaporate water. The next OFE can absorb returning water. Keep recharge and terminal lateral discharge distinct.
4. Scale fresh rill and interrill supply by *s*. Use the existing no-rill branch on intact rock without imposing a thermal freeze. Incoming classes can deposit or continue. In the absence of a local texture, use the nearest upslope soil texture for transport calculations. There is no imported mineral source. Preserve management, including the current Armored Bare rule. No new rock-energy law, loose fines, fracture leakage or runon partition was introduced.

The solver reports soil stores per total area, with actual layer and frost depths. The [HBP 3.0 reader](../../../requirements/hbp-recharge.md) requires a positive entry count. For an empty OFE only the writer emits one empty slot, with zero thickness and zero layer values. The input retains the exposure fraction. The pass is a routing handoff. It cannot reconstruct a hillslope or identify its survey components. In particular the existing writer leaves interception IDs 103 and 104 at zero. Check canopy storage in the water Parquet table.

## Cedar histories

All comparisons start on 1 January 1980 and end on 31 December 2003. They include 8,766 real days per hill, including initialization. Inputs retain the GW8 Map climate, vegetation, terrain, snow, frost and bottom conductivity. Only the specified receiver changes. Each release process used one worker on the same host. Independent processes ran concurrently.

- On hills 143, 149, 178, 790, 793, 796 and 862, the [independent comparison](verify.rs) matched all 61,362 daily events or absences against D0. It compares lateral discharge, tile flow, recharge, event timing, surface discharge, peak, detachment, deposition, hourly series and all ten-minute water and class values. Hill 862 repeated byte for byte. The archived D0 experiment stored unscaled mineral snapshots. Its entire pass should therefore differ.
- The [state check](check.py) compares every D0 geometry, snow and frost-depth snapshot and verifies first-day retention and stores after area scaling. It checks every exposed slot for zero soil and frost and observes snow on each. The largest absolute daily hill residual in the 16 histories was 1.32 × 10⁻¹⁰ m³. Across the nine exposure controls, the absolute difference between summed pass detachment and deposition plus export was below 3 × 10⁻⁸ kg. These are rounded pass totals. Internal surface, soil, lateral, link and transport checks ran as usual.
- A separate [leap-year test](surface.py) uses the null profile on the P4 deck. All 366 days have zero mineral depth, capacity, soil water, frost water, lateral drainage and recharge. The pass delivers 11,478.574 m³ of water with zero detachment, deposition and class export. Maximum SWE was 33.167 mm. Peak daily canopy evaporation was 0.0895 mm. This caught an early implementation that disabled canopy demand with root depth.
- The [compact reader](../r4d/README.md) matched the earlier conversion on 22,721,472 days across 2,592 A, D0 and D1 passes. The two carryover examples retained gross exchanges. Annual decoding in reverse order reproduced the forward values for each new pass. The GW8 fork and pending-spill controls resumed across annual and buffered policies in both directions with one and four workers, preserving files and diagnostics. No new watershed benchmark or cross-platform deployment was performed.

### Why the fully exposed cases differ

R2 C retained a 1,520 mm placeholder for vegetation and texture. R8 removes it. On rock, canopy evaporation uses atmospheric demand limited by intercepted water. The transport calculation no longer uses texture inferred for exposed bedrock. These changes can affect timing and deposition. The two replays do not isolate the separate effects.

| Hill and contact | R2 C surface / lateral (m³) | R8 surface / lateral (m³) | Recharge in both (m³) | R2 C → R8 sediment export (kg) |
| --- | ---: | ---: | ---: | ---: |
| 149, terminal OFE 5 | 2,168,178.087 / 0 | 2,168,178.085 / 0 | 547,614.589 | 8,075.706 → 8,023.780 |
| 793, interior OFEs 2 and 3 | 1,973,053.896 / 1,308,797.128 | 1,973,194.335 / 1,308,656.292 | 257,115.008 | 3,050.111 → 2,798.840 |

First water difference and maximum daily surface difference, in m³, with R2 C first. Days are calendar ordinals.

| Hill | First | Maximum surface |
| --- | --- | --- |
| 149 | 1980 day 82, surface 525.393738 → 525.344177 | 1982 day 16, 3,623.979736 → 3,615.336670 |
| 793 | 1980 day 1, lateral 22.674084 → 22.674059 | 1989 day 310, 556.334839 → 578.590698 |

On 149, gross detachment stayed at 8,744.697 kg. Deposition increased from 668.991 to 720.917 kg. On 793, detachment fell from 3,847.274 to 3,526.327 kg and deposition from 797.163 to 727.487 kg. Surface and lateral changes largely cancel in total water. The 8.2% export difference on 793 warrants an explicit operator decision on the texture and canopy assumptions before accepting C equivalence. Neither control establishes an observed rock fraction.

### Runtime and memory

Each cell shows elapsed seconds / CPU seconds / peak KiB for a single full release history. The first three columns produced identical HBP bytes within each hill. D0 changes the input and generates more surface activity. These single comparisons do not establish a new performance margin.

| Hill | Baseline .sol | R8 .sol | R8 v2 zero rock | R8 v2 D0 |
| --- | ---: | ---: | ---: | ---: |
| 790, wet | 98.79 / 98.77 / 41428 | 98.66 / 98.64 / 40996 | 98.39 / 98.37 / 41164 | 128.05 / 128.03 / 52140 |
| 793 | 59.71 / 59.70 / 39396 | 59.58 / 59.57 / 39980 | 60.28 / 60.26 / 38852 | 83.25 / 83.24 / 40460 |

Full exposure at the specified contacts took 173.40 s on 149 and 227.15 s on 793. Retain the prior [performance decision](../performance.md). No additional routing domains were introduced.

## Reproduction

Run from the repository root with the [project Python environment](../../../python.md). Use a fresh scratch directory. These are manual checks against retained histories. The archive roots below are local to this study. See the [R4 replay](../r4/README.md), [R2 controls](../r2/README.md) and [GW8 checks](../../20261228_groundwater/gw8/README.md) to rebuild the inputs. Build the baseline separately at `4daec3a8` with `cargo build --locked --release` and supply its absolute executable path in `baseline`.

```bash
set -eu
p=docs/work-packages/20261229_rock_outcrop/r8
archive=/workdir/scratch/cedar-r4.VOLm1xJg
end=/workdir/scratch/cedar-r2.VtluslpM/end
checks=/workdir/scratch/forest-gw8.cUfVUdSA/checks
w=$(mktemp -d)
py=$PWD/.venv/bin/python
bin=$PWD/target/release/wepp-forest-rs
bash "$p/reader.sh" "$w" "$archive"
"$py" -B "$p/surface.py" "$bin" "$w/verify" "$w/surface"
"$py" -B "$p/replay.py" "$archive" "$w/hills" 143 149 178 790 793 796 862
for h in 143 149 178 790 793 796 862; do
    bash "$p/run.sh" "$baseline" "$bin" "$w/hills" "$h" D0
done
for h in 790 793; do
    bash "$p/run.sh" "$baseline" "$bin" "$w/hills" "$h" base legacy M
done
for h in 149 793; do
    bash "$p/run.sh" "$baseline" "$bin" "$w/hills" "$h" contact
    "$w/verify" "$h" "$end/C/$h/pass.hbp"
done
bash "$p/run.sh" "$baseline" "$bin" "$w/hills" 862 repeat
"$py" -B "$p/check.py" "$w/hills" "$archive" "$end" "$w/verify" > "$w/results.csv"
PYTHONPATH=docs/work-packages/20261228_groundwater/read_ahead \
    "$py" -B -c 'from pathlib import Path; import sys, verify; verify.resume(*map(Path, sys.argv[1:]))' \
    "$bin" "$checks" "$w/resumes"
```

[Staging](replay.py) reads each prepared mineral layer in the archived 7778 order. [Timing](run.sh) records each release process. [Reader verification](reader.sh) uses the original R4d comparison and compiles the independent pass comparison against Cargo's resolved input library. The [results](results.csv) include whole-pass SHA-256 values and raw timing. The difference columns compare D0 to archived D0 and contact to C. For other rows the comparison is byte identity within the control group. Separate times and RSS from the reproducible fields. Two reductions of the retained passes produced identical tables.

The baseline and R8 executable SHA-256 values were `01de514210292bd0d59472ee76f80845288ce5a17b335cbd866c718c6ba8e449` and `571a792966e8c44084a06863d1202400db46e3d6898acdacb75d6c37e146f90d`. The locked workspace suite passed 760 tests with six ignored. Four clock tests and all eight Python subhourly checks passed after updating the scratch driver patch. The subhourly diagnostic uses Git HEAD as its build source.
