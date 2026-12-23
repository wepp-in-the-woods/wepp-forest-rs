# S7 · Integrated Wave-1 qualification

[Interactive hillslope comparison](hillslopes.html) · [Event correlation](events.html) · [Event findings](comparison/events.md) · [Inputs and replay](comparison/README.md)

The [first Blackwood MOFE replay](blackwood.md) extends station refinement
for a steep inlet on H202. The [601-hillslope replay](blackwood11.md)
corrects the deposition endpoint on H352 and isolates the effect of channel
width on outlet sediment. The comparisons and timings below retain their
original revisions.

**Accepted for watershed evaluation · 22 December 2026.** Model
`03c3fd22` integrates [S6](../20261222_s6_station/package.md) for
rainfed hourly runs with `distributed_hydrology = true`. The standard
model remains the default. All eight coupled histories passed their
runtime targets. The five-deck median was **1.25× native** against
2×. Deck **485 at 7.47×** was closest to the 8× ceiling.

Keep the 4× water-only target. Treat the small excursions on 485 as
timing noise for this decision and proceed to observed watershed
comparisons. The conservation and stability criteria remain unchanged.

[Reproduction](methods.md) · [Build hashes](builds.sha256) ·
[Requirements](../../requirements/distributed-hydrology-performance.md)

## H2637 comparison

