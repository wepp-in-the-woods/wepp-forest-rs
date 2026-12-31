# Continuous single-layer snow temperature and release

26 December 2026 · Blackwood S14 · Experimental Forest `f0766a25` · CLIGEN `b63800b`

[Interactive winters and hourly storms](enthalpy.html) · [Blackwood package](../package.md) · [Earlier dry spells](../melt/README.md) · [One-layer control](../load/README.md)

**Keep one layer and the archived immediate-drainage control for further
experiments. Hold the new melt calculation.** Warming the whole pack
before melting reduced excessive dry loss. With hourly Harder–Pomeroy
(H–P), it also held back 114.42 mm of January–April liquid delivery to
the soil per station winter. Mean absolute error (MAE) in daily snow
water equivalent (SWE) increased by 14.34 mm [8.48, 20.83]. The tendency
to correct an initial deficit and amplify an initial excess is a concern
for transfer to other sites.

## Did the dry-spell result survive?

Yes. The earlier [diagnostic](../melt/README.md) initialized each
spell separately from the archived ice and temperature. This experiment
runs from 1980 through 2025 without resetting the state to any previous
simulation or measurement. Every hour of precipitation and every
intervening dry hour in the Forest winter routine participates.

| Matched sample | Observed | Archive | Trial | Archived MAE | Trial MAE | Change in MAE, 95% interval |
|---|---:|---:|---:|---:|---:|---:|
| Loss over 673 dry spells, mm | 11.65 | 22.31 | 17.54 | 14.23 | 11.12 | −3.10 [−4.45, −1.97] |
| Gain over 15,133 wet days, mm/day | 7.15 | 10.01 | 10.43 | 10.61 | 10.67 | +0.06 [−0.03, +0.17] |
| Stored SWE over 62,824 days, mm | 251.63 | 267.56 | 307.72 | 99.37 | 113.70 | +14.34 [+8.48, +20.83] |

The dry-spell MAE with separate starts was 11.11 mm. With continuous
state it improved over the archive in 361 spells, worsened in 91 and
tied in 221. Every site improved on this sample. The [spells](spells.csv)
follow accumulation and require observed and modeled snow in the earlier
selection. Dates remain fixed, including dry dates on which an alternative
runs out of snow. The wet comparison uses the [earlier matched set](../retention/replay.py)
with modeled precipitation and opening snow in all eight reference runs.
The [contrasts](contrasts.csv) store opening minus closing SWE for both
kinds of change. The table reverses the sign for wet gains.

On the dry dates January loss fell from 3.85 to 2.51 mm/day against
0.20 measured. April went from 12.02 to 10.09 against 10.27. In May,
16.09 fell to 14.18 against 16.59. The May shortfall on these days
can coexist with greater total May melt because more ice survives
into May across the full histories.

## Which sites and winters benefited?

[Station statistics](metrics.csv) · [Station winters](seasons.csv) · [Timing](annual.csv) · [Wet and dry windows](windows.csv)

Daily SWE results below use smoothed daily air, H–P and immediate
drainage. Bias is modeled minus observed. Count a winter as improved
when the trial has lower mean absolute daily SWE error.

| Station | Archive bias, mm | Trial bias, mm | Archive MAE, mm | Trial MAE, mm | Change in MAE, 95% interval | Improved winters |
|---|---:|---:|---:|---:|---:|---:|
| Ward Creek #3 | +74.28 | +130.40 | 105.65 | 143.78 | +38.13 [25.02, 51.51] | 12/43 |
| Tahoe City Cross | −18.45 | −7.48 | 29.31 | 26.53 | −2.79 [−6.37, 0.98] | 31/43 |
| Rubicon #2 | +124.86 | +171.08 | 130.85 | 173.88 | +43.03 [33.97, 52.40] | 4/43 |
| Palisades Tahoe | −116.99 | −69.67 | 131.65 | 110.62 | −21.03 [−30.70, −9.91] | 35/43 |

