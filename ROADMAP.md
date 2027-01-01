# Campaign roadmap

## WBT variable-width hillslopes

**Branch** `feature/distributed-hillslope-hydrology` · [Stage reports and dependencies](docs/work-packages/20261231_wbt_variable_width_mofe/package.md)

**Goal** — Determine whether mapped flow width improves flood and sediment response at practical watershed cost. Author one interactive HTML report per stage here in Forest-RS.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | Test [shorter surface steps during first arrival](docs/work-packages/20261231_wbt_variable_width_mofe/stage4c/hourly/transfer.md) on 350, 548 and 581 in scratch. Check [both geometries](docs/work-packages/20261231_wbt_variable_width_mofe/stage4c/hourly/length.html), especially rectangular 350. Keep erosion hourly and coupling experimental. | Check all five classes, internal redistribution and the 350 and 548 storms against the [adopted solver](docs/work-packages/20261231_wbt_variable_width_mofe/stage4c/hourly/adoption.md). The paired budget remains unmet. |
| Waiting | Blackwood full histories and report → 4d synthesis | Operator review before resuming watershed experiments and again before synthesis. |

**Stop here** — Keep H2–H6, watershed runs and 4d on hold for operator review. G2 remains experimental.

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
