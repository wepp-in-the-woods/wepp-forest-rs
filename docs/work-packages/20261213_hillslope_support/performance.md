# Hillslope runner wall time and peak memory

Rust finished faster on all ten repeated decks. For daily output,
Rust used more memory on eight decks and matched the Forest peak on
two. For binary hillslope passes (HBP), Rust used less memory on all
ten. The sample covers 314,495 OFE-days per complete pass through the
decks. The separate Tahoe stress case is excluded from these totals.

| Output | Rust wall (s) | Forest wall (s) | Forest / Rust | Rust peak RSS (MiB) | Forest peak RSS (MiB) |
|---|---:|---:|---:|---:|---:|
| Daily water balance | 5.687 | 14.154 | 2.49× | 18.15 | 4.88 |
| Binary hillslope pass | 9.161 | 59.803 | 6.53× | 35.03 | 895.77 |

Wall times sum three-run medians by deck. Peak resident set size (RSS)
is the highest individual process peak across measured runs. The
120-year Middlebourne case set both Rust peaks and the Forest HBP peak.
[Raw samples](performance.csv) include the warm-ups.

Restoring Forest's archived reports increased its total from 14.15 to
19.16 seconds (+35%). The output directory grew from 73.5 to 163.3 MiB
for one run of each deck. Rust wrote 28.1 MiB of daily CSV. Binary
pass output totaled 27.7 MiB for Rust and 21.1 MiB for Forest including
the native loss report. For the six decks where both produced HBP 2.0,
Rust took 2.49 seconds and Forest 20.02 seconds (8.05×). This subset
has a different mix of sizes and climates.

## Single stress run

Tahoe P49 spans 100 years and 13 OFEs, the largest OFE-year count
in the archive. These single measurements cover 474,812 OFE-days.

| Output | Rust wall (s) | Forest wall (s) | Forest / Rust | Rust peak RSS (MiB) | Forest peak RSS (MiB) |
|---|---:|---:|---:|---:|---:|
| Daily water balance | 4.676 | 14.079 | 3.01× | 16.68 | 4.50 |
| Binary hillslope pass | 8.244 | 67.541 | 8.19× | 89.43 | 2,797.27 |

The archived Forest report set took 19.347 seconds and peaked at
4.50 MiB. For concurrent pass generation, size workers from the HBP
measurements. On this deck the Forest HBP process alone reached
2.73 GiB before accounting for file storage and other workers.

## Per-deck results

### Daily water balance

| Deck | Years × OFEs | Balance | Rust s | Forest s | Forest / Rust | Rust MiB | Forest MiB |
|---|---:|---|---:|---:|---:|---:|---:|
| Grand Lake P23 | 3 × 1 | hourly | 0.033 | 0.074 | 2.26× | 4.50 | 4.50 |
| Leaburg P1 | 6 × 3 | hourly | 0.113 | 0.284 | 2.51× | 4.88 | 4.88 |
| McKenzie P325 | 6 × 5 | daily | 0.095 | 0.332 | 3.51× | 4.88 | 4.50 |
| Charleston roads P1 | 16 × 3 | hourly | 0.288 | 0.740 | 2.57× | 6.00 | 4.88 |
| Pullman P143 | 39 × 1 | hourly | 0.991 | 1.260 | 1.27× | 8.47 | 4.50 |
| MIPA P1 | 35 × 2 | hourly | 0.345 | 1.075 | 3.11× | 8.32 | 4.50 |
| Victoria P10 | 22 × 5 | hourly | 0.893 | 1.984 | 2.22× | 6.73 | 4.50 |
| Hangman P181 | 17 × 19 | hourly | 1.979 | 4.679 | 2.36× | 6.38 | 4.88 |
| Centralia P1408 | 100 × 1 | daily | 0.315 | 1.505 | 4.77× | 16.30 | 4.88 |
| Middlebourne P1 | 120 × 1 | hourly | 0.634 | 2.219 | 3.50× | 18.15 | 4.88 |

### Binary hillslope pass

