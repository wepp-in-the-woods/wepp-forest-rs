# One hourly ice and liquid balance at four Blackwood stations

25 December 2026 · Forest `f0766a25` and two scratch variants · CLIGEN `b63800b` · Water years 1983–2025

[Interactive comparison](storage.html) · [Work package](../package.md) · [Design and donor review](../retention/architecture.md) · [Preceding dry spells](../retention/retention.html)

The subsequent [hourly compaction study](../compaction/compaction.html)
tests continuous settling and tracked ice temperature on the same
histories. See its [scientific results](../compaction/README.md).

**Keep immediate drainage as the experimental control for Harder–Pomeroy.**
Separating ice and liquid, revising pack geometry and removing the 350 kg/m³
release rule reduced mean daily SWE error by 227 mm. Holding 1% of pore
volume then added 2.75 mm of error. We can distinguish that incremental
effect of storage. We cannot assign the full 227 mm improvement to removal
of a single comparison. With RST the two experiments made SWE worse.

**Hold adoption, calibration and basin runs.** The new H–P pack was too
deep and light. Its apparent agreement on mean spring loss combines
excess March loss with insufficient May loss. A remaining settling cutoff
turned a small numerical difference into an extra compaction step in a
real storm. Test continuous hourly settling next, then examine the melt
gate and thermal history separately.

## Observed performance

Equal station means from [distributed runs](metrics.csv) with smoothed
daily temperatures. MAE is mean absolute error. Bias and lag are simulated
minus observed. First zero follows each series' own first maximum and can
precede fresh snow. Each treatment has 172 complete station winters.

| Phase and drainage | SWE MAE (mm) | SWE bias (mm) | Depth MAE (m) | Peak bias (mm) | Peak lag (d) | First zero lag (d) | First zero MAE (d) |
|---|---:|---:|---:|---:|---:|---:|---:|
| RST inherited | 117.6 | +29.2 | 0.38 | +19.8 | +9.3 | +3.9 | 17.3 |
| RST immediate | 149.5 | −143.2 | 0.26 | −405.4 | −24.5 | −27.7 | 29.6 |
| RST 1% | 147.2 | −139.8 | 0.26 | −392.4 | −25.1 | −28.2 | 30.2 |
| H–P inherited | 326.6 | +319.0 | 1.34 | +624.0 | +37.0 | +37.0 | 37.3 |
| H–P immediate | 99.4 | +15.9 | 0.49 | +12.1 | −10.5 | −0.9 | 12.1 |
| H–P 1% | 102.1 | +24.1 | 0.51 | +36.7 | −10.1 | −0.9 | 12.1 |

With embedded hourly temperatures, corresponding SWE errors were
124.9, 146.8 and 144.4 mm for RST and 328.4, 100.2 and 103.0 mm for
H–P. The [standard checks](paired_mae.csv) give the same ranking.

### What the averages conceal

| Site | RST inherited MAE | H–P inherited MAE | H–P immediate MAE | H–P 1% MAE | Immediate H–P peak bias | Observed / immediate median density |
|---|---:|---:|---:|---:|---:|---:|
| Ward Creek #3 | 126.4 | 486.9 | 105.6 | 113.3 | +138 | 368 / 230 |
| Tahoe City Cross | 32.5 | 139.5 | 29.3 | 28.8 | −51 | 300 / 175 |
| Rubicon #2 | 156.9 | 457.7 | 130.8 | 140.5 | +314 | 325 / 244 |
| Palisades Tahoe | 154.7 | 222.3 | 131.7 | 125.8 | −353 | 425 / 231 |

SWE quantities are mm. Density is SWE divided by depth in kg/m³ on
common positive pairs. Different sensor footprints and rounding in
shallow snow make this a diagnostic proxy. The immediate H–P mean peak
bias of +12 mm conceals a 246 mm mean absolute peak error. Depth is
biased high by 0.45 m despite early peaks and substantial local SWE
deficits. RST's lower depth error with immediate drainage coincides
with a large loss of water. The inherited pack appears to compensate for
limited RST snowfall. These comparisons cannot establish the true rain
fraction or identify the physical pore capacity.

