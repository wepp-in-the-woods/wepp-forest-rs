# Soil exchange on connected rectangles

[Decision report](../exchange.html) · [Hillslope study](../package.md) · [Reader checks](review.md) · [Earlier cover experiment](../i3/README.md) · [Blackwood reference runs](../../20261231_wbt_variable_width_mofe/stage4c/hourly/flow10.md)

**1 January 2027. Recommend adaptive ten-minute exchange with one additional hour on connected rectangular profiles.** The five Blackwood rectangles support that choice for daily runoff, peak magnitude, soil deposition and sediment delivery. Hourly water volume moved farther from the reference on two rectangles. The decision concerns connected, distributed hillsides only. This experiment leaves production, single elements and the closed optimization campaign unchanged.

The [switch investigation](../transition/README.md) and [production adoption](../adoption/README.md) supersede this recommendation. The original experiment and its results follow.

## What changed inside the rectangle

All paired comparisons keep width, grade, weather and cover identical. We excluded variable-width trials from the decision. The model passes direct surface flow between connected sections within each routing interval. It holds soil return for the following hour at internal boundaries and reports it in the hour of formation at the outlet. Tile withdrawal, erosion and reporting stay hourly. An exchange supplies the accumulated infiltration to the soil calculation and returns the space available in the first two layers to the surface calculation. Water can move sideways through the soil or into deeper layers between exchanges.

The [candidate build](candidate.sh) applies the existing whole-hillside trigger to every connected profile. Net rain or melt exceeding the previous hour on any section selects the current and next hour. A rise in completed direct flow selects the next two. The first comparison each day uses zero and the mask clears at midnight. Selected hours use six ten-minute exchanges with two five-minute internal soil steps per exchange. Other hours use one exchange with eight 7.5-minute internal steps. Surface intervals remain ten minutes. The fixed-ten control refines every hour.

## Synthetic histories

We used the [frozen inputs](../i0/manifest.json) and [six-section profiles](../i0/profiles.csv). Two wet histories give 60 mm in one hour (C4) or 100 mm in six hours (C6). RBB and RBF both start with exposed rock and a high-severity burn. The final hectare has burned soil or intact forest. Each rectangular plan covers 300 × 100 m. Uniform, concave and convex slopes have the same 90 m fall. The [268 complete one-year simulations](totals.csv) include both histories, both covers and three grades. Additional controls concentrate on the uniform rectangle. The comparison week runs from 7 through 13 January 1980 inclusive.

- The [schedule file](schedules.csv) records start and exclusive stop in hours since 1 January at midnight. Hour 150 is 06:00 on 7 January. Exchange counts apply inside and outside that window. Zero selects the automatic rule. Zero internal steps requests the usual eight or twelve. The surface count applies on 7 January only. The feedback mask assigns bits 0–5 to the sections uphill to downhill. A clear bit suppresses the update of remaining space inside an hour, including any decrease. Every section resets at hour close. The last flag enables the adaptive code’s compensated sum of daily intake.
- The [hourly trace](hourly.csv) covers 06:00–13:00 on 7 January. Hours label interval starts. The [surface trace](intervals.csv) covers the mineral sections of the uniform RBF hillside under C6 for the principal controls. Times count seconds within the hour. Blank updated soil space means no exchange. Available and remaining volumes bracket each interval. The next available volume includes any feedback. Blank hydraulic fields mean no erosion solve or no direct outflow. The [timings](timing.csv) include observation costs and have no role in the release benchmark.
- The hourly, adaptive and fixed-ten histories start on 1 January. At 06:00 on 7 January the worked example held 1,114.22, 1,114.26 and 1,113.95 m³ of soil water respectively. The controlled ladder changes the schedule at 06:00. For each surface interval we required identical prior hourly fluxes, daily states and 06:00 soil water within each group. Changing surface intervals from midnight changed any section’s opening water by less than 0.00000038 m³.
- In the storm-only ten-minute run, available space first changed during 06:00–06:10. At 06:10 the burn at 100–150 m had 307.86 m³ available versus 307.61 m³ with hourly exchange. Supply did not yet exhaust the available space. Intake first differed at 08:50–09:00. A separate peak-only test held history through 09:00 fixed. With feedback enabled, 116.41 m³ entered the first forest section at 09:10–09:20, versus 113.59 m³ with feedback withheld. The next interval passed 24.42 versus 66.17 m³ to the final section.
- Updating space only on burned sections gave 4,409 kg delivery. Updating only the forest gave 988 kg. Updating all sections gave 295 kg. The effects interact. Do not add them as independent reductions. The ten-minute soil update with feedback withheld until hour close gave 4,710 kg. These tests change when the calculation can use available space. They do not measure field infiltration.
- The 30-second synthetic comparison uses 30-second surface steps on 7 January with 30-second internal soil steps and exchanges from 06:00 to midnight. The one-minute comparison follows the same pattern. The five-minute test uses five-minute surface, exchange and internal steps during the storm. The tests with “Fine” in their names use a common one-minute surface and internal soil step to separate the exchange effect. The 30-second runs measure numerical sensitivity. They cannot establish convergence or predictive accuracy.