| Deck | Years × OFEs | Balance | Rust s | Forest s | Forest / Rust | Rust MiB | Forest MiB |
|---|---:|---|---:|---:|---:|---:|---:|
| Grand Lake P23 | 3 × 1 | hourly | 0.053 | 0.293 | 5.56× | 5.25 | 27.75 |
| Leaburg P1 | 6 × 3 | hourly | 0.190 | 1.402 | 7.36× | 7.88 | 68.96 |
| McKenzie P325 | 6 × 5 | daily | 0.197 | 1.262 | 6.42× | 8.25 | 91.18 |
| Charleston roads P1 | 16 × 3 | hourly | 0.464 | 3.058 | 6.59× | 10.88 | 171.19 |
| Pullman P143 | 39 × 1 | hourly | 1.208 | 4.166 | 3.45× | 14.09 | 291.67 |
| MIPA P1 | 35 × 2 | hourly | 0.660 | 6.364 | 9.64× | 16.95 | 330.61 |
| Victoria P10 | 22 × 5 | hourly | 1.224 | 6.268 | 5.12× | 14.98 | 318.56 |
| Hangman P181 | 17 × 19 | hourly | 2.865 | 16.904 | 5.90× | 29.91 | 646.61 |
| Centralia P1408 | 100 × 1 | daily | 0.922 | 7.643 | 8.29× | 25.68 | 745.00 |
| Middlebourne P1 | 120 × 1 | hourly | 1.377 | 12.442 | 9.04× | 35.03 | 895.77 |

## What the runners wrote

* **Water** compares `wepp-forest-rs run` daily CSV with the standard
  `wepp_hill` WAT and required loss output. This includes formatting,
  startup, parsing, simulation and writing. It measures the command a
  user runs. Forest prints more columns and uses fixed widths.
* **Pass** compares Rust `write-pass` with the Forest HBP-enabled
  `wepp_hill` writing a binary hillslope pass and the required loss
  output. Both use the original hillslope ID. The standard Forest
  executable writes text even when given a .hbp filename. The binary
  comparison uses the optional WQ build with chemistry disabled.
* **Archive** runs standard Forest with every original report selection.
  This measures the effect of restoring the original output requests.
  Rust daily output is selected by its CLI. There is no Rust equivalent
  of the complete native report set.

The [benchmark](../../../tools/benchmark_hillslopes.py) stages fresh
copies verified against [inventory.csv](../../../diagnostics/hillslopes/inventory.csv).
Only the report selections in scratch controls change. Climate,
management, soil, slope, sidecars and run length stay fixed. No active
chemistry or irrigation. P26 and P5 are invalid inputs and excluded.
The cases span short production hillslopes, roads, frost, RAP, long
histories and many OFEs. This is a purposive sample.

For each run the driver checks exit status and Forest's success marker.
It counts daily records including leap days or verifies the HBP header,
year count, start year, OFE count and footer with 366 slots per year.
A pilot revealed the need to accept Forest's schema 2.1 when it carries
extra source components. The measured runs use validated outputs only.
These are completion checks. See the [parity package](package.md) for
physical comparisons.

## Memory and output costs

Rust materializes the [climate and forcing series](../../../src/continuous/mod.rs)
before the simulation. For a memory investigation, profile those allocations
on the 120-year Middlebourne deck first. The standard Forest runner stays
near 5 MiB in the water runs.

