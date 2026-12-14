# Grand Lake thaw through the last soil cell

**Corrected in Rust.** Heat reaching the ice at the bottom of the
profile must cross the thawed portion of the last cell. Skipping
that resistance melted too much ice, changed spring evaporation
and affected runoff the following winter.

## First event

[Inventory 1526](../../../diagnostics/hillslopes/forest2006/skid-sandy-loam/p23.run)
is a single 254.6 m OFE with Grand Lake CO weather for 2020–2022,
Forest2006 skid sandy loam (2006.2, KSFLAG 1), restrictive conductivity
0.00036 mm/h, initial saturation 0.75, management 98.4 and hourly
balance. Retain `wepp_ui.txt`, `snow.txt` (0, 100, 250), `pmetpara.txt`,
`gwcoeff.txt`, `chan.inp` and `chntyp.txt`. No chemistry is enabled.

At the end of 2021 day 97, snow is gone and profile water is 51.02 mm
in Forest vs 51.020206 in Rust. Day 98 has no liquid input. At hour 15
only cell 30 contains ice. The thaw front is 381.995261 mm below the
surface. [Forest MLTTP](https://github.com/wepp-in-the-woods/wepp-forest/blob/a430e57c95d2b0089858a50c3f963b3d048aee4a/src/mlttp.for#L120-L127)
backs up to cell 29 at the bottom of the mesh. Visiting this empty
cell consumes the minimum one second. On [advancing to cell 30](https://github.com/wepp-in-the-woods/wepp-forest/blob/a430e57c95d2b0089858a50c3f963b3d048aee4a/src/mlttp.for#L272-L357),
flag 3 places 1.9951765 mm of thawed soil above the ice.

Rust `841fed275d51f5fcc90fb94fa5788a65cee1db5d` advanced the
clock but retained the resistance to cell 29. In `ca31c75c64fa86fd3a181132ede571f974ccafe5`,
the existing completed-cell calculation handles that visit too.
The pinned openWEPP `ce22bcd` frost helper recomputes the heat path
in its thaw loop. The Rust runner retains Forest's per-cell updates.

| Same native inputs at 2021/098 hour 15 | Parent Rust | Forest and corrected Rust |
|---|---:|---:|
| Resistance (m² K/W) | 0.517312825 | 0.520016611 |
| Heat flux (W/m²) | 37.0385590 | 36.8459816 |
| Ice left (mm water equivalent) | 1.1455987 | 1.14766776 |

At a surface temperature of 19.1605225 °C, the corrected path delivers
36.8459816 × 3599 = 132608.69 J/m². Independently, reducing ice from
1.54351455 to 1.14766776 mm at 335000 J/m² per mm requires
132608.67 J/m². The difference is consistent with single precision.
The [regression](../../../src/continuous/frost.rs) also checks
13.3873411 mm residual frozen thickness, liquid fraction 0.100927956
and conservation including the frozen-zone reserve. It fails on the
parent at the residual ice assertion.

An existing one-second test passed on the parent and initially failed
after the change. Its 100 mm soil layer had zero pore capacity despite
holding liquid at 30% by volume. Actually visiting the cell now routes
the excess. The fixture uses the existing 50% porosity control to
isolate travel time. Its expected ice and tolerance are unchanged.

## Full-history response

| Quantity (mm) | Forest | Parent Rust | Corrected Rust |
|---|---:|---:|---:|
| 2021/098 layer 1 available liquid before evaporation | 3.77160287 | 3.7587557 | 3.7716106 |
| 2021/098 evaporation | 1.54 | 1.5314264 | 1.536572 |
| 2021/099 profile water | 49.60 | 49.524807 | 49.597294 |
| 2022/060 profile water | 52.29 | 52.34834 | 52.2851 |
| 2022/061 liquid input | 15.06 | 15.058418 | 15.058418 |
| 2022/061 FIN | 8.85767397 | 8.7649617 | 8.857675 |
| 2022/061 runoff | 6.111221 | 6.2039332 | 6.111220 |

The last layer's FRZW at 2021/098 water balance entry is
−0.055999357 mm in Forest, zero on the parent and −0.056000208 mm
afterwards. This quantity subtracts dry-point water in the frozen
depth. Physical ice is the sum of fine-cell SLSIC. The native WAT
file reports 0.02 mm of physical ice at the end of the day.

## Reproduce

From the Rust repository with Forest
`a430e57c95d2b0089858a50c3f963b3d048aee4a` available locally,
run the [paired replay](skid_trace.sh). Its [trace patch](skid_native.diff)
runs only in scratch. The script compares WAT and ELEMENT to clean
Forest, prints all 30 fine-cell inputs and both visits, and replays
1,096 days against each Rust revision. The probe log also records
FIN followed by layer pairs of ST and FRZW at water balance entry
(OPEN) and before evaporation (ET), all in metres. For the equivalent
Rust probe, print `daily_fin`, then each layer's `st` and `ice` before
the first hourly `column.percolate` call and before evaporation in
a scratch copy of `src/continuous/mod.rs`.

```bash
pkg=docs/work-packages/20261213_archive_parity
work=$(mktemp -d)
bash "$pkg/skid_trace.sh" "$work/skid" ../wepp-forest
cargo test --locked --lib skid_thaw_reaches_the_open_part_of_the_last_cell
cargo fmt --all --check
cargo test --workspace --locked
cargo build --release --locked
```

## Archive results

The largest daily runoff gap on 1526 fell from 0.0927122 to
0.000007 mm. The new maximum is on 2021/093, 12.19857 vs 12.198563 mm.
Over 1,096 days Forest totals 124.874147252 mm and Rust went from
125.316235851 to 124.874147282 mm. WAT prints Q and deep percolation
with seven significant digits, profile storage and evaporation to
0.01 mm. Rust prints round-trip single precision.

The [full replay](package.md#reproduce) used the clean Forest build
above and the separate WQ binary from
`f2a99bf7906db066763f27a8f0bbb65ce84750c3`. All 370 tests passed
and all 1,674 expected outcomes held. Native WAT and ELEMENT were
byte-identical. Of 1,672 paired histories, 58 Rust daily files
changed. Maximum daily Q gaps shrank on six, held on 50 and grew
on two. Apply the [183 updated rows](skid_impact.csv) after the
Tahoe update to reconstruct all 20,064 comparisons.

* On [bed 36, archive 1503](bottom_freeze.md#corrected-replay),
  maximum profile water, evaporation and deep percolation differences
  fell from 0.29709, 0.2882884 and 0.11218434 mm to 0.00499,
  0.00498982 and 0.000004 mm. The Q maximum stayed at 0.000004 mm.
* On 1514 the maximum Q gap rose from 0.000016 to 0.000039 mm
  (2022/061, 8.394548 vs 8.394509 mm). On 1510 it rose from
  0.000007 to 0.000009 mm (2021/093, 14.34078 vs 14.340789 mm).
