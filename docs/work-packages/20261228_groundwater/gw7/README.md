# GW7 · Moving a prepared WEPPpy project to recharge passes

28 December 2026 · [Groundwater campaign](../package.md#gw7) · [HBP contract](../../../requirements/hbp-recharge.md) · [Frozen interfaces](../gw2/README.md) · [Connected controls](../gw6/README.md)

**The staged migration and rollback passed.** Starting with a prepared
project or migrating a completed project gave the same hill files and
reports. A watershed-only rerun used all eight original recharge passes.
The public Forest writer remains disabled for HBP 3.0.

## What changes for a project

In a 2.2 pass the hill has already withdrawn groundwater for the stream.
In 3.0 it supplies daily bottom drainage in m³. The watershed owns the
stores and decides where that water returns. Every hill must therefore
run from the first day to migrate. A filename change cannot recover the
missing history. Terminal lateral outflow continues to enter the reach.

The private WEPPpy runner starts with prepared hourly v1 controls. It
writes v2 controls in a separate directory and preserves the original
project. The distributed solver runs on every hill. The migration makes
the 261222 snow assumptions explicit so defaults cannot change the study.
A separate clean project exercised hourly Harder–Pomeroy and the
single-layer pack. Its results stay outside the paired comparison.

For the generated 7778 bed the runner checks the entire original profile
against WEPPpy's producer. It creates `pw0.channel.sol` with the same
200 and 400 mm boundaries and an inactive restrictive footer. Even a
hill using the same source soil retains its original lower boundary.
Supplied channel soils pass through unchanged. An active restriction
stops routing. The staged controls omit the old groundwater settings
and the runner skips the independent TotalWatSed3 recurrence.

| Installed combination or input | Decision |
|---|---|
| Approved 261222 pair, v1, homogeneous HBP 2.2 | Retain for historical runs and rollback |
| Staged 261228 pair, v2, qualified reader, all HBP 3.0 | Accept after verifying every pass, its daily projection and the routed reports |
| Wrong executable or reader digest, stale writer or router declaration | Reject before simulation |
| Genuine 2.2 pass substituted for hill 8 | Reject the generation before routing |
| Changed hill soil on reuse | Require all hills to run again |
| Unmatched generated bed or active supplied restriction | Reject the channel preparation or run |
| Wrong gauge schema after routing | Keep the prior selection |
| Changed original backup | Refuse rollback and retain the staged selection |

Trust anchors come from the operator's installation. Both role sidecars
must match the installed executables and their live capability responses.
The interchange extension must support the exact reader contract. A
version string alone is insufficient. The study assumes a stable source
project and one writer. An atomic `current` file selects a generation
only after the final checkpoint, routing key, schemas and row counts
pass. Keep the generation named by `hill-owner` for every dependent
reroute. There is no automatic garbage collection or public job selector.

## A controlled change to the aquifer

The synthetic GW6 fork covers 1 January 0001 through 31 December 0003.
Eight hills supply three reaches over 1,095 days. The test checks 8,760
hill days, 3,285 reach days, 1,095 daily gauge rows and 157,680 ten-minute
gauge intervals. Each routed table, including channel sediment, matched
its corresponding GW6 control in values and metadata.

| Whole history | Migrated | Watershed rerun |
|---|---:|---:|
| Initial regional storage (mm) | 6 | 0 |
| Routed water (m³) | 142,084.994 | 142,084.994 |
| Regional gain below routing (m³) | 4,530.477 | 81.369 |
| Water at gauge (m³) | 146,615.471 | 142,166.363 |
| Sediment export (kg) | 414,999.828 | 414,999.828 |
| Flow-weighted concentration (mg/L) | 2,830.532 | 2,919.114 |

Removing the initial storage reduced dilution below the channel. The
4,449.108 m³ difference in gauge volume equals the difference in regional
gain. The sediment mass stayed fixed. This tests the location of the
water addition and reporting arithmetic. It gives no evidence for field
parameter values or improved storm prediction.

The [replay](replay.py) captured only a watershed invocation on reuse,
verified the same physical pass files and checked every digest. Rollback
verified the original installation and inventory before withdrawing the
private selection. A fresh legacy run reproduced all 82 original files,
including the legacy sediment summary. The [evidence](evidence.json)
includes both inventory digests, eight pass digests and unrounded totals.

## Reproduce

| Source | Revision or artifact |
|---|---|
| Forest-RS | `a800d3e425b089553c83e9bc9be68e38abb651e4` plus [GW5](../gw5/writer.patch), [GW6](../gw6/connect.patch) and [GW7](staged.patch) in scratch |
| WEPPpy | `a38cd7feeaed24632908eaee8368eafd7bfae35f` on `feat/forest-rs-groundwater-gw7`, based on merged GW3 `f9c205229`. See `docs/work-packages/20261228_gw3/gw7.md` there for the staging example |
| wepppyo3 | `190f86abd66cc798b5f8272f41c6321be372f23e`, Linux Python 3.12 interchange extension |
| Approved 261222 sidecar SHA-256, watershed | `4caba03d10675dc40e0122237cb345bbf546bbea7c7202ced60ad526d835b178` |
| Approved 261222 sidecar SHA-256, hill | `3b98ddc97bf1a688856f0d1a565e67210f325a844117ece6b696944baaadeeff` |

Use the [project environment](../../../python.md), a completed
[GW6 replay](../gw6/README.md#replay), the indicated WEPPpy checkout
with its approved pair and the committed native package. From Forest-RS
run the [manual check](replay.sh) with a fresh destination on a filesystem
with room for a full Rust test build.

```sh
G=docs/work-packages/20261228_groundwater/gw7
T=/workdir/scratch/forest-gw6.j4083HpG
X=$(mktemp -d /workdir/scratch/forest-gw7.XXXXXXXX)
CARGO_BUILD_JOBS=8 bash "$G/replay.sh" "$T" /workdir/wepppy-gw7 /workdir/wepppyo3-gw3 "$X"
```

The script builds and tests the archived source with isolated patches,
creates a private pair and installs the interchange library into a
temporary Python environment. It checks both readers against the 48
pass fixtures and six network scenarios before the project replay.
Rebuilding elsewhere can change executable digests. Sidecars include
build time and a reroute references a unique owner directory. Each run
checks these identities against its own installation and inputs. Across
builds the script compares the pass hashes, old inventory and scientific
results. The second build reproduced them. Formatting, 748 Rust tests
(six ignored) and 60 Python tool tests passed.

WEPPpy recorded the source review and final test results in
`0ad12579017d998085fabb62e1c0d83c56ce8a27`. The isolated broad run
passed 14,910 tests with 585 skipped and 1,154 deselected. Separate
checks passed 148 runner and writer tests and 610 soil and Roads tests.
The 516 fixed Roads profiles reproduced all published summaries and
3,612 native output hashes. The existing warning about stale full-project
Roads routing evidence still applies.

**Review before GW8.** This was a controlled integration test. Production
publication, UI and queue integration, automatic retention and deployment
remain outside it. Real basin behavior and runtime on the frozen decks
still require [GW8](../package.md#gw8).
