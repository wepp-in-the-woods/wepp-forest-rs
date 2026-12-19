# HBP read-ahead tracker

**19 December 2026** · [Package](package.md) · [Active plan](prompts/active/implementation.md)

| Stage | Status | Exit evidence |
| --- | --- | --- |
| 00 — Design | [Reviewed](review.md) | [Contract](../../requirements/hbp-read-ahead.md), [sizing probe](annual.rs) and [annual data](annual.csv) |
| 01 — Feasibility | [Annual scan and three-year decks verified](annual-scan.md), full admission open | 1,024 MiB default, 512 MiB floor, annual sizing, early rejection and successful retry with the reported budget |
| 02 — Reader | Annual parser tested, range reads open (R3–R5, R8) | Bounded validation and read-ahead, immutable views, cancellation and one-worker progress |
| 03 — Integration | Pending 02, R6 | Production watershed command, budget parsing, caller and guide updates, zero pass scratch |
| 04 — Qualification | Pending 03, R9–R10 | [Workload matrix](package.md#qualification-matrix), Windows timings at both budgets, exact outputs and operator guidance |

Keep the footprint of pass handling separate from total process memory.
Record any unqualified machine or workload explicitly. Update this table
and the plan together when evidence changes the next action.

The [RQ launcher handoff](package.md#launcher-handoff) remains separate.
The [largest local watershed](annual-scan.md#largest-local-watershed)
has verified topology and climate. Complete interval passes were absent
at inspection. Check generation identity before measuring that case.
The synthetic screen reports a lower bound only. Full budget enforcement,
retry and end-to-end qualification remain open.
