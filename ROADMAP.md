# Campaign roadmap

## Forest hillslope hydrology

**Branch** `feature/distributed-hillslope-hydrology` · [D6 decision](docs/work-packages/20261227_subsurface_hydrology/package.md#current-handoff) · [Interactive D6 report](docs/work-packages/20261227_subsurface_hydrology/d6/lateral-flow.html)

**Goal** — Evaluate distributed hydrology with D6 on Blackwood and Cedar while preserving the [hillslope performance budget](docs/work-packages/20261227_subsurface_hydrology/controls.md#d6-performance-requirement).

| When | Next action | Ready to move on when |
| --- | --- | --- |
| D7b · Cedar review | [Review terrain depth and storage assumptions](docs/work-packages/20261227_subsurface_hydrology/d7b/regolith/regolith.html). Check independent evidence for shallow connected soils before revising any depth. [Inspect the eight runs](docs/work-packages/20261227_subsurface_hydrology/d7b/factorial/cedar.html) and [compare C with G](docs/work-packages/20261227_subsurface_hydrology/d7b/factorial/README.md). | Decide whether to trace the October 1994 runoff deficit on matched standard and prior distributed controls. Keep current settings pending review. |

Hold D8, additional fitting, fire effects, sediment qualification and [S14–S16](docs/work-packages/20261223_blackwood_snow/package.md). Reopen [U6–U8](docs/work-packages/20261227_subsurface_hydrology/coupling.md#execution-sequence) only for a specific timing question.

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
