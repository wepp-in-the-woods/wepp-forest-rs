# Long hillslope batches on Forest

**Verified locally, 18 December 2026.**
[Reproduction](methods.md) · [Supervisor contract](../../run-files/v1/batch.md)
· [Ordered writer](../../../src/continuous/parquet/batch.rs)

The native batch now simulates later hills through successive full buffers
while retaining a single numeric-order Parquet stream. The unmodified
opaque-fleet / disturbed9002 run fell from **885.86 s to 100.36 s** at
16 workers, including publication. The other candidate execution took
97.36 s. All 169 paths and SHA-256 digests matched. These are fresh
measurements from Forest, unrelated to the downstream pass comparison
in job `1a7636c8-6333-4ed3-abcb-d1a824b5c053`.

## Through publication on /wc1

Quiet runs, including input reads, simulation, encoding, consolidation,
closing, hashing, publication and process exit. [All trials](measurements.csv)
include binary labels, worker count, allocation, load, samples and
inventory digests. Wall and CPU are in seconds. Cores = (user + system) /
wall. Rates count real hill-days. Peak RSS uses MiB. Spill is the largest
observed sum of extra staging files in decimal MB, sampled about once
per second. The staged products themselves become the published files.

| Hills × years | Binary | Workers | Wall | User | System | Cores | Days/s | RSS | Spill |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 159 × 100 | Parent | 1 | 976.12 | 963.55 | 3.21 | 0.99 | 5,949 | 132.5 | 0 |
| 159 × 100 | Candidate | 1 | 972.95 | 959.96 | 3.11 | 0.99 | 5,969 | 131.8 | 0 |
| 159 × 100 | Parent | 16 | 885.86 | 966.47 | 6.52 | 1.10 | 6,556 | 905.3 | 0 |
| 159 × 100 | Candidate | 16 | 100.36 | 981.78 | 6.34 | 9.85 | 57,865 | 778.1 | 87.10 |
| 17 × 1,000 | Parent | 16 | 1,183.77 | 1,172.09 | 10.83 | 1.00 | 5,245 | 2,248.2 | 0 |
| 17 × 1,000 | Candidate | 1 | 1,184.75 | 1,175.16 | 5.40 | 1.00 | 5,241 | 338.2 | 0 |
| 17 × 1,000 | Candidate | 16 | 204.72 | 1,221.78 | 11.26 | 6.02 | 30,329 | 2,510.3 | 923.99 |

Full-deck speedup was **8.83× over the parallel parent** and **9.69×
over candidate serial**. The new path used 1.6% more CPU-seconds than
the parallel parent. Both published 1,929,083,774 bytes. The original
parent serial control on CPU 16 took 971.72 s. The table uses the paired
serial allocation. The two quiet full candidate times
differed by 3.1%. The first execution took 97.36 s. Its cumulative child resource counters
included the preceding run, exceeding the 16-CPU mask. Those cells are
blank in the CSV. The repeat uses per-PID wait4. Other earlier captures
were checked against /proc CPU ticks. Output hashing and all comparisons
ran outside the timers.

The millennium batch published 2,075,498,258 bytes. Parallel speedup was
**5.78× over the parallel parent** and **5.79× over candidate serial**.
Observed RSS increased by 262 MiB over the parallel parent as more pass
histories were active together. To isolate the existing memory cost,
candidate hill 1 alone, one worker, used 63,856 KiB at 100 years and
250,576 KiB at 1,000. Omitting its pass gave 54,788 and 165,976 KiB
with unchanged interchange. None of these serial runs spilled. Forcing
and encoder memory still grow with the simulation.

### Sustained progress

The separately timestamped millennium probe reversed controls. The table
uses the first hill 1 update reaching each milestone. Rates divide all
reported real hill-days by elapsed seconds since launch, including startup.
Counters advance in steps of 128 days so other hills can be further along.

