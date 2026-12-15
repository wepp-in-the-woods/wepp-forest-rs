# Blackwood sediment with corrected Bieger channel widths

**Completed. Use corrected geometry for future runs and keep 19 Pa as the
reference shear.** The WBT upstream-area error affected all 306 reaches.
Correcting it increased the outlet width from 0.5 to 5.4 m. The 19 Pa run
still exported 1,463 tonnes on days outside events without hillslope
surface runoff, against 177 tonnes of suspended sediment observed at
USGS 10336660. The geometry correction explains very little of that gap.

![Fourth-order median width increases from 0.305 to 4.7 m. The 19 Pa export totals are nearly unchanged for both the flood and non-event groups.](widths.png)

## Refit and validation

The [hydrology fit](../20261214_blackwood_hydrology/package.md) remained
fixed at Kcb 0.65, quarter bedrock conductivity, 0 °C snow threshold
and groundwater recession 0.04/day. We reused all 586 Rust hillslope
passes from January 1980 through December 1992. After two years of
warm-up, the [six shear trials](scores.csv) used the same 19 events from
1982–85 and the same ranking as the [original calibration](../20261214_blackwood_sediment/package.md).
We maximized the count within ±50% of measured mass, breaking ties by
median absolute log ratio and then distance to 19 Pa. At 10, 15, 19,
25, 35 and 50 Pa the counts were 6, 5, 5, 5, 5 and 4. **10 Pa again
won at the lower edge of the tested grid.**

| Widths | Shear | Validation hits | Event load bias | All-day load bias | Without hillslope runoff¹ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Archived | 19 Pa | 10/17 | −76.16% | +7.35% | 1,466.0 t |
| Corrected | 19 Pa | 10/17 | −76.15% | +7.43% | 1,462.7 t |
| Archived | 10 Pa | 11/17 | −72.95% | +37.99% | 2,499.4 t |
| Corrected | 10 Pa | 11/17 | −72.93% | +37.96% | 2,493.3 t |

¹ The [partition](partition.csv) includes 1,729 days outside the observed
event windows with no hillslope surface runoff. USGS measures suspended
load and WEPP reports total export. Masses are metric tonnes, without
area adjustment. The 2,464 validation days run from January 1986 through
29 September 1992. Earlier studies examined these dates.

* No [event](events.csv) entered or left the ±50% band at either shear
  after correcting width. The corrected 10 Pa fit had four low and two
  high events. Its February and March 1986 floods together yielded 504
  tonnes against 5,228 measured. Hillslopes delivered 384 tonnes and
  channels detached 120 tonnes with zero reported deposition. Lowering
  shear from 19 to 10 Pa added 31 tonnes to those floods and 1,031
  tonnes to the days without hillslope surface runoff outside events.
* [Daily discharge](flow.csv) validation KGE changed from 0.568845 to
  0.569208, NSE from 0.5740 to 0.5754 and volume bias from −23.78%
  to −23.83%. Channel surface area approximately doubled from 3.60 to
  7.42 ha using the archived reach lengths. The [water budgets](sources.csv)
  show that local channel input rose from 207,035 to 405,122 m³ and
  the net channel loss term rose from 242,354 to 508,052 m³. Outlet
  volume fell by 67,176 m³. Hillslope inputs were unchanged.

## Why the large width correction had little effect between events

On [1 May 1987](may1.csv) at 19 Pa, 239 reaches detached sediment
under each geometry. Outlet export fell from 7,625.01 to 7,622.13 kg,
versus 1,360.78 kg observed. Reach 739 widened from 0.4 to 1.0 m while
its detachment changed from 585.23 to 585.09 kg. The corrected model
still detached sediment on every one of the 1,729 days, with a median
151 reaches at 19 Pa and 212 at 10 Pa.

Routed width affects channel area, storage and the hydrograph. The
sediment calculation in [sediment_section](../../../src/channel.rs)
can solve for its own eroding width using discharge, friction slope,
bare roughness and critical shear when the bed is erodible. The
alternative branch uses the supplied bottom width. The deep erodible
bed means the solver can use the first branch throughout this run.

