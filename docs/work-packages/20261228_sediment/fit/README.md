# Blackwood streamflow and sediment calibration with terminal deep recharge

28 December 2026 · [Sediment package](../package.md) · [Protocol](plan.md) · [Groundwater boundary](../../20261228_groundwater/gw7a/README.md)

## Water settings frozen before the sediment fit

**Use 100 mm total basin-equivalent storage, 30 days turnover and 100% local return for this experiment.** The [23 histories](results/water.csv) include three completed GW7a controls, a 12-case grid and eight refinements. Select the largest arithmetic mean of daily NSE and KGE over the 3,925 days with both gauge measurements. The historical native simulation supplies context only. A score near the best sampled value does not establish a unique optimum.

| History | NSE | KGE | Mean score | Volume bias | Storm bias | Matched low-week MAE, m³/s |
|---|---:|---:|---:|---:|---:|---:|
| wepp_260430 | 0.621 | 0.718 | 0.670 | −14.1% | −24.1% | 0.0256 |
| 50 mm, 10 d, full return | 0.723 | 0.830 | 0.777 | +0.8% | −11.4% | 0.0491 |
| 100 mm, 30 d, 98% return | 0.742 | 0.823 | 0.783 | +0.4% | −13.4% | 0.0309 |
| **100 mm, 30 d, full return** | **0.742** | **0.824** | **0.783** | **+1.0%** | **−13.1%** | **0.0313** |
| 60 mm, 60 d, full return | 0.719 | 0.831 | 0.775 | +0.8% | −10.7% | 0.0102 |

The daily winner scores 0.78320 versus 0.78274 at 98% local return. Routing all ordinary drainage to the stream is the upper boundary of the fraction search. It implies zero deep seepage for this particular calibration. The one-way boundary still governs all nonzero seepage. At 98% return, 7.95 mm/year enters the deep aquifer over the comparison dates. These similar scores do not establish the true loss rate.

**The timing errors compensate.** May–June discharge is 17.3% low and July–September is 26.8% high. The model matches the day of peak daily mean flow in 16 of 36 storms and supplies only 66.0% of the gauge water in the two major 1986 floods. [Peak diagnostics](results/peaks.csv) use daily means. Instantaneous flood peaks can differ.

The [observed low weeks](results/weeks.csv) average 0.0709 m³/s against 0.0780 simulated. A high 1983 week (0.309 versus 0.160) offsets low years such as 1987 (0.005 versus 0.040). The 60 mm, 60-day case cuts mean absolute low-week error by 67% at a cost of 0.0084 in daily score. It also spills 67.2% of gross shallow input compared with 32.6% for the daily winner over 1980–92. A similar gauge score can represent different subsurface pathways. Retain that contrast for a low-flow application.

### Setting the shallow store

Use the [original capacity allocation](../storage/study.py) over 26.5791 km². Keep each reach's initial capacity allowance of 0.6 m times channel footprint. Allocate the remaining volume in proportion to **directly** contributing hill area. For 100 mm this gives about 2.658 million m³ across the watershed. The channel file stores each reach volume divided by its own footprint as `drainable_depth_m`. Those equivalent depths can be very large on narrow channels. They are not geological measurements.

Set `shallow_turnover_days` to 30 and `local_return_fraction` to 1.0 across 315 reaches. Start empty. Each day the store drains 1 − exp(−1/30) of opening water. Overflow enters the reach the following day, separately from shallow baseflow. The channel can infiltrate the admitted water. The fraction does not specify the baseflow share of outlet discharge.
