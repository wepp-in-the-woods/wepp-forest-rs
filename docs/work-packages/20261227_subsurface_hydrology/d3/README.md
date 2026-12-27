# D3 anisotropy and competing fluxes

27 December 2026 UTC · [Campaign](../package.md) · [D2 contact decision](../d2/README.md)

Use Series resistance with **one linear mobile fraction** in both directions. This changes the D2 power and floor and replaces Room’s lateral reserve. The linear hypothesis connects two physical limits, zero at field capacity and saturated gravity drainage at the liquid limit without ice. It permits an analytical recession test. It cannot locate a water table within a cell.

## Properties

[Reconstruction](directions.py) reads the restored 7778 decks under the archived drainage extra directory. [Inventory](inventory.csv) gives file hashes and contributing thickness in mm, vertical K in mm/h and supplied horizontal to vertical ratio A in depth order. Values come from the [source restoration](../../20261226_hourly_snowpack/roots/README.md) and [preparation study](../../20261226_hourly_snowpack/contacts/README.md). Treat them as model inputs. Their field uncertainty is unknown.

For total thickness d compute Kv = d / Σ(dᵢ/Kᵢ), Kh = Σ(dᵢ Aᵢ Kᵢ) / d. All 1,001 intervals over 178 OFEs matched the initialization log within 0.74 parts per million. The check allows 32 REAL epsilons scaled by endpoint over width for conversion, summation and thickness subtraction. Initialization logs precede the split of the top interval and cover adjustment. Cedar 1 has 130 mm at A = 10 and 70 at A = 1 in the second interval. Kv is 32.4 and Kh is 221.94 mm/h. Keep the runtime upper 200 mm treatment distinct. No new depth curve. In D4 use current frost Kv in the resistance and scale supplied Kh by frost Kv / current unfrozen Kv. That preserves the fractional frost reduction separately from cover. Keep D2's basal conductivity and mobile daily cap as an outlet.

## Local checks

Let W = max(0, S − max(0, F − ice)) using the [D1 depths](../d1/stocks.md). The shared multiplier is min(1, W / (U − F)). Ice cannot itself drain. Multiply the D2 gravity contact K and Kh d sin(atan(grade)) / length by that fraction. An interior contact uses both half thicknesses. At a blocked contact allow the horizontal request. Limit downward movement to receiving room including simultaneous outflow. Limit the sum by W and prorate any shortage. Debit the generating layer exactly once.

[Hand checks](probes.csv) use mm and hours. At grade 0.75 the projection is 0.6. For a metre of slope with saturated layers 100 and 50 mm thick, isotropic K = 10 gives 0.9 mm/h. Profiles with horizontal K of (14, 2) and (6, 18) give the same total. With only the upper layer wet they give 0.84 and 0.36 mm/h. Flat, dry and ice-only cases give zero. With 15 mm mobile and two requests of 15 mm the explicit step debits 7.5 mm each. The table retains unmet demand. Checks straddle both wetness bounds. This opening-rate allocation tests conservation. D4 must integrate rates as stocks change.

## Restrictive column

[Pulse](pulse.csv) supplies 8 or 10 mm/h for three hours, then nothing for three. Upper stock begins at 30 mm with F = 10, U = 40. The 50 mm receiver has 20 mm room, sealed below. The 100 mm donor has Kv = 10, Kh = 100, length 2 m and grade 0.75. Changing receiver Kv from 10 to 1 lowers contact K from 10 to 2.5 mm/h. Excess exits at the top.

At 8 mm/h the restrictive case **does not quite fill**. The unconstrained solution at three hours is 10 + 240/5.5 + (20 − 240/5.5) exp(−0.55) = 39.999368 mm. The original saturation expectation failed. Keep this case alongside a stronger pulse. At 10 mm/h and 480 steps/h, the restrictive upper cell fills while 6.769 mm leaks down, 8.123 leaves laterally and 5.107 overflows. Upper stock recedes to 27.307 mm. With no contrast the lower cell fills first and the upper reaches just 33.578 mm by hour three. D4 will check convergence independently.

Carry this law into integration. These synthetic columns demonstrate a possible mechanism. None of the 75 sampled Cedar OFEs has a downward source K step below the treatment boundary.

## Repeat

From the repository root with a fresh folder under the D1 scratch path, about 0.7 s wall here.

```sh
mkdir "$work/d3"
.venv/bin/python -B docs/work-packages/20261227_subsurface_hydrology/d3/directions.py "$work/d3"
```
