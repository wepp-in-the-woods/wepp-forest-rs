# Five-minute runoff and erosion diagnostic

**Evaluated 17 December 2026.** Keep hourly production settings. Use five-minute calculations to test the timing of rain and direct runoff together. Report the peak of runoff production separately from the peak reaching the hillslope outlet.

On 442 simulated days with direct runoff alone, the median five-minute peak was 3.03 times the hourly peak. Total export on those days rose 13.1%. On 182 days with both direct runoff and soil return, the corresponding ratio was 1.14 and export fell 1.6%. These are paired model sensitivities. The sample contains no measured storm hydrographs or sediment yields.

![A modeled McKenzie fire event. The peak of direct runoff production rises from 50.9 to 110.9 mm/h with finer averaging. Routing reduces the five-minute peak to 101.2 mm/h. Sediment delivery depends on the timing of rainfall as well as runoff.](storm.png)

## Run a diagnostic on the current model

From this branch, run [the diagnostic](../../../tools/subhourly.py) with Python 3, Git, tar, patch and Cargo. The first run builds an instrumented archive of Git HEAD under `target/subhourly`. Later runs reuse that build while model inputs to the build and instrumentation are unchanged. Local uncommitted model changes stay outside the archive.

```sh
python3 tools/subhourly.py diagnostics/hillslopes/disturbed/p4-one-year/p4.run \
    --minutes 5 --output target/p4-five
```

Supply a new output directory. The command accepts a [TOML hillslope control](../../run-files/v1/hillslope.md) or an archived positional control under `diagnostics/hillslopes`. Archived inputs are verified and converted in scratch. Select any positive integer divisor of 60 minutes. Five minutes is the default and 60 reruns the hourly control. Use a single rainfed OFE, hourly balance and untimed CLIGEN. Breakpoint and scheduled rain already have a separate routed solver on main. Water quality outputs and pass files are outside this diagnostic.

* `hourly.csv` is the regular daily output of the hourly model. Only this model advances the next day's state.
* `comparison.csv` pairs hourly and experimental generation peaks (mm/h) and outlet sediment export (kg/m) by calendar year, Julian day and OFE. The method column identifies refined days. Dry, inactive, melt, contour and return-only days retain hourly results.
* `intervals.csv` includes every slot of each refined day, including zero flow. Start minutes count from midnight on the model clock. Inspect the net rain, direct runoff and return depths (mm), combined mean rate (mm/h), gross detachment, deposition and export (kg/m). A day with no qualifying direct runoff produces no interval rows.
* `run.txt` records the source revision, diagnostic build identifier, input path and requested step.

The [interval clock](clock.rs) preserves hourly totals. The [diagnostic](../../../tools/subhourly/diagnostic.rs) passes each wet interval to the current erosion solver and advances rill width within the day. Soil drainage, return timing, winter and overnight state remain on the production schedule. A generated peak alone cannot establish outlet discharge. The historical replay below adds a separate travel test.

### Current model checks

`python3 tools/test_subhourly.py -v` checks 1, 5, 15 and 60 minutes on P4's first year, water and sediment accounting, the untouched hourly history and rejection of incompatible controls or existing outputs.

Using the 1.1.1 model at `5312a05e0fe0899e489864553c5b6067f28e27cc` with the [100-year P4 input](../../../diagnostics/hillslopes/disturbed/p4/p4.run), 425 of 36,525 days were refined at five minutes. The hourly CSV matched the uninstrumented binary byte for byte. Runoff summed to 47,779.569 mm. Paired export summed to 11,153.938 kg/m hourly and 11,201.517 kg/m with refined days. The largest changes were on 2079 day 197, from 50.86636 to 110.86772 mm/h and from 31.59788 to 37.13619 kg/m. Reaggregating interval water and sediment differed from daily values by at most 2.85 × 10⁻¹⁴ mm and 1.14 × 10⁻¹³ kg/m. These checks are separate from the 1.0.0 study below.

## What changed within a storm

[McKenzie P4](../../../diagnostics/hillslopes/disturbed/p4/p4.run) represents high-severity fire on clay loam. On modeled 2079 day 197 (July 16), each calculation passed 56.5734 mm. This event had the largest hourly to five-minute differences in both peak and export. [Interval record](p4.csv)

