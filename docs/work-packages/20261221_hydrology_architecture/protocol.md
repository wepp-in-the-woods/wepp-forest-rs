# Frozen development protocol

Score the five development rows, full history, separately. Run native
stdin with archived output choices, Rust hillslopes with one worker,
Parquet and HBP, including the explicit WQ ledger on both P11s. Native
lacks the Rust WQ tables. Also pair those decks without the Rust WQ
table to measure common work. All other inputs stay fixed. CPU affinity
is one logical CPU. No jobs in parallel in the timing lane. Even the
short decks cover several years. Use one complete execution per sample,
discard warm-up 0 and reverse order between rounds 1–3. Take medians of
within-round wall ratios, nearest-rank p95 across decks, ratio of summed
scored wall times and the worst individual pair. Any failure or deck
over 4× blocks acceptance. Challenges are single diagnostic histories
on the reference and the coarsest mesh to expose sensitivity. No pooled
speed score for those. Test A04 first at 20 m as the cost floor.

Use adjacent seven-day reporting windows starting day one, including
the final partial week, and their whole-history union. Also check merged
pulses from midnight one day before through midnight seven days after
each focal date. Use the same windows on every mesh, include all opening,
closing and in-flight stocks, and retain recession in subsequent weeks.
Dates are calendar year / Julian day from Stage 1 maxima and the package.

| ID | Focal dates |
|---|---|
| 1 | 4/353 |
| 925 | 2025/075, 2025/352 |
| 1641 | 8/130 |
| 1617, 1660 | 2001/332, 2002/025 |
| 459 | 2009/001 |
| 485 | 2011/105 |
| 1143 | 2025/074, 2025/352 |

No field uncertainty is available to license yield or flood changes.
Require dry retention to remain dry, identical management actions, no
change in exceedance of local critical shear or onset of detachment,
and the same hourly peak bin at focal events for decision equivalence.
Report continuous differences without granting a magnitude tolerance.
For a same-mesh optimization require unchanged outputs including source
chemistry. No mesh selection for production follows from this screen.

## Reproduction

Run from the repository root on Linux (Python 3.12 from `uv sync --locked`).
The measurements used Linux 6.8.0-155-generic, Intel Xeon E5-2697 v2,
rustc 1.92.0 and CPU 6. Binaries use independent target directories.
Concurrent diagnostics on a different core never share a timed worker.
RSS is Linux wait4 maximum KiB, including pre-exec pages. The first
series hashed the binary in memory and has a 36–40 MiB launcher floor.
Later series stream the digest. Use the history payload counters to
distinguish storage below this floor.

```sh
pkg=docs/work-packages/20261221_hydrology_architecture
w=$(mktemp -d)
git -C ../wepp-forest show b96bfced25b7388e930100693f5549df93375a99:release/wepp_261207_hill > "$w/native"
chmod +x "$w/native"
sha256sum "$w/native"
.venv/bin/python -B "$pkg/build.py" "$w" control 173f487f
.venv/bin/python -B "$pkg/build.py" "$w" trial beda8975
bench() { taskset -c 6 .venv/bin/python -B "$pkg/bench.py" "$w" "$@"; }
bench base native control trial
bench common native control trial --common
.venv/bin/python -B "$pkg/score.py" "$w/base/raw.csv"
```

Use the exact pins in the package, including pre-rebase Rust objects.
The native run writes WAT, LOSS, soil, plot, element, event, pass and
requested yield text. Rust writes its normal interchange set (including
the reporting peak) and HBP. These are operational comparisons with
different serialization work. No timings include conversion, build,
staging or the audit probes. Check native success text as well as exit.
