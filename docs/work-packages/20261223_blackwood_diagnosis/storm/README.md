# S9.3 · Blackwood storm duration and routing

[Interactive comparison](storm.html) · [Five-flood summary](summary.csv) · [All 60 cases](metrics.csv) · [Hillslope supply](supply.csv) · [Methods and reproduction](methods.md)

**Keep production MC4 and the existing forcing for now.** Changing when the
same daily precipitation arrives explains much of the December 2005
peak error. It does little for two major missed floods. The benefit of
faster routing changes sign with the storm schedule. Keep the 60 s volume
calculation as a numerical reference in scratch.

## The five floods

Start with [corrected, calibrated R25](../lateral/availability/calibration.md)
and replay from January 1980. For two days redistribute each OFE's received
precipitation uniformly or according to six-hour increments at one nearby
station. Compare both against the generated schedule at fixed routing.
Snow physics and hillslope resistance stay fixed. The [station choices](stations.csv)
are timing proxies. All hills share each proxy schedule.

The table gives 48-hour RMSE of half-hour means at USGS 10336660 in m³/s.
Each pair goes from generated timing to the station schedule.

| First day | Proxy | Production MC4, 600 s | Volume trial, 60 s |
|---|---|---:|---:|
| Jan 1, 1997 | Ward Creek #3 | 35.36 → 34.21 | 40.49 → 31.88 |
| Dec 31, 2005 | Rubicon #2 | 41.67 → 12.91 | 48.15 → 9.66 |
| Jan 8, 2017 | Ward Creek #3 | 20.91 → 20.89 | 20.91 → 20.88 |
| Apr 7, 2018 | Palisades Tahoe | 12.50 → 11.74 | 12.42 → 11.66 |
| Oct 24, 2021 | Tahoe City Cross | 12.94 → 12.22 | 14.82 → 12.11 |
| All 480 half hours | | **27.38 → 20.30** | **30.88 → 19.12** |
| Excluding December 2005 | | 22.43 → 21.76 | 24.75 → 20.82 |

**December 2005 accounts for 93% of the reduction in squared error at
production settings** and 76% with the 60 s trial. All five remain in
the primary score. This is event attribution within the calibration
record. There is no new full-record NSE or KGE for the altered schedules.

### Where timing helps

On December 31 the observed crest was 63.85 m³/s at 11:00. Production
MC4 with generated precipitation gave 168.35 at 18:30. The station recorded
96% of its daily precipitation before noon. Applying those fractions
gave 62.81 at 08:30. Equivalent duration rose from 5.88 to 16.00 hours
against 14.24 observed. With 60 s volume routing the peak fell from
228.19 to 64.88 but arrived at 06:00. All crest times are interval starts.

The better shape came with **more excess water**. With the same 4.90
million m³ of precipitation, two-day liquid supply rose from 3.90 to
4.74 million m³ and closing snow water fell by 0.84 million m³. The
production seven-day bias grew from +33.9% to +43.4%. Even the original
daily mean of 41.27 against 37.94 m³/s concealed a very large crest error.

On January 1, 1997 the 60 s generated first-day crest of 83.14 m³/s
looks close to 82.54 observed. It came four hours early and a **larger
115.62 m³/s surge followed on January 2**. Station timing raised the
first half hour of January 2 from 18.14 to 41.13 against 71.64 observed.
The 48-hour crest fell to 48.21 and the week was still 47.6% low.
Production routing also retained a large deficit. The production run
already opened the first half hour at 1.49 against 15.17 m³/s.
The [earlier S8 comparison](../../20261222_s8_blackwood/calibration/storm/README.md)
used different antecedent histories and instantaneous peaks. Its effect
size does not carry over directly.

### Where timing falls short

- **January 2017.** All three schedules delivered 192.11 mm of precipitation
  and zero new liquid supply on day one. Production discharge peaked at
  1.50 against 47.22 m³/s. Channel routing has little new water to work with.
- **April 2018.** With generated precipitation, 1.69 of 1.76 million m³
  of two-day liquid supply entered soil. Reinfiltration contributed only
  0.015 million m³ of that entry. Production weekly bias stayed near −71%
  under all three schedules. The first half hour already averaged only
  1.40 against 12.06 m³/s. Changing the next two days cannot repair the
  preceding history.
- **October 2021.** The station schedule moved the production first-day
  peak from 06:00 to 21:30 against 22:00 observed. The next day still
  produced a larger surge of 26.52 m³/s. Weekly bias fell from +277%
  to +263%. Uniform timing gave the lowest production RMSE here. The
  experiment preserves water carried across midnight by the generated
  clock, including the 172.28 mm received on day two.

## Routing decision

Pooled RMSE in m³/s across all five events. The last column gives median
wall seconds per water replay, including warmup and output, from
[15 concurrent-batch measurements per method](times.csv).

| Method | Generated | Uniform | Station | Median s |
|---|---:|---:|---:|---:|
| Production endpoints, 600 s | 27.38 | 22.06 | 20.30 | 0.50 |
| Production equations, 60 s | 30.80 | 20.97 | 19.16 | 2.91 |
| Volume, 600 s | 30.60 | 20.91 | 19.10 | 0.43 |
| Volume, 60 s | 30.88 | 20.92 | 19.12 | 2.19 |

Shortening the endpoint step or changing the reach handoff at 600 s
produces similar shifts in pooled error. At 60 s the two methods
differ by less than 0.1 m³/s in every pooled column. The 600 s volume
result looks competitive here but still attenuates the [subdivided pulse](../mc4/README.md#fixed-pulse).
Gauge agreement alone cannot select the numerical clock.

The 60 s trial ran stably and conserved water. Its largest absolute weekly
residual was 5.15 × 10⁻⁸ m³ or less, versus 0.229 m³ or less in production.
All trials had nonnegative outlet rates and closing storage. Curtailed
withdrawals were below 0.006 m³ per week. The 60 s trial cost about 4.4
times the production water replay by median elapsed time. See also the
[serial repetitions](../mc4/README.md#cost). These measurements do not establish
coupled R3 cost.

All 601 hills completed in about 10 min 18 s with 38 workers. The 12,020
generated HBP payloads matched the archive byte for byte. The 46-year
coupled control took 7 min 45 s with 14 workers and reproduced the daily
outlet and sediment budget files exactly. Alternative schedules and
routers used water-only channel replay with fixed requested exchange.

**Close S9 without a production change.** Any future routing promotion
requires coupled R3 and runtime checks. Next resolve the [S10 Reynolds
ambiguity](../package.md#s10--reynolds-ambiguity) in isolation. Retain
these floods for later discharge attribution. No snow changes were tested.
