# Connected tile supply and the B2 hourly discrepancy

**Donor defects repaired. Independent histories remain open.**
Forest e8d2cc1afb55c58e7299f60618616bf58ef4301c and Rust
9a38a60c74e5e5a4b87bcdc8bf6839d94581f9da both withdrew from layer 7
at the 1 m pipe, even though that layer is entirely below the pipe.
Both also used surface COCA to determine excess in every donor.

Forest bebedaa5f1479f811887cfea12086733a0fdda50 and Rust
4275b9b46c6dfae5b0039113d10244b91eaf884f use the upper donor at
an exact boundary and each layer's own air correction. In Rust the
same excess calculation serves the wet scan and both drain branches.
No changes to demand, geometry, soil inputs, chemistry or acceptance
thresholds. The [prior result](../20261213_sediment_precision/package.md)
is retained on its original revisions.

## Physical check

For [OFE 1, 2016 day 33 hour 4](event.in) the original 1 m pipe
withdrew 0.007898 mm from layer 7. Layer 6 had only 0.004448 mm
above field capacity corrected for its own entrapped air and ice.
The other eligible layers were dry. Both corrected routines withdraw
that available amount from layer 6 and leave layer 7 unchanged.
The interior pipe control shifts the pipe to 0.99 m and varies surface
COCA and donor ice with local excess fixed. Three Rust checks failed
on the parent including the [archived B2 steps](b2_steps.txt). They
pass after correction. The earlier fixtures remain unchanged.

## Reproduce

From this Rust repository use a Forest checkout containing the matching
work package and git history. The native script stages scratch builds
from the exact parent and correction, with published WEPP-WQ
f2a99bf7906db066763f27a8f0bbb65ce84750c3. WQ is disabled on B2.

~~~bash
p=docs/work-packages/20261213_hourly_tile
work=$(mktemp -d /workdir/b2-XXXXXXXX)
export TMPDIR="$work"
unset WQ_RESEARCH_REV
cargo test --workspace --locked
cargo build --release --locked
bash "$FOREST/tools/build_wepp_wq_pair.sh" /workdir/WEPP-WQ "$work/pair"
bash "$FOREST/tools/build_wepp_wq_library.sh" /workdir/WEPP-WQ "$work/lib"
python3 -B "$FOREST/$p/replay.py" "$work/lib" "$work/traces"
WEPP_TILE_TRACES="$work/traces" cargo test --release --locked --test tile_inlet -- --ignored
python3 -B docs/work-packages/20261213_sediment_precision/native.py "$FOREST" "$work/fixtures"
cmp "$p/b2_steps.txt" "$work/fixtures/b2_steps.txt"
# The last comparison in this command fails. Keep its complete staged histories.
python3 -B tools/replay_tile.py "$FOREST" "$work/pair/wepp_hill" "$work/tile"
python3 -B docs/work-packages/20261212_tile_inlet/b2_steps.py "$FOREST" "$work/tile" "$work/steps"
python3 -B "$p/differences.py" "$work/traces" "$work/steps" | diff "$p/differences.csv" -
~~~

All 300 ordinary Rust tests passed. On Forest inlets the release test
matched the native withdrawal and eight closing liquid stocks exactly
for 1,826 daily and 43,824 hourly steps. On Rust inlets the native
probe also matched saturated thickness on every step. The water,
disabled-drain, capacity, multi-OFE and treatment checks ran successfully.

## Independent 2014–2018 histories

Volumes below are daily HBP values in m³ over 90,000 m². Compare
the original V2006.2 Hoytville deck with all p2 files, empty wepp_ui.txt
in hourly mode only, no soil overrides and the existing rotation control.
The table uses calendar year/day. The ignored tile_pass check reports
all schedules before failing at the existing 0.0001 m³ limit.

| Mode | Forest total | Rust total | Largest gap on | Forest | Rust | Absolute gap |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| Daily | 35648.380844 | 35648.327534 | 2016/039 | 10.189713 | 10.130033 | 0.059680 |
| Hourly | 26687.916455 | 26687.599284 | 2016/033 | 15.577295 | 15.091145 | 0.486151 |
| Rotation | 22094.026213 | 22094.046329 | 2018/089 | 4.703254 | 4.711300 | 0.008046 |

The parent daily and rotation histories agreed and the hourly maximum
was 0.710802 m³ on 2016/033. Correcting just the layer boundary brought
all schedules under the limit but failed the independent local-excess
check. Changing only COCA preserved the parent histories and still
drained layer 7. With both corrections, differences in available
supply appear in tile fluxes.

[Every unequal daily or hourly step](differences.csv) includes the
entering layer 5 and 6 stocks. At 2016/033 hour 4, Forest entered with
38.206264 mm and Rust with 38.200863 mm in layer 6. Both withdrew down
to 38.199037 mm. The difference of 0.005402 mm explains the daily
volume gap to HBP precision. On 2018/113 two hourly differences cancel
in the daily sum before rounding.

Next trace the first unequal stocks, already present at winter handoff
before percolation on 2014/003. Layer 3 entered with 0.02117253095 m in
Forest and 0.02117252909 m in Rust. On 2016/026 hour 13 the layer 5–6
transfer merits separate comparison near PERC's 95% saturation switch.
Scratch checks changing the lateral threshold arithmetic, percolation
comparison and unfrozen conductivity left the peak gaps unchanged.
Restoring SAXPAR/SAXFUN expression order in scratch changed the
differences without resolving them. Those experiments are excluded.
