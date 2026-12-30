# Campaign roadmap

## R · Rock outcrop, Armored Bare and Disturbed OSS

**Branch** `feature/distributed-hillslope-hydrology` · [Campaign and decisions](docs/work-packages/20261229_rock_outcrop/package.md)

**Goal** — Measure how exposed rock and soil transitions affect Cedar, implement the supported changes and verify the complete workflow on Forest.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · R10a–R10b | [Build soils across CONUS](docs/work-packages/20261229_rock_soil_builder/conus.md) in a separate change. Preserve the [R10 baseline](docs/work-packages/20261229_rock_outcrop/r10/README.md). | Top-horizon rock and exposed rubble affect inputs. Missing survey information never prevents a valid build. Record all assumptions. |
| RS5 and release review | [Verify actual projects](docs/work-packages/20261229_rock_soil_builder/package.md#sequence-and-review-gates) and [operational readiness](docs/work-packages/20261229_rock_outcrop/r10/handoff.md). | Review fully exposed sediment, protection margins, signed-in operations, release identities, recovery and Forest owner. |
| After approval | [R11–R13 and R15](docs/work-packages/20261229_rock_outcrop/package.md#phase-3--deploy-to-forest-and-verify) · Stage on Forest, verify Cedar and Blackwood and report. | Operator reviews evidence for adoption. R14 independent basins are follow-on work. |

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
