# Channel geometry · revision 2 · 18 December 2026

**Historical results at `3d6396b`.** The [routing minimum follow-up](../20261218_channel_routing_minimum/package.md) supersedes the advice below about small positive routing grades. The evidence and recommendations for terrain and profile producers still apply.

**Revision 2 decision.** Retain the Forest defaults and the original paired deck. The historical gradient at Blackwood Creek element 910 remains unresolved. A small positive input should pass through. For a nonpositive integrated mean retain the native numerical substitutes, 0.0001 m/m for routing and 0.000001 for channel soil and timing. Neither estimates the historical energy gradient.

[Methods, builds and commands](methods.md) · [325 reaches](audit.csv) · [Connected profiles](anchors.csv) · [Event and period budgets](budgets.csv) · [Residuals](checks.csv)

**Next action for terrain and profile producers.** In Peridot's `write_channel_slp`, compare the simplified profile integral before formatting with the read-back integral. Flag a lost positive mean with TOPAZ ID, contributing stations, units, represented length, fall and the conditioning increment. Retain full precision in diagnostic output. The [scratch transformation](audit.py) writes extra digits only where an entire positive mean vanished. Gate any production serialization revision on the origin of that residual slope, checks on genuine flats, adjacent links and short diagonal cells, and a versioned comparison of affected watersheds. WBT should distinguish enforced drainage increments from resolved relief in the handoff. WEPPpy can surface the flag alongside the final channel ID and file. No upstream files were edited.

Obtain surveyed thalweg and simultaneous water-surface elevations across the two junctions and along 907–910–912 at known flows, with the lateral tributaries tied to the same datum. Repeat at 840 and 858 and seek historical cross sections or imagery before reconstructing 1980–86. A plausible modern grade is sufficient for sensitivity work. The paired observation needed to select a hydraulic grade is missing. Do not tune to yield, impose a minimum positive grade, average neighboring slopes automatically or add a reach exception.

## Where the fall went

1. The unconditioned 30 m DEM falls 0.156372 m from row 117 column 278 to 116,279. After conditioning, elevations are 1932.34130859 and 1932.34087859 m. The 0.000430 m difference matches the project's flat increment in `relief.diagnostics.json`. It reports successful conditioning without fallback fill. That tiny positive fall maintains drainage direction. It carries little evidence about the real bed. WBT prints both elevations as 1932.341 m and fall as 0.000 m. This tabular precision loss does **not** feed the slope writer.
2. WBT's northeast D8 step spans 42.426407 m. The downstream cell belongs to 912. Peridot owns one cell here, uses the 30 m single-cell convention and duplicates its positive flow-vector slope 0.000010135197 m/m at both endpoints. Its unrounded represented fall is 0.000304056 m. There is no simplification on that reach. The four-place writer emits two zeros. WEPPpy copies both to pw0.slp. The resulting 30 m by 5 m reach is channel 285, TOPAZ 424. Its routing substitute implies 0.003 m and the soil substitute 0.000030 m.
3. The separate 1 m [Sierra Nevada B22 samples](terrain.csv) fall 0.703491 and 0.637817 m across the same nominal nodes. A 15 or 30 m search for the lowest pixel includes uncertainty in lateral position. At 30 m the disks share 511 pixels at 910, one at 858 and none at 840. Transform EPSG 32610 cell centers to 26910, take disks about the containing 1 m cell centers and reject any masked or truncated window. All passed. No inference of independence from the project DEM or historical channel position is warranted.

| Element (TOPAZ) | WBT length / deck m | Raw / conditioned WBT fall m | Deck fall m | Modern local fall m, 15 / 30 m | Three-link terrain grade m/m, 15 / 30 m |
| --- | ---: | ---: | ---: | ---: | ---: |
| 840 (1124) | 114.853 / 72.4 | 0.50549 / 0.50549 | 0.26477 | 0.23254 / 0.06580 | 0.003780 / 0.006011 |
| 858 (944) | 60 / 30 | −0.39575 / 0.06519 | 0.03300 | 0.08630 / 0.05884 | 0.005784 / 0.006623 |
| 910 (424) | 42.426 / 30 | 0.15637 / 0.00043 | 0 | 0.70349 / 0.63782 | 0.009971 / 0.008574 |

858 has a credible low local grade. Its first positive ordinate and rounded zero give a mean of 0.0011. The neighboring terrain gradient is several times larger. At 840 even the local terrain estimate varies by a factor of 3.5. Neither neighboring relief nor the sign of raw DEM fall is sufficient for a replacement rule.