[Annual errors](annual.csv) support [paired contrasts](paired_mae.csv).
Immediate H–P beat inherited H–P in every water year when pooled across
stations. It beat inherited RST in 29 of 43 years, reducing MAE by
18.25 mm (95% interval 8.64–28.97). For H–P, 1% minus immediate was
+2.75 mm (1.69–3.98). For RST the same contrast was −2.31 mm
(−2.96 to −1.77). We resampled 43 whole water years with replacement
10,000 times, keeping stations and treatments together, weighting by
day count and taking percentile limits. The seed was 20261225.
These intervals omit forcing, systematic measurement and site selection
errors. The years informed the investigation, so this is an in-sample
diagnostic.

## Timing and rain on snow

[Fixed dates and full months](windows.csv) follow the earlier
[selection](../retention/replay.py). Dry dates required snow at opening
in SNOTEL and all eight original simulations, with neither measured nor
received precipitation. Keep all 5,591 dates, including the 181 on which
both daily H–P experimental packs already opened bare. Positive loss is
the decline in SWE, in mm/day. The last column uses all calendar dates,
including snow-free days and storms.

| Period | Dry dates | SNOTEL loss | H–P inherited | Immediate | 1% | Immediate all-date SWE bias (mm) |
|---|---:|---:|---:|---:|---:|---:|
| March | 1,894 | 4.30 | 0.61 | 9.30 | 9.42 | −16.5 |
| April | 2,100 | 13.70 | 2.06 | 14.43 | 14.82 | −26.0 |
| May | 1,597 | 28.81 | 8.32 | 21.98 | 22.68 | +37.9 |
| Combined | 5,591 | 14.83 | 3.36 | 14.85 | 15.24 | |

On 6,029 March–May days with modeled precipitation and an inherited
opening pack in every run, observed SWE gained 2.04 mm/day. Daily H–P
gained 10.87, 4.42 and 4.51 mm/day respectively. The wet mask uses
modeled precipitation. Station precipitation may differ. In the CSV,
month 0 pools the selected sample, including other seasons for wet dates.

### Ward Creek #3, smoothed daily H–P

[Event ledger](events.csv) includes both phases, temperatures and modes,
opening and closing SWE and gauge precipitation. All entries below are
mm. The rain and snowfall split is from immediate drainage. Release
includes rain and melt delivered to the ground. SNOTEL measures SWE.
We lack direct release observations and did no watershed routing.

| Inclusive dates | Observed SWE change | Modeled rain / snow | Immediate melt | Immediate SWE change | Release inherited / immediate / 1% |
|---|---:|---:|---:|---:|---:|
| Dec 29 1996 – Jan 1 1997 | −22.9 | 408.9 / 34.9 | 67.6 | −32.7 | 0.0 / 476.5 / 475.5 |
| Dec 30 2005 – Jan 1 2006 | +53.3 | 154.3 / 326.7 | 12.9 | +313.9 | 0.05 / 167.1 / 153.2 |
| Jan 8–9 2017 | +66.0 | 185.9 / 86.7 | 12.9 | +73.8 | 0.6 / 198.8 / 195.1 |
| Apr 6–8 2018 | −48.3 | 101.0 / 14.8 | 45.1 | −30.3 | 0.0 / 146.0 / 146.3 |
| Apr 23 – May 2 2022 | −195.6 | 0 / 0 | 127.7 | −127.7 | 0 / 127.7 / 130.8 |

In January 2017 immediate H–P started at 696.7 mm against 378.5 observed.
The event increment improved despite the incorrect entering stock.
December 2005 remains problematic with 481.0 mm modeled precipitation
versus 337.8 at the gauge. In the 2022 dry spell immediate H–P went
from 332.7 to 205.0 mm versus 523.2 to 327.7 observed. The 1% treatment
released more than it melted by drawing down 3.1 mm of retained water.
The difference between station release and measured basin discharge
still requires connected hillslopes, travel time and groundwater.

## Experimental contract

