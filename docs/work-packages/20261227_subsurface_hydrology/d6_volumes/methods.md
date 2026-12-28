# D6 internal soil volumes · Replay and checks

28 December 2026 UTC · [Findings](README.md) · [Original controls](../controls.md#development-panel) · [Compact build](../d6_speed/methods.md)

Start at `e44d59b4` with the new scripts in this directory. The scratch parent is the verified compact D6 build from the `22a06dae` experiment. See [build identities](builds.sha256) and the [original D6 source panel](../d6/README.md). This investigation uses the distributed calculation. It reuses the earlier paired standard verification and makes no claim about running the split model in standard mode.

## What changed

The [first build](prepare.py) inserts [persistent liquid stores](volumes.rs) into each original soil column. One volume exercises the original calculation. Two, four or eight equal lengths each have area A/n, the original vertical properties and the original accepted hourly infiltration depth. Thus the sum of input volumes is unchanged. Multiplying both lateral rate and limiting lateral depth per hour by n accounts for the shorter travel length. The source D6 sweep retains eight intervals per hour, depth overlap, analytical competition and the original coefficient-equality rule. The surface grid stays at its 2 m target.

The final cell alone supplies the next OFE. Its outflow depth divided by n is the equivalent OFE depth. Internal receipts and debits cancel by volume. Deep drainage and redistribution use each local profile. Mean liquid is available to the OFE before the final-hour evaporation step. We share net liquid withdrawals in proportion to the layer's liquid and additions equally. Apply the original excess and surface return tests locally, then send the area mean return on the original clock. Subdivision preserves the common upper-heat thaw correction, frost calculation, ice profile, vegetation, ET demand and mean surface intake boundary. It does not resolve strip-specific infiltration, plant stress, frozen water or the travel time from an internal return location. Those simplifications limit inference from the fine-grid comparison. The experiment retains aggregate ledgers and does not instrument individual internal fluxes.

The [second build](grade_build.py) changes only lateral drainage factors on the three single-OFE hills. Both members of a pair use the analytical cascade to eliminate changes in eligibility for the integrated correction. [Integrate](grades.py) each piecewise-linear slope profile over equal fractions of its length. For each local grade s multiply the source rate and capacity by g(s)/g(mean), where g(s) = s / √(1 + s²). The source coefficient retains its original rounding. Check the mean of all local slopes against the total rise divided by length. A separate trapezoidal integration reproduced all 42 tabulated grades within 10⁻⁹ rise/run. The order controls preserve the projected factors and change their positions only in the soil calculation.

## Histories and evidence

The [launcher](run.py) retains Blackwood Kcb 0.95 and S12 precipitation ×1.20, Cedar Kcb 0.80, all original meteorology, management, frost, snow, partial horizons and original timing. Run January 1980 through December 2025 for Blackwood and December 2003 for Cedar. Include spin-up when measuring first changes, signed daily extremes, total flux differences and final stocks. Report mean calendar-year sums over 1982–2025 or 1982–2002. Summer is July through September. Stock includes liquid and ice above the wilting reserve. The displayed events start January 1, 1997 at Blackwood and November 25, 1999 at Cedar. Peaks are hourly surface rates from the pass history. All water fields use mm, peak uses mm/h, hour is one-based and timing uses seconds.

- In [runs](runs.csv), `wet0` covers 1980 only. The six arms are the original D6 candidate (`base`), compact D6 (`fast`) and the compact experimental driver with 1, 2, 4 or 8 volumes per OFE. `full1` repeats the design over complete histories. The 11 output files match across all three one-volume paths on all four hills. The complete one-volume outputs match the original archive.
- `uniform` and `local` pair the OFE mean and mapped grades at 2, 4 and 8 volumes. The three two-volume uniform cascades reproduce all output bytes of the matching original-rule runs. None has an interior cell. `swap` and `reverse` are eight-volume sensitivity tests on 101 and 561. [Profiles](profiles.csv) exclude duplicate controls. [Differences](differences.csv) subtract the one-volume case or the uniform cascade at equal subdivision, as indicated. Totals apply to fluxes only.
- [Confirmation](confirm.py) rotates the original, compact and two-volume builds across their three original cores twice. All 24 [repeats](repeat.csv) reproduce every output. [Timing](timing.csv) uses three-run medians and the largest individual RSS. GNU time includes process I/O. One worker per process, pinned to Linux CPUs 0–23 on the [same host](../d6_speed/methods.md#timing-and-identity-checks). The grade build overlapped part of the initial long run, and some reductions and grade checks ran concurrently on the host. Timings are workload samples. The same cost ordering held for all four hills in each repeat.
- [Reduction](analyze.py) checks input identity, executable hashes, surface grids, clocks and the five water ledgers on 24 pilots and 70 complete histories. The largest absolute daily hillslope residual was 5.67 × 10⁻¹¹ m³ or less and absolute cumulative drift stayed below 3.96 × 10⁻⁹ m³. The maximum lateral coefficient times interval was 0.08205. The [D6 reader](../d6/results.py) checks calendars, OFE areas and hourly sums against daily surface volumes. All 38 distinct profile configurations passed these checks.

## Manual commands

Use the [project Python environment](../../../python.md) and the local archives named in [prepare.py](prepare.py) and [the D6 launcher](../d6_speed/run_speed.py). This run used `/workdir/scratch/forest-volumes.HubbimX3`. Choose fresh scratch for a new run. The standalone builds use scratch marker files and never expose new production settings.

```sh
set -eu
e=docs/work-packages/20261227_subsurface_hydrology/d6_volumes
py=$PWD/.venv/bin/python
w=$(mktemp -d /workdir/scratch/forest-volumes.XXXXXXXX)
"$py" -B "$e/prepare.py" "$w"
"$py" -B "$e/run.py" "$w" wet0
"$py" -B "$e/run.py" "$w" full1
"$py" -B "$e/grade_build.py" "$w"
"$py" -B "$e/run.py" "$w" slopes
"$py" -B "$e/run.py" "$w" order
"$py" -B "$e/confirm.py" "$w"
"$py" -B "$e/analyze.py" "$w" runs
"$py" -B "$e/analyze.py" "$w" repeat
```

On the completed scratch directory only the last two commands are needed. Compare the resulting six CSV files with the committed copies. Binary paths can affect executable hashes across builds and timings vary. Scientific outputs and deck hashes should match.
