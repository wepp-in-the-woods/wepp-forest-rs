# Compressed HBP 3.0 read-ahead

**29 December 2026 · Forest-RS pre-merge follow-up** · [Groundwater package](../package.md) · [Operational contract](../../../requirements/hbp-read-ahead.md) · [CLI examples](../../../run-files/recharge.md#reading-passes-on-network-storage)

The operator requested optional buffering for high-latency pass storage. The historical 2.x reader already batches compressed years. The [GW8 build](../gw8/README.md) accepted the same memory flag on 3.0 but used it only to admit one decoded year. It held the first year from validation, then reopened every hill for each subsequent year.

Keep that 3.0 default. Add `--pass-read-ahead` to `watershed` or `watershed-resume` when reducing file opens warrants extra worker memory. Raising `--pass-memory-mib` alone still leaves 3.0 in annual mode. The flag does not change producer contracts, the hydrologic clock, input validation, physics, reports or the format of a checkpoint. No launcher changes or new environmental settings are required.

## How the reader uses memory

The complete preflight scan binds the digest of each validated annual zlib block. The first year stays decoded. With read-ahead enabled, the reader retains the longest common sequence of later compressed blocks that fits alongside the largest decoded year in the initial batch. This prefix can only shorten as more hills are counted. Release surplus bytes whenever the common end moves earlier. This avoids a second trip to storage for data that already fit.

Later refills read one adjacent byte range per hill with the routing worker pool. Only the current year is decoded. Each annual decode checks the retained digest. A failure reports the lowest failing hill and leaves the calendar in place for a fresh read. Cached input represents the validated generation. Edits to an already buffered range on disk do not alter its in-memory copy. Keep pass generations immutable during a run.

## Measured effect

[Raw samples](samples.csv) · [Measurement script](measure.py) · [Output and restart checks](verify.py)

Blackwood Rule, 601 hills, 315 reaches, January 1980 through December 2025, ten workers on CPUs 16–25. One serial execution per setting. The worker memory target covers pass buffers. The RSS measurements include all process memory, including decoder workspaces, validation, channels, output and allocator overhead.

| Mode | Target (MiB) | HBP opens | Opens per hill | Wall (s) | CPU (s) | Peak RSS (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Annual | 1,024 | 27,646 | 46 | 293.48 | 2,248.75 | 575 |
| Read-ahead | 512 | 4,207 | 7 | 295.51 | 2,243.54 | 1,342 |
| Read-ahead | 1,024 | 2,404 | 4 | 287.31 | 2,229.64 | 2,548 |
| Read-ahead | 4,096 | 601 | 1 | 286.69 | 2,231.50 | 3,346 |

The 4 GiB target eliminated every post-validation HBP open in this history. At 1 GiB the worker used nearly 2.5 GiB of resident memory. Leave headroom and size concurrent jobs accordingly. These local trials establish file-open counts and output identity. They cannot predict the number of NFS requests or cold-cache performance on a deployment. Keep the [original GW8 timing decision](../gw8/README.md#speed-decision) tied to its own executable.

On the connected D2 control (1,000 hills, three years, eight workers, 512 MiB), the new build took 13.69 s in annual mode and 13.72 s with read-ahead. Median CPU time was 88.06 and 88.08 s. Maximum RSS was 122 and 159 MiB. The median within-pair change was +0.37% over five alternating pairs after warm-up. All twelve runs produced identical outputs. Linux inotify counted 3,000 versus 1,000 opens. A separate `strace -f -e trace=openat` check found 3,000 on the prior executable, 3,000 without the flag on the new one and 1,000 with the flag.

## Correctness

Source revision `a5f9c2bc`, compared with `3b15ca44` using the [GW8 inputs](../gw8/methods.md). Release SHA-256 was `01de514210292bd0d59472ee76f80845288ce5a17b335cbd866c718c6ba8e449` after the change and `e9b8887ee134091758bef93e820b3978f49e2913491e18277f8ecb23d016f565` before.

- On each deck, all files including checkpoints and all terminal diagnostics matched byte for byte across the tested buffer settings on the new executable. Relative to GW8, each deck matched all 19 ordinary output files, including water, sediment and source balances. All 49 checkpoint pairs matched on forcing, dates and state. The binary SHA-256 is part of the checkpoint contract. The audit checked that identity and the dependent digests separately for each build.
- The fork and pending-spill examples resumed in both directions between annual and buffered mode with one versus four workers. Both reproduced uninterrupted output and stderr. Duplicate switches failed. The legacy headwaters test exercises the switch on the existing 2.x reader.
- The locked workspace suite passed 751 tests with six ignored. The GW3 consumer test passed separately and 60 Python tool tests passed. The bounded new recharge regression took 0.48 s by itself in the debug build. It checks the leap-day storm, dry hill, stale and truncated reads, buffered data, deterministic first error, digest failure and retry.

## Manual replay

Use the project Python environment on Linux. Keep the test pass directories idle and local. The open counter monitors the directory rather than a particular process and rejects queue overflow. Count each open of a hill HBP, including validation. Exclude sidecars and the receipt. The script includes startup, complete validation, routing, mandatory reports and publication in the measured command. Use the original release host described in [GW8 methods](../gw8/methods.md) for comparisons.

```sh
set -eu
p=docs/work-packages/20261228_groundwater/read_ahead
gw8=/workdir/scratch/forest-gw8.cUfVUdSA
checks=/workdir/scratch/forest-gw7a.o4mpt5ef/checks
x=$(mktemp -d /workdir/scratch/hbp3-replay.XXXXXXXX)
cp "$gw8/formal/d2/candidate" "$x/before"
cargo test --workspace --locked
cargo test --locked --bin wepp-forest-rs gw3_consumers -- --ignored
cargo build --locked --release
cp target/release/wepp-forest-rs "$x/after"
WEPP_FOREST_TEST_BIN="$x/after" .venv/bin/python -B -m unittest discover -s tools
.venv/bin/python -B "$p/measure.py" "$gw8" "$x/after" "$x/trials"
.venv/bin/python -B "$p/verify.py" "$gw8" "$x" "$checks"
```

The original GW8 workspace has its final D2 deck and `bench` under `formal/d2`. With a freshly reproduced workspace, use its equivalent `d2` directory there and retain the matching original router for the baseline check. Regenerate no hill passes solely to toggle this flag.