[Build script](build.py) takes a clean Git archive of Forest
`f0766a25739873b7b8b2ccaf29f321d78127964b` and compiles five separate
executables. No production option is added. Compare the original
[WINTER](../../../../src/continuous/winter.rs) with the same
[one-layer transition](store.rs) at pore fractions 0 and 0.01.
The [openWEPP review](../retention/architecture.md) documents the 1%
reference. No fitting was performed.

All water stocks and fluxes here are metres of water equivalent per
unit area. D is snow depth in metres. In one hour, use opening ice I,
liquid L, snowfall F, fresh depth H, rain R, and inherited cold settling
factor s. The four Forest melt terms, one rain-heat term within those
four, and the daily temperature midpoint gate stay fixed. Potential is
zero on a bare start. Melting draws only on opening ice.

~~~
M  = min(I, max(0, potential))
I' = I − M + F
D' = (D/s + H) I'/(I + F)                 when I' > 0, else 0
C  = min(f max(0, D' − I'/0.917), max(0, 0.522 D' − I'))
L' = min(C, L + M + R)
Q  = L + M + R − L'
W' = I' + L'
~~~

The volume ratio uses 917 kg/m³ ice and 1,000 kg/m³ water. The inherited
522 kg/m³ bulk bound restricts additional liquid only. It stayed inactive in
these runs. Density reached 257.8 kg/m³ at most in either experiment.
Pore storage occasionally reached 82.4 mm in a deep pack. Saturation
has a kink but release is continuous at fixed geometry. There is no
iterative solve, refreezing, latent-heat budget or added climate field.
The hourly rain flag assigns available space to old liquid and melt
first. It provides no tracer information. Cold settling still depends
on bulk density, so liquid can affect later geometry.

## Verification and remaining discontinuity

- [Hourly audit](audit.csv) covered 14,801,952 dispatched winter hours.
  The [audit builds](audit.rs) round-tripped the snow object through a
  lossless byte array at 616,748 winter midnights, including 58,724 with
  pending tails. WAT and HBP were byte-identical to continuous runs.
  This tests winter state completeness only. All 24,092 ice exhaustion
  hours drained completely, including 1,204 with rain. Counts include
  both modes and treatments.
- [Independent reconstruction](analyze.py) checks ice, liquid, total
  water, capacity, nonnegativity, state continuity and daily exports.
  Hourly closure uses 16 machine epsilons times available water for
  additions, subtractions and conversion. Worst hourly residual was
  7.64 × 10⁻¹³ mm or less distributed and 0.000237 mm standard.
  Daily sums allow 32 epsilons for 24 hourly terms plus WAT float32
  rounding. [Daily balance](balance.csv) uses P − RM − ΔSWE. Worst
  absolute cumulative residuals over the 46 years were 0.000145 mm
  distributed and 0.04384 mm standard. HBP depth × density agreed
  within output precision. All five distributed balance reports passed
  per history. Standard lacks these five reports.
- [Paired differences](pairs.csv) cover every day from 1980. Fields s,
  r, p and d indicate SWE, release, received precipitation in mm and
  depth in metres. Sums of stocks have units of stock-days. Source and
  received totals agree within 0.00032 mm. The same weather can arrive
  on different days because snow presence changes winter dispatch and
  overnight carry. On May 1, 2009 Ward daily RST received 20.743 mm
  inherited and 58.080 immediate. May 2 reversed the difference with
  82.577 and 45.240 mm. Neither experiment changes input precipitation.
- The largest distributed versus standard daily SWE difference was
  3.916 mm inherited, 0.0056 mm immediate and 0.285 mm with pore
  storage. In the [Palisades trace](settling.csv), daily H–P with 1%
  opened February 26, 2019 hour 20 at 250.000215 and 249.999924 kg/m³.
  Standard alone settled, shortening the pack by 30.64 mm with neither
  melt nor precipitation. On March 2 hour 16, capacities were 44.605
  and 44.321 mm and releases 0.163 and 0.447 mm. Compare the
  [earlier threshold probes](../retention/brackets.csv) with the
  [eight new tests](checks.rs) bracketing storage saturation, 250,
  350 and 522 kg/m³, exhaustion, rain, fresh snow and contraction.
