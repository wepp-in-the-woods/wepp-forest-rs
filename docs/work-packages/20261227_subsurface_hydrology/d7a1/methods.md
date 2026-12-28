# D7a1 methods and replay

28 December 2026 · [Question and design](plan.md) · [Blackwood controls](../d7a/methods.md) · [Parent package](../package.md)

## Files and controls

Use the [project analysis environment](../../../python.md) and the completed D7a directory. These are manual experiments. Run from the repository root. Each new hill starts in January 1980 and runs all 16,802 days. The calibration changes only the terminal conductivity of the hillslope soil profiles and the groundwater coefficient. [simulate.py](simulate.py) checks the archived D25 directory digest and the uninstrumented D6 executable against [inputs.json](../d7a/inputs.json), writes separate copies of the changed inputs and links the rest read-only by convention. The channel planes retain their original 0.0001 mm/h restriction. Identical application of 0.115 mm/h to the hills includes the 739 originally sealed OFEs. This is an effective basin parameter experiment.

[baseline.py](baseline.py) checks the 28 soil hashes, the native input and pass checksums, the exact OFE sequence and footer agreement, and the D25 ledger and outlet hashes. Read native EVENT, SUBEVENT and NO EVENT volumes through the [S8 extraction code](../../20261223_blackwood_diagnosis/spring/extract.py). Sum each terminal surface, lateral and groundwater volume across the 601 hills once per day. Tiles and deep losses are zero. Convert to mm using 26,579,114.487 m². The historical wepp_260430 comparison includes other soil and snow differences.

The published local run uses `/workdir/scratch/blackwood-d7a1-1000-e7a69f53`. Set R to that path for analysis of existing outputs. Use a new directory for model execution. Keep S unchanged. Use the current checkout for the study scripts, which build the replay from the pinned model revision.

```sh
uv sync --locked --group analysis
P=$PWD/.venv/bin/python
D=docs/work-packages/20261227_subsurface_hydrology/d7a1
S=/workdir/scratch/forest-d7a.ice44
R=$(mktemp -d /workdir/scratch/d7a1.XXXXXXXX)
"$P" -B "$D/baseline.py" "$S" "$R"
"$P" -B "$D/replay.py" "$R"
"$P" -B "$D/simulate.py" "$S" "$R" 12 36 0.04
"$P" -B "$D/simulate.py" "$S" "$R" 36 36 0.04
"$P" -B "$D/simulate.py" "$S" "$R" 36 36 0.04 0.15 sealed source
"$P" -B "$D/simulate.py" "$S" "$R" 601 36 0.04 0.115 source
for b in 0.01 0.02 0.1; do
    "$P" -B "$D/simulate.py" "$S" "$R/validation" 12 12 "$b" 0.115
done
```

The two positional counts specify sample size and worker count. The default grid contains 0.05, 0.1, 0.2, 0.4, 1 and 3.6 mm/h. The 12, 36 and full-basin runs reuse completed hills through the output hard links. The original queues overlapped, with longest historical CPU times first. An interrupted basin queue and an interrupted expanded sample retained completed passes. We moved uncompleted folders and logs to separate scratch directories and restarted the respective hills from their first day. No daily histories were spliced.

## Reservoir and channel comparison

[groundwater.py](groundwater.py) reads daily water balances by year and Julian day, uses the driver's product of single-precision OFE length and width to convert bottom drainage to volume, then sums those volumes in double precision. Check daily pass volumes against the unmodified coefficient 0.04, including the original five internal balance checks per hill. Four single-precision epsilons allow for independent rounding of the drainage field and baseflow. This numerical tolerance only tests the reconstruction. The three direct validation runs change gwcoeff.txt in independent full histories for 12 hills each. Their surface and lateral volumes must be identical to the corresponding 0.04 histories.

```sh
"$P" -B "$D/groundwater.py" "$S" "$R" inputs
"$P" -B "$D/groundwater.py" "$S" "$R" survey
"$P" -B "$D/groundwater.py" "$S" "$R" validate
"$P" -B "$D/groundwater.py" "$S" "$R" panel
"$P" -B "$D/analysis.py" "$S" "$R" sweep
for b in 0.04 0.01 0.02 0.031 0.1 source; do
    "$P" -B "$D/groundwater.py" "$S" "$R" route "$b"
done
```