**Ward 2022 illustrates the attraction and risk.** From January 8 through
February 13 the pillow gained 10.16 mm. The archive lost 176.13 mm
from an opening 708.84 mm. The trial lost 76.42 from 726.79. The
earlier isolated trial lost 76.71. By April 1 the continuous trial
reached 437.13 mm against 444.50 observed and 247.44 archived. But
at Rubicon on April 1 the trial increased 445.58 to 594.28 against
355.60 observed. Across four stations the trial improved 2022 daily
MAE by 1.99 mm. Excluding 2022 it worsened daily MAE by 14.73 mm.

| H–P treatment | Depth MAE, m | Peak bias, mm | Peak MAE, mm | Peak lag, days | First zero lag, days | First zero MAE, days |
|---|---:|---:|---:|---:|---:|---:|
| Archived, immediate | 0.241 | +12.09 | 246.45 | −10.51 | −0.93 | 12.14 |
| Trial, immediate | 0.307 | +102.72 | 271.00 | −5.28 | +4.49 | 13.46 |
| Archived, 1% pores | 0.233 | +27.09 | 249.50 | −10.34 | −0.93 | 12.14 |
| Trial, 1% pores | 0.357 | +192.03 | 303.94 | −0.04 | +9.15 | 15.14 |

Peak-date MAE fell from 13.36 to 10.36 days with immediate drainage.
The storage trial nearly removed mean peak-date bias while making
peak mass worse. First zero means the first snow-free day after each
series' own first maximum. Fresh snow may follow. Each series has
172 complete station winters. Depth averages the four station MAEs
on available observation dates.

**Phase and air checks.** With embedded hourly temperatures and H–P,
daily SWE MAE rose from 100.20 to 119.14 mm. With daily air and legacy
RST it fell from 149.51 to 123.64 mm, but peak bias remained −308.44
mm and first zero was still 19.52 days early. Slower release compensates
for inadequate snow input. The RST trial with 1% storage reduced daily
error to 107.02 mm while retaining a −222.73 mm peak bias.

## Where did the delayed water go?

[Seasonal budgets](budget.csv) · [Release decomposition](attribution.csv) · [Hourly method](attribution.py) · [Storm comparisons](events.csv)

For the two H–P immediate-drainage histories, mean January–April
delivery fell from 760.56 to 646.14 mm. Of this reduction, 73.65 mm
occurred on days with no modeled precipitation and 40.77 mm on wet
days. This uses **all** January–April dates. May, June and July
delivery increased by 34.37, 66.46 and 27.91 mm respectively. Mean
annual delivery was 1,812.68 mm archived and 1,812.69 mm in the trial.
Annual differences also include the change in storage at the boundaries.

The following accounting uses each trial hour's entering ice and
weather in successive substitutions. The order matters. It does not
assign an independent causal effect to each term.

| January–April, trial minus control | mm per station winter |
|---|---:|
| Change in rain received | −0.04 |
| Evaluate archived MELT with the trial weather, dispatch and opening ice | +14.38 |
| Allow positive supply on days disabled by the daily midpoint | +33.54 |
| Replace this positive supply calculation with the temperature and precipitation update, including same-hour fresh snow | −146.11 |
| Subtract refreezing | −16.19 |
| Net change in delivery | −114.42 |

The main reduction occurs even on dry days without liquid available to
refreeze. Compare the [1% pore calculation](../storage/README.md) with
immediate drainage. Annual gross refreezing rises from 22.70 to
211.74 mm and gross melt rises from 1,374.48 to 1,563.77 mm. Retained
water can change phase repeatedly. Dry-spell MAE falls to 9.49 mm, but
daily SWE MAE rises to 131.98 mm. The archived storage change alone
raised daily MAE by just 1.44 mm. This interaction warrants keeping
liquid capacity separate from the heat experiment.

### Wet events and changing winter activation