| Calculation | Maximum generation rate (mm/h) | Sediment exported (kg/m of field width) |
| --- | ---: | ---: |
| Hourly | 50.866 | 31.598 |
| 15 minutes | 96.547 | 36.567 |
| 5 minutes | 110.868 | 37.136 |
| 1 minute | 115.030 | 37.411 |
| 5 minutes with hourly rain intensity for interrill delivery | 110.868 | 31.605 |
| One pulse per hour at that hour's five-minute peak, hourly rain intensity | 110.868 | 29.787 |

For this event, nearly all of the extra export disappeared when the interrill calculation used hourly rain intensity. The short period of intense rain coincided with substantial excess. The first five-minute interval starting at minute 15 alone exported 8.263 kg/m. Water timing and the rain energy term deserve separate tests in a revised model.

## What the architecture supports

* [The weather adapter](../../../src/continuous/forcing.rs) reconstructs a storm from CLIGEN duration, time to peak and peak intensity. [GRNA and depression storage](../../../src/event.rs) yield irregular cumulative liquid and excess records. [Hourly partitioning](../../../src/continuous/hourly.rs) retains the daily runoff after recession infiltration and allocates it by excess. The 1.0.0 continuous runner used no-breakpoint climate inputs. The short intervals here are inferred.
* [The erosion solver](../../../src/continuous/erosion.rs) takes a duration, depth, discharge rate, rain intervals and entering rill width. It can be called for an arbitrary interval. Each call still solves steady sediment continuity in space. Water travel and time-dependent sediment storage within rills are separate questions.
* [Soil drainage](../../../src/continuous/soil.rs), the [24-slot water balance and OFE transfers](../../../src/continuous/mod.rs), erosion boundary arrays and hourly pass records assume hours. A fully coupled five-minute run would require reviewing percolation, lateral flow, tile drainage, melt, time alignment between elements and day-end carry. Hourly pass files cannot recover the intra-hour peaks.
* The pinned [openWEPP WAT5 study](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260810-five-minute-generation-power-equivalent-cutover-001/package.md) kept five-minute generation diagnostic and declined a power-equivalent erosion reduction. WAT5 splits the forcing before infiltration. This experiment redistributes the post-storage increments already computed by Forest Rust.

## Experiment

The [ten controls](histories.csv) cover 276,126 single-OFE days with hourly balance. Each starts at the beginning of its record. [Inventory IDs](../../../diagnostics/hillslopes/inventory.csv) count data rows from 1. They retain soil versions 7778 or 9002, conductivity settings, management and sidecars. There are 6,227 wet days. The probe selects the 624 active, non-melt, non-irrigated, non-contoured days with final direct excess. The 5,417 return-only days and 186 other wet days retain production results. Olympia P1319 has no eligible events. P4 supplies 446 of 624 comparisons and 94% of their hourly sediment. The sample is highly uneven.

1. [Scratch probe](probe.rs) apportions the model's positive liquid and excess increments by exact time overlap onto one-minute bins, preserving each hour's production amounts after infiltration and storage. Return is uniform within its recorded hour. Aggregate to aligned 5, 15 and 60 minute bins. A peak is the maximum bin mean. For mixed days it includes concurrent soil return.
2. Start every alternative from the production day's entering rill geometry and soil state. Recalculate hydraulics, interrill delivery, rill detachment, transport and deposition for each wet interval, carrying width forward within the day. Sum exports. Only the production state advances overnight. Full-period alternatives are sums of paired daily substitutions.
3. For a separate outlet peak estimate, feed the one-minute direct-only series to the [conservative kinematic wave experiment](../20261214_hourly_sediment/wave.rs), with the day's Forest friction, slope and length. Start each sampled day empty. Apply no further infiltration. Retain end storage in the water check. This test isolates travel and smoothing. No routed series drives the sediment numbers above.

## Resolution and cost

[Methods and checks](methods.csv) compare the same 624 days. Export sums kg/m across heterogeneous profiles and periods, useful only for paired comparisons. The absolute difference column sums absolute daily export differences from the one-minute calculation. It prevents opposite signs cancelling. Counts cover wet erosion calls on eligible days only.

| Step or alternative | Calls | Median event peak / hourly peak | Export (kg/m) | Absolute difference (kg/m) |
| --- | ---: | ---: | ---: | ---: |
| Hourly | 2,568 | 1.00 | 2,684.56 | 164.27 |
| 15 minutes | 9,088 | 1.82 | 2,730.92 | 53.35 |
| 5 minutes | 26,138 | 2.13 | 2,741.88 | 15.83 |
| 1 minute | 128,301 | 2.31 | 2,746.65 | 0 |
| 5 minutes in hours with direct runoff only | 11,717 | 2.13 | 2,741.88 | 15.83 |
| One peak pulse per hour | 2,568 | 2.13 | 2,675.37 | 177.68 |

