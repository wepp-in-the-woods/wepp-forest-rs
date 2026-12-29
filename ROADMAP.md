# Campaign roadmap

## R · Rock outcrop, Armored Bare and Disturbed OSS

**Branch** `feature/distributed-hillslope-hydrology` · [Campaign and decisions](docs/work-packages/20261229_rock_outcrop/package.md)

**Goal** — Measure how exposed rock and soil transitions affect Cedar, implement the supported changes and verify the complete workflow on Forest.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | Review the [Cedar cohort](docs/work-packages/20261229_rock_outcrop/r0/README.md#transition-cohort) before [R1](docs/work-packages/20261229_rock_outcrop/package.md#r1--full-cohort-and-terrain). Reconstruct all 68 candidates, hill 1 and matched controls. | Preserve all contacts, slope breakpoints, management and control histories. |
| Next | R2–R5 · Separate hydraulic and Armored Bare effects, then replay Cedar with fixed weather. | Six interactive reports and an operator decision on mechanisms and cost. |
| After R5 | [R6–R10](docs/work-packages/20261229_rock_outcrop/package.md#phase-2--implementation) · Implement the accepted soil design. In parallel, complete the CLIGEN-RS and ERA5-Land workflow. | A pinned release set and a reproducible local `disturbed-oss` project pass both climate paths. |
| After R10 | [R11–R15](docs/work-packages/20261229_rock_outcrop/package.md#phase-3--deploy-to-forest-and-verify) · Stage on Forest, verify hillslopes, watersheds and rollback. | Operator reviews evidence for adoption. |

**Stop here** — Await operator review before R1. Keep the R5 review ahead of cross-repository implementation. Carry open work in the package when clearing this board for merge.

## Board rules

- On `main`, keep the template and rules only. On a campaign branch, insert one live board above these rules. Small changes can use a work package alone.
- Keep the board to one screen. Show what can start now, what can run in parallel and what must wait. Name the dependency or decision that unblocks waiting work.
- Replace rows as priorities change. Remove finished work. Keep evidence and handoffs in [work packages](docs/work-packages/README.md), measurements in [replays](docs/replays/README.md) and deferred ideas in the [backlog](docs/backlog/TRACKER.md).
- Before merging to `main`, transfer any open actions to their packages and remove the live board. Preserve the template and rules.

## Template

```markdown
## Campaign name

**Branch** `branch-name` · [Work package](path/to/package.md)

**Goal** — One outcome the campaign must deliver.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | Link the work to start. | State an observable result. |

**Stop here** — State the exit decision and what stays outside scope.
```