Four-station means for the fixed storm intervals with H–P and immediate
drainage. All columns are mm. Each SWE change includes the effect of
the entering stock on melt. Delivery includes rain and pack drainage.

| Dates | Observed SWE change | Archive change | Trial change | Archive delivery | Trial delivery |
|---|---:|---:|---:|---:|---:|
| 29 Dec 1996–1 Jan 1997 | −31.75 | −32.56 | −22.90 | 390.55 | 380.89 |
| 30 Dec 2005–1 Jan 2006 | +96.52 | +253.01 | +260.27 | 136.07 | 128.82 |
| 8–9 Jan 2017 | +73.66 | +51.65 | +57.07 | 176.05 | 170.63 |
| 6–8 Apr 2018 | −65.40 | −18.35 | −16.78 | 116.25 | 114.67 |

The [driver](../../../../src/continuous/driver.rs) checks temperature,
pack presence, pending precipitation, frost and timed input to decide
whether the winter routine runs. Changing snow survival changed that
choice on [739 station-days](dispatch.csv). All source climates were
identical within pairs. In particular, at Ward on 25 October 1982 the
archive dispatched the winter routine and carried part of the storm
past midnight. The trial had lost its early snow and passed the warm
day's rain directly. On October 26 the archive received 100.73 mm,
including 100.26 mm snow. The trial received 19.08 mm, all snow.
Retain this difference as a consequence of state and timing. Excluding
water year 1983, trial daily MAE still rose by 13.61 mm. Only 15 station
winters had identical dispatch dates. Their mean observed SWE was just
37.14 mm, so they are a poor proxy for all winters. Mean annual snowfall
over the full scored set differed by −0.50 mm.

## Hourly calculation

[Scratch Rust implementation](phase.rs) · [Pinned build](build_heat.py) · [Preceding analytical solution](../melt/README.md) · [openWEPP donor review](../retention/architecture.md)

Start from the one-layer load study at `7fae5eef` and extend the dry
temperature calculation at `f2ac56c3`. Keep the Forest clock, phase
split, daily melt dew point, original radiation, air, cloud, wind and
rain MELT terms, and load-dependent settling. The bulk enthalpy
[openWEPP experiment](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260910-stage3-snow-accuracy-runtime-001/artifacts/bulk_enthalpy.rs)
motivated a simple equilibrium partition. Retain the dry study's heat
capacity and fusion constants for comparability.

1. Express energy as water depth at the latent heat of fusion. For ice
   I, liquid W and bulk ice temperature T relative to 0 °C, store
   H = W + c I T, where c = 2.1 / 333.4 K⁻¹. All stocks use metres
   in the solver and mm in the published balances. Add snowfall F at
   min(air, 0 °C), rain R at the liquid reference, and the signed
   Forest rain term D. The incoming enthalpy is R + c F min(air, 0) + D.
   Bare rain without ice or new snow bypasses the exchange with its
   original sensible heat. The proxy D uses positive daily dew point
   when available and air otherwise. It is an inherited assumption.
2. Equilibrate precipitation at the start of the hour. Freeze liquid
   against cold content or melt ice with excess heat. Ice and liquid can
   coexist only at 0 °C. With total mass M, the liquid amount is H
   bounded to [0, M]. Negative H implies all ice with T = H/(c M).
   Export sensible heat beyond complete melt. New snowfall can melt
   immediately here. The archived calculation limits melt to opening ice.
3. Integrate the dry atmospheric supply q₀ at freezing with the earlier
   linear air and dew point feedback K. While cold, solve
   c I dT/dt = q₀ − K T analytically for constant weather. The time
   constant is τ = c I/K. Positive supply reaches freezing after
   τ log1p(−K T/q₀) hours. Spend only the remaining time melting.
   Negative supply at 0 °C first freezes available liquid at rate −q₀.
   Cool the resulting ice for any time left. Stop heat uptake on ice
   exhaustion and record unused supply. There is no daily activation
   cutoff within the snow calculation and no iterative temperature solve.