- [CPU measurements](timing.csv) used three rotating orders, eight
  concurrent workers and one thread per run. Sum the median CPU seconds
  per site, phase and air combination across 16 runs per mode. Distributed
  inherited, immediate and 1% took 99.0, 132.3 and 131.1 seconds.
  Standard took 21.3, 23.3 and 23.3 seconds. The roughly 33% distributed
  cost increase includes changed delivery to downstream hydrology and
  output. It cannot be assigned to the hourly algebra without profiling
  under matched inputs. Audit binaries were excluded.

## Next test for operator review

Use the February 2019 pair as a regression for an analytic hourly
compaction law. A candidate form for excess structural depth above a
physically justified limiting depth is exponential relaxation over a
step with fixed load and temperature. Derive the rate and limiting
volume independently. Require conserved ice mass, no expansion by
settling, finite behavior on depletion and convergence under splitting
a constant-forcing hour. Compare immediate and 1% storage again. Audit
the age reset on traces of H–P snowfall before attributing errors to
settling alone. A new sharp density cutoff would recreate the problem.

Keep the daily melt gate separate. The [earlier exposure check](../retention/README.md)
found only 0.235 mm/day of additional positive potential on the dry
sample if the gate opened. Simply releasing more early melt could
worsen March. Test signed cold content and rain heat only once a cooling
flux can be independently defended. Require depth, monthly loss and
rain-on-snow evidence alongside SWE before advancing to basin tests.

## Reproduction

Use the [station inputs and offline reproduction](../air/README.md#offline-reproduction)
through the climate manifest comparison. Use the pinned Forest source
above for the baseline build. Set `stations` to that run directory.
The [96 histories](run_study.py) use 1980–2025 continuously, a common
level one-OFE plot, nearest gridMET weather, smoothed daily or embedded
bounded ERA5-Land temperatures, MELODIST H4 humidity, S12 precipitation
×1.20, new snow density 100, settling density 250 kg/m³, RST −1.5 °C
and H–P offset 0 °C. The original run files and climate hashes are reused.
The 32 legacy outputs matched archived WAT and HBP bytes. All three
timed passes agreed for every treatment.

Score 15,706 dates per station from October 1, 1982 through September
30, 2025 including zero and edited SWE. Use all 8,080 available depth
readings per site, 8,444 at Palisades. [SNOTEL methods](../snow/methods.md)
document QC and units. Restricting SWE to V flags gives mean site MAE
434.8, 146.3 and 150.7 mm for daily H–P. The same ordering persists.
Grid elevation, canopy, timing and gauge catch can bias comparisons.
Use the existing [Rubicon repair](../air/README.md#rubicon-input-audit).

From the repository root, setting `stations` to the completed air study
directory (called `work` in its instructions), use a fresh scratch path.

```sh
b=docs/work-packages/20261223_blackwood_snow
u="$b/storage"
stations="$work"
scratch=$(mktemp -d)
sha256sum --quiet -c tests/fixtures/snow.sha256
sha256sum --quiet -c "$b/air/snapshot.sha256"
.venv/bin/python -B "$b/baseline.py"
rustc --edition=2024 --test "$u/checks.rs" -o "$scratch/checks"
"$scratch/checks"
.venv/bin/python -B "$u/build.py" "$scratch"
.venv/bin/python -B "$u/run_study.py" "$scratch" "$stations"
.venv/bin/python -B "$u/run_study.py" "$scratch" "$stations" audit
.venv/bin/python -B "$u/analyze.py" "$scratch" "$stations"
.venv/bin/python -B "$u/render.py" "$scratch"
uv run --no-project --with playwright python -B "$u/browser.py"
```

Timings vary. The [renderer](render.py) embeds daily water values to
0.01 mm and depth to 0.001 m. Annual chart errors use these rounded
series. Full-record tables use unrounded outputs. Pass the hosted
report URL to [browser checks](browser.py) for the Pages path test.