| Hill 1 milestone | Wall s | Least advanced of hills 2–16 | Total reported days | Cumulative days/s | RSS KiB | Spill MB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 16,384 | 4.62 | 13,056 | 325,248 | 70,348 | 1,982,308 | 39.1 |
| 100,000 | 21.61 | 85,248 | 1,753,344 | 81,126 | 2,235,652 | 271.3 |
| 200,000 | 41.73 | 167,552 | 3,466,496 | 83,062 | 2,503,080 | 549.9 |
| 300,000 | 61.37 | 249,472 | 4,939,112 | 80,477 | 2,292,672 | 786.9 |
| 350,000 | 71.08 | 295,808 | 5,501,660 | 77,401 | 2,146,988 | 875.9 |

RSS and spill use the nearest periodic sample. At 74.66 s all later hills had reached at least day 312,576. Hill 17
started immediately after hill 1's terminal. That final reassignment
leaves a single long history once its peers finish. The tail and slow
early IDs still constrain throughput. Shared load also matters. The
quiet trial overlapped more CPU work. Use the quiet end-to-end comparison
for the speedup. The probe finished in 161.27 s. At 100.24 s spill
had fallen to 268.8 MB and by 125.05 s it was zero. At 150.22 s RSS was
1,276,476 KiB with one remaining worker. Allocator retention and the
shared writer contribute to process RSS after simulation buffers drop.

### Repeatability and skew

Elapsed seconds for the same first 16 hills, with fresh copies each time.
The first parent sweep ran in ascending worker order. For each worker
count the subsequent order was candidate, parent, candidate. The two
serial repeats ran separately from the other counts. The slowest
eight-worker parent trial averaged 0.91 cores during competing work.
The gain persists against the faster parent for each parallel count.

| Workers | Parent A | Candidate A | Parent B | Candidate B |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 109.26 | 109.79 | 118.57 | 113.66 |
| 4 | 99.63 | 32.77 | 96.35 | 32.88 |
| 8 | 124.87 | 17.43 | 100.36 | 17.32 |
| 16 | 99.74 | 12.74 | 108.75 | 13.91 |

At 16 workers, seven-year parent times were 1.070 and 1.015 s against
0.973 and 1.042 s. With 100 years on hill 1 and seven on the rest,
parent took 7.73 and 7.51 s, candidate 7.83 and 7.43 s. Reversed repeats
changed the sign of the small differences. Neither control required a
later full buffer. There is little scope for gain while waiting solely
for the one long hill.

## Why the workers stopped

In 1.2.1 every producer acquired its hill's ticket at the first full buffer
and the owner retained priority until retirement. Each real day here emits
at least WAT, SOIL, PASS and PEAK. A 16,384-observation window fills by
day 4,096. The physical simulation cannot progress through a blocking sink.
A seven-year control can fit in that first window.

In the original 16-hill progress probe, 14 later IDs had reported day
3,840 and one had reported 3,968 when hill 1 finished day 36,524.
At second two of the full run, 16 threads including the joining thread
were in futex waits and one was runnable. The progress run took 98.09 s,
close to the quiet 99.74 s. On the candidate, the slowest later hill had
reported 29,952 and seven had reached 36,524 at hill 1's terminal. This
reversed-control run finished in 13.35 s with identical products.

## Resource bounds

- Sorted dispatch, fixed scoped workers, no helper thread in the model.
  The current owner feeds the same typed tables directly. A later full
  buffer tries the writer without waiting. If unavailable it writes a
  [private binary stream](../../../src/continuous/parquet/batch/spill.rs)
  in the dataset's disposable spill subdirectory. A short history waits
  at its last flush with no spill. One worker always owns the next ticket.
- As soon as an owner's next flush obtains the writer, it decodes pending
  windows in order straight into the original tables, then drains the
  current buffer. Even an empty final flush drains a pending prefix.
  Original 4,096-row Arrow batches and 16,384-row Parquet groups span
  hills exactly as before. No second dataset or final merge. Static event
  and chemistry labels are represented by enums and projected to their
  original strings. Binary encoding retains floating-point bits, optional
  values and dynamic WQ measures. Snappy frames check corruption and the
  expected window count detects premature EOF.
