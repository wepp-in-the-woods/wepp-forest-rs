# Campaign roadmap

## R · Rock outcrop, Armored Bare and Disturbed OSS

**Branch** `feature/distributed-hillslope-hydrology` · [Campaign and decisions](docs/work-packages/20261229_rock_outcrop/package.md)

**Goal** — Measure how exposed rock and soil transitions affect Cedar, implement the supported changes and verify the complete workflow on Forest.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · Operator review | Review the [Cedar design](docs/work-packages/20261229_rock_outcrop/r5/README.md) and [national fallback study](docs/work-packages/20261229_rock_soil_builder/rs1/README.md). | Decide on the fallback order, permitted materials, handling of unknown shares, zero-soil receivers and the compact reader. |
| After approval · R6 | [Joint contracts](docs/work-packages/20261229_rock_outcrop/package.md#phase-2--implementation) · Freeze the survey API, donor scope, provenance, physical boundaries and climate fixtures. | Each producer and reader can reproduce the same decisions, including review cases. |
| R7–R10 | [Implementation](docs/work-packages/20261229_rock_outcrop/package.md#phase-2--implementation) · Develop the survey API and native builder in parallel with climate delivery. Complete RS4 national verification and RS5 project checks. | Account for every national key. A pinned local `disturbed-oss` project passes both climate paths. |
| After R10 | [R11–R15](docs/work-packages/20261229_rock_outcrop/package.md#phase-3--deploy-to-forest-and-verify) · Stage on Forest, verify hillslopes, watersheds and rollback. | Operator reviews evidence for adoption. |

**Review gate** — Keep implementation behind R5 approval and R6 contracts. Runon partition stays deferred. Performance work stays closed. Carry open work in the packages when clearing this board for merge.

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
