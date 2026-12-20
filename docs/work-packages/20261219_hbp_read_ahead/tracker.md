# HBP read-ahead tracker

**19 December 2026** · [Package](package.md) · [Active plan](prompts/active/implementation.md)

| Stage | Status | Exit evidence |
| --- | --- | --- |
| 00 — Design | [Reviewed](review.md) | [Contract](../../requirements/hbp-read-ahead.md), [sizing probe](annual.rs) and [annual data](annual.csv) |
| 01 — Feasibility | Nominal sizing adopted | [Scale decks](annual-scan.md), [historical estimates](admission.md) and [integrated estimates](nominal-target.md) |
| 02 — Reader | Integrated | Verified annual ranges, synchronous batches, immutable views and one-worker progress. Overlap deferred |
| 03 — Integration | Native CLI verified | [Option and migration](../../run-files/v1/watershed.md#pass-memory), traced writes and matched reports at 512 and 1,024 MiB |
| 04 — Qualification | [Forest connected trials](routed-trials.md) | 36 Mallorca invocations, 46-year nominal network, both large networks, late failure and recovery |
| 04 — Windows CLI | [Nominal comparison](windows.md) | Native 1,000-hill output parity. The operator accepted 4.8% longer median time and 65% lower peak working set |
| 04 — macOS CLI | [Apple Silicon comparison](macos.md) | Matched 208 hashes and verified refill recovery on 5,000 hills. The 1,000-hill default took 7.837 s with 212 MiB median peak RSS |
| 05 — GitHub release | In progress | [Forest proxy decision](package.md), native CI and package validation |
| 04 — Additional platforms | Deployment follow-up | [Workload matrix](package.md#qualification-matrix), cold NFS, constrained local storage and representative openWEPP worker headroom |

The [Windows refill trial](windows.md#refill-and-recovery) confirmed the
year-three reopen at 512 MiB and completion from RAM at 1,024 MiB. On
5,000 hills the control, unlocked retry and locked 1,024 MiB run took
136, 229 and 264 seconds respectively. Keep this single series separate
from the accepted nominal comparison.

The rollover test now fails both hills after a valid two-year batch,
then restores one at a time. Both worker counts report hill one first
and keep the next date available for retry.

The [memory contract](../../requirements/hbp-read-ahead.md#admission-before-routing)
supersedes the initial allocation and overlap requirements in R3–R5 and R8.
Keep process RSS and pass estimates separate. The [RQ launcher handoff](package.md#launcher-handoff)
remains separate.

The [46-year NFS replay](nominal-target.md#full-46-year-nfs-replay) finished
in 498.49 s at the default target. All 13 Parquet files, the manifest and
stderr matched. Both large reader trials completed at the tested settings.

The [first 4 GiB study](local-replay.md#four-gib-on-local-storage) saved
20% of replay opens with batches. The [full routing comparison](routed-trials.md#full-process-memory-and-elapsed-time)
verified both large decks at 4 GiB. Peak RSS reached 4.95 GiB on 24,218
hills and 4.84 GiB on 50,000. Preserve the distinction between a pass
target and host headroom.