- Each delayed producer owns at most one extra file, opened once for a
  backlog and rewound on the same handle. Six daily rows × 366 days ×
  1,000 years plus 1,001 annual rows and five particle classes allow 135
  windows, rounded up. The cap is 2,211,840 staged observations per
  worker. For W workers the file payload is bounded by W × 135 × the
  encoded size of one maximum-width window including frame overhead.
  WQ width depends on the selected union. At the cap a wider or longer
  history must wait for its turn. The bound is independent of the number
  of controls. The cap limits only the storage used for lookahead.
- Each worker still holds at most one typed window. The base observation
  shrank from 232 to 216 bytes on this target, or 3.375 MiB per full
  window before dynamic WQ values. Codec buffers have fixed sizes and
  replay decodes one row at a time. Other costs include the existing
  16 MiB stack reservation, forcing history, compressed annual pass
  blocks, pass directory, assembled HBP and shared Arrow writers.
  Staged final products grow with selection size. Hard links share data.
- A slow low ID can still delay retirement, reassignment and consolidation.
  No completed hills accumulate in a queue. The next ticket is always
  assigned to a running worker. Independent failures drop their private
  spill, retire in order and allow remaining work. Shared writer or spill
  failure sets batch cancellation. Waiters check it on notification or
  the existing 100 ms poll, producers check between days and replay checks
  between windows. A blocking syscall can delay exit. Publication ignores
  the spill directory and retains the existing rollback and commit point.

## Phase measurements

On hills 1–16 the instrumented parent accumulated 821.02 worker-seconds
in acquire. Its 109.77 s wall time includes simultaneous waits. The
instrumented candidate recorded 45.32 and 24.63 worker-seconds there.
Each trial used 16 workers. These durations overlap and cannot be added
to process CPU or elapsed time.

| Scratch variant | Wall s | Spill peak MB | Spill writes s | Consolidation estimate s | Close / bind / publish s |
| --- | ---: | ---: | ---: | ---: | --- |
| Parent | 109.77 | 0 | 0 | 3.18 | 0.114 / 0.572 / 0.016 |
| Snappy | 14.15 | 78.55 | 1.15 | 3.04 | 0.107 / 0.578 / 0.017 |
| Plain | 13.01 | 279.92 | 0.77 | 2.89 | 0.156 / 0.569 / 0.020 |
| Plain | 13.16 | 257.71 | 0.75 | 2.86 | 0.107 / 0.560 / 0.010 |
| Snappy | 11.58 | 83.24 | 1.10 | 2.93 | 0.086 / 0.547 / 0.021 |

