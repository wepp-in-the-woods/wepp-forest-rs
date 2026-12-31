# R4a–d · Faster clean-water transfers and hillslope passes

29 December 2026 · [R campaign](package.md) · [Cedar comparison](r4/cedar.html) · [R4 methods](r4/README.md)

**R4d closed · [Performance report](r4d/performance.html) · [Decision](r4d/README.md) · [Reader comparison](r4c/reader.html) · [Evidence and replay](r4c/README.md) · [R4a profile](r4a/performance.html)**

**Operator decision, 29 December 2026.** End performance work for the R campaign. Use the existing single hill pair (+13.62% elapsed) and five routing pairs (+4.51% median elapsed) in R5. The hill measurement exceeded the proposed 5% screen. No further timing or optimization is required for the scientific decision.

R4b is deferred. The existing sweep already avoids the erosion solve on pure returns. The R4c scratch reader cuts peak decoded D0 storage by 75.9%. R4d preserved 2.x admission and measured a 51.5% drop in peak process memory on D0. The operator chose to retain HBP 3.0 after the [file-size analysis](r4a/README.md#keep-the-hbp-30-format). No writer change, schema revision or new event tag is scheduled.

The hillslope can sometimes tell **before transfer** that a parcel carries only clean return water. It can establish **zero export for a surface event** only after solving the sediment balance. A clean parcel can cause erosion downstream. A day with zero export can include both erosion and deposition. These decisions belong at different points in the calculation.

## What Cedar tells us

The [R4 timings](r4/results/cost.csv) compare historical assignments (A) with intact rock under existing management (D0). Across 864 hills and 371 reaches in 1980–2003, hill batch time rose from 1,584 to 1,704 s and median watershed time from 203 to 220 s. Watershed peak RSS rose from 816 to 1,380 MiB. The hill batches ran concurrently. Remeasure in isolation before attributing the cost.

| Full history including initialization | A | D0 |
| --- | ---: | ---: |
| Surface events, one per hill-day | 1,316,535 | 2,899,807 |
| Positive surface volume and zero hourly export sum | 1,280,239 | 2,827,430 |
| Of those, positive current-day gross detachment | 27,371 | 44,512 |
| Of those zero-export days, positive completed mass | 27,372 | 44,514 |

The [completed ledger](../../../src/continuous/erosion/timed.rs) accounts for opening and closing suspended mass. On D0 hill 10 on 12 May 1984 and hill 95 on 8 May 1982, deposition was positive despite zero new detachment and zero export. Keep both cases. The table screens for possible storage savings. It cannot count transfers eligible for the first optimization or certify every interval class.

Reproduce from the [R4 replay](r4/README.md) root containing `A/` and `D0/`. Compare counts to the [pass index totals](r4/results/activity.csv). The [flux columns](r4/columns_r4.py) and [terminal ledger](r2/reduce.py) use different orders.

```sh
.venv/bin/python -B - /workdir/scratch/cedar-r4.VOLm1xJg <<'PY'
from pathlib import Path
import sys
import numpy as np

for arm in ("A", "D0"):
    counts = np.zeros(4, dtype=np.int64)
    for hill in range(1, 865):
        root = Path(sys.argv[1]) / arm / str(hill)
        flux = np.load(root / "flux.npy", mmap_mode="r")
        terminal = np.fromfile(root / "terminal", "<f8").reshape(-1, 7)
        event = flux[:, -3] > 0
        zero = event & (flux[:, -1] == 0)
        assert not terminal[zero, 5].any()
        counts += [event.sum(), zero.sum(), (zero & (terminal[:, 3] > 0)).sum(),
                   (zero & (terminal[:, 6] > 0)).sum()]
    print(arm, counts)
PY
```

## R4a · Locate the cost

Freeze the R4 builds, inputs, outputs and machine settings. Use archived A and D0 passes first. Preserve the hashed fraction sidecars and generation receipts. The experimental passes support flux replay only. Test restart on supported controls and never infer the exposed area from mineral snapshots. In a separate instrumented replay count return-only transfers, mixed transfers, pending sediment and fallback reasons. Independently classify finished events by exported mass, detachment, deposition and carryover. Cross-tabulate the two decisions by hill and date.

Measure time in transfer, sediment, pass packing, compression, reads, validation, allocation, routing and writes. Record raw and compressed bytes, reads, resident event counts and peak memory. Include wet hill 790, active sediment storms, midnight carryover and dry controls. Remove probes from timed builds. Take each track forward only where its measured cost warrants work.

## R4b · Streamline known clean return

**Deferred.** Reopen if another workload shows consequential transfer overhead. The design below remains a contingency.

Start at the [distributed transfer](../../../src/continuous/erosion/timed/distributed.rs). Reuse accepted return volume and its closing time. Avoid constructing or processing empty sediment records when the return is the only work due. Use the ordinary path for direct flow, coincident runon, live hydraulic state requiring advancement, suspended or queued sediment, erosion, deposition or uncertain eligibility. Derive eligibility from the state the transfer already owns.

Preserve packet order, contact location, hour and day boundaries, next-day carry, downstream infiltration, potential detachment, class and source accounting. Continue all required soil, winter, vegetation and erosion updates. Test return alone, return plus a direct wave, a previously loaded receiver and a return at midnight. Compare the next OFE and next day, including pending stocks. Require byte-identical 3.0 passes. Leave rill and interrill partitioning unchanged.

## R4c · Compact confirmed zero export

[R4c results](r4c/README.md) cover the following checks on both Cedar histories. The implementation stays in a [scratch patch](r4c/candidate.patch). Finish all physical updates and validate the event at the owning boundary. Require exactly zero exported mass in every daily class, all 24 hourly values and all five classes in each of 144 ten-minute intervals. Retain any positive amount, however small. Reject invalid or inconsistent data under the contract. A rounded daily total or missing array cannot establish zero.

1. In the [watershed pass store](../../../src/pass_store.rs), compact validated 3.0 events in memory. Keep every water sample and supply logical zero class values without repeatedly expanding dense arrays. Account for transient decoding, retained data and [compressed read-ahead](../../requirements/hbp-read-ahead.md). Measure the peak with and without read-ahead at the same memory limit.
2. Measure the initial validation scan and subsequent annual decoding separately. Test whether redundant class reductions or copies can be avoided while preserving every validation, digest check and error path. Keep the original writer and compressed files.
3. Verify gross detachment, deposition, pending mass, source and class ledgers, peak and timing, lateral delivery and bottom recharge. Route the full water history through MC4 and R3. Channels can mobilize stored sediment even when every hill exports clean water.

## R4d · Decide what to retain

[R4d results](r4d/README.md) cover five routing pairs and, at operator request, a single measured hill pair after warm-up. The shortened hill screen cannot establish timing variability. The original plan follows.

The compact reader is the sole candidate. Resolve the extra eight bytes per dense event in the shared layout or demonstrate the effect at a historical 2.x admission boundary. Compare unmodified and compact D0 on identical histories. Hold compression fixed. Repeat the winning combination on A to check ordinary use. Compare optimized D0 against the frozen A baseline for the campaign budget. Keep implementation savings and the cost of changing geology separate.

- Match release options, host, CPU allocation, storage, cache state, forcing, workers and outputs. Time fresh full hill batches at 22 workers and complete watershed commands at 10 threads and 4,096 MiB separately. Follow the [paired benchmark](../../requirements/groundwater.md#watershed-runtime-budget) with warm-up, five alternating pairs, no competing jobs and median within-pair ratios. Publish wall and CPU time, peak RSS per worker and process, pass size and read counts. Separate local and NFS results.
- Target ≤1.02× for routing. Apply the proposed ≤1.05× ceiling independently to hill and watershed elapsed time. Show memory and throughput tradeoffs. Retain the simpler path where gains fall within run variability. If a stage misses budget, identify the remaining cost in that stage before expanding scope.
- Require identical decoded water and sediment histories, stocks, balances, restart results and scientific outputs for each fixed physical case. Check A, D0 and lateral resurfacing D1, active and dry events, tiny exports, midnight and year boundaries, and both carryover cases. Report the first mismatch by date, hill, OFE or reach and quantity. Reject shortcuts that change results.
- Publish one interactive R4 addendum with the counts, timings, memory, parity checks, methods, scripts, hashes and downloadable results. Preserve the original R4 report. Bring separate recommendations for clean return, memory, compression and wire format to R5.

### Deferred size experiment

Include `WATER_ONLY` in the [next independently required HBP revision](../../requirements/hbp-recharge.md#next-hbp-revision--zero-sediment-export). Keep the R campaign on 3.0.

At that revision, measure an isolated `WATER_ONLY` prototype against the best 3.0 implementation under a distinct scratch identity. Preserve the surface event timing, peak, daily class concentrations and fractions, gross detachment and deposition, lateral and tile flow, bottom recharge, all 25 state IDs and their snapshots, 24 hourly water values and 144 ten-minute water volumes. Omit only hourly sediment and ten-minute sediment class arrays. Reconstruct exact zeros only for this explicitly tagged kind. Keep ordinary events, calendar padding and recharge-only days unchanged.

The interval values alone shrink from 144 × 6 × 8 = 6,912 bytes to 144 × 8 = 1,152 bytes. Removing 24 hourly sediment doubles saves another 192 bytes before framing and compression. Zero arrays compress well. Compare actual pass bytes, NFS reads, CPU, RSS and end-to-end time against compact in-memory 3.0.

## Conditional HBP delivery

**Deferred. A future format change requires a separate operator decision.** Apply [HBP version ownership](../../requirements/hbp-recharge.md#version-ownership). Never emit a new kind under 3.0. Treat 3.1 as a proposal for a compatible extension only. An incompatible layout requires a new major. Keep experimental bytes private until the profile is registered.

| Stage | Required evidence if the new encoding advances |
| --- | --- |
| R6 | Freeze the version pair, producer, day encoding, event tag, lengths, zero semantics, checksum coverage and fixtures together. Define exact read and write capabilities and rejection of unknown or mixed profiles. |
| R7–R8 | Update the shared openWEPP parser, wepppyo3 bytes and path readers, Forest-RS writer, watershed reader, reporting projections and release sidecars. Verify equivalent logical surface events against 3.0, including detachment with zero delivery. Preserve all historical acceptance and rejection rules. |
| R9 | WEPPpy negotiates the exact common profile before generation. Bind executable inventories, ordered hill IDs, calendar, profile and artifact hashes to recharge receipts, projections, caches and restarts. Fail closed on stale or mixed generations. |
| R10 | Run shared cross-platform golden and malformed fixtures through every consumer. Include missing arrays on ordinary events, nonzero contradictions, tiny positive exports, wrong versions, lengths, checksums, padding and truncation. Verify both read strategies and replay active sediment and wet Blackwood controls including hill 581. |
| R11–R15 | On Forest, verify the installed pair, NFS behavior, budgets and rollback. Restore a complete matched 3.0 generation or regenerate all passes and dependent artifacts. Never relabel or mix pass generations. |
