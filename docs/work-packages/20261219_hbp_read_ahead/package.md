# HBP read-ahead for watershed routing

**[1.3.1 native builds verified](tracker.md#release-131) · 20 December 2026 UTC**

[Specification](../../requirements/hbp-read-ahead.md) · [Implementation plan](prompts/active/implementation.md) · [Tracker](tracker.md) · [Review dispositions](review.md) · [Annual measurements](annual.csv)

The [annual replay](admission.md) reproduced the [sparse layout](feasibility.md)
for every date in the 46-year archive. At 1,024 MiB it read compressed
data in five batches. The synthetic 50,000-hill trial rejected 3,273 MiB
and verified all three years at an estimated 3,274 MiB. The
[24,218-hill study](local-replay.md) required a higher estimate of
3,432 MiB because 2002 had more event records and larger compressed
blocks than the synthetic peak. The [4 GiB trial](local-replay.md#four-gib-on-local-storage)
kept eight decoders in batch mode and verified every hill-day.

The [integrated reader](nominal-target.md) now uses the original passes
and one decoded year. The [nominal target](../../requirements/hbp-read-ahead.md#admission-before-routing)
supersedes the probe estimates above. Stored lengths and event counts set
the target. Temporary workspace and process overhead need separate headroom.

The [connected trials](routed-trials.md) matched control reports and
diagnostics for all five cases, including full routing on 24,218 and
50,000 hills. At 4 GiB the highest observed process RSS was 4.95 GiB.
The 30-year Mallorca deck matched in all 36 local and NFS runs.

**Release decision** — On 19 December the operator accepted Forest as
the production proxy for the standalone 1.3.1 release. Keep synchronous
batches and the 1,024 MiB default. Both large cases used 4 GiB explicitly.
Cold storage, constrained hosts and container headroom remain follow-up
measurements for sizing deployments. Keep launcher policy separate.

The [HBP 3.0 extension](../20261228_groundwater/read_ahead/README.md) adds opt-in batching for recharge passes. The 2.x release evidence below retains its original scope.

## Why this work

The [verified routing control](../20261219_extensional_routing/package.md#full-46-year-result)
at `3f19217` includes the sediment exchange optimization. On Forest the native
16-worker run finished in 522.35 s with peak RSS of 1,678,292 KiB. An earlier
instrumented run spent 73.37 s opening the pass store, including 50.97 s
in serial storage and checks. The runs differ. No saving is assumed.

The control validates whole hillslope histories, then rearranges them
for chronological routing. Its 512 MiB window covers 741 days here. Across
16,802 dates and 1,740 hillslopes, the 224-byte daily rows, 192-byte weights
and 297,671 interval events of 6,912 bytes produce 14,219,461,632 bytes of
temporary data. The control writes and reads these bytes on the output
filesystem. Actual NFS traffic depends on filesystem caching. The new
[46-year replay](nominal-target.md#full-46-year-nfs-replay) matched the
control hashes in 498.49 s without temporary pass files.

## Annual sizing

The [probe](annual.rs) reads the 1980–2025 `extensional-deepness` HBP 2.2
files through the existing parser. Its [CSV](annual.csv) sums the stored
and raw block lengths across hills by year and counts hillslope-days with
an EVENT. Raw lengths include state snapshots. Neither column measures
the memory required by a decoded routing view.

| Quantity | Measured at 1,740 hills | Projected at 50,000 hills |
| --- | ---: | ---: |
| Smallest compressed year | 67.91 MiB | 1.91 GiB |
| Mean compressed year | 73.36 MiB | 2.06 GiB |
| Largest compressed year | 81.27 MiB | 2.28 GiB |
| Mean raw year | 993.98 MiB | 27.89 GiB |

The projection multiplies by 50,000 / 1,740. Different climates, soils,
storm frequencies and OFE counts change these lengths. Across all 46 years
the original files occupy 4,394,280,791 bytes. Compressed payloads account
for 3,538,277,825 bytes. Budget metadata separately. Retaining every 29-byte
daily directory entry at 50,000 hills for 46 years would itself take
24.41 GB before any expansion into Rust structs.

The busiest day had 1,446 hills with surface events against a mean of
17.7. A synchronized storm on 50,000 hills needs 329.6 MiB for just one
date of 144 × 6 binary64 arrivals. Two such dates exceed the proposed
512 MiB minimum. Even the projected compressed year alone exceeds it.
Measure the actual requirement on the generated deck before routing.

On 19 December 2026 all 46 annual EVENT counts and daily maxima matched
the archived `H.pass.parquet` grouped by year and Julian day. An independent
block table scan agreed on the total stored and raw lengths (3,538,277,825
and 47,943,965,964 bytes respectively).

### Reproduce the measurements

From the Rust checkout, use a fresh target directory to select a single
input-contract library. The original HBP files stay read-only. The probe
uses the annual parser with eight workers. Omit the dimensions for the
original control or supply hill count, first year and year count.

    pkg=docs/work-packages/20261219_hbp_read_ahead
    work=$(mktemp -d)
    cargo build --release --locked --target-dir "$work/target" --bin wepp-forest-rs
    deps="$work/target/release/deps"
    set -- "$deps"/libwepp_forest_input_contract-*.rlib "$deps"/librayon-*.rlib
    test "$#" -eq 2 && test -f "$1" && test -f "$2" || exit 1
    rustc --edition 2024 -O "$pkg/annual.rs" -L "dependency=$deps" \
        --extern "wepp_forest_input_contract=$1" --extern "rayon=$2" -o "$work/annual"
    "$work/annual" /wc1/runs/ex/extensional-deepness/wepp/output > "$work/annual.csv"
    cmp "$pkg/annual.csv" "$work/annual.csv"

## Qualification matrix

| Case | Exercise | Evidence needed |
| --- | --- | --- |
| Nominal, 1–1,000 hills | Short connected case, 1,000-hill 46-year case and independent catchments with contrasting event densities | Verify omission matches explicit 1,024 MiB. Compare startup, wall time and memory with 512 MiB locally and on NFS |
| Large local, 24,218 hills and 10,255 channels | [Real 403-reach path and interval inventory](local-replay.md), 2001–2010 | Verify actual HBP generation and budget, then compare scheduling, routing and reports |
| Medium, 1,740 hills and 723 channels | Original 46-year archive with 1 and multiple years resident, then all compressed blocks resident | Exact [archive hashes](../20261219_extensional_routing/full-archive.sha256), terminal stocks, read counts and peak bytes |
| Extreme, 50,000 hills and 20,000 channels | Heterogeneous multi-year 2.2 inputs, synchronized wet dates, dry years and distinct reach depths | Early rejection at an insufficient budget, exact outputs at a sufficient budget and measured peak RSS |
| Failure and recovery | Truncated or changed input, bad checksum, slow reader, cancellation, 511/512/513 MiB, a larger late year and retry | Deterministic errors, clean shutdown, preserved prior outputs and no pass scratch |

The [native Windows study](windows.md) compared 512 MiB, omission and
explicit 1,024 MiB on a three-year nominal deck and exercised a refill
on 5,000 hills. The operator accepted a 4.8% median nominal slowdown
with 65% lower peak working set. The [5,000-hill series](windows.md#refill-and-recovery)
showed a larger timing gap in single runs. At `wepppy-win-bootstrap`
revision `7922280`, the Windows release uses Fortran binaries. When
the Rust runner is bundled, verify that the launcher inherits its
1,024 MiB default.

The [native macOS comparison](macos.md) used the same inputs, eight
workers and Rust toolchain. At the default the 1,000-hill median was
7.837 s on Apple M1 and 25.899 s on Windows. Compare output hashes to
each host's own control.

Run manual storage trials with constrained RAM on local disk, ample RAM on
slow storage, and NFS for both inputs and outputs. Include a representative
openWEPP worker configuration. At `open-wepp-org` revision `5c5f963`,
`docs/infrastructure-details.md` lists 16 GB and 1 GbE per compute node.
`clusters/openwepp/apps/weppcloud/rq-worker.yaml` sets a 4 GiB request
and 12 GiB limit for the batch worker container. Measure wrapper and channel
memory alongside the reader before recommending a worker setting.

The [historical stress case](../20261214_watershed_scale/package.md#connected-stress-case)
used one year of replicated HBP 2.0 forcing and 25,000 channels. It provides
a generator starting point. Keep its results separate from the new interval
and multi-year tests. Release, deployment and worker configuration changes
remain outside this package.

## Launcher handoff

The larger-budget retry applies to the Rust CLI. At WEPPpy
`9651eb9a6`, `wepp_runner/wepp_rs_runner.py` exposes only the thread count
for both `ForestRunner.watershed` and `ForestRunner.contrast`. Before
offering larger runs through RQ, qualify a single operator-selected allowance
on both paths. Omit the argument by default and never increase it on retry
without an explicit selection. Exercise the existing hillslope generation
and a fresh Omni workspace. Verify generation checks, preserved products
and an actionable error in the last 64 KiB of stderr. Choose worker limits
from measured total process and container memory.

See [accepted qualification decisions](review.md#decisions-for-qualification)
for the performance rule and worker policy. The default and floor
are settled. The Rust package does not change the launchers.
