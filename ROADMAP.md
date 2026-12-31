# Campaign roadmap

## R · Rock outcrop, Armored Bare and Disturbed OSS

**Branch** `feature/distributed-hillslope-hydrology` · [Campaign and decisions](docs/work-packages/20261229_rock_outcrop/package.md)

**Goal** — Measure how exposed rock and soil transitions affect Cedar, implement the supported changes and verify the complete workflow on Forest.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Before R13 scoring | Agree the [erosion control and protection margins](docs/work-packages/20261229_rock_outcrop/r13/plan.md). | Compare the revised profiles and frozen erosion lookup against the [verified 1980–2025 reference](docs/work-packages/20261229_rock_outcrop/r13/README.md). |
| R13 climate integration | Resolve [Daymet solar overflow](docs/work-packages/20261229_rock_outcrop/r13/README.md#why-three-daymet-pairs-failed) in CLIGEN. | Repeat both profiles on 549, 581 and 591 with an approved build. Cross the four hills with both modes. |
| After R13 | [R15 synthesis and operator review](docs/work-packages/20261229_rock_outcrop/package.md#phase-3--deploy-to-forest-and-verify). | Decide adoption. R14 independent basins remain follow-on work. |

**Review gate** — Keep the preset unavailable until project verification. Runon partition stays deferred. Performance is accepted as measured. Carry open work in the packages when clearing this board for merge.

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