A [scratch control](held_width.patch) held the corrected water routing
fixed and restored the archived width, focal parameter and initial bed
width only for sediment. Both water reports, daily volumes and peaks
matched the corrected run exactly. Comparing corrected export with this
control isolates the direct effect of width in the sediment calculation,
including changes in sediment supplied by upstream channels.

* At 19 Pa, this direct effect was zero on all 1,729 days. The 3.34 t
  decrease on those days came through water routing. At 10 Pa, the direct
  effect totaled −0.11 kg out of a 6.11 t decrease.
* At 19 Pa only 10 of 4,749 days had any direct change, including three
  during validation. On 25 October 1991, the largest validation change,
  reported deposition fell from 3,826 kg to zero and export rose from
  135,697 to 139,565 kg. Over all validation days, deposition fell from
  7,332 kg to less than 1 g and detachment fell by 1,024 kg. This
  explains the slight increase in total export.
* During warm-up on 13 February 1981 the 19 Pa export rose from 23,221
  to 39,965 kg, the largest daily difference in the full replay.
  Deposition fell from 16,742 kg to zero. At 10 Pa the largest change
  across the full record was +103 kg on 4 March 1991.

**Next check.** Retain the rebuilt widths. Check the sediment solver's
effective eroding widths and shear against representative channel cross
sections and mobile bed material. The deck assigns 900 m erodible depth
and erodibility 1e-6 everywhere. The [previous controls](../20261214_blackwood_channel/package.md)
show why a global reduction in erodibility would sacrifice storm skill.

## Geometry, model checks and reproduction

The archive `/wc1/runs/th/throbbing-sylvan` used Bieger widths. Replaying
[WBT 7713639](https://github.com/rogerlew/weppcloud-wbt/commit/77136396eed02e8f707a92218345bc25ebe4553b)
on the original D8 rasters preserved the subcatchment grid and every
network column except upstream drainage area. [All 306 areas](blackwood_widths.csv)
matched upstream-node flow accumulation minus one cell, multiplied by
900 m². At outlet element 892 the area rose from 0.1539 to 28.8873 km².
[Geometry checks](geometry.py) reproduce Peridot widths from
1.24 × area^0.435 with area in km². The slope file rounds to tenths
of a metre before WEPPpy applies a 0.305 m minimum. The different
Peridot minimums have no effect at this precision. Of the routed
widths, 200 increased, 32 decreased and 74 stayed the same.

Rust `20c1661b8a0c6e6513a010e713e9131e36616aa5` and native Forest
`23918d27f54dde8e45ee55b244080f1091fec517` with WEPP-WQ
`f2a99bf7906db066763f27a8f0bbb65ce84750c3` routed identical HBP 2.1
passes at both reference shears. [Comparisons](comparison.csv) match
element 892 by date. Both engines gave the same validation event
classifications. Rust exported 42.79 kg more at 19 Pa and 55.25 kg
more at 10 Pa over 13 years. Both largest daily differences occurred
on 1 July 1980, −2.99 and −3.61 kg respectively. Native EBE prints
mass and volume to 0.01 kg and 0.01 m³ and peak flow to 0.00001 m³/s.
[Daily results](daily.csv) and [paired controls](pairs.csv) use 12
significant digits. Direct changes use full precision before rounding.
The [19 Pa](budget19.csv) and [10 Pa](budget10.csv) observers reproduced
the release channel and outlet reports byte for byte. The largest absolute
daily network sediment residual was 0.543 kg.

Run from the Rust checkout with the [channel package prerequisites](../20261214_blackwood_channel/package.md),
Rasterio and PyArrow. Set `FOREST_BIN` or `FOREST_ROOT` and `WQ_ROOT` as
in that package. Set `WBT_BIN` to the fixed Whitebox executable and
`PERIDOT_BIN` to WEPPpy's `wbt_abstract_watershed` at `32d8efa32`.
The [runner](run.sh) defaults to the local paths used here. Supply the
prior hydrology workspace's `full/rock25` as an optional argument to reuse
the passes as in this study. All substitutions are confined to scratch.

```bash
bash docs/work-packages/20261214_blackwood_widths/run.sh
```

Whitebox SHA-256 was `fad79e67c4307eb76b3661245afe23de05b12adcc8546c7216868ac7660db94c`.
Peridot SHA-256 was `31b51155c29ecc7f9b9898b136f0989efb023776e220c74d7c35687727340353`.
