# Surface N recycling before soil uptake

**Decision** Keep recycling as a research hypothesis. Preferential use
of freshly mineralized straw N can reproduce the high-dose tracer
ranking. The low-dose response remains inconsistent with total leaf N.
Do not set a default, add a calibration parameter or backport this
change on these results.

## What changed in the experiment

Use the [previous establishment experiment](../20261212_surface_establishment/package.md)
and its [Colorado wheat observations](../20261212_surface_establishment/observations.csv).
The [Frey dissertation, Figure 3.5B](https://api.mountainscholar.org/server/api/core/bitstreams/c91e19aa-79f9-47ae-ad8e-95112b3112ce/content#page=105)
provides approximate 30-day tracer fluxes. Compare the mixture with
leaves and stems within each fertilizer dose. Common fertilizer label
enrichment and duration cancel under equal recovery. Use live
fertilizer-derived N per remaining dry mass for the main comparison.
[Scores](scores.csv) also report the original-mass denominator.
The field study's transfer estimates, cumulative microbial uptake and
the label remaining at harvest are different quantities.

The [scratch build](run.py) computes donor-limited growth with the
existing surface reaction. Reserve the smaller of that demand and a
specified fraction of newly mineralized residue N for immediate reuse.
Subtract this amount from both the remaining requirement and the fresh
nitrate credit. Satisfy the remaining requirement from available
ammonium including turnover, then nitrate. The tested configuration
retains 20% of fresh N as organic N and credits the other 80% as nitrate.
No direct reuse of organic N or second immobilization is allowed.
The local amount is a subset of gross immobilization.

The [tracer](tracer.rs) assigns this initial withdrawal entirely to
straw, then mixes the remaining credits with accessible opening stocks
within each ion. Track fertilizer, native soil and straw through live,
active, mineral and loose stocks. Assert donor limits, reconstruct stocks
and conserve each source daily within 1e-10 mg N/g initial residue.

## Dose contrasts and timing

The 300 settings combine five priority fractions (0 to 1 by quarters),
five fast N shares (0.39, 0.55, 0.63, 0.67, 0.71), two daily soil access
fractions (0.01, 1), two establishment timescales (0, 14 active days)
and three ammonium oxidation fractions (0, 0.1, 1). Oxidation converts
that share of each opening ammonium source to nitrate before uptake,
including the initial ammonium fertilizer on day one. These are
sensitivity bounds without measured daily speciation. Use the previous
assay's linear dry loss, unit activity and fixed fast C share 0.39.
All settings share parameters across the six treatments.

Ratios below use full soil access, no establishment delay and fast N
share 0.71. Low and high are 10 and 100 mg added N/kg soil. The small
low-dose bars have substantial reading uncertainty.

| Daily oxidation | Priority | Low mix/leaf | Low mix/stem | High mix/leaf | High mix/stem |
| --- | ---: | ---: | ---: | ---: | ---: |
| Observed | | 1.80 | 2.25 | 1.68 | 1.73 |
| 0 | 0 | 0.92 | 1.13 | 0.62 | 1.85 |
| 0 | 1 | 0.85 | 1.13 | 1.60 | 1.60 |
| 0.1 | 0 | 0.92 | 1.22 | 0.71 | 1.75 |
| 0.1 | 0.5 | 0.95 | 1.25 | 0.91 | 1.67 |
| 0.1 | 1 | 1.31 | 1.29 | 1.77 | 1.54 |
| 1 | 1 | 1.87 | 1.42 | 2.43 | 1.56 |

At 10% daily oxidation and high dose, priority shifts fertilizer use
more strongly in N-rich leaves. Live fertilizer N in leaves on days
7, 14 and 30 falls from 1.50, 2.78 and 4.07 to 0.43, 0.79 and 1.20
mg/g initial residue. In the mixture it falls from 1.07, 1.99 and
3.32 to 0.79, 1.45 and 2.45. Day 30 live straw N in leaves rises
from 0.78 to 3.86 mg/g. The first two dates describe modeled timing
only. The dose data constrain the endpoint.

**Why the apparent improvement is incomplete.** The closed assay
has no competing sink for mineral N. At fixed access and composition,
source ordering and oxidation leave total residue N and respiration
unchanged. With fast share 0.71 and full access, the leaf N response
to increased fertilizer remains −0.86 points of initial N against
about +12.2 observed. A 14-day delay on stems brings all six total N
estimates within ±50% and leaves that reversal intact.

Requiring even a positive total N response for both mixture and
leaves limits the low-dose mixture/leaf ratio to 0.916 in the tested
grid. Recombining treatments with different fast shares raises the
maximum only to 0.921. With initial mass as denominator the maxima
are 1.008 and 1.013, near equality. This rules out the measured
central contrast within these scenarios. It does not identify the
cause or prove a universal bound.

## Hillslopes

[Full histories](history.csv) use Rust 4c071f80a10300f3a75e9056e3267769df7aa243
and Forest fixtures 4c46152ccd91a7de8a55fc417b9dbc20814c527e via
replay_wq. Annual and silage p1 run OFE 1 from 2005 through 2007
with the [example composition](../20261212_surface_implementation/surface.toml),
full access and the host's soil reactions. The assay oxidation and
source labels are absent from hillslope runs. Each timescale has its
own zero-priority control. All totals are kg N or C per local ha.

| Deck, no delay | Harvest N, zero → full | Plant uptake N | Implied respiration C | Direct reuse N at full priority |
| --- | ---: | ---: | ---: | ---: |
| Annual | 12.798331 → 12.798216 | 9.572482 → 9.571756 | 1150.389985 → 1150.386059 | 5.921240 |
| Silage | 12.008110 → 12.007934 | 9.872039 → 9.870795 | 1005.068436 → 1005.061865 | 5.441925 |

Direct reuse is a change in routing. It does not measure savings in
soil N because the original reaction could already consume the same
release after mixing. At either timescale the largest daily harvest
difference occurs in 2006 on Julian day 227. Without delay annual
changes from 1.869862 to 1.869745 and silage from 2.023916 to
2.023731 kg N/ha. Even with the 14-day delay no period harvest
changes by more than 0.00021 kg N/ha. These are sensitivity checks.

## Reproduce

Run from the Rust root with a new destination.

```sh
pkg=docs/work-packages/20261212_surface_recycling
work=$(mktemp -d)
python3 "$pkg/run.py" ../wepp-forest "$work/check"
python3 "$pkg/check.py" "$work/check"
cmp "$pkg/scores.csv" "$work/check/scores.csv"
cmp "$pkg/history.csv" "$work/check/history.csv"
(cd "$work/check" && sha256sum -c -) < "$pkg/assay.sha256"
```

Five focused tests passed. The [checks](check.py) cover 5,400 assay
rows, prior zero-priority controls, invariance of total N and C in
the closed system and treatment contrasts. All 12 histories passed
daily audits including direct reuse, with maximum absolute surface
residual below 2.28e-13 kg/ha. Zero-priority daily, budget and soil
C files matched prior controls byte for byte. Two scratch builds
reproduced the assay, scores and histories.

**Next action** Test competition from soil microbes for the same
mineral N in the closed assay. Use fertilizer recovery in soil and
surface material together and retain the seasonal and crop checks.
The present grid omits that competing sink. Check independent mineral
and microbial pool measurements before fitting a competition rate.
