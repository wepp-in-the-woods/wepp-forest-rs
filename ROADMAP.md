# Campaign roadmap

## R · Rock outcrop, Armored Bare and Disturbed OSS

**Branch** `feature/distributed-hillslope-hydrology` · [Campaign and decisions](docs/work-packages/20261229_rock_outcrop/package.md)

**Goal** — Measure how exposed rock and soil transitions affect Cedar, implement the supported changes and verify the complete workflow on Forest.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · R8 and RS4 review | [Review full-rock sediment](docs/work-packages/20261229_rock_outcrop/r8/README.md#why-the-fully-exposed-cases-differ). [Review national exceptions](docs/work-packages/20261229_rock_soil_builder/rs4/README.md) and [R7 staging limits](docs/work-packages/20261229_rock_outcrop/r7/README.md). | Decide on canopy demand, transport texture, weathered contacts, rubble, uncertain rock and incomplete shares before integration. |
| R9–R10 | [Implementation](docs/work-packages/20261229_rock_outcrop/package.md#phase-2--implementation) · Integrate approved soils and both weather inputs. Complete RS5 project checks. | A pinned local `disturbed-oss` project passes both climate paths. |
| After R10 | [R11–R15](docs/work-packages/20261229_rock_outcrop/package.md#phase-3--deploy-to-forest-and-verify) · Stage on Forest, verify hillslopes, watersheds and rollback. | Operator reviews evidence for adoption. |

**Review gate** — Review the R8 full-rock comparison and RS4 exceptions before project integration. Require both soil and climate evidence before R10. Runon partition stays deferred. Performance work stays closed. Carry open work in the packages when clearing this board for merge.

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
