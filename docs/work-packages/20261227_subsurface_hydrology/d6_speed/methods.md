# Reproduce the D6 performance comparison

28 December 2026 UTC · [Decision](README.md) · [Performance requirement](../controls.md#d6-performance-requirement) · [D6](../package.md#current-handoff)

## Matched runs

Start at `891bd5d1`. The [D6 source panel](../d6/README.md#what-the-original-histories-establish) used the thaw experiment at `22a06dae`. The [clean U4 adapter](../u4/methods.md) comes from the U3 wave and the later D6 driver. Both are private builds. They predate the shipped writer fix as described in [U5](../u5/methods.md). Preserve the [calibration and evaluation periods](../controls.md#development-panel), source profiles, partial depths, upper-heat thaw, original rain window and all outputs. Run one column per original OFE with a 2 m surface target, hourly exchange and eight analytical intervals per hour. Keep the earlier D6 coefficient-equality rule throughout the speed comparison.

| Arm | Scratch calculation |
| --- | --- |
| base | Original D6 candidate. Archived binary SHA-256 `1e7320da5b97fbbea6543cfa544e0b967e8f108e4b7f5d280ede862dcddd697d`. |
| u4 | Unmodified [clean U4](../u4/builds.sha256) on the same source geometry. Pilot only. |
| lean, live | Rejected [cache experiment](build_speed.py) on D6 and U4. Within one hydraulic step, [compare input bits](reuse.rs) before reusing a neighboring strip solution. These builds also cache the series limit and bypass construction of an inactive stencil. |
| fast, resume | [Compact histories](fast.py) on D6 and U4 respectively. Cache the unchanged small-argument series limit. Retain the [outlet record](faces.rs) on multi-OFE distributed surfaces without chemistry. No neighbor cache or dry stencil bypass. |

Multi-OFE distributed sediment reads the start, end, accepted duration and outlet depth of each retained hydraulic step. The terminal strip discharge divided by the strip count is already available at the callback. Keep the duration explicitly because subtracting rounded timestamps can change it. Retain separate intake records, minute totals, carrier checks, sediment sources, all step counts and midnight queues. Single-OFE peak reporting needs internal spill and still receives full records. The full iterator rejects an attempt to read a compact record as strip data. The scratch driver already excludes water quality, contour and furrow applications.

## Timing and identity checks

The [runner](run_speed.py) uses one worker per process, CPU affinity on Linux cores 0–23 of a Xeon E5-2697 v2 host, rustc 1.92.0, a 4 GiB process address-space ceiling and a 900 CPU-second limit. The limits are operational safeguards. Time the whole executable including file I/O and diagnostics with GNU time. The comparison includes the U4 exchange journal where present. Sum per-process elapsed time to describe work under concurrent load. Peak RSS is the maximum individual process in KiB. Scheduling, frequency and filesystem activity vary. The summed times are unsuitable as an estimate of parallel watershed wall time.

- Run 1980 from January 1 on Blackwood 581 and 101 and Cedar 741. The first exploratory batch ran during compilation. Two executable identities still matched the copied parent binaries. Discard the entire batch. The recorded pilots use completed builds. The launcher now checks identities before and after execution.
- Run the full distributed panel in concurrent triplets starting with the largest historical CPU costs. Preserve all years through December 2003 at Cedar and December 2025 at Blackwood. Rotate core assignments. The [verification](verify_speed.py) checks calendars in the balance summaries, strip counts, reference inputs, markers, five signed balance ledgers, the integration clock and every output file against the original experiment. Directory fingerprints hash sorted lines of file SHA-256, two spaces, relative path and newline. Deck fingerprints cover only the run file and the input files it names. See [build identities](builds.sha256). Build locations can change binary hashes.
- [Repeat](repeat.py) selected histories twice on the same three cores in rotation. [Cross over](close.py) the three remaining small timing regressions on cores 18–20 twice. The repeats and follow-up runs use separate output directories. Compare medians including the first panel result. Reuse [standard](../d6/records.csv) for historical paired checks, including the documented retry on Blackwood 21.
- [Check archived results](contrasts.py) against the original WAT, daily pass and hourly pass checksums for all 300 source histories and ten refined D6 histories. Rebuild the 15 comparison series with the [D6 reader](../d6/results.py) in scratch. Each annual value averages annual sums over 1982–2002 or 1982–2025. Summer ET covers July through September. Stock is WAT SoilWaterTotal, including ice and the wilting reserve. The [January flood audit](../d6_bw97/methods.md#measurements-and-checks) verified this distinction from layer liquid. This corrects the description only. The original numbers are unchanged. The signed daily extremes in [contrasts](contrasts.csv) use the refined equality case as reference. Zero differences have no extremum date.
- [Probe the first interval](opening.py) independently of timing. The [separate discharge study](face_case.py) uses the same `resume` executable, with the later [volumetric discharge reconstruction](../d6_coupled/README.md) enabled on the 22 source profiles with an interior column. Two or fewer columns cannot supply a three-column stencil. [Reduce](finish.py) the paired histories with the same evaluation years. Signed changes are discharge minus equality. Daily extrema here include spin-up. Keep this separate from performance parity.

## Manual commands

Use the same local archives as [D6](../d6/README.md) and [U5](../u5/methods.md). This study used `/workdir/scratch/forest-speed.ih83`. From the repository root choose a new directory. All scripts require assertions enabled. Run the commands sequentially to avoid overlapping build and simulation work.

```sh
set -eu
p=docs/work-packages/20261227_subsurface_hydrology
h=$p/d6_speed
py=$PWD/.venv/bin/python
w=$(mktemp -d /workdir/scratch/forest-speed.XXXXXXXX)
"$py" -B "$p/d6/panel.py" > "$w/panel.csv"
cmp "$p/d6/panel.csv" "$w/panel.csv"
manifest=$PWD/$p/u4/builds.sha256
(cd /workdir/scratch/forest-u4.Lykrl5B1 && sha256sum -c "$manifest")
for arm in lean live; do "$py" -B "$h/build_speed.py" "$w" "$arm"; done
for arm in fast resume; do "$py" -B "$h/fast.py" "$w" "$arm"; done
for i in 1 2; do "$py" -B "$h/run_speed.py" "$w" wet$i base u4 live lean; done
for i in 3 4 5; do "$py" -B "$h/run_speed.py" "$w" wet$i base resume fast; done
"$py" -B "$h/verify_speed.py" "$w" pilot
"$py" -B "$h/run_speed.py" "$w" panel0 base resume fast
"$py" -B "$h/verify_speed.py" "$w"
"$py" -B "$h/repeat.py" "$w"
"$py" -B "$h/close.py" "$w"
"$py" -B "$h/finish.py" "$w" repeats
"$py" -B "$h/contrasts.py" "$w"
"$py" -B "$h/opening.py" "$w"
"$py" -B "$h/face_case.py" "$w"
"$py" -B "$h/finish.py" "$w" faces
```

The historical run overlapped reductions and the opening probe with the panel. The discharge and confirmation batches overlapped on disjoint cores. Replaying the analysis on a completed directory needs only the verification, contrast and two finish commands. These write derived CSVs and daily tables to scratch. Compare numerical results and output identities across runs. Expect timing, core selection and RSS to vary.
