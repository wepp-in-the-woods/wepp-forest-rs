# Blackwood Creek · Where groundwater emerges and how sediment events compare

28 December 2026 · [Interactive report](valley.html) · [Protocol](plan.md) · [Reproduction](replay.md) · [Groundwater package](../package.md)

**Keep GW7a as the control.** Connected transmission moved the emergence point downstream, but the tested formulation did little to delay discharge and increased spill under the original capacity allocation. Retain event frequency and magnitude as primary sediment evidence. Check how fast each event delivers its mass before accepting a fit.

## What changes when dates need not match?

Use the same 3,925 days at USGS 10336660 as the [previous calibration](../../20261228_sediment/fit/README.md), 1 January 1982 through 29 September 1992. Derive a single threshold from the gauge and apply it separately to each record. At the observed 95th percentile (8.3461 t/day), group exceedances until two consecutive clear days separate them. Include intervening low days. Both observed and simulated episodes can span several weather systems. The earlier 36 storm windows use a different definition.

| Series | Events | Per year | Median t | 90th percentile t | ≥500 t | Largest day t | Top ten days’ share |
|---|---:|---:|---:|---:|---:|---:|---:|
| USGS suspended load | 40 | 3.72 | 74.8 | 739.3 | 5 | 2,458.5 | 50.0% |
| wepp_260430 | 51 | 4.75 | 23.0 | 106.8 | 0 | 117.1 | 7.5% |
| GW7a original R3 | 3 | 0.28 | 9.5 | 13.0 | 0 | 13.9 | 8.1% |
| GW7a prior fit · K2settle06 | 37 | 3.44 | 45.9 | 554.0 | 5 | 52.1 | 3.4% |
| GW7a near total · C10power4 | 50 | 4.65 | 47.3 | 564.2 | 6 | 62.1 | 2.7% |
| Connected · 1,000 m/day, original R3 | 3 | 0.28 | 9.5 | 12.8 | 0 | 13.7 | 8.6% |

The five large events in the prior fit lasted 33–68 days. Four of the five observed events lasted 4–11 days and the remaining event lasted 50 days. The prior fit concentrates 62.8% of total load in April–June against 39.5% observed. Individual storms can be mistimed and still reproduce a credible event distribution. Here the large simulated events accumulate over prolonged spring runoff.

The conclusion depends partly on the event definition. At the 95th percentile and one to three clear days, the prior fit gives 35–38 events against 35–42 measured. At the 99th percentile (51.96 t/day) it gives just one against 18–19. The gauge records 16 days ≥100 t, including three ≥1,000 t. None of the 21 archived R3 parameter sets reaches 100 t/day. The prior fit’s largest seven-day delivery is 194 t against 2,858 t measured. These comparisons require no date matching.

See [event records](results/events.csv), [frequency and magnitude](results/patterns.csv), [exceedance days](results/duration.csv), [calendar years](results/annual.csv) and [rolling loads and historical windows](results/windows.csv). All units are metric. The gauge reports suspended load and model outputs include total sediment. The modeled area is 8.12% smaller. Sampling during floods, unmeasured bedload and the few extreme events in 10.75 years limit inference. There was no holdout, area adjustment or new sediment fit. The historical native deck differs in multiple respects.

## What controls the delay?

The pilot adds a directed connection between shallow stores in the 315-reach network. Recharge-weighted median distance below the receiving reach is 5.05 km across 40 further reaches. Median mapped drop is about 100 m. These are separate medians. Terrain slope approximates the hydraulic gradient. A flat 30 m reach (220) lies on paths carrying 73.9% of source recharge by origin. Its own slope would halt transmission through it. The center-to-center gradient uses the integrated drop over the lower half of the donor and upper half of the receiver, divided by their combined length. We also tested the whole-reach interpretation without a slope floor.

