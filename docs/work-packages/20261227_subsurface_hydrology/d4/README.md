# D4 hourly integration

27 December 2026 UTC · [Campaign](../package.md) · [D3 law](../d3/README.md)

**Advance to the routing test with eight internal intervals per hour.** This choice is provisional for larger systems. The local numerical budget is 0.01 mm per stock or cumulative flux in a six-hour pulse, one thousandth of the 10 mm one-hour input and well below the 0.428 mm historical clock artifact. This is a numerical discrimination target chosen for these fixtures. It says nothing about gauge accuracy.

## Local solution

[Scratch kernel](loss.rs) takes constant supply and signed liquid excess above the ice-adjusted threshold. Pay any deficit first. For each direction use min(k W, capacity) with k in h⁻¹ and capacity in depth/h. D3 gives k by dividing each saturated demand by U − F. For the basal outlet use k = 1/24 h⁻¹ and the separate bedrock conductivity cap. This interprets the historical daily limit as an instantaneous rate. It changes its finite hourly debit.

Between cap crossings, subtract constant losses from input to get J and sum the remaining rates into k. With x = k dt, integrate the linear loss as W₀ (1 − exp(−x)) + J dt [1 − (1 − exp(−x))/x]. Split by the active rates and add the capped contributions. For k = 0 only constant fluxes remain. Use expm1 and a series for the small recharge term when the first neglected term falls below x times half an epsilon. Solve crossing time with log1p. The trajectory is monotone on fixed forcing, so two caps give at most three pieces.

[Exact checks](linear.csv) against 70-digit Decimal passed within eight binary64 epsilons relative to each flux, exact zero for zero demand. Cases include filling a deficit, a 10⁻¹² h interval, full recession, zero rates and individual outlets. Closing values in that table are analytical. In the coupled test use available receiving space divided by dt plus simultaneous receiver outflow at opening as the vertical cap. Supply the receiver with the accepted mean rate. This last approximation needs refinement.

## Independent comparison

[Benchmark](bench.rs) cases 0 and 1 repeat the restrictive D3 pulses. Case 2 starts the receiver at 19 of 20 mm with recharge 16 mm/h. At hour three the contact and upper lateral capacities change from (20, 5) to (12, 8) mm/h while basal and lower horizontal caps change from (0.3, 2) to (0.6, 6). Case 3 fills a sealed receiver under the unrestricted D3 contact. Rain stops after three hours in all cases. [Independent midpoint integration](check.py) truncates receiver credit against actual debits and projects upper overflow. The final two halvings of the [reference](ref.csv) changed every output by less than 0.00001 mm before use of the 16,384 step/h result.

[Trials](trials.csv) report closing mobile depths, gross fluxes and maximum absolute error in mm. Method 0 integrates both demands together. Methods 1 and 2 take vertical or horizontal first, 3 and 4 place recharge at start or end, 5 and 6 place vertical receipt at start or end. Their single-step hourly maximum six-hour errors were 0.139, 1.272, 1.850, 1.132, 3.588, 0.332 and 2.478 mm respectively. Serial processing can create much larger apparent changes than the contact effect under investigation.

Method 0 at 4, 8, 16, 60 and 120 steps/h gave 0.013675, 0.003139, 0.000871, 0.000061 and 0.000011 mm maximum errors. Median kernel time per six-hour run was 2.98, 5.87, 10.78, 39.81 and 79.63 µs across cases. Use the first tested count meeting the budget under further refinement. Preserve hourly forcing, reporting and end-of-hour ET and return clocks. Recheck travel and grid sensitivity separately.

## Repeat

From the repository root, rustc 1.92.0. Scratch bench SHA256 `77ad41020aaae2effd597dbc54451e3be5e5932dfb9e74f9c4d6eeedd7cdf335`. Benchmark and independent check take about five seconds together. Timing columns vary.

```sh
d=docs/work-packages/20261227_subsurface_hydrology/d4
mkdir "$work/d4"
rustc --edition 2024 -O "$d/bench.rs" -o "$work/d4/bench"
"$work/d4/bench" >"$work/d4/out"
.venv/bin/python -B "$d/check.py" "$work/d4"
```
