# Disturbed peak rates and openWEPP

**Investigated 2026-12-14.** The large wepp_260430 peaks are consistent
with compressing daily soil return into short rainfall-excess intervals.
The [openWEPP hourly method](https://github.com/rogerlew/openWEPP/blob/6a5da664d206070706752e6764986eb5347bf91e/docs/work-packages/20260809-hourly-peak-runoff-authority-closure-001/package.md)
offers a useful test for Rust. Its aggregation preserves water and sums
concurrent sources. Its soil calculation puts every positive saturation
return in the first hour on this sample. Check the timing of the inputs
before using the resulting peaks to calibrate erosion.

## How often does peak runoff exceed peak rainfall?

The [Disturbed replay](../20261214_disturbed_equifinality/package.md)
provides 60 distinct single-OFE inputs from 96 treatments with a shared
McKenzie climate, 2000–2099. Each run starts at the beginning of the record.
The comparison includes 46,745 slope-days with positive 260430 and Rust
peaks, positive climate peak intensity and no Rust melt flag. These are
repeated simulations of common storms. Other models can have additional
liquid supply on these dates. The climate comparator is the peak intensity
before interception, in mm/h.

| Model | Above rain | Above 2× | Above 5× | Above 10× | Median peak on the 2,007 legacy exceedances (mm/h) |
| --- | ---: | ---: | ---: | ---: | ---: |
| wepp_260430 | 2,007 | 849 | 171 | 17 | 46.10 |
| Forest | 631 | 42 | 0 | 0 | 7.11 |
| Rust | 632 | 42 | 0 | 0 | 7.11 |
| openWEPP, maximum hourly mean | 1,741 | 548 | 11 | 4 | 6.86 |

Only 111 of the legacy exceedances also exceed rain in openWEPP.
None do in current Forest or Rust. The 632 Rust exceedances are all
return-only days by Rust source classification. Stored water can contribute
to runoff, so an exceedance alone cannot establish an error.
[Counts and quantiles](exceedance.csv) include separate source groups.

![Rates relative to rain, and the relationship between redistributed return and legacy peak.](rates.png)

## What the historical routine did

In the parent of MIXPEAK, Forest `src/irs.for` lines 566–604 add daily
surplus divided by active excess duration to positive excess intervals.
[All 2,007 days](legacy_exceedances.csv) had surplus, positive duration,
zero legacy melt and runoff depth no greater than rain. The two forcing
peaks agreed to within 0.000002 mm/h. The median returned fraction was 92%
and the median active duration was 56.5 minutes. The median added rate was
39.59 mm/h, compared with 2.31 mm/h for the median maximum hourly return.

* The added rate alone exceeded peak rainfall on **1,486** days. The
  largest actual modeled hourly return never exceeded peak rain on these
  2,007 days.
* Even assigning all daily direct runoff to the hour with the most return,
  **1,992** reported peaks exceeded that upper bound for a fixed hourly
  mean after allowing half a printed unit. On 1,141 days the reported peak
  sustained for an hour would exceed the entire daily runoff depth.
  These bounds cannot exclude a shorter pulse.
* Daily runoff stayed within 1% of the legacy depth on 1,874 days in Rust
  and 920 days in openWEPP. The first legacy exceedance was H16 on
  2000-11-29, with 28.449 mm/h runoff against 18.158 mm/h rain.

**Hill 93 on 2088-02-10** had 58.521 mm of runoff, including 58.518 mm of
soil return. The largest modeled hourly return was 4.992 mm. Redistributing
that day's return over 379.26 seconds added **555.470 mm/h** to the active
intervals. This accounts for nearly the entire 555.494 mm/h estimate.
The [earlier paired builds](../20261214_disturbed_equifinality/mixpeak.csv)
isolate the historical change.

| Hill and date | Rain (mm/h) | 260430 | Forest | Rust | openWEPP hourly |
| --- | ---: | ---: | ---: | ---: | ---: |
| 42, 2065-04-12 | 25.608 | 168.552 | 5.437 | 5.437 | 16.173 |
| 93, 2088-02-10 | 37.474 | 555.494 | 4.969 | 4.969 | 8.450 |
| 44, 2079-07-16 | 155.001 | 125.462 | 125.330 | 125.330 | 54.472 |

[Storm records](storms.csv) and [the 20 largest legacy exceedances](largest.csv)
give the source depths in mm and rates in mm/h. Hill 44 had no return in
any model and illustrates the importance of the averaging interval.

## What openWEPP measures

The [WB16 routine](https://github.com/rogerlew/openWEPP/blob/6a5da664d206070706752e6764986eb5347bf91e/crates/openwepp-hillslope-orchestrator/src/direct_runtime/runoff.rs#L1458-L1628)
adds direct excess after infiltration and depression storage to saturation
return in each of 24 bins. It checks their sum against daily runoff, divides
each depth by 3,600 seconds and selects the first maximum. The effective
duration is daily depth divided by that rate. Current Forest and Rust
[MIXPEAK](../20261214_disturbed_equifinality/timing.md) add the event storm
peak and the largest hourly return even if their maxima occur separately.

![Hourly depths passed to WB16 on two legacy exceedances and one openWEPP extreme.](hourly.png)

The [hourly traces](hours.csv) reveal two limitations.

1. On H42, openWEPP assigns all 110.69 mm to direct excess. Rust assigns
   110.36 of 110.76 mm to soil return. H93 also changes from return in
   Rust to direct excess in openWEPP. Similar daily totals can hide very
   different sources. The H42 openWEPP peak cannot validate the
   [19.04 mm/h Rust return experiment](../20261214_disturbed_equifinality/peaks.md).
2. All **3,850** comparison days with positive openWEPP saturation return
   put the full amount in hour one. The [percolation loop](https://github.com/rogerlew/openWEPP/blob/6a5da664d206070706752e6764986eb5347bf91e/crates/openwepp-hillslope-orchestrator/src/direct_runtime/subsurface.rs#L518-L618)
   distributes daily infiltration over its substeps and completes before
   the [lateral loop](https://github.com/rogerlew/openWEPP/blob/6a5da664d206070706752e6764986eb5347bf91e/crates/openwepp-hillslope-orchestrator/src/direct_runtime/subsurface.rs#L1695-L1724).
   The [saturation check](https://github.com/rogerlew/openWEPP/blob/6a5da664d206070706752e6764986eb5347bf91e/crates/openwepp-hillslope-orchestrator/src/direct_runtime/subsurface.rs#L1980-L2005)
   removes the full top-layer surplus in the first substep. No fresh
   infiltration enters between these checks.

Of 1,741 openWEPP exceedances, 1,426 have return in the peak hour and
313 have liquid supply RM above precipitation P. Those groups overlap.
[All 11 above five times peak rain](open_extremes.csv) have RM above P.
The [remaining 196 with neither condition](open_counts.csv) need an
interval-level forcing comparison. The optional five-minute diagnostic
stopped on day six with WAT5-E-001 for additional supply lacking 300-second
timing. We inspected the actual hourly inputs to WB16 instead.

## Is Rust suppressing peaks at comparable volumes?

The [matched-depth analysis](matched.py) uses two separate comparisons.
Both use 1% of the relevant Rust depth as a reporting filter.

**Change timing within Rust.** Keep the same entering state and daily
infiltration. In the [early and late storm trials](../20261214_disturbed_equifinality/peaks.md),
require both alternative daily return depths to agree with the production
return depth within 1%. [Median peak return rates](matched_return.csv)
are in mm/h. The last column counts days when the return component alone
exceeds the production total peak under both schedules.

| Rust sources | Days | Uniform input | Early | Late | Both above current total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct and return | 890 | 3.45 | 12.22 | 12.20 | 596 |
| Return only | 9,348 | 2.60 | 3.42 | 3.24 | 5,820 |

On 322 mixed days both alternative return peaks exceeded twice the
production total peak. These trials isolate a sensitivity to uniform soil
input. They describe unrouted return and discard each alternate state
after one day. They cannot establish the observed outlet peak.

**Compare models at similar daily runoff.** Exclude openWEPP days with
liquid supply above precipitation using the same RM screen as above.
Among [4,381 days with daily runoff within 1%](matched_runoff.csv),
openWEPP peaks were higher on 3,009 of 3,341 Rust return-only days,
410 of 984 mixed days and 2 of 56 direct-only days. On 3,169 of the
3,341 Rust return-only days, openWEPP assigned the entire runoff to
direct excess. This mismatch limits what those peak ratios tell us
about timing. A uniform increase to Rust peaks is unsupported.

## Reproduction and next action

Run the [preceding study](../20261214_disturbed_equifinality/run.sh) from
the Rust root, then pass the printed workspace path to
`bash docs/work-packages/20261214_disturbed_hourly_peak/replay.sh <workspace>`.
The [script](replay.sh) uses scratch builds, the same hourly 9002 decks,
pmetpara and legacy sidecars. It checks binary hashes or source revisions
and compares the generated CSVs. No production model or parameter changed.

* Rust `20c1661b8a0c6e6513a010e713e9131e36616aa5`, Forest
  `23918d27f54dde8e45ee55b244080f1091fec517`. The [historical trace](trace-old.patch)
  uses Forest `f24c957e3633898e0fd4cbbea5ae08c781f29dba` as a proxy.
  All 60 ELEMENT files matched the SHA-256-checked 260430 binary byte
  for byte. This establishes output agreement on these inputs only.
* [openWEPP run](open.py) and [observer](open.patch) at
  `6a5da664d206070706752e6764986eb5347bf91e`. All 2,191,500 daily
  PASS rows matched the unmodified executable exactly. [Checks](components.py)
  reconstruct runoff volume and peak from both hourly series on positive
  days. PASS peak in m³/s converts to mm/h by multiplying by 3,600,000
  and dividing by 9,000.96 m².
* [Histories](histories.csv) give full-period runoff totals in mm, maxima
  in mm/h and each slope's largest absolute 260430–openWEPP peak difference.
  [Analysis](analyze.py) aligns the single OFE by year and Julian day.
  ELEMENT prints to 0.001 mm and 0.001 mm/h. Rust uses its daily printed
  precision and openWEPP uses Parquet values.

**Next test.** Retain infiltration timing through percolation and saturation
in a scratch Rust replay. Calculate the WB16 hourly sum alongside MIXPEAK
using identical source volumes. Check water closure and peak sensitivity to
storm start time before carrying states forward and comparing sediment.
Keep hourly means distinct from subhourly peaks when testing against
observations. Leave erodibility unchanged.