For binary passes, the
[Forest adapter](https://github.com/wepp-in-the-woods/wepp-forest/blob/a6db5c9ebe281fb085a58c83e64923de2bd8f5c2/fpm-src/hillslope_binary_pass_legacy_adapter.f90#L126-L181)
buffers daily states and builds a complete padded history before writing.
The [writer](https://github.com/wepp-in-the-woods/wepp-forest/blob/a6db5c9ebe281fb085a58c83e64923de2bd8f5c2/fpm-src/hillslope_binary_pass_writer.f90#L373-L418)
allocates record payloads plus raw and compressed annual blocks.
[Rust](../../../src/continuous/hbp.rs) compresses each year as it ends,
clears the raw buffer and retains the compressed blocks and directory.
These strategies help explain the RSS gap. They also differ in compression
effort. Forest uses zlib level 9 and Rust uses fast compression. Rust
writes schema 2.0. Forest used 2.1 on Pullman, Victoria, P181,
Middlebourne and Tahoe. The timing difference includes those choices.
To isolate compression cost, benchmark the same payload and compression
level before changing a writer.

## Measurement conditions

Measured December 13, 2026 on Linux 6.8.0-146-generic x86-64, Intel Xeon
E5-2697 v2 at 2.70 GHz. Each pair ran sequentially on the same pinned
logical CPU. Independent groups used different physical cores concurrently.
CPU 2 ran Grand Lake through MIPA in the table, CPU 4 Victoria and P181,
CPU 6 Centralia, CPU 8 Middlebourne and CPU 14 Tahoe. The session used
the host's normal frequency scaling. Treat small differences as noisy.

Each process starts in a new directory under /dev/shm. A monotonic
clock measures launch through exit, including the GNU time wrapper.
GNU time reports maximum resident set size in KiB for that process.
MiB = KiB / 1024. Staging, validation, cleanup and builds are outside
the clock. The RAM filesystem removes most device latency. These peaks
exclude the benchmark driver and separate filesystem storage. They do
not measure total host memory during a parallel batch.

[Raw measurements](performance.csv) include user and system CPU seconds,
logical bytes under output/ excluding logs, and run order. Trial 0 is
the discarded warm-up. Use the median of trials 1–3 for each combination
of case, mode and model, and the maximum peak_kib across those trials.
Divide the sum of Forest medians by the sum of Rust medians for the
ten-case speedup. The sums estimate sequential work. Tahoe has only
trial 1 and is reported separately.

| Executable | Source | SHA-256 |
|---|---|---|
| Rust release, rustc 1.92.0 | `4744ad0489cfc7574ae46f475e8afcadee445766` | `a34626b629ea9fd36db9734946527007e8ae343b86288c5ed231c8541f669f45` |
| Forest standard, GNU Fortran 13.3.0 -O2 | `a6db5c9ebe281fb085a58c83e64923de2bd8f5c2` | `e1da4c1adce776493fa7cfec2a4f8c1f03c48da280c9ebdff87e7404fbf2438b` |
| Forest HBP, same compiler and source | WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3` plus Forest build-helper patches | `3915222c69f96db7fd03ad72b68ee07dd582b01d679ccef5abb7eae08c3242eb` |

## Reproduce

From the Rust repository, set FOREST and WQ to local repositories containing
the listed commits. The benchmark commit adds measurement code and evidence
only. Use equivalent unused physical cores if the host topology differs.
Build paths can change debug hashes.

```bash
set -eu
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
export WQ_RESEARCH_REV=f2a99bf7906db066763f27a8f0bbb65ce84750c3
work=$(mktemp -d /dev/shm/hillslope-time.XXXXXXXX)
export TMPDIR=$work
cargo build --release --locked
git -C "$FOREST" archive a6db5c9ebe281fb085a58c83e64923de2bd8f5c2 src fpm-src tools | tar -xC "$work"
(cd "$work/src" && make clean && make -j12 wepp && make -j12 wepp_hill && make prepare_watershed_includes)
"$work/tools/build_wepp_wq_pair.sh" "$WQ" "$work/binary"

run_hillslope_group() {
    cpu=$1
    shift
    for mode in water pass archive; do
        native=$work/src/wepp_hill
        if test "$mode" = pass; then native=$work/binary/wepp_hill; fi
        taskset -c "$cpu" python3 -B tools/benchmark_hillslopes.py "$mode" "$native" "$@" > "$work/$cpu-$mode.csv"
    done
}
run_hillslope_group 2 --cases grand leaburg mckenzie roads pullman rap & a=$!
run_hillslope_group 4 --cases victoria p181 & b=$!
run_hillslope_group 6 --cases century & c=$!
run_hillslope_group 8 --cases long & d=$!
run_hillslope_group 14 --repeat 1 --warmups 0 --cases p49 & e=$!
for pid in "$a" "$b" "$c" "$d" "$e"; do wait "$pid"; done
awk 'FNR == 1 && NR > 1 {next} {print}' "$work"/{2,4,6,8,14}-{water,pass,archive}.csv > "$work/performance.csv"
```
