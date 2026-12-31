# R4c · Compact zero-export events in the watershed reader

29 December 2026 · [Interactive comparison](reader.html) · [R4a profile](../r4a/performance.html) · [Performance plan](../performance.md) · [Campaign](../package.md)

**Carry the compact reader into R4d for its memory benefit.** Keep HBP 3.0 and annual reads as the default. The experiment preserves all water and sediment results. It leaves the dominant decoding work in place. A single run per setting cannot establish a throughput gain or qualify the R4 runtime budget.

## What ran

We replayed the [R4 Cedar Map histories](../r4/README.md#experimental-design) from 1980 through 2003, including initialization. A uses historical soils. D0 uses spatial assignments, a mineral proxy where needed and fractional intact rock under the existing vegetation. The study compares readers **within** each case. The soil contrast contains several changes.

The archived hills came from Forest-RS `babcf255` with the [R2 patch](../r2/solver.patch). The original R4 watershed reference was GW8 `831319f3`. Both experimental watershed executables use `e6593dd4`, which includes optional compressed read-ahead. The only candidate change is the [scratch patch](candidate.patch). We reused all 1,728 hill passes and both recharge receipts. No hillslope runs, recalibration, producer changes or new format were needed.

## How the reader works

[HBP 3.0](../../../requirements/hbp-recharge.md) still requires the full event. The existing parser checks framing, schema, calendar, states, CRCs, finite nonnegative amounts, consistency across time scales and mass closure. The first scan validates the entire generation. Every subsequent decode checks the block digest, including a cache hit. The reader uses the same compactness predicate for the memory estimate and the retained record.

1. Check all five daily concentrations, 24 hourly masses and 720 ten-minute class masses for exact zero. Any positive field keeps the event dense. This decision never comes from a rounded sum or absence of a record.
2. For zero export, keep duration, concentration time, peak, hourly water at the original routing precision and all 144 binary64 water volumes. Keep the pass totals, gross detachment and deposition, lateral and tile contributions and full-precision bottom recharge. Skip the redundant conversion sums and dense copy. Each interval supplies five zero masses on demand. A dry date remains distinct.
3. Feed the same pulses to MC4 and R3, including every clean pulse. Water can still mobilize channel sediment. Only the local particulate source has no classes to supply. Keep year boundaries, read-ahead and retry behavior.

### Decoded memory

On this x86-64 release build each day occupies 72 bytes. An ordinary event adds 7,288 bytes in the original store. In the candidate a dense event adds 7,296 bytes and a compact event adds 1,440. The latter includes 288 bytes of state with hourly water inline and 1,152 bytes for interval water. The eight-byte increase in the common event allocation also affects the scratch 2.x admission estimate. Near a batch limit that could change a historical read plan. Preserve the existing 2.x footprint or explicitly test that boundary before shipping.

| Across 864 hills | A | D0 |
| --- | ---: | ---: |
| Surface events | 1,316,535 | 2,899,807 |
| Compact events | 1,280,239 | 2,827,430 |
| Largest decoded year, original | 536.7 MiB (1995) | 1,023.8 MiB (1984) |
| Largest decoded year, compact | 143.6 MiB (1995) | 246.6 MiB (1995) |
| Largest transient parser rows for one hill-year | 2.54 MiB | 2.51 MiB |
| Largest raw block plus parser rows for the same hill-year | 7.11 MiB | 7.04 MiB |

The peak moves in D0 because a dense event costs about five times as much as a compact event. In 1984 only 3,338 of 144,180 events remained dense. In 1995 that count was 5,973 of 139,475. The candidate held 238.4 MiB in 1984.

[Annual records and timings](results/annual.csv) · [Admission estimates](results/admission.csv)

The planner charges the daily allocation and the selected event payloads. A decoder still builds a full hill-year of 40-byte parser rows and 7,432-byte events. The transient columns count logical payload bytes. They exclude extra vector capacity, compressed inputs, inflater workspace, indexes and allocator overhead. Parallel decoders can overlap. Process RSS also includes routing state and reporting.

### Measured watershed costs

| Case | Read policy | Reader | HBP opens | Wall s | CPU s | Peak RSS MiB |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| A | Annual | Original | 20,736 | 200.39 | 1549.45 | 814.5 |
| A | Annual | Compact | 20,736 | 197.04 | 1534.06 | 539.8 |
| A | Read-ahead | Original | 864 | 212.34 | 1583.95 | 3,621.5 |
| A | Read-ahead | Compact | 864 | 204.46 | 1545.60 | 3,347.5 |
| D0 | Annual | Original | 20,736 | 213.52 | 1668.52 | 1,354.8 |
| D0 | Annual | Compact | 20,736 | 207.68 | 1641.88 | 641.8 |
| D0 | Read-ahead | Original | 1,728 | 220.44 | 1677.88 | 4,672.7 |
| D0 | Read-ahead | Compact | 864 | 213.25 | 1647.05 | 4,030.7 |

With annual reads, peak RSS fell 33.7% in A and 52.6% in D0. With read-ahead it fell 7.6% and 13.7%. The compressed cache takes most of the memory in that mode. D0 opened each file once instead of twice. Elapsed time fell in all four comparisons, by 1.7–3.7%. These single measurements overlap other work and do not settle the 2% routing target or the 5% ceiling relative to historical A.

[Raw route records and hashes](results/routes.csv) · [Timing and verification script](routes.py)

The [read-ahead policy](../../../requirements/hbp-read-ahead.md) reserves the largest decoded year in a batch plus its compressed ranges. The initial scan supplies year one without retaining that block. At 4,096 MiB the original D0 plan covers 21 years, then three. The compact plan admits all 24 at once. A admits the full history either way. Smaller target comparisons in the viewer are calculations from actual block lengths, with no timing claims. At 1,024 MiB the original D0 annual plan fits by less than 0.2 MiB, but read-ahead cannot admit every year. The compact read-ahead plan needs five batches there.

### Reader time

| Phase, summed worker seconds | A | D0 |
| --- | ---: | ---: |
| Full initial validation, 24 years | 85.42 | 123.03 |
| Subsequent digest, inflate and decode, 23 years | 77.33 | 110.67 |
| Candidate size calculation in the scan | 0.90 | 2.07 |
| Original conversion | 2.13 | 4.48 |
| Compact conversion | 1.62 | 3.44 |

The [probe](probe.rs) uses the actual reader types and conversion functions [extracted from both builds](build_probe.sh). It reads each file once into memory. The initial timer excludes the callback. The annual timer starts at the compressed slice and excludes file I/O. The common scan and decode timings apply to both implementations. They exclude the router's whole-file digest and associated work outside the parser. The first annual row holds the entire scan duration. Later rows hold the individual decodes.

For each retained hill-year the probe duplicates the validated input outside the conversion timers, alternates conversion order by hill and year and verifies the results. Each timing includes consumption of parser rows and allocation of the new records. The duplicate used to check the planner after decode is recorded as `repeat_plan_ns` and excluded from the estimates. These are sums of worker elapsed times. They cannot be added to process CPU or elapsed time. Size classification alone took longer than the conversion savings. The original event-count pass also takes time and was not isolated. No production speedup follows from the conversion comparison.

## Why R3 still runs

On 8 December 1985, 631 hills in D0 supplied surface water and all 864 delivered zero sediment. The channel network remobilized 25.01 kg from its beds and delivered 34.11 kg at the gauge. In D0, 3,196 such days carried 1.93 t past the gauge. In A, 4,196 days carried 14.86 t. The days differ between scenarios. These simulated totals demonstrate the risk of skipping channel routing on clean-input days. Remobilization is a gross exchange across reaches, potentially counting the same mass repeatedly. Gauge load also reflects fresh substrate and material in transit. These numbers cannot identify the source of the outlet load.

The [daily check](clean_days.py) joins R4a pass event tags to archived channel and gauge products. It verifies the event and export masks against each original terminal ledger after applying the existing half-quantum test only to surface volume. For instance, A hill 157 had an unrounded surface volume of 2.83 × 10⁻¹⁰ m³ below the HBP scalar resolution. The comparison covers serialized events. No cutoff applies to sediment on an event. The [annual table](results/clean_days.csv) reports the subset totals and the date of largest gauge load within that subset, with concurrent bed exchange and number of flowing hills.

## Verification

- The [reduction](reduce.py) matched the R4a inventory and block lengths for all 41,472 hill-years. The probe checked 15,147,648 pairs of daily records, including dry dates, every water sample, all five classes at every interval, sediment weights, gross exchange, timing, lateral delivery and bottom drainage. All interval water samples matched bit for bit.
- The [carryover check](results/carryover.csv) reproduces the two D0 days with opening sediment, zero new detachment, deposition and no export. The HBP gross field represents completed mass. It retained 123 µg on hill 10 on 12 May 1984 and 435 µg on hill 95 on 8 May 1982. Across D0, 44,512 zero-export days had new detachment, 44,514 had positive completed mass and 44,499 had positive gross mass at the pass's 1 µg resolution. The [R4a counts](../r4a/results/inventory.csv) distinguish these quantities.
- Each reader produced identical output trees and diagnostics with annual and buffered reads. For each of eight routes, the [GW8 verifier](../../20261228_groundwater/read_ahead/verify.py) compared 20 ordinary files byte for byte against R4, including discharge, groundwater, sediment and class reports. It verified 24 checkpoint pairs and their hashes per history, allowing only executable identity and dependent hashes to differ. The diagnostics include channel bed and suspended stocks by class and source.
- Both supported fork and pending-spill controls resumed across read policies and worker counts. These controls exercise the restart contract. The historical rock sidecars remain suitable only for flux replay.
- All 102 routine release binary tests passed. The separately invoked GW3 consumer test passed the historical, invalid and valid fixtures and network cases. The scratch tests cover a last-interval pulse, gross exchange and the smallest positive binary64 mass for each class. Invalid inputs still fail at the parser. Changed blocks, retries, leap days, clock boundaries and confluences remain covered.

## Replay

From the repository root, use the [project Python](../../../python.md). The report and inventory checks need only the committed tables.

```sh
set -eu
D=docs/work-packages/20261229_rock_outcrop/r4c
PY=$PWD/.venv/bin/python
T=$(mktemp -d /workdir/scratch/cedar-r4c.XXXXXXXX)
(cd "$D" && sha256sum --quiet -c evidence.sha256)
(cd "$D/../r4a" && sha256sum --quiet -c evidence.sha256)
(cd "$D/../r4" && sha256sum --quiet -c evidence.sha256 && cd results && sha256sum --quiet -c outputs.sha256)
"$PY" -B "$D/check.py" "$D/results"
"$PY" -B "$D/report.py" "$D/results" "$T/reader.html"
cmp "$D/reader.html" "$T/reader.html"
```

For the manual network experiment supply the [R4 archive](../r4/README.md#reproduction) and [restart controls](../../20261228_groundwater/read_ahead/README.md). The channel check uses the analysis environment and the [R4a scan tags](../r4a/README.md#reproduction). The scratch locations below identify this replay. Keep other processes out of the two monitored network pass directories. The scripts require Linux inotify, GNU time and the indicated CPU sets. Preserve the initial source tree for the separate probe.

```sh
X=/workdir/scratch/cedar-r4.VOLm1xJg
I=/workdir/scratch/forest-gw8.cUfVUdSA
C=/wc1/runs/wa/warming-championship
F=/workdir/scratch/forest-gw7a.o4mpt5ef/checks
S=/workdir/scratch/cedar-r4a.BcLc4Ol5
"$PY" -B "$D/../r4a/freeze.py" "$X" "$I" "$C"
mkdir "$T/srcbase" "$T/results" "$T/A" "$T/D0"
git archive e6593dd4 Cargo.toml Cargo.lock src third_party examples | tar -x -C "$T/srcbase"
cp -r "$T/srcbase/src" "$T/before"
for dir in tests diagnostics docs; do ln -s "$PWD/$dir" "$T/srcbase/$dir"; done
(cd "$T/srcbase" && cargo build --locked --release)
cp "$T/srcbase/target/release/wepp-forest-rs" "$T/base"
patch -s -d "$T/srcbase" -p1 < "$D/candidate.patch"
(cd "$T/srcbase" && cargo build --locked --release &&
 cargo test --locked --release --bin wepp-forest-rs &&
 cargo test --locked --release --bin wepp-forest-rs gw3_consumers -- --ignored)
cp "$T/srcbase/target/release/wepp-forest-rs" "$T/compact"
"$PY" -B "$D/routes.py" "$F" "$T" restart
bash "$D/build_probe.sh" "$T"
taskset -c 0,1,22,23 "$T/probe" "$X" "$T" 4
"$T/probe" "$X" "$T" carryover
"$PY" -B "$D/reduce.py" "$T"
"$PY" -B "$D/clean_days.py" "$X" "$S" "$T"
for step in base compact verify; do "$PY" -B "$D/routes.py" "$X" "$T" "$step"; done
"$PY" -B "$D/check.py" "$T/results"
"$PY" -B "$D/report.py" "$T/results" "$T/replay.html"
```

[Browser checks](browser.py) take the Chromium executable, offline HTML file and built Pages URL in that order. See [local publication](../../20261223_pages_viewer/package.md#local-verification). The test covers both cases, chart navigation, the planner, file opens, all five CSV downloads and live links on desktop and mobile.

### Limits and decision

The screen used Linux, two Xeon E5-2697 v2 sockets, Rust 1.92.0 release, ten routing threads per case and local storage. A used CPUs 2–11 and D0 used 12–21 concurrently. Each pair kept the same CPUs. A ran annual first on the original build, D0 ran read-ahead first. The compact build reversed each order. The standalone probe on CPUs 0, 1, 22 and 23 overlapped part of the original runs. Compilation and other checks also overlapped. The commands above separate the diagnostics for easier reproduction. No NFS timing or cold-cache claim follows. Build hashes and timings may vary.

The D0 hill batch and routing increases in [R4](../r4/README.md) remain separate concerns. This reader cannot reduce hill generation time. Keep R4b deferred. Use [R4d](../performance.md#r4d--decide-what-to-retain) for the isolated paired timing decision, D1 checks and a separate comparison of optimized D0 against the original A baseline. Preserve annual mode for memory-sensitive workers. Read-ahead remains useful where opening files is expensive. No change to compression, validation, HBP version, deployment or production code is proposed here.
