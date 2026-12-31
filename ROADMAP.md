# Campaign roadmap

## WBT variable-width hillslopes

**Branch** `feature/distributed-hillslope-hydrology` · [Stage reports and dependencies](docs/work-packages/20261231_wbt_variable_width_mofe/package.md)

**Goal** — Determine whether mapped flow width improves flood and sediment response at practical watershed cost. Author one interactive HTML report per stage here in Forest-RS.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | Review the [4b Cedar comparison](docs/work-packages/20261231_wbt_variable_width_mofe/stage4b/cedar.html) and sediment exceptions. | Operator authorizes Blackwood. |
| Waiting | 4c Blackwood → 4d synthesis | Each report receives its own operator review before the next study. |

**Stop here** — Hold before 4c. G2 remains experimental.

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