## Producer and network checks

The [input hashes](geometry.sha256) distinguish the unprepared straightforward-periodical project, the prepared original and the corrected geometry. The historical reconstruction used WBT df62f57 and 77136396eed02e8f707a92218345bc25ebe4553b. In `whitebox-tools-app/src/tools/hydro_analysis/hillslopes_topaz.rs` the path sum includes the last link into the junction. The channel table writes three decimals. The two netw.tsv versions differ only in all 325 upstream areas. The original at 424 was zero, the corrected area 25,149,600 m². All tested grids match. Original project widths differ at 240 final records. The paired slope and structure files match `fresh/rust-width/runs` byte for byte. The prepared original pw0.str matches too, while its pw0.slp has the earlier widths.

The archived production study pins WEPPpy b6a9610 and the Peridot binary from acc3d59. The local Peridot source is 27f4e198a7536b4383c4735909c1ca7fba3560b7. Its `src/wbt/wbt_watershed_abstraction.rs` loads subwta, relief, flovec and fvslop. In `src/watershed_abstraction/watershed_abstraction.rs`, walk_channel sorts owned cells by descending REAL elevation and takes per-cell fvslop. The multi-cell Parquet scalar instead uses endpoint relief over owned distance. Both original and corrected channels.slp preserve the same stations and slopes. At WEPPpy 86e3f20a8301917847218d69521e26218de1c626 and the archived revision, `wepppy/nodb/core/wepp.py::_prep_channel_slopes` converts 2025.8 to 99.1, wraps negative azimuth, applies the minimum width (0.305 m here), removes elevation and order and copies the other two lines. The original project metadata alone cannot regenerate the corrected widths.

The [audit](audit.py) joins each old Parquet wepp_id and one-based chn_enum to TOPAZ ID, corrected metadata, GeoJSON, D8 and subwta. All 2,784 owned cells match, including every outgoing FV slope recomputed in binary32 from conditioned drop and orthogonal or diagonal spacing. All 324 parent links match pw0.str and enter the receiving head. The outlet owns its terminal cell. Thirty links own just one cell, 16 of those span a diagonal. Summed link length falls from 98,202.866 m between WBT nodes to 87,506.478 m on the producer support and rounds to 87,506.9 m. Changing length would also change footprint, reserve, local water, loss and travel time. No length correction was proposed or applied.

Read the metre columns of [audit.csv](audit.csv) as successive comparisons. Node fall sums to 18,796.784 m after conditioning. Owned endpoint fall totals 17,484.814 m, counting zero between identical endpoints of a singleton. Sampling forward slopes as station ordinates and integrating over represented lengths gives 17,193.422 m. The last sample may describe the step into a different reach. In `flowpath_collection.rs`, Douglas–Peucker on normalized position and slope at tolerance 0.01 reduces 197 profiles. The 99-point cap never binds. Fall becomes 17,219.538 m, with 77.377 m of absolute changes and a largest single change of 1.95948 m at 797. Rounding stations and slopes to four places and lengths to tenths gives 17,219.762 m, with 1.387 m of absolute changes. These sums describe all links. Each path has its own elevation difference. Of 1,897 printed ordinates, 17 positive values on 13 reaches round to zero. Exactly one mean is nonpositive. All other 324 pass through, including 840 and 858.

## What Forest reads

The pinned openWEPP ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2 `crates/openwepp-watershed-orchestrator/src/lib_mod/network_frame.rs` projects input stations to metres and retains the ordinates. Forest's two numerical protections come from native input.for and profil.for. [Extracted calculations](native.py) from 3ac8e81ff53378a364ec7f3ea62eea3f53829688 matched both Rust gradients exactly on six profile sets × 325 reaches. This comparison covers the input calculations. R3 and the Rust HBP 2.2 watershed histories are separate from native execution.

- [channel_slopes](../../../src/channel.rs) sums trapezoids in reverse REAL order and divides by the last station. The discontinuity at zero protects hydraulic and profile calculations. The physical basis for the two magnitudes is unknown. At zero the routing grade jumps upward relative to an arbitrarily small representable positive mean. The precision trial measures the effect of crossing that boundary. Geometry supplies the routing mean directly to parabolic Manning depth via √S, celerity and MC4 coefficients. The [soil path](../../../src/continuous/channel_water.rs) uses the profile mean for solar geometry, surface storage and drainage. [WSHTC](../../../src/channel_tc.rs) length-weights the profile mean on the chosen path and uses its 0.375 power in the denominator.
- [Interval routing](../../../src/channel_interval.rs) passes the shared geometry and outlet endpoint mean to [R3](../../../src/channel_r3.rs). R3 uses sin(atan(S)) in sediment_section for effective width and stress and uses normal depth in mixing time. The separate sediment_friction_slope routine includes critical outlet controls for the older spatial calculation. R3 does not call it. Loose storage does not change bed geometry.

