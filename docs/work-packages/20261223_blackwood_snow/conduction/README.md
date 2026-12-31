# Surface melt and refreezing in a single snow layer

26 December 2026 · S14 plot experiment · Forest scratch base `f0766a25` · Whole-pack trial `8081b598` · CLIGEN `b63800b`

[Interactive winters and matched hours](conduction.html) · [Blackwood package](../package.md) · [Previous thermal experiment](../enthalpy/README.md)

**Keep one persistent layer. Hold both new calculations.** The surface
can reach freezing while the interior remains cold. What happens to
that water matters as much as how much melts. Over January–April, a
surface that drains freely produced 104.47 mm more potential delivery
per station winter than warming the whole pack when each hour started
with identical snow. With full contact, 104.75 mm refroze on the way
through the pack. SNOTEL alone cannot distinguish those pathways.

## What changes on a real winter sequence?

Open [matched hours](conduction.html#hours) at Ward Creek #3 on 24 January
2022. Air reached 11.6 °C. In the experiment the surface reached 0 °C
over subfreezing ice. Giving all three calculations the same entering
pack **every hour** produced 5.86 mm of surface drainage. The whole
pack released zero. Full contact refroze all 5.86 mm. These are sums of
24 separate responses. Only the whole-pack simulation supplies the
next starting state.

Choose **Show full winter** to follow each model's own snow from 1980.
On the same day, surface drainage was 5.13 mm. Full contact melted and
refroze 6.35 mm. The full histories had already diverged. During the
[8 January–13 February dry spell](spells.csv), measured SWE rose 10.16 mm.
Gated melt, whole-pack warming, surface drainage and full contact lost
176.13, 76.42, 131.04 and 93.64 mm respectively. All began with too much
snow, between 709 and 733 mm against 558.8 mm observed. By April 1 the
whole pack looked particularly good at 437.1 mm against 444.5 mm measured.
That agreement conceals the excessive winter losses.

### Observational scores

Distributed hydrology, hourly Harder–Pomeroy (H–P), smoothed daily air.
Mean absolute errors (MAE) over water years 1983–2025. Each column
uses the same dates. First zero means the first snow-free day after
each series' first annual maximum. The gated reconstruction has no
independent depth estimate. Depth is the mean of the four station MAEs
on available dates.

| Observed quantity | Gated melt | Whole pack | Surface drainage | Full contact |
|---|---:|---:|---:|---:|
| Daily SWE, mm (62,824 days) | 98.95 | 113.70 | 107.22 | 111.26 |
| Depth, m | — | 0.307 | 0.280 | 0.297 |
| Peak SWE, mm (172 station winters) | 245.89 | 271.00 | 259.95 | 268.23 |
| Peak date, days | 13.36 | 10.36 | 11.34 | 10.20 |
| First zero, days | 12.13 | 13.46 | 12.49 | 12.88 |
| Loss per dry spell, mm (673 spells) | 14.23 | 11.12 | 12.58 | 11.16 |
| Wet-day SWE change, mm (15,133 days) | 10.61 | 10.67 | 10.57 | 10.64 |

[Paired changes and intervals](contrasts.csv) · [Station scores](scores.csv) · [Annual peaks and timing](annual.csv)

Relative to warming the whole pack, surface drainage reduced daily SWE
MAE by 6.48 mm (95% paired interval 4.26–9.02) and first-zero MAE by
0.97 days (0.52–1.41). It increased dry-spell MAE by 1.46 mm (0.84–2.15).
Relative to the same-clock gated calculation, daily MAE still increased
8.27 mm (4.33–12.70). Omitting WY 2022 gives +8.53 mm. Full contact
recovered only 2.45 mm (1.63–3.42) of daily error relative to whole-pack
warming. Mean first-zero lags were −0.94, +4.49, +2.30 and +3.65 days in
table order. The daily score and peak date favor different calculations.

| Daily SWE MAE by station, mm | Gated melt | Whole pack | Surface drainage | Full contact |
|---|---:|---:|---:|---:|
| Ward Creek #3 | 104.01 | 143.78 | 127.17 | 136.77 |
| Rubicon #2 | 130.85 | 173.88 | 159.33 | 171.01 |
| Tahoe City Cross | 29.31 | 26.53 | 27.52 | 26.80 |
| Palisades Tahoe | 131.65 | 110.62 | 114.87 | 110.45 |

**Site bias determines the apparent benefit.** Surface drainage reduced
whole-pack bias from +130.40 to +107.86 mm at Ward and from +171.08 to
+156.00 mm at Rubicon. It deepened deficits from −7.48 to −12.12 mm
at Tahoe City Cross and from −69.67 to −85.63 mm at Palisades.
The phase choice also reverses the ranking. With legacy RST and
smoothed air, whole-pack warming gave 123.64 mm daily MAE, surface
drainage 129.58 and gated melt 149.51. With embedded hourly air the
same three values were 116.93, 123.96 and 146.77 for RST, and 119.14,
110.02 and 99.83 for H–P. A change in loss can mask an error in supply.

### Winter loss, late melt and storms

* On 559 January dry days mean observed loss was 0.20 mm/day. The four
  calculations lost 3.85, 2.51, 3.15 and 2.61. On 141 May dry days
  mean observed loss was 16.59 against 16.09, 14.18, 15.34 and 15.03.
  Earlier release helped in May and aggravated the January excess.
* Of [2,567 selected dry days](../melt/days.csv), [155](clear_cold.csv)
  had zero modeled cloud fraction and a daily air midpoint below freezing.
  This is a modeled sky classification. Palisades supplied 99 dates,
  Ward 33, Tahoe City 21 and Rubicon two. Mean observed loss was
  0.262 mm/day against 0, 0.040, 0.100 and 0.010. The surface improved
  the mean bias while increasing MAE from 0.292 to 0.330 mm/day
  (change −0.004 to +0.082). Full contact gave 0.272 (change −0.045
  to −0.002). These differences are small relative to the 2.54 mm
  reporting increment of an individual SWE reading.
* The [wet sample](../retention/replay.py) retains dates with modeled
  precipitation and opening snow in all eight earlier reference runs.
  [Storm totals](storms.csv) preserve opening and closing stocks. At
  Ward on 8–9 January 2017, the common 272.64 mm precipitation included
  86.70 mm snow. Observed SWE gained 66.04 mm. Whole-pack warming,
  drainage and full contact delivered 192.15, 187.37 and 187.34 mm to
  soil. Each started above 730 mm SWE against 378.46 observed.
  Soil response, routed discharge and sediment were outside this replay.

[Daily SNOTEL readings](../observations.md) include edited values and
zeros. The dry spells cover 23 water years and retain their original
selection even when an alternative runs out of snow. The [paired
intervals](../mixing/summarize.py) resample whole water years together
across stations and calculations, 10,000 draws with seed 20261225.
They describe sampling variability. They omit gauge catch, spatial
mismatch, redistribution, observation edits, rounding (also 2.54 cm in
depth), uncertain precipitation timing and humidity. SWE change alone
cannot identify melt, drainage, refreezing or their timing.

## Separate the effect of changing the surface from changing the pack

The [32 host histories](weather.csv) use four [level one-OFE station
decks](../air/README.md), daily or embedded hourly air, H–P with zero
offset or RST at −1.5 °C, and distributed or standard hydrology. Keep
gridMET precipitation ×1.20, H4 humidity, daily dew point in MELT,
S12 cover and 100 kg/m³ fresh snow. The four snow calculations all
use the archived whole-pack arrival times and phases within each pair.
Only the snow stocks and exchanges change. No liquid carries over.

1. **Whole pack** reproduces the [previous calculation](../enthalpy/phase.rs)
   hour by hour, including opening and closing ice, depth and temperature,
   melt, refreezing and release. It pays the full cold content before melt.
2. **Gated melt** reconstructs the earlier positive-only MELT rule on
   that clock. When the daily midpoint is ≥0 °C, melt is the positive
   part of dry plus rain heat, capped by opening ice. New snow enters
   afterward. This separates dispatch from the earlier live control
   (99.37 mm daily MAE). [Winter activation](../enthalpy/README.md#wet-events-and-changing-winter-activation)
   can otherwise change storm timing, as at Ward in October 1982.
3. **Surface drainage** releases all liquid after the hourly surface balance.
4. **Full contact** allows the remaining cold ice to refreeze passing
   liquid up to its energy deficit, then releases any surplus.

[Matched and continuous calculations](replay_flux.rs) run both surface
cases first from the whole-pack opening at every hour and separately
from their own evolving mass, depth and temperature. Only continuous
runs can be scored for seasonal storage. The [budget](budget.csv) gives
means per station winter, including rain delivered directly to soil.

| January–April, mm | Whole pack | Surface drainage | Full contact |
|---|---:|---:|---:|
| Sum of matched hourly deliveries | 646.14 | 750.61 | 645.87 |
| Continuous delivery | 646.14 | 694.03 | 665.28 |
| Refrozen on passage in continuous simulation | 0 | 0 | 87.77 |

The gated reconstruction delivered 760.56 mm in January–April. All
four continuous histories delivered about 1,813 mm/year over the
scored period. Annual gross refreezing was 0, 22.70, 36.29 and 132.13 mm.
Repeated freezing and melting changes timing even when annual water
delivery is almost unchanged.

[Weather capture](weather.py) checked the prior WAT and HBP outputs
and reproduced all 7,563,168 logged winter hours. It supplied weather
for the other 5,340,768 hours using an empty snow object without
precipitation or host history. The extra call has no effect on the
host state or storm clock. On days that bypassed winter, any residual
trial snow sees this weather and rain passes directly to soil at
daily resolution. [Twelve dates](tails.csv) had residual surface-case
ice on bypass days in the primary pair. All melted out that day.
Only Tahoe City Cross on 25 December 2005 and 10 February 2007 had
both residual ice and bypass rain in the scored years. Omitting both
station winters leaves daily MAE changes of −6.53 mm against the whole
pack and +8.35 against gated melt for surface drainage.

## Analytic hourly calculation

[Surface calculation](flux.rs) · [Phase bookkeeping](../enthalpy/phase.rs) · [Settling](../load/creep.rs) · [Earlier donor review](../retention/architecture.md)

Use metres of water and metres of melt-equivalent heat. Ice mass per
unit area expressed as SWE is I, liquid is L and the persistent ice
temperature T is in °C relative to freezing. Relative enthalpy is
`H = L + c I T`, with `c = 2.1 / 333.4 K⁻¹`. Precipitation equilibrates
first using incoming snow at min(air, 0), rain latent heat and signed
Forest rain heat. Bare rain bypasses ice. If atmospheric supply is
negative, available liquid freezes before cooling resumes for the
remaining fraction of the hour.

Estimate the conductive response of a uniform slab of settled mixed
depth D with a prescribed surface temperature step and insulated base.
Use the fixed conductivity 0.24 W/(m K) from [Essery (2015), Tables 1–2](https://gmd.copernicus.org/articles/8/3867/2015/gmd-8-3867-2015.pdf#page=4).
With ice heat capacity 2,100 J/(kg K), density ρ = 1000 I/D and one
hour of exposure, the Fourier number is
`Fo = 0.24 × 3600 / (ρ × 2100 × D²)`.

For these boundary conditions the sine modes have wavenumbers
`jπ/(2D)` for positive odd j. Integrating the decaying modes over
depth gives the fraction of the initial temperature difference left
in the slab mean after one hour.

```text
R = (8/π²) Σ [exp(−j²π² Fo/4) / j²]      j = 1, 3, 5, …
C = c I
G = −C log(R) / (1 hour)
```

Factoring out the slowest mode keeps log R finite for very thin snow.
For Fo ≤ −1/log(machine epsilon), the reflected contribution scales
as exp(−1/Fo). Use the integrated [semi-infinite step solution](https://web.mit.edu/snively/www/2_005%20Coursenotes-1.pdf#page=273),
`R ≈ 1 − 2√(Fo/π)`. This numerical switch follows precision. There
is no fitted activation temperature. The conductance reproduces the
one-hour mean under a constant step. Holding it fixed with a changing
surface and remixing the pack each hour are approximations.

Use the existing signed dry MELT supply q at freezing and its gradient
K from the [whole-pack experiment](../enthalpy/README.md#hourly-calculation).
A surface with zero heat capacity has temperature
`Ts = min(0, (q + G T)/(K + G))`. Below freezing,
`C dT/dt = G(Ts − T)`. T relaxes toward q/K with time constant
`τ = C(1/K + 1/G)`. With positive q, the surface first reaches freezing
at `T* = −q/G`. If the initial temperature is below T*, the time is
`τ log((q/K − T₀)/(q/K − T*))`, limited by the available interval.
Otherwise melt can start immediately.

For remaining time Δt at a melting surface, let U be the interior
temperature when that interval starts. With mass and conductance
held fixed during exposure, `T₁ = U exp(−G Δt/C)`. The incoming heat
first warms the ice. Melting then consumes both latent heat and the
sensible heat required to remove ice at T₁.

```text
available = max(0, q Δt − C (T₁ − U))
melt      = min(I, available / (1 − c T₁))
refreeze  = min(liquid, −c (I − melt) T₁)     full contact only
```

Refreezing warms the remaining ice and adds frozen mass. Drain the
rest at 0 °C. Excess rain heat and unused atmospheric supply after
depletion are logged separately. No heat is assigned to soil. Supply
can be negative after rain has already melted the last ice. For example,
the matched Ward daily RST case in distributed mode on 30 December
2005, hour 20, had 0.105 mm
ice and 8.774 mm rain. Rain heat of 0.175 mm exhausted the ice,
leaving −0.074 mm of atmospheric supply unused.

## Verification and decision

* The [hourly audit](audit.csv) checks total water, ice, liquid and
  enthalpy against arrivals, actual atmospheric heat and exports.
  Maximum distributed hourly water and heat residuals were 8.89 × 10⁻¹³
  mm and 4.17 × 10⁻¹⁴ mm melt equivalent or less. Standard used f32
  stocks and f64 heat, with corresponding bounds 0.000120 and 0.00000486 mm.
  [Full 46-year water residuals](balance.csv) were below 5.19 × 10⁻¹¹ mm
  distributed and 0.0365 mm standard in absolute value.
* The [largest daily SWE difference between modes](paired.csv) was
  0.009714 mm at Palisades, 4 June 1983, H–P daily surface drainage,
  2169.559894 versus 2169.550180 mm. The table includes period sums
  and the largest differences in release, melt and refreezing.
* No pack exceeded 917 kg/m³ beyond stock rounding. The 522 kg/m³
  limit on additional liquid does not cap ice. RST with smoothed air
  exceeded it in 276 distributed drainage and 221 full-contact hours,
  with embedded air in 96 and 104. H–P never crossed it. No direct
  crust observations validate the thin-pack geometry.
* [Four tests](checks.rs) in each precision compare a 4,096-mode sum
  and a separate 32,768-step Runge–Kutta integration, bracket the
  onset of surface melt, and check exhaustion, bare rain and wet and
  dry balances. Two replays produced identical trial and reference
  binaries, CSV evidence and standalone report.

**Follow-up completed 26 December 2026.** The [paired observations](../outflow/README.md)
and [interactive storm and thaw records](../outflow/outflow.html) address
the question below using two independent alpine sites.

**Original proposal.** Keep the archived single-layer
control. Seek paired hourly snow-lysimeter outflow and internal snow
temperature observations during cold sunny intervals, rain on snow and
spring ripening. Test whether liquid actually escapes with cold ice at
depth. That observation could distinguish bypass from refreezing before
fitting any intermediate drainage rule. Keep S12, production defaults,
calibration and basin experiments on hold.

## Offline reproduction

Start with the [whole-pack archive](../enthalpy/README.md#offline-reproduction)
and retain its `work` and `stations` paths. Use the [project analysis
environment](../../../python.md) from the repository root with the pinned
sources, fixtures and build dependencies available locally. Allow about
10 GB of additional scratch space. The commands regenerate the published
CSVs and HTML in this directory.

```sh
set -e
b=docs/work-packages/20261223_blackwood_snow
s="$b/conduction"
archive="$work"
out=$(mktemp -d)
sha256sum --quiet -c tests/fixtures/snow.sha256
sha256sum --quiet -c "$b/air/snapshot.sha256"
.venv/bin/python -B "$b/baseline.py"
.venv/bin/python -B "$s/weather.py" "$out" "$archive"
rustc --edition 2024 -O --test "$s/replay_flux.rs" -o "$out/test-d"
"$out/test-d"
rustc --edition 2024 -O --test --cfg standard "$s/replay_flux.rs" -o "$out/test-s"
"$out/test-s"
.venv/bin/python -B "$s/run_flux.py" "$out"
.venv/bin/python -B "$s/score_flux.py" "$out" "$archive"
.venv/bin/python -B "$s/compare_flux.py" "$out" "$stations"
.venv/bin/python -B "$s/render_flux.py" "$out"
uv run --offline --no-project --with playwright python -B "$s/browser.py"
```

The [report generator](render_flux.py) embeds the primary daily histories,
selected hourly diagnostics, four-case score table and shared styles.
The [browser checks](browser.py) cover local offline use, keyboard and
pointer controls, both CSV exports and embedded records. Append a served
report URL to the last command to exercise the Pages links.