For speed M times gradient I and reach length L, the transmission rate is M I/L per day. Local spring and deep losses retain rates f/T and (1−f)/T. Original calibration f = 1 makes deep seepage zero here. All scenarios preserve the one-way aquifer boundary. At the mouth, transmitted groundwater enters the final surface reach before MC4. The [kernel](valley.rs) solves each mixed store analytically over each interval using a uniform incoming flux from its parents. At capacity, it routes only incoming excess above the full-store loss rate to the local channel. The [implementation](valley.patch) tracks spring, network spill, queued hill spill, downstream transfer and terminal release separately.

**The same spring rate acts throughout transmission.** For a unit pulse starting in reach i without binding capacity, let p be the share of total drainage forwarded and k the combined loss rate. Mean time to surface water is 1/k plus p times the downstream mean. At the last reach the downstream term vanishes. With uniform T and full return, this equals T times the probability of emerging before the terminal transmission exit. Even at M = 1,000 m/day, only 0.72% of an unbounded pulse reaches that exit. The analytical mean changes from 30.00 to 29.78 days. This measures time from entry into the shallow store to emergence. The simulation also includes the daily exchange and surface routing. No parcel tracer establishes actual travel times to the gauge.

### Capacity can dominate transmission

Full 1980–92 histories. Each case below has 2.658 million m³ total capacity and 30-day turnover. Shares use gross shallow input, including accepted channel drainage. Stock days equal the sum of opening shallow volumes divided by cumulative input. They exclude pending spill. Distance is the release-weighted remaining channel length downstream of the emergence reach.

| Capacity allocation | Mobility m/day | Hill spill | Network spill | Stock days | km left | NSE | KGE | July–Sept bias |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Direct hill area | 0 | 32.6% | 0 | 20.45 | 4.99 | .742 | .824 | +26.8% |
| Direct hill area | 100 | 25.3% | 19.4% | 16.88 | 4.81 | .738 | .825 | +22.2% |
| Direct hill area | 1,000 | 11.3% | 60.0% | 8.92 | 4.49 | .722 | .828 | +10.5% |
| Channel footprint | 0 | 51.0% | 0 | 14.87 | 4.99 | .727 | .827 | +19.4% |
| Channel footprint | 100 | 39.6% | 4.3% | 17.04 | 4.83 | .732 | .825 | +23.3% |
| Channel footprint | 1,000 | 16.9% | 33.6% | 15.03 | 4.31 | .732 | .825 | +19.3% |

Sixteen reaches without direct hill recharge hold only 0.0204% of original capacity and generate 24.7% of network spill at high mobility. Distributing storage by footprint raises their capacity share to 1.23% and cuts their network spill share to 11.4%. It also produces more hill spill. The equivalent uniform drainable depth of 36.05 m over the channel footprint is an experimental volume conversion. Neither allocation identifies real aquifer geometry.

With the original allocation, the smaller summer bias at high mobility coincides with mean low-week flow falling from 0.078 to 0.031 m³/s against 0.071 measured. For the separate 60 mm, 60-day case, mobility 100 increases low-week MAE from 0.0102 to 0.0227 m³/s. All eleven original-R3 runs give three independent sediment events. Holding the original R3 settings isolates the groundwater effect. The interactions between transmission and the fitted channel settings remain untested.

[Network geometry and emergence](results/reaches.csv) · [Delay calculation](results/delay.csv) · [Storage and runtime](results/budget.csv) · [Flow comparison](results/flow.csv) · [Daily records](results/daily.csv)

## Decision

Keep the current local groundwater control and the connected prototype separate. Before adopting subsurface transmission, establish whether mapped valley storage or observed gaining reaches can constrain where water resurfaces. With a spring operating everywhere, simply increasing mobility cannot create an additional long delay. The mixed-store representation also remains sensitive to reach subdivision.

For sediment, prioritize event rates in several load bands, event-mass quantiles, upper-tail duration and peak daily delivery. Keep seasonal mass, total export and the largest one-, three- and seven-day loads visible. Use the 36 matched windows to investigate causes. Compare the joint distribution of daily discharge and sediment load at similar flow magnitudes before attributing the missing extremes to channel erosion, bank supply or routing. The current experiment cannot separate those mechanisms.
