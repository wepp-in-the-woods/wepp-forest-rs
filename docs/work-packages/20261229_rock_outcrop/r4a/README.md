# R4a · Where clean water costs time and memory

29 December 2026 · [Interactive performance report](performance.html) · [R4 evidence](../r4/README.md) · [Plan](../performance.md) · [Campaign](../package.md)

**Recommend moving directly to the in-memory part of R4c.** Retain the ordinary clean return path. Keep HBP 3.0 and all validation. No model or format change was tested. The evidence supports a memory experiment. It gives little reason to expect that experiment alone to close the time gap.

## What changed at Cedar

A uses the historical soil assignments. D0 uses spatial soil assignment, the mineral proxy where required and intact rock under existing vegetation. Both retain the [R4 forcing, management and groundwater settings](../r4/README.md#experimental-design). The contrast includes more than the exposed area. We profiled 1980–2003 including initialization because all 24 years incur cost.

| Work across 864 hills | A | D0 |
| --- | ---: | ---: |
| Hill-days with a surface event | 1,316,535 | 2,899,807 |
| Confirmed zero export | 1,280,239 | 2,827,430 |
| Of these, positive new detachment | 27,371 | 44,512 |
| Of these zero-export events, positive deposition | 27,372 | 44,514 |
| Positive completed mass after wire rounding on zero-export events | 27,370 | 44,499 |
| Raw annual blocks, GB | 31.235 | 43.047 |
| Compressed annual blocks, GB | 3.042 | 3.667 |
| Complete HBP files, GB | 3.265 | 3.889 |

[Per-hill inventory](results/inventory.csv) · [Annual resident records and bytes](results/annual.csv)

The independent [reader scan](scan.rs) confirmed the earlier hourly screen. No event disagreed on the presence of export between five daily class concentrations, 24 hourly loads and all 144 × 5 interval masses. Tag a zero only when every value is exactly zero after successful parser validation. The count excludes dry and subsurface-only records.

The [completed ledger](../../../../src/continuous/erosion/timed.rs) recognizes deposition plus export and accounts for opening and closing mobile stocks. On 12 May 1984 on hill 10 and 8 May 1982 on hill 95, D0 deposited carried sediment with zero new detachment and zero export. The first day also had 23 return-only OFE-hours. The full-precision terminal ledger detects 15 more D0 zero-export days with positive deposition than the rounded pass. All 15 were below half the 10⁻⁹ kg scalar quantum. The [nine-decimal scalar encoding](../../../../src/continuous/hbp.rs) cannot establish whether any process ran.

## Keep the HBP 3.0 format

We independently reproduced the operator’s file-size analysis from all 20,736 annual blocks per case. For each hill, subtract the 24 compressed block lengths from the file length and divide that fixed overhead equally across the 24 years. The quantiles below use linear interpolation across those annual sizes. The compression ratio divides total raw payload bytes by total stored payload bytes, excluding overhead.

| KiB per hill-year | A | D0 |
| --- | ---: | ---: |
| Mean including overhead | 153.74 | 183.14 |
| Median | 87.69 | 123.86 |
| 90th percentile | 361.90 | 386.37 |
| 95th percentile | 414.23 | 436.90 |
| Maximum | 639.53 | 698.49 |
| Mean raw payload | 1,471.03 | 2,027.30 |
| Mean compressed payload | 143.27 | 172.67 |
| Compression ratio | 10.27× | 11.74× |

| OFEs | Hills | Mean A, KiB | Mean D0, KiB |
| ---: | ---: | ---: | ---: |
| 1 | 481 | 67.56 | 97.20 |
| 2 | 91 | 143.78 | 174.57 |
| 3 | 82 | 243.50 | 260.67 |
| 4 | 55 | 308.01 | 323.47 |
| 5 | 155 | 324.79 | 364.09 |

[Annual block lengths](results/blocks.csv.gz) · [Distribution by OFE count](results/sizes.csv) · [Calculation](sizes.py)

Surface event counts rise 120.3% while complete pass size rises 19.1%. At Cedar’s average bytes per hill-year, 1,000 hills × 46 years gives 6.74 GiB for A and 8.03 GiB for D0. This simple scaling retains Cedar’s mix of OFEs, events and per-year overhead. The incremental disk savings from a different encoding remain unmeasured. The operator chose to keep HBP 3.0 unchanged and focus on decoding and in-memory processing.

## The cost of transfer

We instrumented the seven [forest-to-rock transitions](../package.md#r1--full-cohort-and-terrain), including wet hill 790 and hills 149 and 793. We added 10 and 95 for carryover, 16 for no surface events, 198 for a matched unexposed hill, 1 for a single OFE, and 219, 410 and 411 for large increases in surface events. All 30 complete histories matched the original water, terminal and HBP files byte for byte.

| Sum across 15 selected hills per case | A | D0 |
| --- | ---: | ---: |
| Return without direct or incoming packets, OFE-hours | 284,289 | 917,739 |
| Quiet subset, OFE-hours | 246,790 | 289,413 |
| Return plus direct or incoming packets, OFE-hours | 846,378 | 2,037,661 |
| All returns at midnight, OFE-hours | 67,717 | 123,770 |
| Return-only sweep, s | 0.135 | 0.612 |
| Mixed return sweep, s | 169.27 | 334.62 |
| Other active sweep, s | 160.78 | 43.22 |
| Idle sweep, s | 0.55 | 0.45 |
| Daily sediment and reporting span including sweeps, s | 360.15 | 412.18 |
| State and pass packing including compression, s | 13.18 | 15.27 |
| Of which zlib compression, s | 3.42 | 4.15 |
| Final framing and checksums, s | 0.67 | 0.82 |
| Final pass writes, s | 0.087 | 0.114 |

[Instrumented processes](results/hills.csv) · [Breakdown by hill and daily outlet](results/cross.csv) · [Daily counts by hill and date](results/daily.csv.gz)

The [distributed sweep](../../../../src/continuous/erosion/timed/distributed.rs) already calls the erosion solve only for direct discharge or accepted inflow. A pure return joins the outgoing ledger at hour close. Even eliminating every return-only sweep would recover just 0.051% of the 1,202.43 summed D0 worker seconds measured here. The largest individual share was 0.49% on hill 411. This estimate covers the sweep call, including its ledger work. The caller still needs the closing water packet, interval accounting and downstream hydraulics.

Of the 334.62 s measured in D0 mixed sweeps, 232.42 s occurred on days that eventually exported water without sediment. Conversely, 6,974 of the 7,763 sediment-exporting hill-days had a return-only hour somewhere on the hill. Retrospective export and transfer eligibility answer different questions. The shift from other active to mixed hours also means the entire increase in the mixed category cannot be charged to the return operation. Leave flow partitioning and the mixed solve alone.

### Counter definitions

The [scratch patch](profile.patch) classifies each OFE-hour before the sweep. `with_direct` and `with_inlet` each have only that companion to a return. `with_both` has both. `direct_no_return` includes coincident inlet flow. `idle` has none. Within `return_only`, the first matching exclusion is opening mobile or pending mass or a queued next-day link (`stock`), retained hydraulic replay steps (`steps`), then rain, excess or direct water in the minute series (`forcing`). The remaining `quiet` count screens potential opportunities conservatively. The screen does not prove that all hydraulic work can be skipped. `opening` and `closing` count OFEs with positive sediment stocks at daily boundaries. `queued` counts next-day links including clean water. `midnight` includes mixed returns and overlaps the other categories.

Timers use elapsed nanoseconds summed across workers. The daily span starts at timed chain setup and ends before preparing state output. Packing includes the experimental terminal ledger write. The zlib clock excludes CRC. Timer overhead, preemption and R2 diagnostics affect the sums, especially short calls. Never add a child timer to its parent. These selected hills emphasize wet and rocky cases and cannot estimate basin time by extrapolation.

## What occupies the pass store

The [reader](../../../../src/pass_store.rs) retains a decoded year. On this build the logical allocation is 72 bytes per day plus 7,288 per surface event. That comprises 280 bytes of event state, 96 bytes of hourly water and 6,912 bytes of intervals. Each interval holds water and five sediment masses in binary64. A zero-export event therefore carries 5,760 bytes of zero interval masses.

| Peak decoded year | A · 1995 | D0 · 1984 |
| --- | ---: | ---: |
| Resident surface events | 74,109 | 144,180 |
| Of which zero export | 70,505 | 140,842 |
| Day and event payload, MiB | 536.7 | 1,023.8 |
| Zero interval class values, MiB | 387.3 | 773.7 |

This arithmetic excludes allocator metadata, temporary decoding, stored blocks and network state. Subtracting just those arrays from each year separately leaves a maximum of 149.4 MiB for A and 257.7 MiB for D0, both in 1995. These are layout estimates. No compact implementation or measured RSS savings exist yet. For comparison the [R4 paired runs](../r4/results/network_cost.csv) peaked at 816 and 1,380 MiB.

| Single diagnostic scan, summed worker seconds | A | D0 |
| --- | ---: | ---: |
| Read local files | 1.36 | 1.69 |
| Parse, inflate, verify and validate | 115.90 | 165.75 |
| Convert and allocate retained records | 2.50 | 5.32 |
| Release converted records | 0.26 | 0.55 |

[Reader timings](results/scan.csv) · [Scan and conversion harness](build_scan.sh)

The scanner times one complete initial scan per file, excluding its callback. The callback classifies all events and separately times the original `convert` on each year and destruction of the resulting vector. Conversion includes class reductions and freeing transient events. The six workers overlap. This diagnostic does not include the subsequent 23 annual decodes. The actual GW8 router first checks all years, keeps year one, then reads and decodes years two through 24 again. From the block directory, that schedule requests 20,736 logical file or block reads and 6.198 GB for A or 7.416 GB for D0. These figures exclude other process reads. They describe the historical annual mode on local storage. They do not measure NFS traffic or the later [opt-in read-ahead](../../../requirements/hbp-read-ahead.md).

## Full watershed profiles

The frozen GW8 executable processed every original recharge receipt and all 371 reaches, ten routing threads on CPUs 16–25, 4,096 MiB configured, annual reads. Both output trees including restart and sediment products reproduced the [R4 digests](../r4/results/network_cost.csv) exactly.

| One profile each | A | D0 |
| --- | ---: | ---: |
| Wall time, s | 205.05 | 216.69 |
| User + system CPU, s | 1,574.49 | 1,681.52 |
| Peak RSS, MiB | 823.6 | 1,374.7 |
| Process logical reads, GB | 6.223 | 7.441 |
| Process read calls | 21,682 | 21,682 |
| Physical read bytes charged by Linux | 0 | 0 |
| HBP parser, estimated user CPU s | 49.9 | 86.7 |
| Pass store, estimated user CPU s | 2.4 | 4.6 |
| Channel routines, estimated user CPU s | 564.8 | 570.6 |

[Process measurements](results/network.csv) · [All sample groups](results/samples.csv) · [Functions with at least 0.1% of samples](results/symbols.csv)

The local cache served the reads. The increase in logical bytes nearly matches the difference predicted by the annual schedule. Using the last live process counters at 50 ms polling resolution can miss final calls. Sizes and digests of the published outputs are measured separately.

The [sampler](route.py) uses Linux perf user CPU clock at 197 Hz. [Attribution](samples.py) filters by router process name and groups the sampled instruction's symbol, then multiplies its fraction by user CPU time. These are exclusive estimates. They cannot assign shared math, memory copying, allocation, hash or inflation costs to their callers. The HBP parser alone accounts for about 36.8 of the extra 103.0 user CPU seconds. Conversion after validation touches a much smaller part of the calculation. Optimizing the retained layout can help peak memory while leaving substantial parsing cost.

Use the [five R4 timing pairs](../r4/results/pairs.csv) for the 8.63% median routing penalty. Neither this single profile pair nor the instrumented worker sums replace those measurements. The proposed 5% ceiling still applies separately to hills and routing.

## Separate timing without R4a probes

The [original R4 hill solver](../r4/results/router.sha256) ran the same 15 hills concurrently, one worker per physical core on CPUs 2–16. We completed A before starting D0, with the same hill-to-core mapping and no concurrent route. This removes the R4a probes and retains the R2 water and terminal diagnostics. All 30 histories matched their respective archives.

| One matched batch | A | D0 |
| --- | ---: | ---: |
| Batch wall, s | 126.26 | 130.76 |
| Sum of worker CPU, s | 742.95 | 896.77 |
| Largest worker RSS, MiB | 44.45 | 55.96 |
| Hill 790 wall, s | 126.24 | 125.28 |
| Hill 790 CPU, s | 125.97 | 125.14 |
| Hill 790 RSS, MiB | 44.45 | 45.75 |

[Individual unprobed runs](results/baseline.csv) · [Timing driver](baseline.py)

The longest worker determines when the batch finishes. Check the sum of CPU seconds too. A single selected batch does not estimate a watershed-wide ratio or establish a speed improvement. The [original 864-hill comparison](../r4/results/cost.csv) remains subject to contention. Recheck the complete workload with alternating isolated runs at R4d before any adoption decision.

## Decision for review

1. Defer R4b. Keep the ordinary return handling and the full mixed-flow solve. No change to runon, sediment physics or cover.
2. Try only the R4c in-memory representation first. Preserve all water samples and class semantics, validate before compaction and avoid dense re-expansion at each reach. Check peak RSS, transient memory, stored-year planning, read-ahead off and on, both outputs and restart compatibility on supported controls.
3. Keep the writer and HBP 3.0 unchanged. Compression occupied 4.15 s of the D0 worker sample. No evidence here establishes that a new event kind pays for coordinating readers. If routing still exceeds budget after the memory experiment, profile repeated parsing and validation separately within the current format. Keep all integrity checks.
4. Retain the separate hill cost gate. The reader cannot recover hillslope CPU time. Mixed-flow work is worth examining if that gate still fails. The timing evidence gives no physical basis for skipping mixed hours or revising the rill and interrill split.

## Reproduction

The [R4 archive](../r4/README.md#reproduction) supplies the paired passes, fraction sidecars, hill decks, router and expected digests. The original GW8 router is `831319f3` and the R2 hill build is `babcf255` plus [solver.patch](../r2/solver.patch). The store conversion and recharge parser are identical between these revisions. The profiling patch applies only on top of that R2 scratch build. Neither the old fractional snapshots nor these profiles authorize fractional restarts.

For the offline audit use the [project Python environment](../../../python.md) with the analysis group. The published reductions and full R4 handoff digests suffice. From the repository root run

```sh
set -eu
D=docs/work-packages/20261229_rock_outcrop/r4a
PY=$PWD/.venv/bin/python
export OPENBLAS_NUM_THREADS=1
S=$(mktemp -d /workdir/scratch/cedar-r4a.XXXXXXXX)
(cd "$D/../r4" && sha256sum --quiet -c evidence.sha256 && cd results && sha256sum --quiet -c outputs.sha256)
(cd "$D" && sha256sum --quiet -c evidence.sha256)
"$PY" -B "$D/check.py" "$D/results"
"$PY" -B "$D/report.py" "$D/results" "$S/performance.html"
cmp "$D/performance.html" "$S/performance.html"
```

For the manual model replay use the original paths below or a verified copy of the R4 bundle. The verification script checks the exact archived executable hashes. A new binary built at a different path can have a different hash. Keep regenerated evidence separate. Use fresh writable output directories, the listed CPU topology or remap the affinity masks explicitly, GNU time and a Linux host with access to user-space perf samples. Keep model replays out of CI.

```sh
X=/workdir/scratch/cedar-r4.VOLm1xJg
I=/workdir/scratch/forest-gw8.cUfVUdSA
C=/wc1/runs/wa/warming-championship
B=$I/final/pair/wepp_forest_rs_261228
"$PY" -B "$D/freeze.py" "$X" "$I" "$C"
mkdir "$S/probe" "$S/full"
git archive babcf255 Cargo.toml Cargo.lock src third_party examples | tar -x -C "$S/probe"
patch -s -d "$S/probe" -p1 < "$D/../r2/solver.patch"
patch -s -d "$S/probe" -p1 < "$D/profile.patch"
(cd "$S/probe" && cargo build --release --locked -j 6)
bash "$D/build_scan.sh" "$S"
taskset -c 12-15,36-39 "$S/scan" "$X" "$S" 6 > "$S/scan.log"
"$PY" -B "$D/hills.py" "$X" "$S"
"$PY" -B "$D/reduce_a.py" "$X" "$S" "$S/results" inventory hills
"$PY" -B "$D/sizes.py" "$S/results"
"$PY" -B "$D/route.py" "$X" "$B" "$S/full"
"$PY" -B "$D/samples.py" "$S/full" "$S/results"
"$PY" -B "$D/baseline.py" "$X" "$S"
"$PY" -B "$D/check.py" "$S/results"
for name in inventory.csv daily.csv.gz blocks.csv.gz sizes.csv; do cmp "$D/results/$name" "$S/results/$name"; done
"$PY" -B "$D/report.py" "$S/results" "$S/replay.html"
```

Run [browser.py](browser.py) with the Chromium executable, standalone report path and built Pages URL as positional arguments. It uses Playwright and checks keyboard and chart interaction, filtering, navigation, narrow and wide viewports, offline use and CSV fidelity. Use the [viewer instructions](../../20261223_pages_viewer/package.md#local-verification) for local publication.

### Timing and data limits

This host has two Intel Xeon E5-2697 v2 sockets, 24 physical cores and 48 logical CPUs. The study used Rust 1.92.0 release, Python 3.12.3, NumPy 2.5.5, pandas 3.1.2, Linux perf 6.8.12 and local scratch storage. The R4a hill probe used up to 16 workers on CPUs 2–11 and 26–35. The scan and instrumented hill diagnostics overlapped on disjoint cores. An initial D0 monitoring wrapper could not read process counters after exit. Its scientific output matched, but it was excluded from timing and both profiles were collected with live monitoring. The commands above serialize all steps for convenience.

[freeze.py](freeze.py) verifies the original arm identities, controls, soils, fractions, recharge receipts and all 1,728 hill pass, terminal and water histories. [reduce_a.py](reduce_a.py) joins probe rows by hill and calendar day and verifies the rebuilt hashes. [check.py](check.py) checks the full day count, mutually exclusive hour counts, stock continuity, both carryover examples, event tags and output digests. The compressed daily CSV contains counts and boolean outcomes, with no floating timing data. Timings, RSS, symbol samples and binary hashes depend on host and build. Keep those separate from deterministic checks.

[Archived build identities](../r4/results/router.sha256) · [Profile build hashes](results/builds.sha256) · [Local evidence manifest](evidence.sha256)