The [audit](balances.csv) checked five full-year water ledgers against the model’s bounds, the first fourteen days of stocks and transfers, the receiving hour, and all five particle classes. It also checked station changes in each hourly erosion solve, hourly and daily outlet masses and the lower strip’s weekly sediment balance. The largest absolute sediment imbalance was below 5.46 × 10⁻¹² kg. No particle-class transfer differed. Maximum water link error was below 4.55 × 10⁻¹³ m³. Daily section budgets closed to within 2.77 × 10⁻⁵ m³ with single-precision infiltration. [Analysis](analyze.py) uses absolute and relative tolerances of 10⁻⁸ and 10⁻⁹ for mass, and 10⁻⁷ m³ and 10⁻⁶ for water with single-precision input. The [shared reader](../diagnostics.py) checks station endpoints and stress. Hourly production outputs matched the pilot file hashes. The hourly and fixed-ten comparison totals matched I3.

## Continuous Blackwood histories

The [physical scores](blackwood.csv) use the 1980–2025 rectangular runs for 350, 547, 548, 549 and 581 from the [earlier trial](../../20261231_wbt_variable_width_mofe/stage4c/hourly/flow10.md). That trial used Forest-RS `6c29f5d4` and experimental schedules. The [new release runs](benchmark.csv) used `1872d0741c40138299178bd1e1627f0c7bbb04ce` and two scratch variants. All 60 runs matched the prior [output digests](../../20261231_wbt_variable_width_mofe/stage4c/hourly/flow10/parity.csv) for their respective schedules across ten files. We recomputed the physical scores from the archived daily tables and hourly discharge and sediment arrays. We reused the 30-second reference. No new 30-second Blackwood run was necessary.

For each hillside-day credit the smaller whole-hill deposition mass. Divide summed credit by total reference deposition. Count overestimates separately. For outlet gaps, sum absolute differences at the stated interval and divide by total reference mass or volume. Compare the daily maximum hourly mean discharge in the same way. Count the first maximum in each calendar year for peak timing. The pooled ratios weight the original physical totals.

Relative to 30 seconds, fixed ten minutes reduced the hourly volume gap to 1.23% and shifted 11 of 230 annual peak hours. Adaptive gave 2.99% and 22 shifts. Hourly gave 3.90% and 34 shifts. The largest changes in the hourly series warrant separate attention even when daily balances agree.

The [transition counts](transitions.csv) use the archived adaptive flags. A window includes each first hourly exchange following a refined hour, plus its following hour. Count the union across day boundaries. Compare adaptive against fixed ten minutes to keep the same surface interval. The windows on 350 and 581 cover 4.27% and 3.94% of hours and contain 86.47% and 76.35% of the hourly absolute volume gap. This association includes differences accumulated earlier. [Examples](exceptions.csv) select the largest increase on each rectangle in absolute hourly volume error against 30 seconds when switching from hourly to adaptive. They include surrounding hours and daily totals.

For the release comparison we ran five concurrent processes with one worker per hill, using identical [deck hashes](decks.json), output options and two Xeon E5-2697 v2 processors. We ran hourly, adaptive, adaptive, hourly on cores 0–4 and reversed that order on cores 12–16. The fixed-ten follow-up ran twice on each set of cores after those trials. This later timing has more exposure to host load differences. The report sums the five per-profile means and gives the largest per-process memory. The 8.3% adaptive cost applies to these builds and workloads. The earlier timing on a different code revision does not substitute for this comparison.

## Reproduction

Run from the repository root using the [project Python environment](../../../python.md), locked Cargo dependencies, GNU time and taskset. Use a new directory. The synthetic scripts apply the [pilot observer](../i0/observe.py), [station trace](../i1/trace.py) and [schedule experiment](patch.py) to a scratch archive only. The extra experiment file belongs exclusively to that diagnostic build.

```sh
study=docs/work-packages/20270101_synthetic_hillslopes/exchange
work=$(mktemp -d)
bash "$study/build.sh" "$work"
.venv/bin/python -B "$study/run.py" "$work"
.venv/bin/python -B "$study/analyze.py" "$work"
for file in schedules totals hourly intervals balances
do
    cmp "$work/results/$file.csv" "$study/$file.csv"
done
.venv/bin/python -B "$study/render.py" "$work/exchange.html"
cmp "$work/exchange.html" "$study/../exchange.html"
```

Use the [Blackwood replay instructions](../../20261231_wbt_variable_width_mofe/stage4c/hourly/flow10.md) to rebuild the historical cache from its archive if necessary. The study-host path below contains those completed runs. The historical analysis needs the adaptive trial’s hourly masks as well as the reference arrays.

```sh
archive=/home/workdir/scratch/blackwood-flow10.UmVSintq
.venv/bin/python -B "$study/history.py" "$archive" "$work/results"
for file in blackwood transitions exceptions
do
    cmp "$work/results/$file.csv" "$study/$file.csv"
done
bash "$study/candidate.sh" "$work"
.venv/bin/python -B "$study/bench.py" "$archive/decks/rect" "$work"
```

The benchmark verifies output hashes, water ledgers and day counts. Timing and memory vary. Keep the scientific decision separate from adoption. Before changing production, check hourly switching on the two exceptions and preserve the existing single-section behavior.
