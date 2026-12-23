# S3 · Reducing the number of Wave-1 solves

**Comparison complete · 22 December 2026.** Take the **outlet rule**
into S4. It reduced active sediment solves by 52.0% across the eight
histories, preserved hourly outlet delivery in all 12 focal windows
and recovered the short detachment pulse on 1641. Most of the work
saved was on 485. Coupled runtime remains unmeasured. Production
still runs transient sediment.

[Standalone comparison](compare.html) · [Methods and replay](methods.md) ·
[S2 decision](../20261222_s2_wave1/package.md#handoff)

## Interval choice

Use the same accepted minute water and WEPP erosion relationships
as S2. Select one interval for every OFE on a hill for the coming
sediment hour, using that complete hour of water. Apply the first
matching condition in the [outlet rule](clock.rs).

1. Use **one minute** if any OFE has positive direct flow between
   two dry direct minutes in this hour.
2. Use **five minutes** if direct flow reaches the last OFE's outlet,
   any OFE has both wet and dry direct minutes, or any OFE has
   liquid input or local excess.
3. Otherwise use **one hour**. Continue to process runon even when
   the receiver has no direct outflow.

The first trial compared two fixed controls with three alternatives.
Forcing used five minutes for liquid input or local excess and an hour
otherwise. Edges added one minute for any wet/dry change. Pulse used
the first two conditions above with the outlet check omitted.
All three allowed hourly averaging during uninterrupted rain-free
discharge. Each lost roughly 10 t over the same 743 declining hours
on 1143. None could rule out a larger five-minute peak within a
coarse hour. The follow-up added the outlet check and repeated all
eight histories. The original five series reproduced their first
results across all nine tables.

| Rule | Active solves | 1143 export t | 1143 recession t | 1641 OFE 2 detachment kg |
|---|---:|---:|---:|---:|
| Fixed five minutes | 780,154 | 3,489.587 | 38.625 | 18.338 |
| Fixed one minute | 3,835,881 | 3,490.509 | 39.651 | 68.849 |
| Forcing | 311,147 | 3,427.706 | 28.264 | 18.338 |
| Edges | 750,544 | 3,459.226 | 28.802 | 68.849 |
| Pulse | 346,184 | 3,454.390 | 28.630 | 68.849 |
| **Outlet** | **374,619** | **3,489.587** | **38.625** | **68.849** |

The [counts](checks.csv) exclude spatial retries. On 485 the count
fell from 640,180 to 245,016 and on 1143 from 126,998 to 116,447.
On 1641 it rose from 98 to 279. The remaining five histories saved
one call combined. The aggregate reduction depends on this case mix.

## Where the answer changes

- **1143** exported 0.037 kg less than fixed five minutes over six
  years. [Absolute differences](changes.csv) summed to 0.048 kg at
  both daily and hourly resolution. The largest daily change was on
  2022/148, from 424.043 to 424.001 kg. Against one minute the same
  daily sum was 17.085 t, consistent with S2. The [hourly peak](periods.csv)
  stayed at 35.923 t/h in hour 2 of 2025/352 and the aligned five-minute
  peak at 41.457 t/h at 02:05 on 2024/017. Gross detachment and
  deposition increased by 131.868 and 131.905 kg over fixed five
  minutes, mainly on OFE 5. Fixed one minute increased both by
  more than 9 t. Outlet agreement alone cannot verify internal stocks.
- **1641** had six consecutive detaching minutes beginning at 00:12
  on 0008/130. The [matched S2 trace](pulse.csv) shows a maximum
  shear of 9.466 Pa against 5.6528 Pa critical. OFE 2 reproduced
  one-minute detachment. Over the history it delivered 104.359 kg
  to OFE 3, compared with 104.355 kg at one minute and 50.944 kg
  at five minutes. [OFE 3](ofes.csv) deposited it all. An outlet-only
  comparison would miss the change.
- **All seven histories other than 1143** matched five-minute export
  hour by hour. On 925 the hourly maximum remained 101.92 kg/h in
  hour 5 of 2023/337 and the five-minute maximum was 179.63 kg/h
  at 02:55 on 2025/352. The [focal hours](events.csv) include both
  1143 windows and the two P11 hills. Production chemistry used
  the existing transient series throughout.

## Numerical checks

- Water, consumer counters and all 92 production products matched
  the controls. Both fixed series reproduced S2. Across six rules
  all 22,368 [scalar checks](budgets.csv) passed. The 21,533 zero
  scales closed exactly. Maximum relative residual was 1.88 × 10⁻¹⁵.
  As in S2, the conservative bound for fixed one minute on 485
  exceeded 10⁻⁷ of scale with zero measured residual.
- The maximum discrepancy on a [five-class](classes.csv) transfer
  was 3.58 × 10⁻¹⁵ kg. No terminal carry remained. The outlet rule
  had just five hour boundaries with sediment in transit across a
  duration change, totaling 0.000469 kg on 1143. None coincided
  with midnight. Midnight transfers at unchanged duration did occur.
- On 1143 OFE 4, both five-minute intervals beginning at 03:00 and
  04:00 on 2023/093 again failed the 100-cell spatial rate check.
  [Refining at fixed water and duration](stations.csv) accepted
  400 and 200 cells respectively. Keep both cases for regression.

## Handoff

S4 should verify inter-OFE and midnight transfers when the interval
changes with appreciable mass in transit. Check class, source and
bed balances independently. The [clock test](test_clock.rs) shows
that a six-minute pulse touching or crossing the hour boundary can
receive five-minute treatment. Measure its effect on shear and
delivery against one-minute inputs before accepting this rule.
Retain the two 1143 station cases. Keep WEPP relationships and
accepted water fixed. Coupled timing and P11 qualification remain
ahead. A06, the full archive, H2637, P181 and the 240-control suite
remain excluded.
