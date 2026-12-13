# Grand Lake P23 surface thaw stopped with 38 minutes left

**Corrected in Rust.** On [1502](../../../diagnostics/hillslopes/forest2006/bed-0.00000036/p23.run)
the surface thaw stopped at a flagged cell with negligible ice.
This left enough heat unused to melt 0.234 mm of ice farther down.
The thaw correction reduced the maximum daily runoff gap from
1.428807 to 0.002048 mm. A second correction to the frost depths
brought it to 0.002029 mm. The first comparison below isolates thaw.

Compared Rust `546f859d3bd97f9e14ada557a6a048efff11137f` and
`1fa64880388dc55286794562ae230f95c28a216f` against Forest
`61bcd8a83c079102be01b9ae9f0ffd0ee5ee490e`. The complete history
covers one OFE over 2020–2022, 1,096 days, soil 2006.2, KSFLAG 1,
management 98.4, high severity fire on sandy loam, a 0.00000036 mm/h
restrictive layer and hourly balance. The staged inputs include the
empty wepp_ui.txt, snow.txt and pmetpara.txt. No chemistry is active.

## First large split in the top layer

On 2020/343 Forest ended with 108.14 mm total profile water and Rust
with 108.14071 mm. The next day had no precipitation or snow. At hour
13 the two surface temperatures were 6.936919 and 6.936916 °C, and
thaw depths were both 24.631 mm to three decimals. Cell 4 had flag 2
and zero frozen thickness. Its ice equivalent was 9.09494702e-12 m
in Forest and zero in Rust.

The [Rust regression](../../../src/continuous/frost.rs)
`grand_lake_top_thaw_continues_past_a_trace_of_ice_or_an_empty_flag`
supplies the ten native surface cells, residue, density and temperature
to the production solver. Both models also ran with exactly zero ice
in cell 4. The parent stopped even with the native trace of ice.
It calculated heat consumed by subtracting two single-precision values
near 158,000 J/m². Cell 4 required only 0.003047 J/m². Subtraction
returned zero and the loop discarded the rest of the hour. With zero
ice a separate positive-melt check stopped the loop.