The smaller spill reduced storage demand at comparable elapsed time.
Candidate HBP append took 10.41–10.89 worker-seconds, finish 0.68–0.69 s
including 0.06 s writing. The parent used 10.70 and 0.67 s respectively.
See the [counter definitions](methods.md#measurements). These probes
attribute time separately from the uninstrumented performance trials.

The reversed full-deck probe took 86.74 s with 244.81 worker-seconds
waiting, 9.49 staging and approximately 29.94 consolidating. Closing,
binding and publication took 0.24, 5.07 and 0.12 s. The reversed
millennium probe accumulated 318.74 waiting, 10.15 staging and about
29.30 consolidating, followed by 0.20, 5.78 and 0.01 s respectively.
Single-writer throughput and receipt hashing still limit scaling.
These instrumented runs started with lighter host load than the timed
candidate runs. They are excluded from the speedup calculations.

## Determinism and recovery

- [Regression](../../../src/continuous/parquet/batch/tests.rs) holds the
  first ticket, rejects any waiting event and requires six later full
  windows to finish staging. It checks an empty final flush and compares
  Parquet bytes against direct input across the hill boundary.
  Formatting, the focused regression, 19 focused CLI and Parquet tests
  and `cargo test --workspace --locked` passed (588 passed, four ignored).
- The four dense tables covered 5,807,316 real hill-days for all 159
  original hills and 6,209,114 for the 17 extended hills. Checked every
  year, Julian day, simulation index and available month and day through
  0100-12-31 and 1000-12-31. Native HBP readback visited 36,600 and
  366,000 padded slots per hill respectively, version 2.2, one OFE.
  Publication includes eight tables, reporting receipt, version manifest
  and one HBP per hill. The audit checks the five bound source hashes,
  generation digest and complete sorted output inventories.
- [Native execution](../20261218_native_execution/methods.md) probes
  compared the parent, default, one, two and shuffled four-worker runs
  including a repeat. Daily 2.0 and hourly 2.2 passes decoded identically.
  The mixed five-hill run included a three-OFE hill, layer detail, two
  pesticides and a hill without a pass. All 35,066 WQ rows, 19,723 WAT
  rows, nulls, metadata, order, passes, receipts and five diagnostics
  matched. Pinned WQ input digests and all 48 CSVs from 22 histories
  matched. The connected example retained all 21 tables through routing.
- Missing inputs, rejected controls and mid-history failures preserved
  independent successes and sorted errors at one and four workers.
  The shared WQ writer failure, delayed writes, forced crash and residue
  rejection, blocked and broken pipes, publication collision and retry
  probes passed. Linux fault and progress logs are under recovery in
  the private workspace. The deliberate crash leaves isolated evidence.
- Four long hills exercised spill ENOSPC and an independent H2 pass
  failure. The latter allowed all three peers to complete. Both attempts
  withheld publication and preserved the sentinel and inputs. Same-layout
  retry matched the four-hill sources of a separate inline run. Reversing
  the candidate controls preserved all parent bytes including inline
  totalwatsed3.parquet. SIGTERM on a waiting event behind a 1,000-year
  first hill with an active spill returned failure and left only the
  unrelated file.

## Provenance

Forest Linux x86-64, Xeon E5-2697 v2, 24 physical cores with SMT,
125 GiB RAM. Rust and Cargo 1.92.0, locked release builds, no extra
compiler flags. Process affinity initially 0–47, no cgroup CPU or memory
limit at the session, user or slice. Main parallel comparisons and subset
used CPUs 0–15. Paired full serial trials used 17–19, with a separate
serial parent on 16. Long serial used 17–19. Shared host, overlapping
serial jobs, builds and probes. One-minute load is recorded per trial.
Report the measurements as shared-host throughput. Results depend on
storage and competing work.

| Source | Revision | Release SHA-256 |
| --- | --- | --- |
| Parent | `ed4c4779eb63c1e8ded61b7debd0d4f094f7741d` | `1a2a5f77bf3031f54eed677f832d56f5ceed728a77d57857ec7ee27884f1f3b4` |
| Candidate | `8ca81f88827bdf85f587eb083812b6d4cf163009` | `7603ca946309d75e8d466a30a423168d192bf2026d237f28cb4410fa6624e20b` |

The remote default merge shares its model with incident source
`5caef8c1a6fa13eed8de04fd29de578a890eb79a`. Only documentation and
release records intervened. Both the read-only source and private evidence
are on the same /wc1 NFS4.2 mount (32 KiB read and write sizes). The
private `host` file records findmnt source, toolchain and allocation.
Scratch is `/wc1/benchmarks/wepp-forest-rs-hillslopes.CyW7BHT6`.

| Input inventory | SHA-256 of relative names and file digests |
| --- | --- |
| Original | `3ba0921cb2a53ab5e9a7aaa96f9ffc173cd5b54edcbc3f0e9854b96d316e4929` |
| Millennium | `09688ef3375de87228cf2de725eb6a3b9d02d08d6a605ca35600670987cffb36` |
| Seven years | `00e08bc76efa9334e51d067f8539e31d7f1ed07a4897552fb096c5f6474e3f5e` |
| Skew | `68db4f528c5809b93d464226c2d94a16e2fbde4e8d7c1a5abe7ea415fd4b408f` |

A forced release rebuild of the committed model matched the timed
executable byte for byte. The workspace started with 648 GiB free.
A high observation was 28 GiB in use by this campaign. After comparison,
31 trials with identical input and output manifests to retained runs
released their redundant copies. Logs, timings, samples and manifests
remain under the trial names in the CSV, alongside primary products,
private fixtures and the retirement log. Retained space is about 16 GiB.

**Next action** — Review the worker's concurrent job budget against the
measured RSS and NFS demand. Large multi-OFE and wide chemistry histories
can reach the spill limit earlier and were checked for correctness on
existing fixtures only. Deployment, service capacity, other platforms
and the separate WEPPpy comparison are outside this local verification.
