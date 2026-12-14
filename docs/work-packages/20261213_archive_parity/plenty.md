# FRSOIL skips the second frozen layer after a shallower OFE

**Repaired and replayed.** See the [corrected results](#corrected-results).

The current OFE's soil, crop, ice and
geometry must determine its frozen conductivity. Another OFE's last
heat calculation cannot decide whether to use unfrozen conductivity.

[Symptomatic Plenty P8](../../../diagnostics/hillslopes/cloud/sy/symptomatic-plenty/wepp/runs/p8.run)
and [P17](../../../diagnostics/hillslopes/cloud/sy/symptomatic-plenty/wepp/runs/p17.run)
are inventory 1458 and 1467. Both use Dayton 2 SE WA weather, four OFEs,
soil 7778, KSFLAG 1, management 98.4, initial saturation 0.75, a
0.01 mm/h restrictive layer and hourly balance. Stage the archived
sidecars including the empty `wepp_ui.txt`. No chemistry is requested.
Run 1990–2010 in order with Forest `d4fde907ed61838e5b1c88cd76497b2472f9912f`
and Rust `9fdc688aaefef44c04ffe7578b9a6ddbd71c6c56`.

## First failure

On 1990/357 at hour 24, P8 FROSTN locates the lower front for OFEs
1 through 4 in layers 2, 2, 2 and 1. The last call uses a depth of
46.9761901 mm. In Forest `src/cpfrst.inc`, LNFRST is a scalar in
COMMON /PFRST/. FROSTN writes it at `src/frostn.for:388` before
the hourly updates. The next day's SOIL calls FRSOIL before WINTER.
At `src/frsoil.for:83`, every layer below LNFRST gets the unfrozen
conductivity without inspecting its ice.

On **1990/358, OFE 1**, the P8 front is 113.480769 mm deep. The
second 100 mm layer has 2.18478357 and 1.02788431 mm of ice in
its first two 10 mm cells. Both exceed the existing FRSOIL ice
criterion. P17 has 2.11601402 and 1.33106566 mm in the same cells.

The [scratch observer](plenty_trace.diff) calls production FRSOIL
twice. First it uses LOCATE on this OFE's FRDP, then restores the
incoming index and runs the original call. Only the latter supplies
SOIL. At each date below the index changes from 1 to 2 for the
controlled call. All other inputs stay fixed.

| Deck | OFE 1 date | FRDP (mm) | Original layer 2 SSCV (m/s) | Local layer 2 SSCV (m/s) |
|---|---|---:|---:|---:|
| P8 | 1990/358 | 113.480769 | 8.99999941e-6 | 5.19856647e-9 |
| P17 | 1990/358 | 115.385443 | 8.99999941e-6 | 7.71179298e-9 |
| P8 | 2009/350 | 166.895509 | 8.99999941e-6 | 7.10019821e-9 |
| P17 | 2009/350 | 166.897327 | 8.99999941e-6 | 7.28910798e-9 |

For an independent check, use the ten ice depths printed in metres.
Each cell is 0.01 m thick. For ice above 0.001 m, use the greater
of the crop floor (unfrozen K times 1e-5) and
`2.64860137e-6 * (1 - ice / (0.01 * 0.384817034))^(3 + 2 * 3.58552241)`.
Other cells use unfrozen K. Divide the layer thickness by the sum of
cell thickness divided by cell K. For P8 this gives 5.198574e-9
and 7.100202e-9 m/s in double precision on the printed inputs.

## Runoff on the unmodified histories

The largest daily runoff differences occur on OFE 1 on 2009/350.
On 2009/349 P8 has 20.40 mm of snow water and 103.97 mm of profile
water in Forest, versus 20.400002 and 103.97279 mm in Rust. On day 350
both receive about 11.02 mm of liquid. Before the storm the P8
suction terms agree within 0.00000002 m. The respective infiltration
conductivities are 4.08521883e-9 and 3.1730867e-9 m/s.

| Deck | Forest (mm) | Rust (mm) | Absolute gap (mm) | Forest sum (mm) | Rust sum (mm) |
|---|---:|---:|---:|---:|---:|
| P8 | 4.114054 | 4.7330194 | 0.6189654 | 320.185702976 | 322.54577397 |
| P17 | 3.137843 | 3.7246737 | 0.5868307 | 268.880317863 | 270.961826071 |

Each sum spans 30,680 OFE-days and counts routed water more than
once. See [output precision](package.md#baseline-coverage-and-results)
and the [12 fields per deck](melt_impact.csv). The controlled calls
establish the conductivity error. Quantifying its contribution to
runoff requires a full replay after repair.

## Reproduce the original failure

Run the [replay](plenty_trace.sh) from the Rust repository root.
Supply a Forest clone containing the revision above. Both source
trees are extracted into a new directory. The script checks the
first differing vertical conductivity in each history, compares
WAT and ELEMENT byte for byte and verifies all 24 metric rows.

```bash
work=$(mktemp -d)
bash docs/work-packages/20261213_archive_parity/plenty_trace.sh "$work/pair" ../wepp-forest
```

The [scratch Rust check](plenty_rust.diff) reads the four sets of
layer thickness, unfrozen conductivity, crop factor, Saxton parameters
and fine ice depths from the native observer. Rust
`Frost::conductivity` evaluates the current profile's cells.
All four layer 2 results matched the controlled native calls exactly
as `f32`. Both decks passed the byte and metric comparisons.

## Corrected results

The [Forest work-package and native replay](https://github.com/wepp-in-the-woods/wepp-forest/blob/77f6f327fbb3081ab3685af17b7a20b7802a8287/docs/work-packages/20261213_frsoil/package.md)
landed at `77f6f327fbb3081ab3685af17b7a20b7802a8287`.
Forest source `a47d6b5f755d57ae718686847a6dc78fc413ba9e` removes
the dependency on LNFRST from FRSOIL. It checks the current layer's
cells directly. The controlled four SSCV values above now hold
regardless of which OFE set the last hourly index. The first
1990/358 event and the later 2009/350 storm both pass on the
complete histories. WAT and ELEMENT matched byte for byte with
the observers enabled on each build.

Rust `082ddb565347baad85153d936ffab8b07cbc71f7` already inspected
local cells. A separate failure appeared on the clear control.
Averaging ten identical cells changed 8.99999941e-6 to 9.00000032e-6
m/s in the arithmetic mean. Both models now preserve the original
K exactly when no cell exceeds the existing 1 mm ice criterion.
This also covers equality. No freezing or thawing criterion changed.
The new test varies ice in layer 1 while checking layer 2 against
the mixed P8 input, then repeats with clear and boundary cells.
The test failed on the Rust parent and passes after repair.
All four same-input SSCV checks still agree exactly as `f32`.

On OFE 1 on 2009/350 runoff is now 4.733014 vs 4.7330194 mm on
P8 and 3.724694 vs 3.7246737 mm on P17. The maximum differences
moved to earlier events.

| Deck | OFE | Date | Forest (mm) | Rust (mm) | Maximum gap (mm) | Forest sum (mm) | Rust sum (mm) |
|---|---:|---|---:|---:|---:|---:|---:|
| P8 | 1 | 1998/361 | 22.41675 | 22.416702 | 0.000048 | 322.545872776 | 322.54577397 |
| P17 | 3 | 1995/9 | 7.40887 | 7.4090533 | 0.0001833 | 270.960905163 | 270.961826071 |

The largest daily profile water gaps are 0.010214 and 0.00542 mm.
The largest deep percolation gaps are 0.000901766 and 0.00019466 mm.
Both sediment gaps are below 0.0005 kg/m.

## Archive impact

All 1,674 outcomes held, including both malformed inputs and the
three Cook water-only fallbacks. Coupled runs used WEPP-WQ
`f2a99bf7906db066763f27a8f0bbb65ce84750c3`. Among 1,672 paired
histories Forest WAT or ELEMENT changed on 12. Rust daily CSV
changed on 177, including those 12. The [replacement rows](frsoil_impact.csv)
cover all 177, including one whose summary values did not change.
The [ordered replacements](package.md) reproduce all 20,064 metric
rows exactly.

| Maximum daily absolute gap | Smaller | Unchanged among affected runs | Larger |
|---|---:|---:|---:|
| Runoff | 4 | 168 | 5 |
| Peak | 8 | 165 | 4 |
| Sediment leaving OFE | 3 | 171 | 3 |
| Profile water | 13 | 162 | 2 |
| Deep percolation | 9 | 165 | 3 |

The largest increase in maximum runoff gap was 0.0001425 mm on
742. On 1987/37 OFE 1 Forest reported 4.781404 mm and Rust changed
from 4.7937255 to 4.793868 mm. The largest increase in maximum
profile gap was 0.0182 mm on 677. Its new maximum is 0.038 mm on
2023/155, 551.60 vs 551.638 mm. The corresponding maximum increase
for deep percolation was 0.00287055 mm on 637.

## Verify the repair

Run from the Rust root at the revision above with the Forest
work-package available in the sibling checkout. The native replay
extracts and builds its two pinned revisions. The original failure
script above stays tied to the historical Rust and Forest parents.

```bash
pkg=docs/work-packages/20261213_archive_parity
work=$(mktemp -d)
bash ../wepp-forest/docs/work-packages/20261213_frsoil/replay.sh "$work/native"
cargo fmt --all --check
cargo test --workspace --locked
cargo build --release --locked
hill="$work/native/fixed/src/wepp_hill"
python3 -B "$pkg/run.py" "$work/pair" "$hill" "$hill" target/release/wepp-forest-rs --only 1458 1467
python3 -B "$pkg/compare.py" "$work/pair" --only 1458 1467
diff <(grep -E '^(1458|1467),' "$pkg/frsoil_impact.csv") <(tail -n +2 "$work/pair/metrics.csv")
```

All 364 workspace tests passed. The fresh native replay and Rust
release executable reproduced the 24 metric rows above. For all
runs use the [archive commands](package.md#reproduce) with the fixed
Forest executable, the separate WEPP-WQ build and no ID filter.
Compare the resulting metrics with the ordered replacements.
