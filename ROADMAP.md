# Campaign roadmap

## R · Rock outcrop, Armored Bare and Disturbed OSS

**Branch** `feature/distributed-hillslope-hydrology` · [Campaign and decisions](docs/work-packages/20261229_rock_outcrop/package.md)

**Goal** — Measure how exposed rock and soil transitions affect Cedar, implement the supported changes and verify the complete workflow on Forest.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | Review [Cedar’s paired hills](docs/work-packages/20261229_rock_outcrop/r1/hillslopes.html) and [evidence](docs/work-packages/20261229_rock_outcrop/r1/README.md) before R2. | Confirm spatial assignment B as the geological comparison and retain both controls. |
| Next | R2–R5 · Verify a soil-free receiver on a plane, trace transfers across the 102 hills, isolate armor and then route Cedar under fixed weather. | Six interactive reports and an operator decision on mechanisms and cost. |
| After R5 | [R6–R10](docs/work-packages/20261229_rock_outcrop/package.md#phase-2--implementation) · Implement the accepted soil design. In parallel, complete the CLIGEN-RS and ERA5-Land workflow. | A pinned release set and a reproducible local `disturbed-oss` project pass both climate paths. |
| After R10 | [R11–R15](docs/work-packages/20261229_rock_outcrop/package.md#phase-3--deploy-to-forest-and-verify) · Stage on Forest, verify hillslopes, watersheds and rollback. | Operator reviews evidence for adoption. |

**Stop here** — Await operator review before R2. Keep the R5 review ahead of cross-repository implementation. Carry open work in the package when clearing this board for merge.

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