* The selective variant refines every hour containing direct runoff, including mixed hours. Return-only hours keep one solve. It saves 55.2% of the full five-minute calls on these days. The largest daily export change from full five-minute stepping is 9.21 × 10⁻⁷ kg/m or less. Uniform return within each hour makes this close agreement expected. Call counts do not measure wall time.
* The pulse variant divides each hour's runoff depth by its five-minute peak to obtain a duration and retains the hourly rainfall intensity. Against full five-minute export, its summed absolute difference is 169.02 kg/m, compared with 149.00 kg/m for hourly. This tests one possible shortcut.
* The one-minute direct-only peak was a median 10.6% higher than the five-minute peak. The largest five-minute to one-minute daily export change was P4, 2010 day 183, from 7.130 to 7.696 kg/m. Finer steps resolve more of the assumed storm shape. They cannot verify that shape against nature. [Zhang and Garbrecht](https://www.ars.usda.gov/ARSUserFiles/50201000/WEPP/EvalCligenPrecipParms.pdf) document WEPP sensitivity to CLIGEN storm pattern assumptions.
* In the direct-only travel test, the median ratio of routed to generated five-minute peaks was 0.684. The median routed five-minute to routed hourly ratio was 1.78. On 122 of 442 days, even the routed five-minute peak fell below the original hourly generation peak. Day-end storage summed to 0.138 mm across 1,893.342 mm of supply. Moving from 16 to 32 cells changed peaks by 1.77% in summed absolute difference divided by the sum of 32-cell peaks.
* Across all histories, substituting the 624 days raises export from 12,151.98 to 12,209.31 kg/m (+0.47%). All variants share the original 84,510.33 mm summed runoff. Return-only days account for 9,232.99 kg/m of hourly export. This experiment cannot resolve how much return enters erosive rills.

## Verification and replay

Rust source and archive at `8f6832b600089b1ef973796433a1f9b40bd965a8`, imported openWEPP kernels based on `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`. Both builds use Rust. No new native Forest comparison was performed. Run from the repository root with Cargo, Python, pandas, NumPy, Matplotlib and patch. Set PYTHON and WORK_ROOT to choose the interpreter and scratch parent.

The replay uses the common ancestor `9a9733e85a90837362feabff84e39e7aa9df7b09` so a full clone of main can reproduce the study without a release branch. The archived model, Cargo inputs, wave module and run fixtures are identical at both revisions.

```sh
bash docs/work-packages/20261217_five_minute/replay.sh
```

[Replay](replay.sh) builds the pin twice in scratch. [Staging](run.py) verifies input hashes and converts controls to TOML. The two production daily CSVs match byte for byte on every deck. The repeated hourly solve matches production export exactly. Splitting each hour uniformly into twelve equal intervals changes daily sediment by at most 1.29 × 10⁻⁶ kg/m. The largest water discrepancy across hourly reaggregation, daily interval totals and wave outflow plus storage was below 4.4 × 10⁻¹² mm. No one-minute direct depth exceeded net liquid. Gross detachment minus deposition agreed with export within 5.2 × 10⁻¹⁴ kg/m.

[Analysis](analyze.py) matches the sole OFE by input, calendar year and Julian day. [Event results](events.csv) use 12 significant digits. Prefixes p, m, det, dep, inter and calls denote maximum rate (mm/h), export, detachment and positive deposition (kg/m), interrill contribution (kg/m²) and erosion calls. Numeric suffixes are minutes. Flat splits hourly inputs uniformly. Mean_rain keeps hourly rain intensity with timed five-minute water. Wave columns are routed rates in mm/h, fine uses 32 cells. Depths, storage and water and supply errors are mm. Mass error is kg/m. The storm CSV leaves inactive generation slots blank and gives the routed recession through midnight.

**Next experiment.** Compare observed short-interval rain, hillslope discharge and event sediment together. Include direct-only storms and sustained return on the same sites. Test travel time against outlet timing before coupling the routed discharge to erosion. Evaluate whether a small number of intervals capturing the coincidence of rain and excess can reproduce integrated delivery on held-out events.
