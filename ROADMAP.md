# Campaign roadmap

## R · Rock outcrop, Armored Bare and Disturbed OSS

**Branch** `feature/distributed-hillslope-hydrology` · [Campaign and decisions](docs/work-packages/20261229_rock_outcrop/package.md)

**Goal** — Measure how exposed rock and soil transitions affect Cedar, implement the supported changes and verify the complete workflow on Forest.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · R9 review | [Inspect the qualified inputs](docs/work-packages/20261229_rock_outcrop/r9/README.md) and [RS4 exceptions](docs/work-packages/20261229_rock_soil_builder/rs4/README.md). | Agree how to handle unclassified materials and the [full-rock sediment comparison](docs/work-packages/20261229_rock_outcrop/r8/README.md#why-the-fully-exposed-cases-differ). Verify an approved executable inventory and provider coverage. |
| R10 and RS5 | [Implementation](docs/work-packages/20261229_rock_outcrop/package.md#phase-2--implementation) · Create the local preset through Builder and supported APIs. | Fresh and forked projects reproduce both weather paths. Verify the actual survey, management, database and report flows and preserve historical projects. |
| After R10 | [R11–R15](docs/work-packages/20261229_rock_outcrop/package.md#phase-3--deploy-to-forest-and-verify) · Stage on Forest, verify hillslopes, watersheds and rollback. | Operator reviews evidence for adoption. |

**Review gate** — Keep the preset unavailable until project verification. Runon partition stays deferred. Performance work stays closed. Carry open work in the packages when clearing this board for merge.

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
