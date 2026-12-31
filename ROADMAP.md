# Campaign roadmap

## R · Rock outcrop, Armored Bare and Disturbed OSS

**Branch** `feature/distributed-hillslope-hydrology` · [Campaign and decisions](docs/work-packages/20261229_rock_outcrop/package.md)

**Goal** — Measure how exposed rock and soil transitions affect Cedar, implement the supported changes and verify the complete workflow on Forest.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Before R13 | Update the [private Forest pair](docs/work-packages/20261229_rock_outcrop/r11/README.md) with the [R12 correction](docs/work-packages/20261229_rock_outcrop/r12/numerics.md). Recheck Cedar 741 and 822, both queued climate choices, access and rollback. | Verify the paired pins, document browser sign-in status and agree on the erosion control and Blackwood protection margins before scoring. |
| R13 and R15 | [Protect Blackwood, then publish the synthesis](docs/work-packages/20261229_rock_outcrop/package.md#phase-3--deploy-to-forest-and-verify). | Check historical forcing first, then climate options. Operator reviews adoption. R14 independent basins remain follow-on work. |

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