Both 0.04 routes (uniform and survey) use the D7a channel observer and ordinary passes. Other routes use [replay.py](replay.py) to compile a diagnostic copy of ae3db413 in scratch. The only edits observe ten outlet dates and replace the decoded daily groundwater volume in the channel pass store. The sidecar contains day-major, hill-major release in little-endian binary64 m³, rounded through the Forest single-precision pass field and the 10⁻⁹ m³ binary storage unit. The diagnostic reads the same 601 validated HBP files, including all original direct and lateral runoff and sediment inputs. The HBP storage metadata still describe the original 0.04 run. Use the replay stock ledger for the other coefficients. Never use the diagnostic executable with unrelated passes. Channel hydraulics, losses, tributary order and baseflow admission remain unchanged.

The 0.031/day run tests the maximum of the 91-rate screen before channel routing. The [sweep](sweep.csv) applies 91 release rates to each of three fixed recharge series. Each case starts empty in 1980. Its fit columns compare **unrouted** daily hillslope delivery in m³/s with the gauge. The [routed scores](results.csv) use the actual 315-reach network at selected rates. Use the latter for interpreting discharge. The 1989–2005 subset inherits all 1980–1988 stocks. The [panel](panel.csv) reports direct simulation at each conductivity. The survey case uses 0.0018, 0.18, 0.756 and 1.8 mm/h for the four mapped classes and retains 0.01 where there is no detected restriction. Estimate separate conductivity matches for 423.738 mm/year and 39.9% by piecewise linear interpolation between adjacent numeric treatments on the 1989–2005 panel. The panel means are equal-weighted across the chosen hills. The basin means divide summed pass volumes by total area.

[by_soil.py](by_soil.py) accumulates bottom drainage and ET by original footer class, weighting the WAT depths by OFE area. The local mean uses only that class’s area. Its contribution to basin depth divides the same volume by the entire hillslope area. These contributions include exchanges with other soils. Only the sealed comparison on the same hills isolates the effect of changing the written zeros.

## Reproduce figures and checks

[analysis.py](analysis.py) uses D7a original KGE, NSE and the mean of both. The January–July center is the discharge-weighted day of year, differenced model minus gauge within each year before averaging. All daily observations, including estimates, enter fit scores. The [dry interval selection](plan.md#follow-up-checks) excludes estimates. Monthly NSE compares monthly means, while seasonal volumes are mean totals over calendar years. November–March groups calendar months rather than shifting the season to another year. Flood statistics reuse the fixed 50 gauge peaks and five half-hour records from [D7a](../d7a/methods.md#independent-checks-and-interpretation).

The [balance table](closure.csv) reports the maximum and signed sum of daily groundwater residuals. Compare channel base admission summed over reach areas with total groundwater release. Reconstruct channel outflow from surface, lateral and groundwater supply plus net channel-plane exchange minus change in reach storage. Difference soil and channel stocks starting on day two because opening stocks are unavailable. The hill remainder includes unobserved surface and frost stores. The snow check uses daily WAT precipitation minus liquid supply and change in snow storage. Identical climate inputs allow small differences in the day of reported precipitation. For example, 0.011806 mm moves from November 19 to 20, 2014 in the uniform case. Check annual totals and record the day of largest daily departure for each case. The [daily extract](daily.csv) gives discharge in m³/s and the groundwater and soil terms in mm. The unsuffixed deep, surface and lateral columns describe the uniform case at all rates. Survey uses its own columns. Report the solver’s signed channel residual and unmet demand separately. No sediment interpretation follows from this water-only study.

The [influence checks](sensitivity.csv) repeat scoring without estimated observations, without 29 December 1996 through 4 January 1997, and omitting each of the 46 calendar years individually. No water or observation is removed from the model history. These diagnostics describe sensitivity to the selection of dates.

The first two commands use completed simulations. The remaining commands verify, rebuild and exercise the report from the committed reductions without the model archives. Use an existing scratch directory for browser images.

```sh
"$P" -B "$D/by_soil.py" "$S" "$R"
"$P" -B "$D/analysis.py" "$S" "$R" evaluate
"$P" -B "$D/verify.py"
"$P" -B "$D/report.py"
uv run --no-project --with playwright python -B "$D/browser.py" "$R"
```
