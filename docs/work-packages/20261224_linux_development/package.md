# Linux development qualification and Forest comparison

**24 December 2026 · Qualified for local development.** The Core i7-13620H
completed the five single-worker Rust histories in 1.38 s against 4.03 s
in Forest's archived measurements. Use this machine for iterative work.
Forest has more capacity for concurrent jobs and memory-intensive studies.
Measure a representative sustained workload on both hosts before assigning
large batches on the basis of speed.

| Development host | Physical cores | Hardware threads | RAM |
| --- | ---: | ---: | ---: |
| Core i7-13620H | 10 | 16 | 30.6 GiB |
| [Forest](../20261219_watershed_sediment_outputs/methods.md), dual Xeon E5-2697 v2 | 24 | [48](../20261218_native_execution/package.md) | 125 GiB |

The local checks used Ubuntu 26.04.1, Linux 7.0.0-48-generic, Rust 1.92.0
and Python 3.12.13 on AC power. The [runner and release requirements](../../dev-infrastructure.md)
remain separate. No runner was registered.

## Development checks at ef5ca2e6

The [local checks](../../../CONTRIBUTING.md#submit-a-change) passed at
`ef5ca2e6974929386e2d9bc11086f8f8994b1d95`. Formatting passed, 669 Rust
tests passed with five manual tests ignored, and all 59 Python tests
passed using the debug CLI. With dependencies fetched, the workspace
tests took 71.04 s including compilation from a fresh target. The locked
release build took 50.93 s. Other setup work overlapped these timings.
The [site build and check](../20261223_pages_viewer/package.md#local-verification)
verified 17,224 internal links and 32 report payloads at that revision.

- The three-year bundled hillslope produced 1,095 daily rows. The
  [P1 precipitation replay](../../replays/hillslopes.md#compare-with-the-running-fortran-model)
  matched all dates. Both series totaled 957.2 mm. The largest absolute
  difference was 1.78 × 10⁻¹⁵ mm on OFE 1, year 1, day 222. Fortran WAT
  printed 11.70 mm at 0.01 mm precision. Rust forcing converted from
  meters gave 11.700000000000001 mm.
- The [80 mm Grand Lake storm](../../run-files/v1/README.md#run-the-included-storm)
  produced 22 Parquet tables before daily aggregation. Day 1 outlet
  sediment was 4,818.05 kg, compared with the guide's approximate
  4,816 kg. The sediment budget residual was 7.28 × 10⁻¹² kg. The
  [TotalWatSed3 audit](../../python.md#check-an-actual-report) checked
  365 days and 79 fields.

The pinned `wepp_261207_hill` executable from Fortran `b96bfced` needs
`libgfortran.so.5`. On this host P1 segfaulted with the tested GCC 15
and 16 runtimes. Increasing the stack limit from 8 to 64 MiB did not
resolve the GCC 16 failure. The replay passed with Ubuntu 24.04's
`libgfortran5` version `14.2.0-4ubuntu2~24.04.2` isolated to the replay
process and its children. The cause of the crashes remains unknown.

## Five single-worker histories

| Sum of per-deck median elapsed times | Core i7 | Forest | Forest / Core i7 |
| --- | ---: | ---: | ---: |
| S7 distributed Rust | 1.379 s | 4.028 s | 2.92× |
| Pinned Fortran | 1.199 s | 2.977 s | 2.48× |

Compare the [local measurements](single-worker.csv) with the
[22 December Forest measurements](../20261222_s7_wave1/raw.csv).
For each mode and deck, discard rep 0 and take the median of the three
remaining wall times. Sum the five medians per host before dividing.
The ratios compare hosts within each model. Different libraries, builds
and machine loads can affect them. Forest was not rerun.

To repeat manually, use the [S7 timing protocol](../20261222_s7_wave1/methods.md#timing)
at evidence commit `3879be7ad53e2682b6a48a6d462cc0bb9e82eae8`. Its model
sources and Cargo inputs match `03c3fd22`. Use the verified
[development histories](../20261221_hydrology_architecture/cases.csv)
1, 925, 1641, 1617 and 1660 in that order. Run each full history from
its first year. Retain chemistry on both P11 runs in Rust.

Use the [timing routine](../20261222_profile/timing.py) with one worker
pinned to logical CPU 6. Start with distributed Rust then native Fortran
for the warm-up. Reverse order for each subsequent pair. Time startup
through final output in fresh directories, excluding input staging and
verification. Each native run completed with a nonempty pass. Each Rust
deck produced byte-identical files across its four local runs. The
Fortran binary hash matched [Forest's build](../20261222_s7_wave1/builds.sha256).
The locally compiled Rust binary had a different hash. Cross-host
output equivalence was outside this timing check.

## Local batch scaling at ef5ca2e6

| Workers | Median wall time | Speedup over one worker |
| ---: | ---: | ---: |
| 1 | 2.874 s | 1.00× |
| 6 | 0.704 s | 4.08× |
| 8 | 0.671 s | 4.28× |
| 10 | 0.642 s | 4.48× |
| 16 | 0.529 s | 5.43× |

For this synthetic batch, copy the staged Rust control for deck 925
48 times. Omit `distributed_hydrology` to use standard hydrology.
Set IDs 1 through 48 and matching `H<ID>.hbp` pass names. Each hill
covers two OFEs and six years, 2020–25. Run the [hillslopes command](../../run-files/v1/batch.md)
once per trial with controls in ID order, a fresh output directory and
the worker count in `--threads`. Follow the [recorded order](batch.csv),
excluding the eight-worker warm-up from the medians. Time the command
including publication, then compare all output bytes. All 58 files
matched across all 16 invocations. This short batch leaves sustained
performance and parallel throughput on Forest unmeasured.
