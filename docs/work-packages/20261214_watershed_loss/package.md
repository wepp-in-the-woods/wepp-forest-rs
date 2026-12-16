# Direct watershed LOSS reports

**Implemented and verified** at Rust `4ac07968ef895c73feb6218e6e886e40e0342f8f`,
parent `2379824cc7418cf4a505aea6c69c41fa52c68038`. The [CLI](../../user-guide.md#direct-wepppy-parquet)
writes eight summaries alongside the existing MC4 reports in the same
staged publication. No text report is required. The [implementation](../../../src/interchange/loss.rs)
keeps one annual and one full-period accumulator per hill and channel.

## Quantities and contract

The schema source is WEPPpyo3 `5e3540f684c8606f4140afcd72ed5a21df5ab85f`,
`wepp_interchange/src/loss.rs`. WEPPpy `32d8efa320e54a017a879e7b6a1c09d670e8b478`
reads the averages through `watershed_loss.Loss`. The pinned openWEPP
`ce22bcd` publisher needs its own simulation frames. We use the
[existing Arrow writer](../20261214_direct_parquet/package.md) to publish
`loss_pw0.all_years.*` with calendar years and `loss_pw0.*` with
`average_years`. Annual hill schema version is 2. All others use 1.
Every table has its own `table` key. Dates must cover the requested years.

| Suffix | Independent checks |
| --- | --- |
| hill | WSHRED reads each HBP slot before groundwater admission. Add tile to subsurface flow and retain dry-day baseflow. Use m³ for water, kg for detachment, deposition magnitude and delivered mass, ha for area. Delivery is the sum of concentration times surface volume. |
| chn | Use every reach. Element ID is hill count plus channel number. Sum inlet before local runoff, channel lateral volume, routed water, gross detachment in kg and export in tonnes. Only the average carries contributing area. Preserve the legacy spelling `Subsuface Flow Volume`. |
| out | Area is the last reach's contributing area. Precipitation volume uses climate depth times area. The supported channel driver has zero irrigation. Sediment delivery ratio is outlet export divided by total gross detachment, zero with no detachment. Divide totals by years for average rates. Areas and ratios retain their physical definitions. Chemistry is unavailable, so pollutant and phosphorus values are null. |
| class_data | Use outlet particle properties and each class's accumulated export before the downstream REAL concentration conversion. Divide class mass by total mass for the reporting period. The fraction has an explicit empty units string. |

Forest `b96bfced25b7388e930100693f5549df93375a99` ANNCHN and ENDCHN
describe the strict 2.205 lb display limit as about 1 kg. We apply it to
the whole year's or run's export with positive discharge. Crossing the
limit adds five particle rows. All sediment amounts stay in the other
tables. A regression exercises adjacent representable values, equality,
empty flow and a three-year total above the limit with a mean below it.

**Reporting choice.** Direct water volumes sum daily routed discharge,
including recession flows. WSHDRV calls WSHRUN for pre-routing volumes
above 0.001 m³. WSHRUN accumulates TRUNY before WSHPEK calls WSHCHR.
Consequently native LOSS and the sum of native routed events can differ.
On M4 with the same Rust HBP inputs, Forest prints 16,514.3 m³/year in
LOSS and its daily EBE totals 49,591.12 m³ over three years. Rust LOSS
gives 16,531.729584 m³/year and closes against 49,595.188753 m³ routed.
Direct hill baseflow includes all HBP days. For hill 2 it averages
6,717.022634 m³ versus 6,716.8 in native LOSS. These differences are
visible independently of Arrow schema compatibility.

## Verification

Run the [replay commands](../20261214_direct_parquet/package.md#replay)
with the pinned Forest Linux executable available through Git. The
[combined replay](../20261214_watershed_tc/replay.txt) at Rust `5d7917a`
includes timing. The M4 P1/P2/P23 run uses the original V9003 hills,
V7778 channel, hourly sidecars and 600 s point sampling from day one.
All eight Arrow schemas match the converted Forest report including
metadata, keys and units. WEPPpy read 3 hills, 1 channel, 11 outlet
metrics and 5 classes with no loss_pw0.txt. Annual counts were 9, 3, 27
and 15. All particle fields matched at printed precision. The independent
HBP and daily series checks passed. Text outputs matched the parent
byte for byte. The previous five watershed tables matched with metadata.

The largest Rust versus Forest EBE volume difference was 3.133729 m³
at year 2 day 287, element 4, with 21.056271 versus 24.19 m³. Sediment
differed most on year 1 day 263, with 1,095.659754 versus 1,095.67 kg.
Period totals were 9,207.632459 and 9,207.70 kg. Forest prints both
daily quantities to two decimals. An independent `tools/replay_m4.py`
baseline check stops at day 2 INFPAR depth 0.013355212 m versus expected
0.0143533833 m. The parent and updated binary gave identical frost
traces and text histories on those native baseline passes.

### Kamloops network

Stage the [archived edde-ca-20261014 project](../20261212_watershed_validation/networks.csv)
in scratch space. Copy the original runs, keep the 2060 climate,
V7778 channel, management, hourly mode, PM and groundwater files. With
WQ off, change the 53 pass extensions to .hbp and regenerate with the
pinned Forest hill executable. In pw0.run remove the ASCII pass and
initial-condition filenames, add the fourth No after the EBE filename,
and insert pw0.imp after pw0.chn as in the M4 binary control. Run once
with the original outlet-only chan.inp and once with the last two
records set to 21 and the list 54 through 74. Read the eight files with
PyArrow and compare with metadata enabled. All matched as EBE grew
from 366 to 7,686 rows. Group the all-channel Rust water_events.csv
by element, reading discharge as f32 before summing in f64. Maximum
annual differences were 2.91e-11 m³ for discharge, 1.09e-11 kg for
export and 3.64e-12 kg for detachment. Outlet totals were
2,029,706.411486 m³ and 25,894.258531 kg.

## Next action

Retain the consumer and aggregation checks on schema changes. Investigate
water and snow differences separately from the reports. Pond routing,
watershed chemistry, legacy PASS and derived products remain open.
