# Reproducing the paired D6 experiment

27 December 2026 UTC · [Findings](README.md) · [Viewer](../d6/lateral-flow.html#paired) · [Controls](../controls.md)

## Inputs

Use the [D6 coupled archive](../d6_coupled/README.md) recorded at a9b1dcc5. Its synchronized model extends the 22a06dae thaw experiment with discharge reconstruction from 0a429a26. Keep the unreflected divide. The separate writer repair at 59eea6c3 is outside these runs. The five profiles were selected in the coupled study. Distributed is primary. Verify the archived distributed water, pass and hourly hashes against [records.csv](../d6_coupled/records.csv) and reuse their daily reductions. All new simulations are scratch experiments based on the same source. The executable in this checkout does not implement these changes.

Keep the historical weather, S12 Blackwood precipitation ×1.20, Blackwood Kcb 0.95, Cedar Kcb 0.80, smoothed daily temperature reconstruction, hourly Harder–Pomeroy with zero offset, single-layer snow, albedo 0.50 and active frost. Use partial soil depths, source hydraulics, the accepted upper-heat thaw correction and 8 × 450 s soil intervals per hour. Target 1 m soil spacing and 0.5 m distributed surface strips. Start January 1, 1980. Finish December 31, 2003 at Cedar and December 31, 2025 at Blackwood. Compare calendar years 1982–2002 and 1982–2025 respectively. Include the other dates in extreme and balance checks.

These manual scripts depend on the local development archives below. Rebuild missing inputs from the linked studies and update the scratch roots together when moving machines. Never point an output directory at an archive.

| Input | Location |
| --- | --- |
| Paired decks, distributed reductions and model source | `/workdir/scratch/forest-coupled.JQmX9iGq` |
| Original field inputs and single-column standard controls | `/workdir/scratch/forest-d6.jbgPoGgb` and the source identified in [panel.py](../d6/panel.py) |
| [80 m synthetic planes](../../20261226_hourly_snowpack/invariance/README.md) | `/workdir/scratch/forest-spacing.q7giDE/final` |
| [Independent HBP reader](../d5_thaw/README.md) | `/workdir/scratch/forest-d5-thaw.eqITBd/hours` |
| Completed experiment | `/workdir/scratch/forest-group.WdIqCDsY` |

## Schedule and independent checks

[make.py](make.py) copies the experimental model to scratch and checks the source of the soil kernel. The distributed schedule is unchanged. The [standard driver](day.rs) uses a separate clone of the prepared day on each pass. Preparation, weather and winter processing occur once. Predictions for all hourly returns start at zero. Surface calculations proceed downslope using the predicted upstream return for the same day. Every column stops at the [hourly exchange](submit.rs). The existing synchronized kernel handles the eight soil intervals. The standard path keeps single-precision state at hour close. The schedule then finishes the daily uptake and reporting work in order. Only the accepted pass advances persistent state. This prototype covers the rainfed, hourly, untimed decks here. It assumes no contours, irrigation, tile drainage or water quality processing.

Surface return enters the next column on its own hourly schedule. A negative local net input first uses the funded share of arriving return and debits the unfunded remainder from storage. Lateral water travels in separate double-precision volume bins. The receiver credits each bin by depth overlap. Keeping the bins separate avoids adding a rounded lateral depth to surface input and immediately subtracting it. [serial.py](serial.py) uses the original one-column-at-a-time cascade with these same handoffs. It runs independently of the new synchronized face sweep. The five real-grid cascade checks, five original single-column controls, two standard repeat runs, passive traces and four rejoined controls compare actual output files. The Blackwood 101 two-reach control checks the one-unit area difference explicitly and bounds annual reduction roundoff by the column count times double precision.

The accepted return vector must equal the prediction in all 24 bins of every interior cell. The toe cannot feed another cell. If a vector repeats we log the cycle period, first varying donor, hour and maximum departure from that donor’s most recent prediction across the cycle. The reported departure is a local diagnostic, never an exported volume. A fallback disables reconstruction for all layers at that donor for that day and restarts from zero, retaining earlier exclusions that day. There is no convergence tolerance. A watchdog allows two traversals of the column chain plus 24 additional passes per mask before reporting failure. This computational guard is deliberately separate from the physical calculation. No watchdog stop counts as convergence. The [whole-hill sensitivity](wide.py) excludes all faces on the first cycle. The usual [local hydraulic eligibility rules](../d6_face/methods.md) apply in every integrated run.

The original unfixed Blackwood standard runs stopped on 101 at 1997 day 2 after 12 passes, on 161 at 1980 day 12 after 10 and on 561 at 1980 day 12 after 24. The mixed profiles stopped at 2017 day 8 after nine passes going shallower and at 1980 day 13 after 15 going deeper. Cedar completed without intervention. The synchronized cascade completed all five. The [launcher](run.py) verifies the expected failures. The first scratch binary preceded the detailed cycle and whole-hill logs. Its repeated cascade simulations matched the instrumented outputs.

[inspect_day.py](inspect_day.py) traces January 2, 1997. Both traces match their uninstrumented output files. The [one-day experiment](clock_test.py) verifies that each cell is in melt processing with zero direct storm inflow and outflow. It distributes unchanged local net input according to the cell’s own hourly winter profile. It holds the two original fallback masks fixed and also runs with no extra exclusions. The [longer test](season.py) applies that same restriction whenever those conditions hold from 1980 onward. It leaves all other days and the cycle handling rule alone. [event.py](event.py) checks identical preceding daily output for the one-day test and rebuilds the hourly toe export from the accepted trace.

## Ledgers and interpretation

- [reduce.py](reduce.py) uses matched dates, OFE ordering and actual area. It checks complete calendars, nonnegative hourly surface exports and their daily totals against pass files. Peak means the largest hourly area-normalized surface export, in mm/h. ET is Ep + Es + Er. Groundwater release comes from the pass file.
- For each standard hour, compare outgoing lateral volume against the incoming volume accumulated by the next column over the eight intervals. The bound uses double precision, the interval count, up to ten layers and four operations per contribution. For each column compare liquid change to local input plus lateral receipt less lateral export, basal leakage, evaporation and surface return before daily root uptake. Report the worst absolute residual and the area-normalized signed drift.
- For the whole hill use opening minus closing storage plus precipitation less ET, winter trace loss, basal drainage and toe surface and lateral export. Storage includes soil liquid and ice, snow, pending water, canopy carry, surface water, transit and thaw storage. Groundwater lies outside this boundary. Keep actual standard residuals separate from distributed’s five double-precision ledgers. Metadata and timings are descriptive.
- [layouts.py](layouts.py) checks identical expanded input bytes and sidecars for 1, 2, 4, 10, 20 and 40 equal reaches plus lengths 1.25, 18.75, 5.5 and 54.5 m. [regroup.py](regroup.py) checks area-weighted ET over full, evaluation, annual and July–September windows and compares daily water, ice and snow. [storage.py](storage.py) rebuilds distributed layer stocks and transfers on traced days. The [field test](terrain.py) resegments each profile, then [joins](join.py) matching soil records, initial settings and every rotation year. It rejects a changed final year, a grade step and both material changes. A redundant seam must interpolate at model grade precision. [Rejoined runs](rejoined.py) use the restored field geometry.
- For [mixed contacts](interface.py), use 13 columns each of Blackwood 101 and 161 on hill 101 and reverse them. An initial deck with different basal rows failed the common-boundary check SOL-E-006. Use 101’s basal row `1 10000.0 0.00076` on both halves in both directions. This is a synthetic stress test. Cross-check daily latqcc and SubRIn times area on columns 13 and 14. Independently integrate cumulative donor volume at the receiving boundaries using the actual single-precision thicknesses. Assign all remaining volume to the final receiver. Reconcile every distributed layer on the trace days using [layers.py](../d6/layers.py).
- In [changes.csv](changes.csv), field is standard minus distributed. Other trials are changes from the corresponding mode’s original field run. The first differing date for any reported daily series and the first date for each variable are distinct. A zero extreme has no meaningful date. Totals span the full history for fluxes only. The [plane comparison](plane_changes.csv) uses standard minus distributed. Arm names in [field.csv](field.csv) distinguish the original clock (`field`), whole-hill fallback (`wide`), all-cascade reference (`cascade`), full-history local timing (`season`), mixed depths and regrouping controls.

## Replay

Use the [project Python environment](../../../python.md) and Cargo from the repository root. Keep each script in its own interpreter. The historical plane and field helpers have modules with the same name. Each history uses one worker. These checks are opt-in.

```sh
set -eu
b=docs/work-packages/20261227_subsurface_hydrology/d6_group
py=$PWD/.venv/bin/python
w=$(mktemp -d /workdir/scratch/forest-group.XXXXXXXX)
"$py" -B "$b/make.py" "$w"
cargo build --locked --offline --release --manifest-path "$w/model/Cargo.toml"
"$py" -B "$b/run.py" "$w"
for script in serial wide inspect_day clock_test season terrain join rejoined layouts; do
  "$py" -B "$b/$script.py" "$w"
done
for script in reduce interface event storage regroup; do
  "$py" -B "$b/$script.py" "$w"
done
"$py" -B "$b/../d6/report.py"
```

For reduction only, set `w` to the completed experiment and start with the second loop. The reducers write derived Parquet files under the experiment and CSVs beside the scripts. The first loop and launches expect fresh directories. The original runs used the following SHA-256 digests. Build paths and formatting can affect binary hashes. Compare scientific output hashes separately from runtime and memory columns.

| Scratch binary | SHA-256 |
| --- | --- |
| Initial probe | `b044d4db3bd3cfdb6904c498177d6de0be8a427f2820ee31c6fb19335e1d9dcd` |
| Paired | `5c08dbd3910bdc76aaa7ee5ea6ec29f6145bea2bf3ec5eb6e6f08cd2213e8d03` |
| One-way control | `e6244bec4143f0eacf1e6fa0489f72b1137ac7bd0d96d508bb5d68cccd871a92` |
| Whole hill | `3dd33678401424072aa73c8f88f11370a7f80eb7755f6d73a623a68532969621` |
| Passive trace | `3c59972278c804d16d42327201d00b6b90acb1ba1730f2d1f3f66bbcef69117e` |
| January 2 | `194b7284b7c57a33c6f9305d023c401848f0db2078c9ddeb4960052340d3d87e` |
| Full timing test | `6d80635c69c87063bb022d711ce2810a4c297ad717a1314b268caa792351d20f` |
