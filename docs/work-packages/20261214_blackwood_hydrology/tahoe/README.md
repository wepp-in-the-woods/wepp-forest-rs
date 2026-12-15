# Observed Blackwood at Lake Tahoe

The Rust fit tracked daily discharge better than all six archived current-condition runs on the same 9,039 days. It still missed 16.3% of the measured volume. The published BC1 results show much better long-term water yield.

![January 1990 to September 2014 monthly pattern and flood hydrographs. Lowering the snow threshold improves the first flood day but reduces June flow.](comparison.png)

## Matching the historical period

The [WEPPcloud Part II study, Table 2](https://research.fs.usda.gov/download/treesearch/64460.pdf#page=6) evaluated Blackwood Creek (BC1) from 1 January 1990 through 30 September 2014. The first row below is reported by the authors. The remaining rows use approved [USGS 10336660](https://waterdata.usgs.gov/monitoring-location/USGS-10336660/) daily discharge and the same calculation for each run. Negative bias means low simulated volume. The paper's reported bias is shown as a magnitude.

| Source | Daily KGE | Daily NSE | Monthly KGE | Volume bias |
| --- | ---: | ---: | ---: | ---: |
| Published BC1 | 0.610 | 0.590 | 0.690 | 0.1% magnitude |
| July 2020 observed archive | 0.575 | 0.569 | 0.591 | −16.7% |
| August 2020, 10 Pa | 0.581 | 0.584 | 0.634 | −8.1% |
| December 2020, watershed 62 | 0.560 | 0.573 | 0.629 | −7.9% |
| December 2022, watershed 62 | 0.505 | 0.558 | 0.589 | −14.4% |
| Rust, archived inputs | 0.557 | 0.644 | 0.593 | −29.4% |
| Rust, Kcb 0.65 only | 0.693 | 0.703 | 0.736 | −16.2% |
| Rust, KGE fit | 0.694 | 0.704 | 0.737 | −16.3% |
| Rust, NSE fit at −1 °C | 0.687 | 0.731 | 0.668 | −15.7% |

* The [site-specific project](https://doc.wepp.cloud/lake-tahoe-2020/) has several Blackwood variants. The explicit July `lt_obs` archive uses 50 Pa. The [paper, Table 3](https://research.fs.usda.gov/download/treesearch/64460.pdf#page=9) reports 10 Pa. None of the six outlet files reproduced the published statistics. The paper describes local downloads and calibration. The production archive alone cannot identify the exact published deck.
* July used 684 hillslopes, 329 channels, observed Daymet mode, Kcb 0.95, initial groundwater 200 mm and baseflow 0.04/day. Its median hillslope restrictive-layer conductivity input was 0.756 mm/h. The current archive has 586 hillslopes, 306 channels, ObservedPRISM, initial groundwater zero and the same recession coefficient. Its median input was 0.00076 mm/h before applying the 0.25 multiplier. The chapter on streamflow in [Dobre et al.](https://forest.moscowfsl.wsu.edu/engr/library/2022/Dobre2022d/%28D%29Dobre_et_al._2022_J_Hydrology_WEPPcloud_Part_II.pdf#page=5) describes Daymet and 0 °C for Tahoe. These differences prevent attribution to the executable alone.
* The July archive covers 1990–2016. Across all 9,862 days its daily KGE/NSE was 0.588/0.549 versus 0.698/0.699 for the Rust KGE fit. Removing 1990–91 from the published window to allow the older model to warm up gives 0.573/0.574 versus 0.697/0.705. On 1993 through September 2014 alone, beyond the previous comparison, the figures were 0.572/0.572 versus 0.697/0.704. No threshold or coefficient was refitted.
* The 1 January 1997 daily mean was 56.63 m³/s observed, 26.60 in July's archive, 42.68 for the KGE fit and 52.53 for the NSE fit. On 2 January the corresponding values were 55.78, 15.21, 21.11 and 25.94. All simulations drained too quickly on the second day. Mean May flow was 3.40 observed, 1.77 in July's archive, 2.17 for the KGE fit and 2.04 for the NSE fit. The next check should isolate climate forcing and restrictive-layer inputs on the same network.

## Evidence and reproduction

Read-only checks ran on `wepp1` on 14 December 2026 between 19:08 and 19:15 PST (UTC−08:00). Commands included `hostname`, `pwd`, `date -Is`, catalog filtering, targeted metadata and soil reads, and streaming output files from `/geodata/weppcloud_runs` with `tar`. No production job was launched. [Archive identifiers](archives) correspond in order to jul20, aug20, sep20, oct20, dec20 and dec22 in [scores](scores.csv). [Checksums](sources.txt) identify the channel output files. The two archived July outlet volume fields agreed exactly.

Run `bash docs/work-packages/20261214_blackwood_hydrology/tahoe/compare.sh` at the Rust repository root with archive read access and the prerequisites of the [calibration](../package.md). The [comparison script](compare.sh) runs the five [frozen settings](grid) locally from January 1980 through December 2016 at Rust 20c1661. All five reproduced the original 1980–92 daily outlet records byte for byte. The only extension was run duration. The USGS daily series agreed with the previous observations on overlapping dates to within 5 × 10⁻¹² m³/s.

[Scores](scores.csv) use daily outlet volume divided by 86,400, complete monthly means and complete October–September water-year totals. The 1,419 estimated days in the paper period are also excluded in a sensitivity check. The CSV labels paper, common, extension, overlap, post_spin and jul_full refer respectively to 1990, 1992 and 1993 starts through September 2014, 1990 and 1992 starts through 29 September 1992, and the full July archive. All starts are 1 January.

## What 0.756 mm/h represents

The July 2020 value is the median lower-boundary input across hillslopes.
The area-weighted median is the same. Neither statistic is a field estimate
of basin bedrock conductivity.

July hill 101 and current hill 324 share SSURGO map unit 1652213. Both
headers give 0.21 µm/s for a paralithic Cr horizon. The
[2020 generator](https://github.com/rogerlew/wepppy/blob/44b1d67bee5438ebc53e8064cbb55608201a866e/wepppy/soils/ssurgo/ssurgo.py#L956-L959)
converted that value directly to 0.756 mm/h. The
[2023 parameter change](https://github.com/rogerlew/wepppy/commit/cdf7339069d7)
added a separate factor of 1/1,000 for a bedrock proxy, yielding 0.000756
mm/h or 0.00076 in the current file. Both use an imposed 10,000 mm
lower-layer thickness. The scaling is a modeling assumption. See the
[WEPPpy history](https://github.com/rogerlew/wepppy/blob/32d8efa320e54a017a879e7b6a1c09d670e8b478/wepppy/soils/ssurgo/ssurgo.md#L420-L453).

On 14 December 2026 at 19:19 PST, a read-only tar stream from wepp1
retrieved the July hillslope soil and slope files. The old rule reproduces
all 684 footers. Of these, 175 hills (29.2% of hillslope area) have 0.756.
Where no restrictive layer was detected, 154 hills (12.7%) inherited the
last soil horizon's conductivity, 25.2–558 mm/h. The newer generator uses
0.01 mm/h for that case. The newer rule also has a precision limitation.
On 178 current hills (29.8%), 0.0005 µm/s becomes 0.0000018 mm/h after
conversion and scaling, then prints as zero at five decimal places.
Rust treats this as impermeable at the lower boundary.

For a controlled sensitivity check, copy the current Kcb 0.65 trial's
hill 324 inputs and sidecars into scratch. Run Rust 20c1661 with
`run p324.run --output daily` from 1980 through 1992. Change only the
third field of the final `1 10000.0` line in the private soil file.
Sum each column for simulation years 3–13 and divide by 11.

| Boundary input (mm/h) | Precipitation (mm/yr) | Surface runoff | Lateral flow | Deep percolation | Transpiration |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.00076 | 1546.9 | 474.8 | 401.8 | 6.8 | 699.1 |
| 0.756 | 1546.9 | 12.9 | 18.5 | 1075.4 | 446.3 |

This isolates a hillslope response. Deep percolation can return as
baseflow. The example does not determine outlet yield, validate either
conductivity, or verify the exact July 2020 executable.
