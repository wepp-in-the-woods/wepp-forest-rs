# Native Windows watershed qualification

**19 December 2026 · [Qualification matrix](package.md#qualification-matrix) · [Trials](windows.csv) · [Control hashes](windows.sha256)**

**Disposition** — The operator accepted the nominal Windows timing regression
on 19 December under the [paired timing rule](review.md#decisions-for-qualification).
Keep the 1,024 MiB default. The default reduced median
peak working set by 65% on the nominal deck and increased median elapsed
time by 4.8%. All three paired differences exceeded the control's entire
0.555 s range. Moving to 512 MiB did not recover the time. Both settings
already fit all three years.

## Nominal results

The second round reversed the order of the first and third. Differences
are reader minus control for each round. Working set is the median of
the observed peaks. The final explicit run checks option equivalence.

| Mode | Median staged, s | Median wall, s | Wall range, s | Paired differences, s | Peak MiB |
| --- | ---: | ---: | --- | --- | ---: |
| Control | 4.396 | 24.724 | 24.263–24.818 | — | 493.8 |
| 512 MiB | 3.520 | 26.359 | 25.673–26.562 | +1.635, +1.744, +1.410 | 171.5 |
| Omitted | 3.496 | 25.899 | 25.890–25.946 | +1.175, +1.072, +1.683 | 171.8 |
| Explicit 1,024 MiB | 3.434 | 25.806 | Single run | — | 171.6 |

The default reached the staged water report 0.900 s earlier by median.
From that point to exit the median was 22.437 s against 20.248 s. All
ten invocations matched the first Windows control byte for byte, including
the 14 Parquet files, manifest and terminal storage diagnostics.

## Scope

Manual Windows 11 x64 study on local NTFS, build 10.0.26300.10253.
The Core i7-1260P has 12 cores and 16 logical processors. The host
reported 15.69 GiB of physical memory. Both executables used Rust 1.92.0,
`x86_64-pc-windows-msvc`, the locked release profile and eight routing
workers. This study covers the standalone CLI. Hosted release checks and
future Windows bootstrap integration remain separate.

| Executable | Source revision | SHA-256 |
| --- | --- | --- |
| Scratch control | `3f1921734ce6b0729f9390a59ecd76edda76bd28` | `41b70f359842152e5b238d762af29c5e1ce345f5d05ee12b6f0c1a28e32b0297` |
| Annual reader | `887cfa9db3f97632876707789cc99c2bb9c78b59` | `2180113181c840c46a498554379181961a6c721124968024a367cace7a379427` |

Both reported version 1.3.0. The reader passed 608 native release tests
with four fixture-dependent tests ignored.
With `--pass-memory-mib 511` it exited 1, named the 512 MiB minimum and
left the requested output directory absent.

## Measurement

Use identical HBP 2.2 passes for each pair. The [generator](scale.py)
uses eight climate variants and three 365-day years. The first two have
no surface events. The third has three events per hill. The annual
reader retains adjacent compressed years and decodes one year at a time.

| Case | Hills | Channels | Stored bytes by year | Batch at 512 MiB | Batch at 1,024 MiB |
| --- | ---: | ---: | --- | --- | --- |
| Nominal | 1,000 | 400 | 22,059,000 / 20,680,000 / 22,671,125 | 1–3 | 1–3 |
| Wide | 5,000 | 2,000 | 110,295,000 / 103,400,000 / 113,355,625 | 1–2 then 3 | 1–3 |

The [planner](../../../src/pass_store.rs) adds the largest decoded year to
the retained bytes. At 64 bytes per day and 7,288 more per HBP 2.2 event,
three years require about 106 MiB and 530 MiB respectively. The wider
case separates the two settings while admitting every individual year.

[Windows PowerShell](windows.ps1) times one process at a time from launch
through exit, including validation and publication. It samples the Windows
peak working set every 100 ms. The final fraction of a second can be
missed. This includes routing and report buffers beyond the pass target.
`staged_s` records the first observation of the staged `chnwb.parquet`
file after validation and channel setup. It approximates startup. It
does not isolate validation, replay or decoding. The comparison uses
normal file caching after a nominal reader smoke run. No caches were
flushed. Builds and tests finished before the timed series.

## Refill and recovery

Once the staged water report exceeded 8 KiB, the harness opened the first
pass with exclusive sharing and held it until the process exited. No input
bytes changed. At 512 MiB the reader reported `HBP hill 1 year 3` and OS
error 32, exited 1 and left the output directory empty. The first two
years used the buffered pass data. A separate read attempt confirmed
the lock during routing.

The unlocked retry at 512 MiB and the locked run at 1,024 MiB both
matched the wide control. The larger batch finished while the first
pass remained inaccessible. Both decks allowed exclusive opens again
after exit. An independent second pass verified 208 hashes across the
13 successful processes.

| Wide trial | Wall time, s | Peak MiB | Result |
| --- | ---: | ---: | --- |
| Control | 135.808 | 702.2 | Reference |
| 512 MiB with lock | 157.845 | 505.8 | Expected failure at year three |
| 512 MiB retry | 228.806 | 553.2 | 16 matches |
| 1,024 MiB with lock | 264.097 | 750.8 | 16 matches |

The wide deck was a functional test with one run per condition in fixed
order. Both successful reader runs took considerably longer than the
control despite earlier staging. The 1,024 MiB run also used more memory
than the control. The lock and differing run order preclude attributing
the time difference to the budget. Establish paired unlocked timings
before extrapolating the nominal result to larger Windows projects.

The study used an additional shared read handle to inspect the staged
report because NTFS listed its length as zero even at 618,164 bytes.
The saved script incorporates that observation directly. It closes the
report handle immediately and holds only the pass lock.

## Cross-platform checks

Compare native controls first. [Key and outlet checks](check_routing.py)
covered all 1,095 dates, 438,000 nominal and 2,190,000 wide channel-days,
annual IDs and finite outlet results. The Windows outlet totals were
16,428,158.89 m³ and 50,389,304.55 kg on the nominal case, and
82,140,793.88 m³ and 251,924,756.37 kg on the wide case.

The Windows and Linux controls matched 10 of 16 nominal hashes and 9 of
16 wide hashes. Both controls already differ in floating-point columns in
the event and loss reports and in terminal sediment stocks. The first
daily sediment differences in `ebe_pw0.parquet` and largest absolute
differences across all days were as follows.

| Case | Year, Julian day | Linux, kg | Windows, kg | Maximum difference, kg |
| --- | --- | ---: | ---: | ---: |
| Nominal | 1, 1 | 230.50527625541991 | 230.50527625541994 | 2.33 × 10⁻¹⁰ |
| Wide | 1, 7 | 1683.2262358680819 | 1683.2262358680814 | 1.86 × 10⁻⁹ |

The largest absolute terminal stock difference was below 10⁻¹⁰ kg on
each deck. Use the exact Windows hashes for the same-platform gate.

## Repeat the study

Use fresh checkouts of the two revisions. For each on Windows run
`cargo +1.92.0 build --release --locked --bin wepp-forest-rs`. Copy the
binaries to a fresh study directory as `control.exe` and `reader.exe`.
In the reader checkout run `cargo +1.92.0 test --workspace --release --locked`.

On Linux use the [scale probe build](annual-scan.md) and the reader's
release CLI. Generate both cases once and transfer the complete directories
without text conversion. Verify transfer hashes before extraction.

    pkg=docs/work-packages/20261219_hbp_read_ahead
    work=$(mktemp -d)
    cargo build --release --locked --target-dir "$work/target" --bin wepp-forest-rs
    bash "$pkg/probe.sh" "$work/target/release/deps" "$work/scale" scale
    for spec in "nominal 1000" "wide 5000"; do
        set -- $spec
        python3 -B "$pkg/scale.py" "$work/$1" "$2" --binary "$work/target/release/wepp-forest-rs"
        "$work/scale" "$work/$1" 512 --generate
    done

From the study directory run the following in Windows PowerShell 5.1.
Check that the first command exits 1 without creating `rejected`. Use the
[trial script](windows.ps1) in a trusted session under local policy.

    .\reader.exe watershed nominal\runs\pw0.run.toml rejected --pass-memory-mib 511
    .\windows.ps1

Each invocation gets a new destination. For every successful run the
script checks all 15 interchange entries and raw stderr against that
deck's first native control. Copy the results back to Linux for independent
checks. Run these from the repository root with the study's results
directory available as `results`.

    (cd results && sha256sum -c "../$pkg/windows.sha256")
    for deck in nominal wide; do
        uv run --locked --group analysis python -B "$pkg/check_routing.py" "$deck" "results/$deck-1-control/interchange"
    done