## Coupled tests and results

The isolated `single` trial applies 0.00997072044 m/m through pw0.slp and adds 0.299122 m of profile fall (0.296122 m above the routing substitute). The `precision` trial restores only the erased producer mean, below the hydraulic substitute. These trials isolate two explanations.

For `joined`, hold the original integrated fall between the outer junctions of 907–910–912. It is 1.8555 m over 240 modeled metres, versus 2.688715 m over 312.426 mapped metres on conditioned terrain. Use relative drops from the four modern 15 m searches to distribute those 1.8555 m. This assumes the deck-scale total is fixed and modern relative relief is informative. The three drops change from 1.0395, 0 and 0.816 m to 0.859366, 0.419031 and 0.577103 m. The middle grade becomes 0.01396769 m/m. The first inner node rises 0.180134 m, reducing 906's fall equally. The second drops 0.238897 m, increasing the falls on 908 and 909 equally. Hold the tributaries' upstream anchors. All links remain downhill. The model reads back 1.855500033 m on this path. The [transformation](profiles.py) uses constant grades at existing stations, sufficient for these mean-based consumers.

`all15` and `all30` repeat this operation for the three nonoverlapping neighborhoods, including 832–840–845 and 853–858–860. The two additional fixed falls are 0.584274 and 1.684853 m. [All 17 changes](anchors.csv) include tributaries. Residuals after REAL readback were below 0.00000006 m on the three paths. Unchanged records retain their original bytes. The modern samples supply plausible scenarios. No probability is assigned to them.

| 1980–86 | Peak shear at 910 Pa | Bed at 910 kg | Network bed kg | Fresh kg | Outlet kg | Outlet m³ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original / noop | 1.421 | 304,182.5 | 1,843,931 | 1,063,952 | 605,435 | 195,043,529 |
| Precision | 0.183 | 669,681.6 | 2,191,563 | 1,117,336 | 311,187 | 195,043,516 |
| Single | 108.504 | 18.6 | 1,560,006 | 1,043,555 | 868,964 | 195,043,533 |
| Joined | 141.843 | 1.8 | 1,567,004 | 1,051,793 | 870,204 | 195,043,532 |
| All 15 m | 141.843 | 1.8 | 1,640,850 | 1,056,559 | 801,124 | 195,043,532 |
| All 30 m | 148.018 | 1.7 | 1,656,378 | 1,059,778 | 788,815 | 195,043,527 |