[Forest MLTTP](https://github.com/wepp-in-the-woods/wepp-forest/blob/61bcd8a83c079102be01b9ae9f0ffd0ee5ee490e/src/mlttp.for#L421-L448)
uses ice times latent heat divided by flux for a complete melt.
A partial melt takes the remaining time. Lines 443–445 document the
one-second minimum as a way to advance the clock through thin cells.
Rust now uses the same timing for surface and bottom thaw. An independent
test checks both adjacent floating-point values around one second.
The pinned openWEPP ce22bcd helper in
`hydrology/support_helpers_mod/coupling/frost.rs` has the original
consumed-energy stop.

| Cell | Entering ice (mm) | Heat flux (W/m²) | Seconds used | Final ice (mm) |
|---|---:|---:|---:|---:|
| 3 | 0.299085019 | 76.4420547 | 1310.71155 | 0 |
| 4 | 9.09e-9 or zero | 69.1733398 | 1 | 0 |
| 10 | 0.420766475 | 34.2597961 | 2288.28857 | 0.186747668 |

The independent melt calculation is
`34.2597961 × (3600 − 1310.71155 − 1) / 335000000` metres.
The test also checks the residual frozen thickness (1.7825875 mm),
liquid fraction (0.131451532) and conservation of ice, liquid and
ponded water. Forest and Rust reached 98.217 and 98.215 mm thaw
depth at hour 14 on the full replay. Rust previously reached 95.982 mm.

| OFE 1, mm | Forest | Rust parent | Rust corrected |
|---|---:|---:|---:|
| 2020/344 layer 1 available water before evaporation | 2.31775 | 2.50231 | 2.31778 |
| 2020/344 layer 2 available water before evaporation | 1.40970 | 1.07171 | 1.40967 |
| 2020/344 evaporation | 0.52 | 0.549234 | 0.518027 |
| 2021/33 runoff | 0.5832301 | 0.5471788 | 0.5829032 |
| 2021/92 runoff | 18.70572 | 17.276913 | 18.703691 |
| 2022/61 runoff, largest remaining gap | 10.50952 | 10.816899 | 10.511568 |
| 2020–2022 runoff | 173.714673 | 170.492176 | 173.716299 |

## Surface marker above deeper frost

The thaw correction exposed a separate difference on [1532](../../../diagnostics/hillslopes/forest2006/young-forest-clay-loam/p23.run),
young forest on clay loam with the same climate, years, soil version,
KSFLAG, management version and hourly mode. On 2021/21 Rust produced
0.020995 mm of runoff and a peak of 0.13068001 mm/h. Forest had no
event. The previous evening's profile water was already 155.10 mm
in Forest and 155.2546 mm in Rust.

On 2020/343 at hour 3, FRZNG set the top cell's flag to 2 with
zero frozen thickness. Restoring liquid to the dry point left
1.74622983e-10 m of ice in Forest and zero in Rust. The parent
required positive ice for this flag to mark the start of freezing at
the surface. [WATDST lines 343–510](https://github.com/wepp-in-the-woods/wepp-forest/blob/61bcd8a83c079102be01b9ae9f0ffd0ee5ee490e/src/watdst.for#L343-L510)
uses the flag to distinguish a thawed interval below a new front
from thawed soil open at the surface. The distinction affects the
next hour's surface temperature and heat flux.

The [native experiment](marker_trace.diff) transfers the residual
ice to liquid immediately before WATDST. A second control clears
only the flag. The two controls have identical water stocks.

| Forest inputs | THDP (mm) | TFRDP (mm) | TTHAWD (mm) | FRDP (mm) | Frozen thickness (mm) |
|---|---:|---:|---:|---:|---:|
| Observed flag 2 | 0 | 0 | 61.53862 | 280 | 218.46135 |
| Flag 2, zero ice | 0 | 0 | 61.53862 | 280 | 218.46135 |
| Flag 0, zero ice | 61.53862 | 0 | 0 | 279.99997 | 218.46135 |

Cell 7 has 8.4613692 mm frozen at its base. The open interval is
therefore 70 minus 8.4613692 mm. The marker adds no frozen thickness.
The matched Rust test
`grand_lake_surface_marker_preserves_the_open_interval_after_dry_point_restoration`
failed at THDP = 0.06153862 m for flag 2 with zero ice.
Rust `cfc69b06b6fe3a28bd0278dd4803a875048c0412` now uses the flag
with zero thickness above deeper frost. The depth calculation reads
the cells without changing water stocks. On 2021/21 both runs now
have zero runoff and peak. On 2021/92 Forest runoff was 20.04942 mm
and Rust moved from 20.097612 to 20.049452 mm.

## Archive replay

The first correction changed 254 Rust daily files. Maximum daily runoff
gaps decreased on 28 and increased on 15. The second correction resolved
the increases on 1504 and 1532. The table shows the largest daily
runoff gaps over the complete histories.

| ID | Parent (mm) | Thaw only (mm) | Both (mm) | Forest total (mm) | Final Rust total (mm) |
|---|---:|---:|---:|---:|---:|
| 1502 | 1.428807 | 0.002048 | 0.002029 | 173.714673 | 173.714766 |
| 1504 | 0.017093 | 0.037342 | 0.000025 | 324.365977 | 324.365930 |
| 1508 | 0.158247 | 0.158497 | 0.000126 | 328.130459 | 328.129399 |
| 1524 | 0.541816 | 0.0396111 | 0.000166 | 327.065149 | 327.066910 |
| 1527 | 0.4180505 | 0.000537 | 0.000537 | 136.539531 | 136.537168 |
| 1530 | 0.044049 | 0.081351 | 0.081351 | 154.035390 | 154.077562 |
| 1532 | 0.037544 | 0.048192 | 0.000033 | 315.952305 | 315.952690 |

All 1,674 statuses held, including two expected input failures and
three water-only fallbacks. Only Rust daily files changed. Relative
to the parent, the [combined replacement metrics](thaw_impact.csv)
cover 256 histories. The marker correction alone changed 39 relative
to the thaw correction. See the [package](package.md) for output
precision, period sums and the order of earlier replacements.
Coupled cases used WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3`.

| Largest daily absolute difference after both changes | Smaller | Same among changed files | Larger |
|---|---:|---:|---:|
| Runoff | 38 | 208 | 10 |
| Peak | 35 | 211 | 10 |
| Sediment leaving OFE | 11 | 235 | 10 |
| Total soil water | 30 | 217 | 9 |

The largest runoff increase was on [tall grass sandy loam 1530](../../../diagnostics/hillslopes/forest2006/tall-grass-sandy-loam/p23.run).
On 2021/92 Forest reported 16.72977 mm, Rust 16.773819 before and
16.811121 after. The absolute period-total gap fell from 0.118529 to
0.042172 mm. The other nine increases in maximum daily runoff gap were
at most 0.000141 mm each. Keep 1530 open for a separate trace.
For 1502 the final peak gap is 0.00093994 mm/h and the profile water
gap is 0.01841 mm. The peak gap on 1532 fell from 0.13068001 mm/h
after the first correction to 0.0004963 mm/h after both.

## Reproduce

Use the Rust repository root and a Forest clone with the pinned merge.
The [driver](thaw_trace.sh) builds the native executable in scratch,
applies [MLTTP](thaw_trace.diff) and [WATDST call site](marker_trace.diff)
instrumentation there and checks unmodified and observed WAT and
ELEMENT files byte for byte for each deck. The zero-ice and flag
controls are separate replays. The driver checks both the heat
calculation and the depth partition.

```bash
pkg=docs/work-packages/20261213_archive_parity
work=$(mktemp -d)
bash "$pkg/thaw_trace.sh" "$work/trace" ../wepp-forest
cargo fmt --all --check
cargo test --workspace --locked
cargo build --release --locked
native="$work/trace/native"
python3 -B "$pkg/run.py" "$work/pair" "$native" "$native" \
    target/release/wepp-forest-rs --only 1502 1532
python3 -B "$pkg/compare.py" "$work/pair" --only 1502 1532
diff <(grep -E '^(1502|1532),' "$pkg/thaw_impact.csv") <(tail -n +2 "$work/pair/metrics.csv")
```

Repeat with the earlier Rust release binaries and fresh pair directories
for the two intermediate comparisons. All 358 workspace tests passed
at the final revision. In thaw.log, CELL records index, flag, frozen
thickness (m), ice (m) and volumetric liquid content. MELT records
layer, cell, elapsed seconds, demand (J/m²), flux (W/m²) and thermal
resistance (m² K/W). RESULT records layer, cell, seconds used, ice,
frozen thickness and liquid content. In marker.log, FINE adds a
layer index before the CELL fields. DEPTH reports the five depth
columns in the control table in metres.
