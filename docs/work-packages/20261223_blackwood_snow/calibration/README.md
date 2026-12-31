# Blackwood Creek · Independent snow calibration

23 December 2026 · [Interactive results](fit.html) · [Methods and reproduction](design.md) · [Work package](../package.md)

**Operator review.** RST gave the better four-station daily SWE score.
The lead nearly disappears when Tahoe City Cross is left out and the
two rules are refitted. Keep the production defaults. See the subsequent
[fitted watershed comparison](../watershed/README.md) and [interactive report](../watershed/watershed.html). The [earlier basin report](../basin/phase.html)
uses the original −1.5 °C threshold and zero offset.

The [station map](fit.html#locations) shows the four fitting stations
and CSS Lab relative to Blackwood Creek. Select a station or a
station–hill pair and choose **Compare snow** to open its records.
The locations CSV includes geographic coordinates for both endpoints.

## What was fitted

Use the same 43 complete water years ending 1983–2025, equal local
station weights and the mean of NSE and original KGE for both rules.
The S12 climates, including precipitation ×1.20, are fixed. Each
history starts in 1980. Higher values of both scores indicate better fit.

| Distributed model | Setting (°C) | Starting score | Fitted NSE | Fitted KGE | Mean | Standard at selection |
|---|---:|---:|---:|---:|---:|---:|
| Legacy RST | −1.90890634 | 0.4851 | 0.5526 | 0.5108 | **0.5317** | 0.5317 |
| Hourly Harder–Pomeroy | +3.25717 | −1.8487 | 0.5344 | 0.4686 | **0.5015** | 0.5015 |
| Historical wepp_260430 | −1.5 fixed | 0.5252 | 0.5352 | 0.5152 | 0.5252 | — |

The [exact run settings](optima.csv) identify the numerical solutions.
Rust `42ed64a3` uses the legacy air threshold or adds the hourly offset
to solved hydrometeor temperature before fractional partitioning.
Both adjustments favor rain relative to their respective starting rules.
The H–P 50% point moves from +0.44 to −2.82 °C in **particle** temperature.
Such a large correction merits scrutiny. It cannot establish local phase
physics from a storage observation alone.

## Search and numerical limits

The [response data](response.csv) include 27,026 distributed RST positions
and 6,433 distributed offsets plus eight standard checks. RST covers every
distinct wet-hour decision within −3 to +3 °C under the [station
assumptions](design.md#numerical-design). The maximum holds from the
tested −1.90890634059906 up to but excluding −1.9088226556777954 °C in
f32 comparisons. The bound scores are 0.4206 and −2.4037. The H–P
endpoints −2 and +4 °C score −2.8916 and 0.4386. Neither aggregate fit
is on a boundary.

[Refinement](convergence.csv) raised H–P from 0.501485 at 0.001 °C spacing
to 0.501490 at 0.00001 °C local spacing. This is the best sampled result.
A narrow unsampled maximum remains possible. Standard prefers the next
warmer offset by less than 0.000001 in score on the paired bracket.
The fitted digits indicate reproducibility, not observational precision.

## How much does the station choice matter?

| Local station | Best sampled RST (°C) | Best sampled H–P (°C) | RST score at shared fit | H–P score at shared fit |
|---|---:|---:|---:|---:|
| Ward Creek | −0.215 | +1.669 | 0.433 | 0.415 |
| Tahoe City Cross | −2.888 | +4.000 | 0.196 | 0.231 |
| Rubicon | −1.655 | +2.830 | 0.796 | 0.750 |
| Palisades Tahoe | −0.800 | +1.880 | 0.702 | 0.609 |

These are [profile comparisons](sensitivity.csv) within the evaluated
set. Tahoe City Cross reaches the upper H–P bound. Omitting it moves
the best settings to −1.072 and +2.317 °C and the three-site scores to
0.7441 and 0.7439. This measures sensitivity to site choice, without
providing a held-out validation score.

**Opposite errors on shared hills explain the sensitivity.** Ward and
Tahoe City Cross observe average annual peaks of 947 and 385 mm.
Both use H149 and H195, where the fitted simulations average 520 and
514 mm respectively for RST and H–P. The same modeled snowpack is too
small for Ward and too large for Tahoe City Cross. November–March
precipitation at Tahoe City Cross averages 4.85 mm/day compared with
8.48–9.35 on these hills. [Exposure, forcing, elevation and point
support](../snow/README.md#site-and-forcing-differences) all matter.
A shift toward rain can offset a wet input while worsening another site.

[Station checks](stations.csv) show mean pair RMSE with equal station
weight of 214.2 mm SWE for RST and 226.1 mm for H–P, versus 207.6 for
historical Fortran. Depth RMSE reverses the Rust ranking at 0.624 and
0.569 m respectively. Different density and timing can give a closer
depth with the wrong water content. Depth uses fewer valid days. CSS Lab,
the regional check, gives 0.411 and 0.435 versus 0.459 for Fortran.
Snow pillows include edited observations. Shared storms and reused
hills prevent treating pair scores as independent replicates.

All selected station histories matched production daily SWE exactly.
Across the 16 hill runs, [snow balances](balances.csv) closed within
0.0015 mm per OFE-day. Hill precipitation matched rain plus snowfall
within 0.000023 mm/day. The modeled partition precedes retention and
melt. No basin-wide phase observation was used.

**Decision.** Review station representativeness and the strong H–P shift
before assigning physical meaning to either fit. The operator subsequently authorized
watershed evaluation of these settings. No further calibration or adoption is authorized here.
