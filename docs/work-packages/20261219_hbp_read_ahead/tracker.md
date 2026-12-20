# HBP read-ahead tracker

**19 December 2026** · [Package](package.md) · [Active plan](prompts/active/implementation.md)

| Stage | Status | Exit evidence |
| --- | --- | --- |
| 00 — Design | [Reviewed](review.md) | [Contract](../../requirements/hbp-read-ahead.md), [sizing probe](annual.rs) and [annual data](annual.csv) |
| 01 — Feasibility | [Scale decks](annual-scan.md) and [estimated retry verified](admission.md), enforcement open | 1,024 MiB default, 512 MiB floor, annual sizing, early rejection and successful retry with the reported budget |
| 02 — Reader | Verified annual ranges and synchronous batches, bounded allocations and overlap open (R3–R5, R8) | Bounded validation and read-ahead, immutable views, cancellation and one-worker progress |
| 03 — Integration | Pending 02, R6 | Production watershed command, budget parsing, caller and guide updates, zero pass scratch |
| 04 — Qualification | Pending 03, R9–R10 | [Workload matrix](package.md#qualification-matrix), Windows timings at both budgets, exact outputs and operator guidance |

Keep the footprint of pass handling separate from total process memory.
Record any unqualified machine or workload explicitly. Update this table
and the plan together when evidence changes the next action.

The [RQ launcher handoff](package.md#launcher-handoff) remains separate.
The [local study](local-replay.md) verified the 24,218 hill references
and 10,255 structure rows. All 88,444,136 hill-days matched at 3,432,
4,096 and 8,192 MiB. The 1,024 MiB trial rejected before replay.
At 4,096 MiB, [batch reads](local-replay.md#four-gib-on-local-storage)
kept eight decoders and cut replay opens by 20% on the local deck.
Holding adjacent decoded years passed all nine transitions but reached
5.00 GiB RSS. Keep batch mode as the baseline during allocation work.
The [replay study](admission.md#compressed-read-depth) measured warm
NFS opens and read times. Worker allowances remain provisional. The
46-year 1,000-hill subset covers reader memory, with independent routing
qualification still open. The CLI, asynchronous reader and final report
comparisons remain pending.
