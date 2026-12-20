# Ten-year interval passes for unprofitable-hotdog

**19 December 2026 · Private sizing study on Forest**

The [2001–2010 inventory](local-annual.csv) covers all 24,218 hills and
88,444,136 hill-days. The 10,255-channel structure has a 403-reach path.
The generated deck requested ten years, consistent with the daily records.
All 24,218 pass references and all 10,255 channel rows matched the
[original network](annual-scan.md#largest-local-watershed) after translating
TOPAZ IDs to WEPP IDs.

The pass files occupied 16,257,673,669 bytes. Their compressed blocks
totaled 13,642,563,587 bytes and expanded to 143,117,008,096 bytes.
There were 629,306 hill-days with an EVENT. The widest storm affected
24,178 hills in 2006. The largest **annual** allocation occurred in 2002.

| 2002 cost | MiB |
| --- | ---: |
| Compressed blocks | 1,423.57 |
| 365 daily rows per hill | 539.52 |
| 205,751 event rows | 1,425.34 |
| Year headers | 1.66 |
| Index including trial hashes | 25.13 |
| One provisional decoder allowance | 16.00 |

The first three rows alone exceed 3,388 MiB. Even the smallest compressed
year exceeds the 1,024 MiB default. The synthetic [50,000-hill case](admission.md#memory-and-retry)
has more daily rows but only 150,000 events in its peak year and smaller
compressed blocks. Size from actual years. Neither hillslope count nor
peak simultaneous activity predicts the required pass memory on its own.

## Verified replay

The [admission probe](admission.md#memory-and-retry) rejected 1,024 MiB
before replay. All admitted runs matched the reference hashes for
88,444,136 hill-days. Each replay read 13,642,563,587 bytes across
242,180 blocks after the initial validation.

| Pass MiB | Compressed years per batch | Replay opens | Peak RSS KiB |
| ---: | --- | ---: | ---: |
| 3,432 | One at a time | 242,180 | 3,667,944 |
| 4,096 | 1, 1, 2, 1, 1, 1, 1, 2 | 193,744 | 3,586,636 |
| 8,192 | 4, 4, 2 | 72,654 | 7,565,868 |

The estimated minimum allowed one decoder in 2002 and eight in the
other years. At 4 and 8 GiB, batch mode used eight decoders throughout.
The 4 GiB trial paired 2003–2004 and 2009–2010, saving 48,436 opens
(20%) compared with reading each year separately. It peaked at
3,715,339,895 charged bytes in 2002, leaving 552.8 MiB under the
experimental accounting.

### Four GiB on local storage

Before the 4 GiB trials, all 24,218 file checksums matched the original
study list. With warm files, batch mode took 202.49 s wall time, including
128.43 s validating and computing reference hashes. Reading the compressed
batches took 1.24 s. During the 2002 decode and hash check, 84 samples
of Linux per-thread `schedstat` counters over 8.45 s showed 8.45 CPU
seconds per worker to two decimals on all eight workers. This measures
reader activity. It excludes channel scheduling, routing and reports.

The separate [rolling trial](admission.md#keeping-the-current-year-available)
verified all nine transitions with two decoded years resident. Releasing
the previous compressed buffers made this possible. It took 212.20 s including validation. Reading one year at a time
required 242,180 replay opens.
It used seven decoders for 2002, three for 2003 and eight otherwise.
Peak charged capacity plus provisional workspace was 4,089.4 MiB.
Peak process RSS was 5,237,812 KiB (5.00 GiB), compared with 3.42 GiB
for batch mode. These measurements do not isolate allocator retention or
bound workspace for other inputs.

Keep batch mode as the baseline at 4 GiB on this deck. Verify allocation
bounds and measure actual routing stalls before enabling overlap. Both
probes ran synchronously with other studies on the host. These single
runs cannot establish a speedup. The 4 GiB allowance covers pass handling
only. It cannot be used as a container memory limit.

## Input provenance

The saved project used a different executable and had no passes at
inspection. A private copy of the project was prepared with WEPPpy
`9651eb9a6` and its installed `wepp_forest_rs_261219_hill` executable.
The original settings and outputs were left untouched. The study used
a separate Redis process for preparation and RAM-backed directories
for preparing inputs. Pass files were generated on local disk.

The private preparation driver reused identical soil tasks based on the
source path and all transformation arguments. No retention companions
were present. All 8,075 soil files produced before stopping the ordinary
preparation matched byte for byte. There were 226 distinct soil tasks.
All 24,218 slope and management files matched. WEPPpy generated the Forest
controls. A separate preparation in the study directory confirmed all
inputs used for generation, including the ten-year hourly TOML controls.
The legacy empty `wepp_ui.txt` marker was absent from the generation
directory. Forest takes the hourly setting from TOML.

Each hill used the installed binary's `write-pass` command with its
own control. All IDs succeeded. An independent inventory consumed the
finished files in completion order, requiring exactly one of every ID.
The [replay trial](admission.md) reads them in indexed order. These are
fresh study passes. The live RQ generation, routing, report publication
and cold NFS behavior are outside this measurement.

| Artifact | SHA-256 |
| --- | --- |
| Installed hill binary | `36764f9f0452fd85b1ad6186403796376d946cf711c0fd04f1a7e58ee6d75389` |
| pw0.run.toml | `2114405c3e09868e0b7d2897d135ddf4a5e625f845d4276bc9162efba88647f1` |
| pw0.str | `0627d93c5261bf97d4aba15ec41d2b14918ff65104b8129377b90d63fdf824b8` |
| HBP checksum list in filename order | `7770ef254315aa6155dcdd8c01b95485c9f3289e14167a0bd5d92d4f8534c55f` |

## Recheck a prepared generation

Use the [inventory build](package.md#reproduce-the-measurements) and
[admission probe](admission.md#reproduce). Set `study` to the private
project containing the corresponding prepared runs and generated passes.

    run=/wc1/runs/un/unprofitable-hotdog
    output="$study/wepp/output"
    uv run --locked --group analysis python -B "$pkg/local_case.py" "$run" --deck "$study/wepp/runs"
    (cd "$output" && export LC_ALL=C && sha256sum H*.hbp | sha256sum)
    "$work/annual" "$output" 24218 2001 10 > "$work/local.csv"
    cmp "$work/local.csv" "$pkg/local-annual.csv"
    status=0
    "$work/admit" "$output" 24218 1024 || status=$?
    test "$status" = 2
    /usr/bin/time -v "$work/admit" "$output" 24218 3432
    /usr/bin/time -v "$work/admit" "$output" 24218 4096 10
    /usr/bin/time -v "$work/admit" "$output" 24218 4096 rolling
    /usr/bin/time -v "$work/admit" "$output" 24218 8192 10
