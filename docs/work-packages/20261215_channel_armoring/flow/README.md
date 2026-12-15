# Blackwood Creek sediment events, Yalin capacity and flow

**15 December 2026. The channel transport limit did not explain the missed loads.** The 17 observed windows in 1986–92 used 0.37% of modeled outlet capacity in aggregate. During those windows the simulated water volume was low in every event. The eight unmatched simulated events fell within the observed windows' range of simulated flows and peaks. Four of the eight already had more water than measured on their dates. The results give little support for increasing all flows or imposing a single peak cutoff.

## Outlet capacity

![Actual and measured event masses compared with the five-class Yalin capacity at the Blackwood outlet](capacity.png)

The [event table](events.csv) gives the dates and all five class masses in tonnes. The table below includes the historical [Lake Tahoe comparison](../package.md#comparison-with-the-lake-tahoe-observed-blackwood-run) and the largest missed flood.

| Observed window | USGS suspended (t) | Rust total (t) | Modeled capacity (t) | Used by Rust |
| --- | ---: | ---: | ---: | ---: |
| 6–11 Mar 1986 | 2,853.9 | 154.5 | 30,543 | 0.51% |
| 3–6 Mar 1991 | 103.8 | 76.8 | 6,644 | 1.16% |
| 6–8 May 1991 | 20.0 | 9.2 | 5,961 | 0.15% |
| 22–26 May 1991 | 55.3 | 25.0 | 12,137 | 0.21% |
| 16–18 Apr 1992 | 30.5 | 15.0 | 6,173 | 0.24% |
| 17 observed windows | 6,654.5 | 1,370.6 | 371,855 | 0.37% |
| 8 unmatched windows | 107.3 | 749.7 | 187,790 | 0.40% |

* Each day we captured the **final** class capacity at the last cross section of outlet element 892, after the routing branch updated the potential load. Each rate already includes wetted width. Multiply by the same effective seconds as the daily export calculation (volume divided by peak, with the solver's unit conversions), convert lb to kg, then sum across days. We never add capacity from upstream reaches to outlet capacity. The result depends on modeled flow, slope, width and the simulated particle mixture. It is an equivalent mass under the daily solver's assumptions. It cannot establish the natural stream's capacity, or capacity under a different mixture or hydrograph.
* During those 89 observed days, the highest daily ratio of total export to capacity was 3.86%. The most heavily used single class reached **65.24%** on 17 February 1986 (class 5). Even the largest measured event was only 9.34% of its modeled total capacity. The highest individual measured day reached 45.16% of modeled daily capacity. Gauge suspended loads are included for scale. Modeled export covers all classes.
* The [instrumented solver](trace.py) checked every active segment across all 306 channels. **Zero of 268,990 segment evaluations** during observed events reached or exceeded capacity in any positive outgoing class. Neither the detachment limiter nor the end-of-detachment capacity branch fired. The same held for the 157,760 segment evaluations in the eight unmatched windows. Across all 36 observed windows including the earlier years, no positive outgoing class reached capacity at a segment end.
* Capacity still affects erosion at the upstream boundary. In 12,026 of 15,129 inlet checks on observed dates, the remaining fraction was below one while shear exceeded the erosion threshold. This includes arbitrarily small reductions. Three inlet checks had zero or negative remaining fraction (one on 8 May 1987, two on 6 March 1991). The check includes a small-capacity guard. This count alone does not establish that erosion would otherwise have occurred. As an independent check, the [10× Yalin coefficient rerun](../capacity.md) raised export by 1.02 t across all 17 events. No observed event gained as much as 0.09%. The 0.1× run lowered their combined export by 8.71 t.

## How much do the flow distributions overlap?

![Event distributions for measured and modeled flow, maximum modeled peak and peak divided by the simulated daily mean](flow.png)

The entries below are medians with the middle 50% in parentheses. The last column counts the fraction of 17 × 8 pairings in which the observed window had the higher value, splitting ties. Half indicates little separation by rank. This is descriptive and does not establish a predictive cutoff.

| Quantity | Observed dates (17) | Unmatched simulated dates (8) | Observed higher |
| --- | ---: | ---: | ---: |
| Gauge mean, m³/s | 3.25 (2.41–4.61) | 2.04 (0.47–2.40) | 85% |
| Gauge maximum daily mean, m³/s | 4.25 (3.26–5.83) | 2.36 (0.67–2.97) | 90% |
| Simulated mean, m³/s | 1.14 (0.77–2.49) | 1.48 (1.00–1.78) | 47% |
| Simulated volume, million m³ | 0.40 (0.23–1.34) | 0.43 (0.26–0.82) | 48% |
| Simulated maximum peak, m³/s | 1.94 (1.08–5.06) | 7.28 (4.37–8.02) | 26% |
| Peak divided by mean on peak day | 1.26 (1.03–1.43) | 3.68 (1.64–4.53) | 12.5% |

Simulated volume totaled 53% of measured on observed dates and 93% on unmatched dates. Gauge means separate the groups more clearly than simulated means. Across both periods (36 observed, 12 unmatched), simulated peaks were higher on observed windows in 39% of pairings and peak-to-mean ratios were higher in 18%. In the earlier period alone peak magnitudes had almost no separation (53%). The gauge series provides daily means only. It cannot validate the within-day simulated peak.

**Window choice matters.** The seven simulated windows overlapping at least one observed event had median flow 3.45 m³/s and median peak 12.31 m³/s, both higher than unmatched simulations. Those seven windows cover 135 days and overlap eight observed windows. They select simulations already producing high sediment and can extend well beyond observed dates. The 17 gauge windows also include nine events missed entirely. The three groups are not independent. Restricting each window to its own [threshold-exceeding days](core.csv) left all three median peaks and median peak-to-mean ratios unchanged.

## Two kinds of unmatched event

![Five sharp events have large hillslope shares. Three broader events have large channel shares. March 1991 is a sharp observed event.](peaks.png)

* **Five hillslope-dominated windows** had peaks 3.47–7.11 times that day's mean. Together they exported 301 t against 13 t measured. Hillslopes supplied 218 t of the modeled total. For 22–24 October 1989, hillslopes supplied 73 of the 83 t modeled against 3.5 t measured. A change to channel detachment alone cannot eliminate that supply.
* **Three channel-dominated windows** had ratios of 1.38–1.72. They exported 448 t against 94 t measured. The largest was 27 May–17 June 1991 with 322 t modeled, 57 t measured and 286 t of channel detachment. Water volume was only 3.5% high.
* March 1991 is a counterexample to screening by peak shape. It had a peak ratio of 5.74 and was 85% hillslope supplied. Its observed-window load was within ±50% of the gauge. The two large 1986 floods also require more sediment and water.

**Next check.** For sharp pulses, compare the storm forcing, runoff timing and hillslope sediment against March 1991. For broad spring events, compare channel detachment on rising and falling limbs at similar discharge. Retain combined outlet flow. These fixed-flow replays do not quantify how many extra events a flow increase would trigger.

## Reproduction

Use the [parent assignment](../package.md) at Rust fa2d8a371cdccb4abfd1366c36e5608a3b18e50b. After the parent run.sh and capacity.sh, run `bash flow/run.sh "$STUDY"` from the parent package. The optional second argument supplies a separate directory for the coefficient runs. The scripts use the wepppy Python environment, Cargo and scratch storage. The original analysis ran these steps individually.

The historical run covers 1 January 1980 through 31 December 1992. The three standard water and sediment files matched the unmodified model byte for byte. [Analysis](analyze.py) checked 4,749 days × 306 reaches, outlet volumes, exports by class, gross detachment and deposition against the prior run. Daily observations start in 1982. The later comparison covers 1 January 1986 through 29 September 1992. We kept the existing 8,346.10 kg/day threshold (95th percentile of scored gauge loads), padded by one day on each side and merged touching windows. An unmatched event is a simulated window with no overlap. Gauge sediment may still be nonzero.

[Window days](window_days.csv) retain class totals in kg, water volume in m³, discharge in m³/s and branch counts. [Event rows](events.csv) use O for gauge windows and S for simulation windows. The scratch trace retains double precision and summaries use 12 significant digits. [Distribution statistics](distribution.csv) include early, later and pooled comparisons. [Plot code](plot.py) uses one point per window.

## How much hillslope sediment reaches the outlet?

**The daily model delivered essentially everything.** In the [zero-erodibility replay](delivery.csv), channel K was zero in both soil and channel records for all 306 reaches. The solver retained its transport and deposition calculations. Water files matched the production reference byte for byte. Daily hillslope inputs, outlet peak and volume matched. The ratio is outlet export divided by hillslope sediment entering channels. It excludes erosion and deposition before hillslope delivery.

| Period or fixed windows | Hillslope input (t) | K = 0 export (t) | Delivery |
| --- | ---: | ---: | ---: |
| Full 1980–92 | 4,667.7553 | 4,667.7487 | 99.99986% |
| 17 observed events | 584.4638 | 584.4631 | 99.99988% |
| Eight unmatched events | 263.5440 | 263.5437 | 99.99986% |
| Five hillslope-dominated | 218.1221 | 218.1218 | 99.99987% |
| Three channel-dominated | 45.4219 | 45.4219 | 99.99984% |

Across the eight windows, both the baseline and zero-K runs recorded **zero deposition**. The zero-K mass difference of 0.368 kg is explained by −0.397 kg of handoff rounding and −0.028 kg of network residual. Across all 13 years the original simulation deposited only 0.039 g. The zero-K run recorded negligible exchange below 10⁻⁴⁰ kg. Neither run establishes a field delivery ratio.

Five of the eight original unmatched windows still exceeded 8.346 t/day with K = 0. All three channel-dominated windows fell below. Outside observed windows in the later period, threshold days fell from 117 to 13. Redetecting contiguous events produced 11 unmatched windows because six pulses previously part of long matched events became separate. A raw event count alone obscures this change.

In the five hillslope-dominated windows, 106.4 of 218.1 t leaving the zero-K run were in class 5 and 47.1 t in class 4. Only 13.0 t of suspended sediment was observed. Matching that number solely by retention would require excluding 94% of the hillslope input from those windows. That arithmetic is not a calibrated loss fraction. Bed load, temporary storage, timing and excessive hillslope supply cannot be separated with these measurements.

### Are the capacities plausible?

Dividing event capacity by modeled water volume gives **18.3–28.3 kg/m³** across the 17 observed events and a pooled 20.3 kg/m³. Converting each class with its modeled relative density gives about 0.94 m³ of particles per 100 m³ of water pooled. The model's English-unit capacity per unit width is multiplied by width, integrated for effective duration and converted to kg once. The volume check gives no evidence of a gross conversion error. The implied transport is physically possible by volume, but the data do not establish that the stream can carry those loads. About 94% of the summed capacity belongs to classes 1–3, compared with 29% of simulated export. Spare capacity for fines does not imply equally large capacity for sand. [Event concentrations and source totals](sources.csv) use the modeled volume for WEPP and measured volume for USGS.

For the three channel-dominated unmatched events, [pair each day](pairs.csv) with the closest observed-event day by Euclidean distance in log modeled mean and log modeled peak discharge, allowing reuse. In the largest unmatched window, May–June 1991, mean simulated discharge was 2.61 m³/s in both sets. Network detachment per unit outlet volume was 57.7 versus 42.7 mg/L, while measured suspended mass per measured volume was 11.9 versus 37.5 mg/L. This descriptive match pools different dates and spatial patterns. It cannot isolate a causal detachment effect.

**Next investigation.** Compare the existing daily and 600-second sediment routing on this same forest-assigned deck with K = 0 and the same hourly hillslope passes. Check by class whether incoming pulses precede the channel peak and what fraction settles. Preserve later days to check the fate of retained material. Revisit source supply and detachment separately before calibrating capacity. Reproduce this section using [check_delivery.sh](check_delivery.sh) with the completed parent scratch after the flow replay. The [deck change](no_detach.py), [delivery scoring](delivery.py) and [source calculations](sources.py) ran individually.

## Controlled test of the settling rule

[The production constant-flow segment routine](../../../../src/channel.rs) integrates the excess above transport capacity. With no lateral source and constant capacity T, the exit load for incoming G > T is T + (G − T) exp(−wₛ W L / Q), where wₛ is fall speed, W width, L length and Q flow. Below T the deposition phase passes the input unchanged. This follows [the WEPP channel equations, §13.5.6](https://www.ars.usda.gov/ARSUserFiles/50201000/WEPP/chap13.pdf#page=14). The [probe](settling.rs) checked the exact constant-capacity solution below, at and above the transition, including adjacent floating-point values. All 15 assertions passed.

A second test used the full daily reach routine on the P23 fixture with critical outlet control switched off, a 0.7 m bed width, 894 m length, slope 0.001, no side inflow, zero erodibility and upstream class 5 alone (0.2 mm, fall velocity about 0.0248 m/s). The inputs represent a 600 s effective duration for the daily solver. These are synthetic probes of the routing law. They do not reproduce a particular Blackwood reach or a measured sediment pulse.

| Flow (m³/s) | Deposited from 1 kg | Deposited from 100 kg |
| ---: | ---: | ---: |
| 0.01 | 0 kg | 97.30 kg |
| 0.10 | 0 kg | 69.55 kg |
| 1.00 | 0 kg | 23.99 kg |

[Full test output](settling.csv) includes a high-load numerical stress test. Run [probe.sh](probe.sh) with the flow scratch directory after run.sh. In all three cases, light loads traveled through without loss. The larger pulse deposited less at higher flows. The solver models net exchange, so its near-zero net deposition cannot tell us whether gross settling and immediate re-entrainment would both be large. It also lacks a mobile store of the newly deposited classes for later remobilization. Evidence supports investigating this model limitation. It does not establish a Rust translation error or a target retention fraction.