4. Settle the opening pack with its entering temperature and mix new
   volume. Shorten for net ice loss. Refrozen water fills pores before
   expanding the pack to respect the 917 kg/m³ pure-ice limit. Drain at
   hour end with either zero storage or 1% of pore volume, subject to
   the previous 522 kg/m³ limit on **additional liquid**. Keep the
   archived rain-first release flag as bookkeeping. It cannot distinguish
   rain that froze and remelted from older water.

The heat budget is confined to snow. No new vapor mass exchange,
soil heat coupling, albedo change, explicit vertical gradients or
additional temperature observations enter this calculation. A warm
surface may melt while deeper snow is cold. The homogeneous layer
may overstate how much mass must warm during a sunny hour. The
empirical MELT slopes have no independent validation as conductances.

## Verification and limits

[Hourly audit and input hashes](audit.csv) · [Daily balances](balance.csv) · [Hydrology pairs](pairs.csv) · [Runtime samples](timing.csv)

* Each of four level one-OFE plots used [the same climate and site inputs](../air/README.md)
  as the earlier load study. Keep S12 precipitation ×1.20, cover 0.90,
  100 kg/m³ fresh snow, H4 phase humidity, H–P offset 0 °C or RST
  −1.5 °C. Cross two phase rules, smoothed daily or embedded hourly air,
  two drainage settings, two melt calculations and distributed or
  standard hydrology. All 128 histories run 16,802 days, 1980–2025.
  Only water years 1983–2025 enter observation scores. No parameter fit,
  basin simulation or change to production defaults was made.
* The [runner](run_heat.py) matched deck bytes, climate hashes and all
  64 archived controls. Three rotating repetitions reproduced HBP and
  WAT byte for byte. The 64 instrumented trials restored snow state,
  temperature and pending precipitation through a midnight checkpoint
  and reproduced the uninterrupted files. A fresh rebuild repeated all
  128 trial executions with and without logging, including byte-identical
  hourly ledgers. Median paired CPU ratios across decks were 0.86
  distributed and 0.95 standard. These are concurrent scratch timings
  with different winter dispatch counts, unsuitable for a speed claim.
* The [independent reconstruction](measure_heat.py) uses total enthalpy
  and the integrated heat flux over the cold part of the hour. Verify
  gross melt and refreezing separately through the intermediate liquid
  amount, then both closing stocks, capacity, liquid release, temperature,
  unused energy, density, HBP and daily WAT. For 15,259,824 dispatched
  trial hours, the largest water residuals were below 8.47 × 10⁻¹³ mm
  distributed and 0.000120 mm standard. Heat residuals were below
  4.17 × 10⁻¹⁴ and 4.84 × 10⁻⁶ mm equivalent respectively. For each
  hour the audit checks component errors against 32 machine epsilons
  times available water, and heat errors against 64 times the sum
  of stock and forcing magnitudes in the applicable precision. These
  allow for input, phase, geometry and output rounding. They do not
  determine a physical cutoff. The [five focused tests](checks.rs)
  exercise warming and depletion boundaries, fresh snow, rain mixing,
  cooling after refreeze, bare rain and both drainage rules.
* Every distributed run passed five daily hydrology balance checks.
  Across trial histories the largest absolute 46-year cumulative
  P − delivery − change in SWE discrepancy from rounded WAT was below
  0.00015 mm distributed and 0.041 mm standard. For H–P daily air and
  immediate drainage, standard SWE MAE changed from 99.37 to 113.70 mm
  just as in distributed. Maximum daily trial SWE separation across all
  pairs was 0.00977 mm. Runoff is sensitive to the underlying hydrology.
  The largest trial difference was 62.13 mm on 17 February 1986 at
  Tahoe City Cross for RST, embedded air and pore storage. Distributed Q
  was 40.28 mm and standard Q 102.41 mm. Neither is a watershed flow.