The merged parent independently reproduced the [R12 results](../20261218_hydrograph_routing/package.md#connected-histories) to published precision. Relative to the parent the joined trial loses 276,927.762 kg of loose bed, 0.000579 kg of suspension and 12,158.574 kg of fresh supply. That accounts for 264,769.189 kg more export. Gross pickup rises from 13,013,203.839 to 13,027,079.813 kg and deposition falls from 14,857,135.295 to 14,594,083.508 kg. Both are internal transfers. At 910 the parent rejects 271,138.567 kg for capacity and settles 33,043.952 kg with no pickup. Preserving only the drainage increment raises rejection to 629,865.948 kg. In the joined trial, rejection falls below a gram and 5,504.730 kg is picked up.

[Other deposits](displacement.csv) matter. Joined adds 21,819.921 kg at 912 and 1,673.114 kg at 933. At 15 m the broader reconstruction moves 96,015 kg more into 845. At 30 m it puts 159,389 kg more into 840 instead. The 858 closing store falls from 36,486 to about 23,600 kg in both broader trials. The path after 910 is 912, 916, 918, 921, 923, 926, 928, 931, 933, 936, 938, 943, 945, 947, 949, 950.

### Floods and melt

| Window | Original → joined outlet kg | Original → joined bed gain at 910 kg | Original → joined network bed gain kg |
| --- | ---: | ---: | ---: |
| 25 October 1982 | 6,324.440 → 78,434.731 | 76,950.714 → 76.875 | 243,477.976 → 170,813.845 |
| 13–22 February 1986 | 662.628 → 662.298 | 36.269 → <0.001 | 1,110.831 → 1,108.531 |
| 6–11 March 1986 | 504.767 → 503.804 | 37.322 → <0.001 | 624.126 → 620.828 |
| 6–30 June 1986 | 52,483.487 → 52,329.352 | 2,745.169 → ≈0 | 81,789.827 → 81,042.055 |

The October event gives the largest daily export change. On day 298 the opening bed at 910 was 128,365.550 kg originally and below a gram in joined. Inflow was 82,327.246 versus 82,250.570 kg. Original capacity rejection alone took 76,205.394 kg. Joined picked up only 71.791 kg that day. The export change comes primarily from passage of incoming load. The two winter events and June melt have no comparable capacity blockage at 910.

[Outlet hydrographs](waves.csv) have their largest ten-minute mean difference on 24 September 1981 ending 22,800 s, 0.445631 → 0.454521 m³/s. The largest WSHTC difference occurs the next day, 2.106912 → 2.103691 h. Both solved period peaks occurred at 24,000 s on 25 October 1982, 36.300995 → 36.300999 m³/s. Peak times differed on 104 days. The [largest daily peak change](extremes.csv) was 0.229710 → 0.231266 on 7 September 1985. The largest daily volume change was 26,592.688 → 26,581.992 m³ on 3 December 1985 following 10.692 m³ less network storage the preceding evening.

Net network loss rose from 492,242.082 to 492,243.042 m³ and closing routed water fell from 606.468 to 604.063 m³. Outlet reach loss alone was 21,253.66 → 21,253.67 m³ in rounded text. Across all cases the maximum daily water residual was 0.119 m³ per reach and 0.404 m³ for the network, with absolute period residual below 0.84 m³. Small period differences approach accounting precision. Maximum daily [class and source](classes.csv) residuals were below 3 × 10⁻⁹ kg and period residuals below 4.2 × 10⁻⁸ kg. The maximum cut discrepancy was below 6.58 × 10⁻⁹ kg.

### Shared storm duration

[Off-path differences](offpath.csv) begin at 911 on 25 January 1980 in the single trial. Previous duration changed from 28,800 to 25,200 s. WeatherMemory::routing carries the last eligible local duration in deck order. Channel water takes the maximum with upstream support. The serial weather scan precedes parallel route levels. Only 911 changed outside the single path. Replacing previous duration with the original trace restored all 911 records exactly. The held trial exported 868,964.484597 versus 868,964.484559 kg. Joined affected five off-path reaches and the wider trials 19 and 21. The largest off-path peak change was 0.000140 m³/s at 849 on 26 January 1986. Treat this legacy dependency separately from geometry. No independent evidence supports changing that clock here.

## Independent controls and verification

The [Mallorca TOPAZ project](topaz.sha256) declassified-ruse has 58 hills, 23 reaches and one flat input, 78 (channel 20, TOPAZ 54). Four owned cells flow southwest. The REAL endpoint drop is 0.000061035 m over 21.213 m. Parquet reports 0.00000287722 m/m but FVSLOP.ARC already contains four zeros. More digits at the writer cannot recover this case. Preserve its fallback. All 10,957 days matched byte for byte across the two watershed output trees, with 4,192,112.727 m³ and 24,340.945 kg exported. Grand Lake's 894 m, 0.03 m/m reach retained its positive grade and gave byte-identical outputs on both one-year runs, 8,570.038 m³ and 4,816.487 kg. These controls establish reproducibility and coverage of two different zero mechanisms. No independent energy slope has been measured.

Single wall times on a shared host were 85.219 s for Blackwood hills and 247.651 s for the parent watershed. Observed no-op, precision, single, joined, all15, all30 and held took 267, 308, 310, 308, 310, 309 and 293 s. Clean joined took 301 s and the two step-report runs 292 and 293 s. Some runs overlapped. Do not interpret the differences as speed estimates.

The [analytical controls](test_profiles.py) cover the integral, simplification threshold, serialization and anchored confluence. The Rust test checks the actual parser, mixed sign and neighboring REAL cancellation values, rejection of malformed records, independent Manning discharge recovery and shear direction. The existing declassified-ruse regression including 5 × 10⁻⁷ remains intact. The following passed, with 11 run-file and Parquet tests and 573 workspace tests passing, four ignored.

```bash
cargo fmt --all -- --check
cargo test --locked channel_profile_drop_and_hydraulic_response --bin wepp-forest-rs
cargo test --locked flat_channel_uses_distinct_routing_and_soil_gradients
cargo test --locked --test run_files --test parquet
cargo test --workspace --locked
cargo build --release --locked --bin wepp-forest-rs
python -B docs/work-packages/20261218_channel_geometry/test_profiles.py
```
