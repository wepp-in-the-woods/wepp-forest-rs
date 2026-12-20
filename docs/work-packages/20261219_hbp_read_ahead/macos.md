# Native macOS watershed qualification

**19 December 2026 · [Qualification matrix](package.md#qualification-matrix) · [Trials](macos.csv) · [Control hashes](macos.sha256)**

## Elapsed comparison on 1,000 hills

With eight routing workers and the default pass target the M1 took
7.837 s versus 25.899 s on Windows, a 69.7% reduction in elapsed time.
The control showed a similar gap. This compares two complete systems.
It cannot isolate the CPU or the operating system.

Times are medians of three rounds except for the explicit option check.
The middle round reversed the order. The ratio divides the [Windows
elapsed time](windows.csv) by the Mac time. The last column is the
median of per-process peak resident memory on macOS.

| Mode | Mac elapsed, s | Mac range, s | Windows elapsed, s | Ratio | Mac peak MiB |
| --- | ---: | --- | ---: | ---: | ---: |
| Control | 7.652 | 7.640–7.826 | 24.724 | 3.23× | 542.0 |
| 512 MiB | 7.869 | 7.842–7.909 | 26.359 | 3.35× | 212.3 |
| Default | 7.837 | 7.810–7.899 | 25.899 | 3.30× | 212.0 |
| Explicit 1,024 MiB | 7.838 | Single run | 25.806 | 3.29× | 208.8 |

Within macOS the default reduced median peak RSS by 61% with a
0.185 s increase in median time (2.4%). The default took 0.011, 0.247
and 0.170 s longer than its paired controls. The corresponding 512 MiB
differences were 0.083, 0.217 and 0.202 s. Both settings fit the full
three-year compressed history. The control range was 0.186 s. One
default pair and two 512 MiB pairs exceeded that range. Treat the small
slowdown as an observation without inferring a general performance change.

## Refill and elapsed comparison on 5,000 hills

| Mode | Mac elapsed, s | Windows elapsed, s | Windows / Mac | Mac peak MiB |
| --- | ---: | ---: | ---: | ---: |
| Control | 38.657 | 135.808 | 3.51× | 811.6 |
| 512 MiB retry | 38.749 | 228.806 | 5.90× | 871.6 |
| Explicit 1,024 MiB with unavailable pass | 38.707 | 264.097 | 6.82× | 861.9 |

These are single runs in fixed order. All three successful Mac runs
finished within 0.1 s of each other. The larger slowdown observed on
Windows did not appear here. Treat the ratios as descriptive. Paired
runs with all files available are needed to assess larger projects.

Both machines made hill 1 unavailable once the staged water report grew
past 8 KiB. Windows used an exclusive lock. macOS temporarily renamed
the private copy until process exit. The 512 MiB reader consumed two
buffered years before reporting `HBP hill 1 year 3` with OS error 2
after 27.022 s. It exited 1 and published no partial results. Restoring
the file allowed a clean retry. With 1,024 MiB the reader already had
all three years and finished while the file was unavailable.

A second audit verified 208 SHA-256 matches across 13 successful timed
runs, including each manifest, 14 Parquet files and raw stderr. All
6,020 input files matched their initial hashes after the last run.

## Scope

The Apple M1 host has four performance and four efficiency cores, 16 GiB
of RAM and a local APFS SSD. Both builds ran as native ARM64 executables
on macOS 27.2.1 (26B131), using Rust 1.92.0 for `aarch64-apple-darwin`.
Both reported version 1.3.0. The locked release workspace suite passed
608 tests with four ignored. The reader rejected 511 MiB before creating
the output directory. This manual CLI study leaves hosted release checks
and distribution separate.

| Executable | Source revision | SHA-256 |
| --- | --- | --- |
| Control | `3f1921734ce6b0729f9390a59ecd76edda76bd28` | `f72974adb32ee3beffaa67e9ba36d074c6d95776d4f748b3133e51f8f16efbdd` |
| Annual reader | `887cfa9db3f97632876707789cc99c2bb9c78b59` | `3a5582332cd0a4ac2f78a0f070cce55b3dacff3b9c274e08cdd1c36a596c3175` |

The [Windows study](windows.md) used a Core i7-1260P with local NTFS.
Both systems ran eight routing workers with the same source revisions,
compiler version, input archives and run order. One nominal smoke run
preceded the timed trials. Caches remained enabled and builds had finished.
Elapsed time includes validation, routing and publication. The harness
observes the first staged water report at 100 ms intervals and uses
Darwin's per-child peak RSS from `wait4`. The Windows study sampled peak
working set. Compare memory within each platform. Differences in hardware,
storage, power management and operating system all contribute to timings.

## Scientific checks

The [report checker](check_routing.py) verified keys, dates and outlet
values on both Mac controls. Each had 1,095 days. The 400-channel case
covered 438,000 channel-days and the 2,000-channel case 2,190,000.
Outlet runoff and sediment totals agreed with [Windows](windows.md#cross-platform-checks)
at the reported precision.

The Mac and Windows controls shared 9 of 16 hashes on each fixture.
Their differing report values occurred in sediment and loss columns and
one nominal time of concentration. On year 1 day 104, `tc_out.parquet`
reported 0.10974673181772232 h on Mac and 0.10974672436714172 h on
Windows. The largest absolute difference in terminal sediment stocks
was below 1.25 × 10⁻¹⁰ kg across both fixtures.

| Daily sediment in `ebe_pw0.parquet` | First difference, year/day | Mac, kg | Windows, kg | Maximum absolute gap, kg |
| --- | --- | ---: | ---: | ---: |
| Nominal | 1/1 | 230.50527625541991 | 230.50527625541994 | 2.33 × 10⁻¹⁰ |
| Wide | 1/2 | 1966.3985791386685 | 1966.398579138668 | 1.86 × 10⁻⁹ |

These differences predate the reader change. Require exact reports
and terminal diagnostics against the native control on each machine.

## Reproduction

Use two disposable source directories at the pinned revisions. In each,
build with `cargo +1.92.0 build --release --locked --bin wepp-forest-rs`.
In the reader tree also run `cargo +1.92.0 test --workspace --release --locked`.
Copy the two executables into a fresh local study directory as `control-bin`
and `reader-bin`. Prepare the [same Linux fixtures](windows.md#repeat-the-study)
and transfer both directories intact. Use private copies because the
refill trial temporarily renames one input. Verify the transfer hashes
and run the [macOS script](macos.py) from that study directory.

    ./reader-bin watershed nominal/runs/pw0.run.toml smoke --threads 8 2> smoke.err
    python3 -B macos.py

Keep `results` outside the repository. From the repository root, point
`results` at its absolute path and verify the two native controls.

    pkg=docs/work-packages/20261219_hbp_read_ahead
    hashes="$PWD/$pkg/macos.sha256"
    (cd "$results" && shasum -a 256 -c "$hashes")
    for deck in nominal wide; do
        uv run --locked --group analysis python -B "$pkg/check_routing.py" "$deck" "$results/$deck-1-control/interchange"
    done
