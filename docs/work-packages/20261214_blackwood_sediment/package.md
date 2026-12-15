# Blackwood Creek sediment after streamflow calibration

**Completed. Keep 19 Pa as the baseline for further investigation.**
With the [calibrated hydrology](../20261214_blackwood_hydrology/package.md)
fixed, 10 Pa won on the 19 training events. It placed 11 of 17 later
events within ±50% of observed sediment, one more than 19 Pa. The cost
was a rise in all-day mass bias from +7.3% to +38.0%. Neither shear
reproduced the two largest storms. No project inputs or defaults changed.

![Ratios for 17 events and total loads. Lowering shear added 31 tonnes during the two floods and 2,080 tonnes outside the event windows.](events.png)

## Which predictions improved?

The primary hydrology uses Kcb 0.65, one quarter of the archived hillslope
bedrock conductivity, a 0 °C snow threshold and 0.04/day groundwater
recession. The [scores](scores.csv) use 1982–85 for fitting and 1 January
1986 through 29 September 1992 for validation. Previous studies have
examined the validation dates. They did not enter shear selection.

| Hydrology | Shear (Pa) | Fit within ±50% | Validation within ±50% | Event mass bias | All-day mass bias |
| --- | ---: | ---: | ---: | ---: | ---: |
| Archived (control) | 19 | 6/19 | 9/17 | −78.8% | −4.5% |
| Previous Kcb 0.75 (k75) | 10 | 6/19 | 12/17 | −74.3% | +31.5% |
| KGE fit (rock25) | 19 | 5/19 | 10/17 | −76.2% | +7.3% |
| KGE fit (rock25) | 10 | 6/19 | 11/17 | −72.9% | +38.0% |
| Kcb 0.65 alone (k65) | 10 | 6/19 | 11/17 | −73.1% | +38.2% |
| NSE fit at −1 °C (k65M1) | 10 | 7/19 | 11/17 | −60.1% | +49.3% |
| NSE fit at −1 °C (k65M1) | 25 | 7/19 | 8/17 | −66.2% | +2.0% |

Bias columns cover validation. At 10 Pa, the primary fit had four low
and two high [events](events.csv). Compared with 19 Pa it brought
15–18 January 1986 and 16–18 April 1992 into range. The 4–9 May 1989
event rose from 134% to 158% of observed. That event also explains the
one lost hit against the previous 10 Pa fit, which predicted 147%.

## Where the sediment went

The [daily partition](partition.csv) accounts for every validation day.
Totals below are metric tonnes. WEPP reports total export at element 892.
[USGS 10336660](../20261214_blackwood_hydrology/observed.csv) measures
suspended load. The modeled and gauged areas are 26.696 and 29.01 km².
These raw comparisons have no area or bedload correction.

| Period | Days | USGS | Hillslope input | Outlet at 19 Pa | Outlet at 10 Pa |
| --- | ---: | ---: | ---: | ---: | ---: |
| 13–22 February and 6–11 March 1986 | 16 | 5,228 | 384 | 472 | 503 |
| Other 15 events | 73 | 1,427 | 371 | 1,114 | 1,297 |
| Outside events, no hillslope surface runoff | 1,729 | 177 | 0 | 1,466 | 2,499 |
| Outside events, surface runoff without sediment | 363 | 278 | 0 | 1,079 | 1,552 |
| Outside events, positive sediment input | 283 | 376 | 1,687 | 3,904 | 4,478 |

The two floods carried 78.6% of observed event mass. The primary fit
reproduced 35.7% of their water volume and, at 10 Pa, 9.6% of their
sediment. The other 15 events together were 9.1% low in mass at 10 Pa.
Decreasing shear sent 90.7% of the added export outside the events.
The NSE hydrology with 10 Pa captured 80.6% of the two floods' water
and 25.6% of their sediment. Its higher all-day bias limits its use.

On 952 days outside events, hillslopes contributed no surface runoff
and modeled discharge was at or below observed. Export still exceeded
observed suspended load on 901 of those days at 19 Pa and 947 at 10 Pa.
The respective totals were 715 and 1,212 tonnes against 153 observed.
Excess water alone cannot explain this pattern.

**Next check.** Trace the channel sediment budget on 1 May 1987, the
largest simulated load in that subset. Mean flow was 1.35 m³/s versus
2.21 observed. Export was 7,625 kg at 19 Pa and 9,907 kg at 10 Pa versus
1,361 kg observed. Start with inflows and available bed material, then
check reach detachment, deposition and routing. Zero hillslope surface
runoff allows lateral flow, groundwater and channel inputs. The exported
mass minus hillslope input column (`net_channel_kg`) includes storage and
routing effects. It cannot measure gross channel detachment or establish
a model defect on its own.

## Reproduction and checks

From the Rust checkout at `20c1661b8a0c6e6513a010e713e9131e36616aa5` run

```bash
bash docs/work-packages/20261214_blackwood_sediment/run.sh
```

The [runner](run.sh) uses the hydrology package's archive and Python
dependencies. To reuse the five verified 13-year hillslope histories,
pass the hydrology runner's `full/` directory as the only argument.
The [replay](route.py) starts in January 1980 and includes two warm-up
years. It varies critical shear across 10, 15, 19, 25, 35 and 50 Pa for
each of the three frozen hydrologies. It changes all 306 channels in
both `pw0.chn` and V7778 `pw0.sol`, leaving erodibility at 1e-6 and
retaining the 586 hillslope passes and all other inputs per hydrology.

* [Scoring](analyze.py) uses the same [event dates](../20261214_blackwood_negative_sediment/windows.csv)
  as the corrected study. Maximize the count with modeled/observed mass
  between 0.5 and 1.5 inclusive, then minimize median absolute log ratio
  and distance from 19 Pa. Both 0 °C fits chose the lowest tested shear.
  At −1 °C, 25 Pa won the four-way tie on median error. Validation
  covers these choices, the 10 and 19 Pa references and earlier controls.
* [Checks](check.py) reconstruct the 36 windows from the 95th percentile
  of observed daily suspended loads across the scored record, with one
  day of padding on both sides and contiguous days merged. They verify
  training ranks, event classifications and the mass partition.
* [Boundary extraction](boundary.py) sums surface runoff and sediment
  across all 586 hillslopes per day. It verifies unique hills, complete
  calendars and finite, nonnegative values. [Daily records](daily.csv)
  give flow in m³/s, runoff in m³ and mass in kg for the validation
  configurations. CSV numeric output uses 12 significant digits.
* All 21 routes had 4,749 finite, nonnegative daily outlet records.
  Each shear replay preserved discharge, peaks and byte-identical
  `chan.out` and `chanwb.out`. The previous Kcb 0.75, 10 Pa outlet
  file reproduced byte for byte. [Full histories](totals.csv) include
  warm-up. At 19 and 10 Pa the primary fit exported 22,450 and 27,773
  tonnes respectively. The largest daily change was on 13 February
  1981, from 23,221 to 40,545 kg.
* A second run using the same frozen hydrology histories reproduced
  all 16 rerouted outlet files, the five CSV tables and the figure byte
  for byte.
