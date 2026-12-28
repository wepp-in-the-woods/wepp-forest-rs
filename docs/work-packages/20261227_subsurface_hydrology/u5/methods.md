# U5 matched replay and resource measurements

28 December 2026 UTC · [Findings](README.md) · [Hourly exchange](../u4/methods.md) · [Campaign](../package.md#current-handoff)

## Reference pairs

The study starts at `f0e08a5c` on `feature/distributed-hillslope-hydrology`. The latest shipped source change is `59eea6c3`. [U1's pin script](../u12/pin.py) verified the 75-hill inventory, 69 archived output triplets, 142 manifest entries and separate historical controls. [Build hashes](builds.sha256) cover the shipped reference and generated source, adapter executable and pilot input. [Run identities](sources.csv) identify each binary, complete input directory, eleven-file output directory, water table, pass table and hourly pass file. Directory hashes use the [U3 path convention](../u3/methods.md#offline-reproduction).

- **Shipped** pairs the pristine release build (`stock`) with a disposable [copy](ship_build.py) containing the [adapter](ship.rs) (`original`). It calls the same hourly soil closure, on the same OFE, in the same order. Surface spacing targets 2 m within each input OFE. The seven distributed decks subdivide the hills into short OFEs, so the actual strips can be shorter. This comparison retains the shipped preparation, original soil law, frost, return order, precision and last-hour ET. It tests extraction on this path. The production executable does not contain the adapter.
- **D6** pairs the previous integrated driver (`prior`) with the [U4 scheduler](../u4/README.md) (`original`). The five field references use the [coupled experiment](../d6_coupled/README.md), the two planes use the [paired experiment](../d6_group/methods.md) at `ef7d1509`. Both sides use prepared partial-depth profiles, common upper-heat thaw, 1 m target columns, 0.5 m target surface strips, integrated faces with the existing analytical fallback, eight drainage intervals per hour and one surface exchange per hour. Use [U4 build hashes](../u4/builds.sha256) for the archived and clean adapter builds. These references predate the shipped writer repair.
- **Fixed** changes the [within-minute forcing window](../u4/methods.md#two-internal-clocks) separately in each extraction. All parity claims compare original clocks. The alternate window affects the hydraulic speed bound and allocation arithmetic before a new arrival. A packet can still split the step that receives it. Neither run changes the exchange interval or day-prepared thermal state.
- **Standard** uses the pristine executable with the matching S deck. The U1 pin checks equal settings apart from the distributed selection and equal input files. Retain standard for context. The [experimental standard iteration](../u12/README.md) remains separate. The scratch adapter expects the distributed callback and sparse history. Only the unmodified binary runs standard.

The [runner](runs.py) starts Cedar 381 and 681, Blackwood 101, 161 and 561 and both 80 × 160 m planes on January 1, 1980. Cedar ends December 31, 2003 and Blackwood ends December 31, 2025. The plane in each basin has ID 1. Hold Cedar Kcb 0.80, Blackwood Kcb 0.95, Blackwood precipitation ×1.20, smoothed temperatures, hourly Harder–Pomeroy at zero offset, single-layer snow, 0.50 albedo and active frost. Retain the reference-specific differences above. Comparing the two paths directly would mix changes to processes, spacing, state history and implementation.

## What is verified

[verify.py](verify.py) checks unique case directories, successful exits, executable identities, input identity across distributed runs, calendars, ordered OFEs, fixed areas and all output hashes. The [D6 reduction](../d6/results.py) checks the distributed balances for surface, soil, surface links, lateral links and the whole hill against each driver's arithmetic bounds. Residuals are signed in m³. Worst retains the sign at maximum magnitude. Drift sums the signed residuals over the full history. The different ledgers overlap. Use the whole-hill value for overall closure. Standard lacks these distributed diagnostics.

The first comparison replays five fields and two planes under both distributed clocks. On the [21 trace dates](../u3/tape.rs) the adapter also calls the intact surface routine with exactly the live trial's entering state and soil replies. The second call checks every posted infiltration depth by bits, consumes no soil water and returns no flux to the simulation. It checks closing wave, attributed arrivals, direct departures, transit, partitions, wetting and mixing histories, sparse hydraulic steps, minute totals and event rows for equality. Counts in [consumers.csv](consumers.csv) include unretained advances under steps. Only retained steps have individual strip records. A fresh Blackwood 101 extraction repeats this test.

[recheck.py](recheck.py) independently reduces the archived U4 files in new directories. It reproduces the seven main profiles in all nine U4 result tables and rechecks their original outputs against D6 and their hourly postings against U3. Blackwood 101 and Cedar 381 also run again from 1980 using the clean U4 build (`again`). Check their files, recorded cell-hours and balance summaries against the original U4 histories. Long replays and patched builds are manual only.

The hourly pass file (HBP) uses one-based hours. Each day the writer divides accepted hourly depths by their daily sum and scales to the daily pass volume, stored in single precision. Dry bins are zero. Check daily sums against pass depth using the [existing precision allowance](../d6/results.py). At selected hours check direct depth × area plus return volume against total depth × area, allowing three binary64 rounding operations for the conversions and sum. Independently reconstruct normalized hourly totals from the accepted bins using two sums of 24 bins and 12 operations for conversions and scaling, times binary64 epsilon and daily depth. The [D6 journal](../u4/methods.md#accounting-by-hour) also accumulates individual direct packets. Normalized values never feed back into either wave.

## Reading the tables

- [Parity](parity.csv) counts matched files, calendar days and hourly bins including dry hours. [Resources](resources.csv) gives per-process user plus system CPU seconds, peak resident KiB and balance diagnostics. Archived D6 timings are historical. Compilation, postprocessing and the independent U3 replay are excluded. The adapted shipped run includes its selected-day control checks and tracing. The U4 build includes the interface journal. The processes ran concurrently with one model worker each.
- [Annual means](years.csv) use calendar 1982–2002 and 1982–2025. Fluxes are mm/yr, peak is the largest combined surface bin in mm/h. Full totals (mm) include the first two years and Cedar 2003. [Event budgets](events.csv) use mm and include the preceding day's reported soil water, daily fluxes and closing states. Opening stock excludes subsequent morning thermal preparation. Delivery adds direct plus returned surface water, lateral export and baseflow. Basal drainage feeds groundwater and is counted separately. These are selected reported quantities. The internal balance also covers canopy, surface and transit stores.
- [Timing changes](dates.csv) report first differences and extrema in hourly bins. Shared days have positive peaks in both histories. For each shifted peak, [timing.py](timing.py) independently decodes both HBP days. It calculates the gap between the two competing hourly volumes within each run and the [volume-weighted center](timing.csv) as the sum of bin depth times hour midpoint, divided by total depth. Its shift in seconds describes the binned distribution. It cannot resolve subhourly motion. [Peak shifts](shifts.csv) compare those days using the first maximum. [Wet days](wet_days.csv) records crossings of zero, without imposing a flow threshold. [Daily changes](changes.csv) retain first differences, signed extremes, both values, cumulative flux differences and evaluation means. All changes are fixed minus original. In [local traces](forcing.csv), terms use local cell depth in mm and locations matter only for changed values. [Toe records](toe.csv) use whole-hill area, with matching integrated data in [U4](../u4/hourly.csv).
- [Pilot](pilot.csv) limits Blackwood 581 to calendar 1980, changing only the length of the run in the prepared 300-column distributed deck. This is a leap year and warm-up throughout. It includes the January 13 flood. Compare pristine with extracted shipped, and paired D6 with its U4 extraction (`integrated`). Use the original clocks. Apply a Linux address-space cap of 16 GiB and CPU cap of 900 seconds per process. These are local resource limits chosen to allow the earlier high-memory case while bounding a failed run. Peak RSS is a different measurement from address space. The historical paused jobs remain untouched.

## Offline reproduction

Use the [project Python environment](../../../python.md), GNU time, prlimit, offline Cargo cache and pinned local archives. Run from the study checkout at the repository root with the U5 scripts available and assertions enabled. A later checkout must have identical shipped sources, dependencies and lock file. The archival paths in [runs.py](runs.py) and [verify_live.py](../u4/verify_live.py) must resolve. Keep the original reference archives read-only.

```sh
set -e
p=docs/work-packages/20261227_subsurface_hydrology
u="$p/u5"
work=$(mktemp -d /workdir/scratch/forest-u5.XXXXXXXX)
py=.venv/bin/python
"$py" -B "$p/u12/pin.py" "$work"
manifest="$PWD/$p/u4/builds.sha256"
(cd /workdir/scratch/forest-u4.Lykrl5B1 && sha256sum -c "$manifest")
cargo build --offline --locked --release -j 16
cp target/release/wepp-forest-rs "$work/reference"
"$py" -B "$u/ship_build.py" "$work"
"$py" -B "$u/runs.py" "$work" stock standard
"$py" -B "$u/runs.py" "$work" original fixed repeat
"$py" -B "$u/recheck.py" "$work"
"$py" -B "$u/runs.py" "$work" prior integrated again
"$py" -B "$u/verify.py" "$work"
"$py" -B "$u/timing.py" "$work"
for table in changes consumers dates events forcing parity pilot shifts timing toe wet_days years; do
    cmp "$work/tables/$table.csv" "$u/$table.csv"
done
```

The recorded directory was `/workdir/scratch/forest-u5.Sw27`. The actual batches overlapped. Each script waits for its subprocesses. Compare source and output identities separately from CPU, memory and location-dependent executable hashes. A separate preliminary pristine Cedar plane run also reproduced the same eleven files. It is excluded from the counts and resource tables.