* **Thin refrozen packs need review.** The 522 kg/m³ liquid limit
  cannot prevent a denser ice matrix. No H–P trial crossed it. RST
  exceeded it on 2,063 distributed and 2,053 standard hours, reaching
  pure ice within rounding. For example, at Ward in the distributed
  daily RST trial on 28 October 1981, hour 3, 0.2360 mm refroze into
  1.7485 mm of ice. The result was 1.9845 mm in 3.7937 mm of depth
  (523.11 kg/m³). The recorded first cases include warm-up. There
  is no evidence here to validate the geometry of an ice crust.

The [paired intervals](contrasts.py) use the earlier 10,000 whole-water-year
bootstrap draws, seed 20261225, keeping sites and alternatives together.
Intervals are percentiles of paired MAE changes and are omitted for
single-year samples. Dry sequences cover 23 water years. Scores use
[the frozen daily SNOTEL observations](../observations.md), including
edited SWE. Restricting to the earlier V flag screen raises daily MAE
from 146.31 to 166.49 mm in the immediate H–P pair. That screen changes
seasonal coverage. Pillow quantization (2.54 mm), depth quantization
(2.54 cm), edits, spatial support, wind redistribution, gauge catch
and humidity and storm timing uncertainty are outside the bootstrap.
The hourly report places observed **daily** storage at closing midnight.
There is no independent pack discharge measurement. No inference of
improved outlet timing follows from these plot calculations.

## Offline reproduction

Use the repository [Python environment](../../../python.md) with the
analysis group. Use the [load study](../load/README.md#offline-reproduction)
paths `stations` and `dir` with archived controls, including uncompressed
or Zstandard-compressed audit logs. The [builder](build_heat.py) applies
the experiment only to a pinned scratch archive. Run from the repository
root. The archive and executable versions are fixed by the preceding
study. All observation data are local.

```sh
set -e
b=docs/work-packages/20261223_blackwood_snow
c="$b/enthalpy"
work=$(mktemp -d)
sha256sum --quiet -c tests/fixtures/snow.sha256
sha256sum --quiet -c "$b/air/snapshot.sha256"
.venv/bin/python -B "$b/baseline.py"
rustc --edition=2024 --test "$c/checks.rs" -o "$work/checks"
"$work/checks"
.venv/bin/python -B "$c/build_heat.py" "$work"
.venv/bin/python -B "$c/run_heat.py" "$work" "$stations" "$dir"
.venv/bin/python -B "$c/run_heat.py" "$work" "$stations" "$dir" audit
.venv/bin/python -B "$c/measure_heat.py" "$work" "$stations" "$dir"
.venv/bin/python -B "$c/contrasts.py" "$work" "$stations"
.venv/bin/python -B "$c/attribution.py" "$work"
.venv/bin/python -B "$c/render_heat.py" "$work"
uv run --no-project --with playwright python -B "$c/browser.py"
```

The [renderer](render_heat.py) embeds six-decimal daily and hourly
series and uses browser gzip decompression. The [browser checks](browser.py)
exercise the offline report and accept an optional served URL under
the [work-package site](../../20261223_pages_viewer/package.md).
Runtime measurements vary. The numerical tables and renderer use
the full simulation outputs, with rounding only in published records.

## Next experiment for review

**Follow-up completed 26 December 2026.** The [matched surface
experiment](../conduction/README.md) implements the proposal below.
[Explore winters and matched hours](../conduction/conduction.html).

Keep one persistent layer and immediate drainage. First separate the
effect of warming all the ice from the change in available ice and
storm timing. Use the same hourly arrival sequence and entering mass
for paired diagnostic calculations. Compare the present bulk response
with an analytic surface heat flux derived from thermal conductivity
and the duration of exposure. Require an explicit destination for
heat after surface melt and a closed energy budget for the remaining
cold ice. Check whether losses on cold clear days and late spring
disappearance can both improve. Retain wet events, the four contrasting
stations, annual peak magnitude and the thin-pack cases as checks.
Keep this proposal separate from calibration and production adoption.
