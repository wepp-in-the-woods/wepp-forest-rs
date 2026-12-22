# Keep the current adaptive step for development

The 2 m model passed this bounded stability check. Keep the 60 s ceiling
and existing CFL limit. The shorter steps gave diminishing changes in
hourly outlet flow and ten-minute water and sediment deliveries on every
exporting deck. The dry outlet remained dry. Proceed to functional checks
of connected hillslopes and channels. Defer optimization and final qualification.

[Protocol](package.md) · [Reproduction and units](methods.md) · [All 24 runs](runs.csv)

## What changed at the outlet

In the table, compare the current and finest runs for total surface outflow
and largest hourly mean flow. The last two columns sum absolute differences
in delivered sediment over matching ten-minute intervals, first from the
60 s to 30 s ceiling and then from 30 s to 15 s. This prevents differences
of opposite sign from cancelling. All sediment values are kg.

| Deck | Outflow change | Peak change | Current export | 60 to 30 s | 30 to 15 s |
|---|---:|---:|---:|---:|---:|
| 1 | −0.033% | −0.018% | 1,170.32 | 2.144 | 1.064 |
| 925 | −0.023% | +0.057% | 618.13 | 5.798 | 2.689 |
| 1641 | Dry | Dry | 0 | 0 | 0 |
| 1617 | −0.012% | −0.285% | 1.266 | 0.0204 | 0.0155 |
| 1660 | −0.043% | −0.465% | 1.664 | 0.0342 | 0.0204 |
| 459 | −0.041% | +0.389% | 0.0000319 | 0.0000266 | 0.00000282 |
| 485 | −0.002% | −0.241% | 0.00240 | 0.000145 | 0.0000681 |
| 1143 | −0.004% | −0.028% | 3,208,162 | 42,924 | 18,297 |

[Full histories and focus windows](totals.csv) · [Absolute changes](changes.csv)
· [Ten-minute pass readback](delivery.csv) · [Largest changes](largest.csv)

Every full-history hourly maximum retained its date and hour. Each
ten-minute water and sediment maximum retained its time. No outlet
day switched between dry and flowing. All 12 focal dates retained their
outlet peak hour. Total variation of hourly flow changed by less than
1% on every flowing deck. There was no sign of growing oscillations
in the delivered series at these reporting scales.

## Where timing matters

- **1143.** Six-year sediment export fell from 3,208 to 3,194 to 3,189
  tonnes. On [2025/352](events.csv) the outlet delivered 187.371,
  187.400 and 187.351 tonnes. On the smaller 2021/003 event, export
  changed from 457 to 386 to 352 kg while flow stayed near 155 m³.
  A stable period total can conceal sensitivity on a particular day.
  The largest ten-minute water difference occurred on 2024/358 in slot
  21. The three volumes were 4.238, 0.043 and 0.046 m³. In slot 23
  they were 4.028, 7.987 and 7.958 m³. Keep this timing case for
  channel routing checks.
- **P11.** On 1617 and 1660 the sums of absolute daily sediment
  differences increased on the finer pair, to 0.011 and 0.014 kg
  respectively. The corresponding ten-minute differences declined.
  On 2001/347 the largest change in midnight water in transit on
  1660 was 0.023 m³. The next day's outflow was 9.211, 9.201 and
  9.197 m³. Final transit was zero. Neither deck shows uniform
  convergence of every daily quantity.
- **485 and 925.** Across both comparisons there were 28 daily peak-hour
  changes on 485 and one on 925. Some [winning margins](peak_changes.csv)
  are zero. On 485 on 2014/013 the first hour fell from 0.794 to
  0.709 to 0.661 m³ while hour 24 stayed at 0.741 m³. The day’s winner
  moved between two pulses. The full-history peak remained in hour 2
  on 2013/272.
- **Entry and storage.** Summed daily entry differences decreased on
  six decks. On 1641 the finer comparison changed entry by 0.0032 m³
  over 16 years, and on 1617 by 0.0201 m³ over three years.
  On 485 summed absolute differences in closing retained water fell
  from 20.35 to 9.65 m³ across the 16-year record. These are daily
  stock comparisons. Each run carries its own recession across dates.

## Conservation and verification

The [recorded hydraulic advances](steps.csv) numbered 14,878,620,
29,434,051 and 58,583,838. The actual mean steps were 54.99, 27.80
and 13.97 s. The three maxima were 60, 30 and 15 s.

The independent [budgets](budgets.csv) covered 77,802 hill-days,
11,124 adjacent weeks including partial weeks, 36 focus windows and
24 full histories. There were [zero misses](misses.csv) at 10⁻⁷.
Maximum relative residuals were 4.80 × 10⁻¹³ or less for water,
4.42 × 10⁻¹⁵ for any class and 1.42 × 10⁻¹⁵ for total sediment.
The largest absolute signed sum of weekly residuals was 5.83 × 10⁻⁹ m³
for water and 1.88 × 10⁻¹⁰ kg for total sediment. [Source ledgers](source.csv)
closed within the existing arithmetic bounds. P11 [chemistry](chemistry.csv)
retained all operation keys, zero final pending mass and full-history
species residuals below 4.71 × 10⁻¹⁵ kg.

All eight current-step runs matched the saved 2 m HBP, Parquet, metadata
and applicable chemistry products byte for byte. All 196 baseline budget
rows also matched. These results support continued development on the
current grid. They do not establish field accuracy or the accuracy of
individual sub-step arrivals.
