# HBP read-ahead tracker

**19 December 2026** · [Package](package.md) · [Active plan](prompts/active/implementation.md)

| Stage | Status | Exit evidence |
| --- | --- | --- |
| 00 — Design | Scaffolded | [Contract](../../requirements/hbp-read-ahead.md), [sizing probe](annual.rs) and [annual data](annual.csv) |
| 01 — Feasibility | Next | 1,024 MiB default, 512 MiB floor, annual sizing, early rejection and successful retry with the reported budget |
| 02 — Reader | Pending 01 | Bounded validation and read-ahead, immutable views, cancellation and one-worker progress |
| 03 — Integration | Pending 02 | Production watershed command, budget parsing, caller and guide updates, zero pass scratch |
| 04 — Qualification | Pending 03 | [Workload matrix](package.md#qualification-matrix), Windows timings at both budgets, exact outputs and operator guidance |

Keep the footprint of pass handling separate from total process memory.
Record any unqualified machine or workload explicitly. Update this table
and the plan together when evidence changes the next action.