The [offline report](hillslopes.html) adds all 19 OFEs for 1987–2020.
The candidate in this report is `d5a72f2b`. It corrects two deposition
boundaries exposed by the requested H2637 replay. All three models
completed 12,419 days. The previous nine histories retained identical
daily comparison values. See the [failures, checks and results](comparison/README.md#h2637-and-the-two-deposition-boundaries).
The timing results below still refer to the original S7 qualification.

## Paired wall times

Seconds are medians for the coupled series. Each ratio is the median
of three paired wall ratios with fresh hourly Forest runs. The first
five decks determine the development median. The water column uses
the complete repeat of the isolated S0 diagnostic.

| Deck | Native s | Coupled s | S7 coupled | S6 coupled | S7 water |
|---|---:|---:|---:|---:|---:|
| 1 | 0.814 | 0.831 | 1.03× | 1.08× | 0.98× |
| 925 | 1.017 | 1.002 | 0.99× | 1.05× | 0.95× |
| 1641 | 0.836 | 1.039 | 1.25× | 1.19× | 1.01× |
| 1617 | 0.158 | 0.594 | 3.74× | 3.82× | 1.34× |
| 1660 | 0.152 | 0.562 | 3.75× | 4.00× | 1.30× |
| 459 | 0.741 | 1.394 | 1.88× | 2.07× | 1.34× |
| 485 | 0.952 | 7.112 | 7.47× | 7.52× | 3.995× |
| 1143 | 2.256 | 9.409 | 4.23× | 4.28× | 2.00× |

Each series had 64 successful executions including warm-ups. All 16
additional [P11 runs](p11.csv) completed. Chemistry and its reports
added [median paired times](increments.csv) of 0.183 s on 1617 and
0.187 s on 1660. Every common output was byte-identical.

| Series | Observations | Per-deck ranges | Group statistics |
|---|---|---|---|
| Coupled | [Raw](raw.csv) | [Scores](scores.csv) | [Groups](groups.csv) |
| Water, initial projection | [Raw](water/initial/raw.csv) | [Scores](water/initial/scores.csv) | [Groups](water/initial/groups.csv) |
| Water, observer removed | [Raw](water/contention/raw.csv) | [Scores](water/contention/scores.csv) | [Groups](water/contention/groups.csv) |
| Water, unchanged repeat | [Raw](water/raw.csv) | [Scores](water/scores.csv) | [Groups](water/groups.csv) |

The initial water diagnostic still checked whether to record erosion
during water advances. On 485 it scored 4.025×. Removing the unused
observer in scratch preserved all water checks. The corrected diagnostic
scored 4.006× with a 0.228 s scheduling delay in round three.
The unchanged repeat scored **3.995×** with individual pairs of
4.087×, 3.995× and 3.951×. Use approximately 4× for planning.
The data establish no meaningful speedup between projections. All
three series use the same water physics. The production timings include
the full recorder and erosion calculation.

| Series and group | Median | Nearest-rank p95 | Worst pair | Ratio of sums |
|---|---:|---:|---:|---:|
| Coupled, development | 1.245× | 3.750× | 4.100× | 1.357× |
| Coupled, all eight | 2.812× | 7.467× | 7.563× | 3.191× |
| Water repeat, development | 1.010× | 1.344× | 1.368× | 1.019× |
| Water repeat, all eight | 1.319× | 3.995× | 4.087× | 1.775× |

Excluding warm-ups, coupled Rust used 66.003 CPU seconds and peaked
at 55,212 KiB RSS against 20.543 s and 95,020 KiB native. The water
repeat used 36.980 s and 37,632 KiB against 20.467 s and 95,024 KiB
native. The largest scheduling delay in that repeat was 0.270 s on
native 1143. All three 1143 water pairs were below 2.05×.

## What runs

The [existing run-file option](../../run-files/v1/hillslope.md#distributed-hourly-model)
selects 2 m distributed water with the adaptive 60 s ceiling and hourly
soil exchange. The [erosion clock](../../../src/continuous/erosion/timed/distributed.rs)
uses the same accepted minute depths on all OFEs. It resolves short
pulses across hourly boundaries, gives active outlets at least five-minute
resolution and allows quiet interior flow to use hourly solves.
Only direct runoff drives interrill delivery. Local rainfall excess
enables rain intensity and melt suppresses it. Toe return enters clean.
Each interval uses the existing shear, Yalin capacity, detachment,
settling and particle relationships. Positive arriving loads are blended
even below Forest's threshold in the distributed path to preserve
[class supply](../20261222_s4_transfers/package.md#class-supply-and-stocks).

The two [S6 reductions](../20261222_s6_station/package.md#what-saved-time)
are active. Retry only a failed Wave-1 rate integral at fixed water and
time. The grid owns its spacing, so workers and simultaneous calls share
no retry state. A failed finest trial or another solver error stops the
run. The five classes retain OFE and day of origin across deposition
and midnight. In-flight packets carry sediment. There is no additional
mobile mineral store or new sediment process. Daily reports sum signed
station changes separately from source and bed budgets. Regenerate
distributed passes before watershed comparisons.

## Verification

- [Eight histories](consumers.csv) ran from day one through 25,934
  hill-days. All 92 [S6 products](../20261222_s5_coupled/products.csv)
  matched byte for byte. All eight standard histories and both additional
  P11 runs without chemistry matched their prior Rust controls.
- The [water check](water/verified.csv) matched the accepted advances,
  packet order, daily states, management, peaks and retained water outputs.
  All 3,728 [water balances](../20261222_s0_water/budgets.csv) reproduced
  exactly. Maximum relative error was 2.04 × 10⁻¹³. Binary32 roundoff
  bounds exceed the 10⁻⁷ target, so the observed result applies to these inputs.
- The ordered ledgers for 624,086 interval solves matched [S4](../20261222_s4_transfers/checks.csv),
  covering [22,368 balances](../20261222_s4_transfers/balances.csv)
  across five classes and the total for events, weeks and histories. Maximum relative error was
  2.78 × 10⁻¹⁵. The strict reader checked 25,986 records with padding.
  All six [P11 budgets](../20261222_s5_coupled/chemistry.csv) reproduced.
- All 60 placements of the 1641 pulse matched the [shifted trials](../20261222_s4_transfers/phase.csv)
  including both joins, all six changes of interval and the minute
  control. Adaptive OFE 2 detachment stayed at 68.849 kg. The two
  [five-minute controls](retries.csv) on 1143, OFE 4, 2023/093 at
  03:00 and 04:00 recovered the same 400 and 200 station intervals.
  The adaptive schedule used one minute and needed neither retry.
- Against the earlier transient solver, 1143 increased from 3,205.37
  to 3,493.86 t exported over six years. The largest change was
  93.67 to 105.79 t on 2022/005. Summed absolute daily differences
  were 328.18 t. These reproduce the accepted S5 comparison.

The workspace passed 655 tests with five ignored. The release library
passed 424 with one ignored. All 59 routine Python checks passed.
The [standalone diagnostic](../../../tools/subhourly/driver.patch)
initially failed to apply on the committed model. Moving its observer
into the standard timed branch and selecting the standard solve
restored all seven checks. The four Rust clock tests also passed.

## Watershed checks

All [three layouts](sides/totals.csv) ran 2,192 days with fresh 1143
and 925 passes. One and eight workers and the channel observer agreed
on all 19 files per layout. Mirrored banks matched. Maximum relative
[balance error](sides/windows.csv) was 3.76 × 10⁻⁸. The two head inputs
delivered 1,470.54 t at the outlet, compared with 1,484.54 t for side
inputs. MC4's existing acceptance rule kept discharges and stocks
nonnegative despite negative raw estimates on 907 head days and 851
side days. The fixtures leave ample substrate.

[Kamloops](kamloops/comparison.csv) reproduced all 83 files with one
and eight workers across 53 hillslopes and 21 reaches. Maximum relative
[balance error](kamloops/balances.csv) was 2.20 × 10⁻⁸. Only hill 45
produced surface runoff, on [days 208 and 314](kamloops/events.csv).

| Kamloops, 2060 in kg | Standard | Corrected transient | Wave-1 |
|---|---:|---:|---:|
| Reported hill detachment | 0.138 | 0.877 | 0.749 |
| Reported hill deposition | 0.088 | 0.868 | 0.161 |
| Hill export | 0.050 | 0.0094 | 0.588 |
| Watershed export | 5,584.96 | 5,585.38 | 5,585.81 |

The original 167 kg turnover did not recur. The [corrected transient](../20261222_interrill/package.md)
totals include internal settling, while Wave-1 uses station differences.
Export changed as well. The new calculation delivered 0.436 kg of
[hillslope material](kamloops/sources.csv) to the outlet. Channel sources
accounted for the remaining 5,585.37 kg. The case uses generated weather.

## Timing report and handoff

Retain the existing time of concentration calculation. With the same
fixed 925 side pass, both worker counts reproduced all 20 [S6 outputs](../20261222_s6_station/package.md#watershed-timing).
Mineral activity on a zero-shear OFE can still change reported friction.
On 1143 the historical outlet differences are −6.62 min on 2020/014
and −20.32 min on 2024/129.
The second case selects a different tributary. Routed discharge and
sediment were unchanged by those timing fields. Defer further TOC work.

Next compare routed discharge and sediment against observed watershed
records with inputs and parameters held fixed. Start by checking gauge
coverage, temporal resolution and existing calibration and evaluation
windows. Separate measured suspended load from modeled total delivery.
Keep the ±50% event comparison separate from conservation checks.
No field validation, default change, release or deployment is implied.
A06, the archive sweep, P181 and the 240-control suite remain held.
