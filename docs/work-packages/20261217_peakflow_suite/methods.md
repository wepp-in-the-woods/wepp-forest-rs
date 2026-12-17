# Rolling five-minute candidate replay

**Manual investigation only.** Never call this replay from test discovery,
continuous integration, release gates or a general verification workflow.
The [results and decisions](candidates.md) apply to the listed revisions.

## Reproduce

Use a completed [suite](package.md#build-and-run) with its original
production histories and five-minute comparisons. The paths below assume
the existing local suite. A new replay needs a new destination. The
runner reads the named commits directly from Git. Keep these objects
available in the local repository. No branch merge is needed.

```sh
python3 -B tools/peakflow/campaign.py target/peakflow-events target/my-campaign \
  --manual-run --jobs 8 --reconstruction 7ad8909 --reservoir 71b0252 \
  --wave 871cbb8 --adaptive 4a22f80
python3 -B tools/peakflow/report.py target/my-campaign
```

For a smaller investigation append one or more `--control 1342/p4-bp5.toml`
options to the first command. Without revision overrides the runner uses
the four local branch tips. The second command reads complete results
only. Isolated numerical checks on any of the five branches use
`cargo test --manifest-path tools/peakflow/Cargo.toml --locked --target-dir target/probe`.
They have no route to a deck replay.

The [runner](../../../tools/peakflow/campaign.py) assembles one scratch
release executable from the model revision, diagnostic clock and the
four isolated versions of `tools/peakflow/model.rs`. This gives every
candidate the same frozen day. The source digest covers the actual
assembly. The package records the four revisions and model revision
in [run.json](candidate-results/run.json). The experiment never writes
to the production state. Every deck starts at its first day. A successful
run requires both the production daily history and the original aligned
clock comparison to remain byte identical. For a saved production CSV
predating P6b, compare every original column after removing only the new
trailing `peak_5min_mm_h` column. The reporter also verifies
the paired dates and native direct hourly and aligned five-minute peaks.

## What enters each calculation

* Untimed CLIGEN uses the eligible direct-runoff days of the five-minute
  study. Reconstruct minute depths from the storm increments while
  preserving each hour's final local excess and rain. Record the remainder
  of the hourly water separately. Exclude melt, inactive, contour, dry and
  return-only cases from this comparison.
* For a breakpoint day with spill or surface discharge, average the
  pre-routing spill of the native 32 strips and sum it into minutes.
  P5 retains the native outlet hydrograph on accepted hydraulic intervals.
  P0 uses its hourly means. The other routes receive gross spill. Native
  capture, reinfiltration, unequal strip supply and overnight mobile
  water can make P5 differ even with identical timing. Separate the
  zero-outlet subset in the strata report.
* Each alternative starts with empty routing storage, constant daily
  friction and uniform redistribution over the same slope. It receives
  no further infiltration, soil return or runon. Count undelivered water
  at midnight as terminal storage. These are independent day experiments
  inside a continuous replay. They cannot assess storms across midnight
  or candidate feedback to later days. Use W32 to compare methods with
  those assumptions held fixed. P5 tests the consequences of relaxing
  them on breakpoint decks. Neither supplies field observations.

| Name | Calculation | Local branch |
| --- | --- | --- |
| P0 | Hourly mean direct generation or native hourly direct outlet | revised-peakflow |
| P1 | Minute reconstruction without travel time | peakflow-reconstruction |
| P2 | Uniform travel times up to the concentration time at peak minute supply | peakflow-reconstruction |
| P3 | Nonlinear reservoir with a steady plane storage profile and exact dry recession | peakflow-reservoir |
| P4 | Eight upwind cells, Heun time integration and minute forcing | peakflow-wave |
| W32 | P4 with 32 cells for a matched spatial comparison | peakflow-wave |
| P5 | Existing timed surface discharge before pass aggregation | revised-peakflow |
| P6a | Event-active five-minute forcing and erosion with stability-limited hydraulic steps | peakflow-adaptive |
| P6b | Minute refinement on pulse, sheet stress or travel triggers, hourly slow recession | peakflow-adaptive |
| P6c | Compare a full step to two halves, accept the halves under a 1% local water tolerance and solve erosion once per pair | peakflow-adaptive |

The first campaign uses eight cells for P6. For the [spatial check](candidate-results/32/run.json)
use a fresh destination and replace `--adaptive 4a22f80` with
`--adaptive 7ac2966` from `peakflow-adaptive-32`. Only P6 changes to 32 cells. The tolerance in P6c controls local water
error. It supplies no bound on peak, sediment or spatial error. The
parameters were fixed before the deck run. No site was used to fit them.

## Read an event

Each control directory has `candidates.csv`. Join on control path, OFE,
year and Julian day. Times are seconds from midnight. Depths use mm
over the hillslope. Rates use mm/h. Sediment uses kg per metre of width.
Raw values are round-trip decimal, aggregates use ten significant digits.

* `peak_mm_h` is the largest mean over any complete 300 seconds in the
  day. With piecewise constant flux, evaluate every knot with either
  window edge there, including day limits. Report the earliest tied start
  within prefix sum rounding uncertainty. `aligned_mm_h` uses clock
  boundaries. `step_mm_h` is the largest available step mean. Its duration
  varies across methods. None of these is a measured instantaneous peak.
  The hourly plateau in P0 supplies no subhourly timing information.
* `source_mm`, `out_mm`, `storage_mm` and `residual_mm` audit generated
  water against discharge plus storage. P0 and P5 are observations of the
  existing calculation and leave alternative storage and residual blank.
  `tail_mm` counts delivery after the last minute with positive source.
  `return_mm` stays out of the peak and the experimental sediment solves.
* `native_export_kg_m` is the unmodified daily model result.
  `export_kg_m` replays steady erosion using local excess for rain
  detachment and outlet water for rill hydraulics. The scratch adapter
  separates these two operands in `continuous/erosion.rs::solve`.
  The clock is hourly for P0, adaptive for P6 and five minutes for
  other methods, including the P5 sediment sensitivity calculation.
  A zero-outlet interval has no steady solve. Width evolves within that
  day only. This cannot model suspended inventory, delayed delivery or
  in-transit deposition as native timed erosion does.
* `active_bins` counts five-minute bins touched by intervals with positive
  gross detachment. `gaps` counts breaks between runs. For long or
  fractional solves these are coverage estimates. Use the [original
  event report](package.md#five-minute-erosion-activity) for aligned
  activity. A failed budget leaves sediment and activity blank. The
  reporter excludes that date for **every** method's sediment comparison
  and preserves the failure operands in `holds.csv`.
* `steps` counts accepted hydraulic advances, or source minutes for P1
  and P2. P6c costs three Heun advances per trial, including each rejection.
  `solves` counts steady erosion calls. Route and erosion wall times
  exclude the shared forcing and peak accumulator. P0 and P5 have no
  measured routing cost here. Parallel timings describe this replay only.

The [reporter](../../../tools/peakflow/report.py) sums absolute daily
differences and divides by the summed reference for the percentages.
Bias retains sign. Timing is the reference-peak-weighted absolute difference
in window starts where both peaks are positive. Sediment totals cover the
common valid dates only. Totals pool treatments and stations including
shared storms. They are comparisons of the deck, with no interpretation
as a watershed yield or number of independent events.
