# Connected watershed trials and refill recovery

**Forest · 19 December 2026 · [Qualification matrix](package.md#qualification-matrix)**

## Scope

These manual trials use the native watershed command, including validation,
routing and Parquet publication. Each pair uses the same inputs, thread
count and a fresh destination per invocation. Compare all filenames and
file bytes, including the manifest, plus terminal diagnostics. Check keys
independently with [check_routing.py](check_routing.py). This covers daily
reach and soil rows, selected outlet reports, annual hillslope and channel
rows and finite outlet totals. Keep the scientific interpretation of a
synthetic stress case separate from that of a calibrated watershed.

| Release used | SHA-256 |
| --- | --- |
| Scratch control, [verified exchange build](../20261219_extensional_routing/package.md#full-46-year-result) | `4846bf0a82d994af1904252523b32cdcfd63e4ac3534c57604878244c861cbde` |
| First integrated reader, `c2b01ad` | `4786bc1785c6ca073b89e0ef2676b13dc5ecb16da1a146876f3a2fcc15324f8d` |
| Refill fix, `75634e8` | `a21903466ca0473d738f95d7c83d38e4529153f842890c7260018a7a9e45a3a4` |

The control's executable code section matched the archived exchange run.
The private ten-year local run began before the refill fix. Other candidate
runs used the fix. These trials leave the live projects and the RQ launcher unchanged.

## Results

All cases matched their controls byte for byte. The [63 saved hashes](routing.sha256)
cover Mallorca, long, local and extreme, with one subdirectory per case
and a sibling `CASE.err`. The local deck omits the optional timing report.
The [three-year nominal hashes](nominal.sha256) are separate.

| Case | Days | Channel-days | Outlet runoff, m³ | Outlet sediment, kg | Maximum peak, m³/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nominal | 1,095 | 438,000 | 16,428,158.89 | 50,389,304.55 | 1,354.69 |
| Mallorca | 10,957 | 252,011 | 4,192,112.73 | 24,340.95 | 32.59 |
| Long | 16,802 | 6,720,800 | 1,464,716,836.29 | 797,035,586.00 | 528.18 |
| Local | 3,652 | 37,451,260 | 15,723,278,381.19 | 336,363,380.71 | 1,540.47 |
| Extreme | 1,095 | 21,900,000 | 821,407,915.46 | 2,519,470,666.08 | 59,873.48 |

The checker also rejected three deliberate changes to copies of the
nominal outputs. These were an incorrect reach ID, a missing soil row and
a nonfinite runoff value.

### Full-process memory and elapsed time

| Case | Threads | Pass MiB | Control s | Reader s | Control peak KiB | Reader peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Long | 8 | 512 | 595.38 | 695.03 | 1,117,832 | 669,056 |
| Long repeat | 6 | 512 | 456.72 | 419.33 | 987,804 | 639,784 |
| Local | 16 | 4,096 | 2,312.90 | 1,944.71 | 1,598,596 | 5,185,440 |
| Extreme | 16 | 4,096 | 916.35 | 855.20 | 2,312,500 | 5,075,588 |

These runs overlapped on a shared host. In particular the local reader
used 16 separate cores while its control used both logical CPUs on eight
cores. The extreme pair used the same CPU list at different times. Avoid
attributing the wall-time differences to the reader. In the two largest
cases the reader used more RAM while eliminating the scratch files. The
largest measured peak was **4.95 GiB** for a 4 GiB pass setting. Worker
sizing also needs wrapper, filesystem and container headroom.

The long case ran more slowly in the first comparison. Other study jobs
shared its CPUs at different times. For the repeat, start both commands
together with six workers apiece. Give the reader logical CPUs 0–5 and
the control 6–7 and 12–15 on Forest. These sets use distinct physical
cores. The two processes averaged 5.36 and 4.90 CPUs respectively. The
slowdown did not recur and both matched the original control. One repeat
cannot establish a general speedup.

### Repeated Mallorca comparison

The [measurements in execution order](mallorca.csv) cover 36 successful
four-worker runs. Each series used three repetitions per storage class.
Use control, floor (512 MiB), default (1,024 MiB omitted), reverse that
order, then repeat the first order. Compare each result and stderr with
the first local control. Inputs and outputs shared the selected filesystem.
The files were warm. The first series shared cores with larger trials.
Local control times varied from 17.63 to 39.82 s. The repeat used cores
8–11 without another study process on those cores or their siblings.

| Repeat | Reader | Median s | Range s | Paired seconds minus control | Highest RSS KiB |
| --- | --- | ---: | ---: | --- | ---: |
| Local disk | Control | 17.98 | 17.27–18.47 | — | 407,280 |
| Local disk | Floor | 18.15 | 17.32–19.08 | −0.32, +0.05, +1.10 | 107,936 |
| Local disk | Default | 17.63 | 17.62–19.43 | −0.85, +0.36, +1.45 | 109,172 |
| NFS | Control | 17.67 | 17.25–17.76 | — | 406,504 |
| NFS | Floor | 17.54 | 17.40–17.82 | −0.22, −0.27, +0.57 | 108,380 |
| NFS | Default | 17.42 | 17.20–17.46 | −0.34, −0.21, −0.05 | 109,852 |

The original HBP files totaled about 77 MiB. Both settings fit the full
compressed history. The repeated measurements show a smaller memory
footprint and no consistent elapsed-time regression. They cannot establish
a speed advantage for deeper read-ahead on a slow or cold filesystem.

## Refill recovery

A three-year test uses two production HBP files. It holds years one and two
in the first batch, changes a byte in hill one's third year and truncates
hill two. Year two still succeeds. Loading year three identifies hill one,
then hill two once hill one is restored. After restoring both, the same
reader loads year three. The old code advanced the batch even on failure.
The [fix](../../../src/pass_store.rs) commits the range only on success and
selects the first failed hill in order. No extra accounting is required.

Run `cargo test --locked --bin wepp-forest-rs rollover_uses` for this check
at one and 16 workers. The eight pass-store tests together took 1.64 s.
The workspace passed 608 tests with four ignored. All 44 Python tests
passed. Workspace Clippy retained the same 1,009 existing diagnostics.

For a separate CLI check, stage the 46-year `extensional-deepness` control
with a **separate copy** of H1.hbp, free of hard links and symlinks. Keep all other inputs read-only.
Use eight workers with `--pass-memory-mib 512`. For each format use a new
destination. After more than 8 KiB of channel water rows reach the staged
Parquet file or the text file, truncate only the private H1 copy. Restore
that copy between runs.

Both formats exited 1 at the next refill with
`HBP hill 1 year 1985: failed to fill whole buffer`. Parquet left only
the existing sentinel file, byte-identical. Text left partial
`chanwb.out`, `chan.out` and `water_events.csv`. Discard those reports
and retry in a fresh destination. The CLI never retries on its own.

## Inputs and comparisons

- **Nominal** uses the [three-year 1,000-hill fixture](annual-scan.md)
  at 512 MiB with eight workers. The revised executable matched all
  [16 saved hashes](nominal.sha256), including stderr.
- **Mallorca** uses the 30-year HBP 2.2 deck from the
  [channel geometry study](../20261218_channel_geometry/package.md),
  `declassified-ruse`, with 58 hills and 23 reaches. Use the prepared
  `study/ruse` directory. Copy only the watershed control, its input
  files and H1 through H58 into private local and NFS directories.
  The SHA-256 of `LC_ALL=C sha256sum runs/* output/*.hbp` with both
  globs expanded under the C locale was
  `be8ab74c478f9743741f08f9a8772df2988f2a1108db4728c842491a928064d6`
  on both volumes.
- **Long** starts from a private copy of the nominal runs directory.
  Use the original 1980–2025 `extensional-deepness` climate for p1.cli,
  set the watershed duration to 46 years and point the sibling output
  directory at the original passes. The 400-reach synthetic tree connects
  the first 1,000 passes. The original archive remains read-only.
- **Local** uses the [ten-year private deck](local-replay.md). The
  watershed control, structure and list of 24,218 HBP checksums matched
  the study digests. The outlet is element 34,473.
- **Extreme** uses the [three-year 50,000-hill deck](annual-scan.md)
  with 20,000 channels and three synchronized or staggered wet dates per
  hill. The outlet is element 70,000.

For each prepared project set `deck` to the watershed TOML, `dest` to a
new working directory and `case_name` to one of `nominal`, `mallorca`,
`long`, `local` or `extreme`. Use the [control build](prompts/active/implementation.md#concrete-steps-and-acceptance)
and an optimized candidate. From the Rust repository root run the following
with the selected thread count and MiB value. Omit the memory option for
the default case.

    pkg=docs/work-packages/20261219_hbp_read_ahead
    /usr/bin/time -v -o "$dest/old.time" "$control" watershed "$deck" "$dest/old" --threads "$threads" 2>"$dest/old.err"
    /usr/bin/time -v -o "$dest/new.time" "$candidate" watershed "$deck" "$dest/new" --threads "$threads" --pass-memory-mib "$mib" 2>"$dest/new.err"
    diff -qr "$dest/old/interchange" "$dest/new/interchange"
    cmp "$dest/old.err" "$dest/new.err"
    uv run --locked --group analysis python -B "$pkg/check_routing.py" "$case_name" "$dest/new/interchange"
