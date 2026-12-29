# Campaign roadmap

## R · Rock outcrop, Armored Bare and Disturbed OSS

**Branch** `feature/distributed-hillslope-hydrology` · [Campaign and decisions](docs/work-packages/20261229_rock_outcrop/package.md)

**Goal** — Measure how exposed rock and soil transitions affect Cedar, implement the supported changes and verify the complete workflow on Forest.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | Review the [R4a profile](docs/work-packages/20261229_rock_outcrop/r4a/performance.html) and [evidence](docs/work-packages/20261229_rock_outcrop/r4a/README.md). | Decide whether to skip R4b and prioritize memory in R4c. |
| Next | [R4c–d](docs/work-packages/20261229_rock_outcrop/performance.md) · Test compact storage of validated zero-export events under HBP 3.0. | Verify unchanged outputs, peak memory and separate hill and route costs. Keep HBP 3.0 unchanged. |
| R5 | Synthesize hill, watershed and performance evidence. Keep runon partition deferred. | Operator selects mechanisms, execution budget before implementation. |
| After R5 | [R6–R10](docs/work-packages/20261229_rock_outcrop/package.md#phase-2--implementation) · Implement the accepted soil design. In parallel, complete the CLIGEN-RS and ERA5-Land workflow. | A pinned release set and a reproducible local `disturbed-oss` project pass both climate paths. |
| After R10 | [R11–R15](docs/work-packages/20261229_rock_outcrop/package.md#phase-3--deploy-to-forest-and-verify) · Stage on Forest, verify hillslopes, watersheds and rollback. | Operator reviews evidence for adoption. |

**Stop here** — Review R4a before optimization. Keep production and cross-repository changes behind R5 approval. Carry open work in the package when clearing this board for merge.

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
