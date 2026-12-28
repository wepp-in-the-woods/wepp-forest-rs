# Campaign roadmap

## Forest hillslope hydrology

**Branch** `feature/distributed-hillslope-hydrology` · [D6 decision](docs/work-packages/20261227_subsurface_hydrology/package.md#current-handoff) · [Interactive D6 report](docs/work-packages/20261227_subsurface_hydrology/d6/lateral-flow.html)

**Goal** — Assess the current distributed D6 and hourly snow model through broader use while preserving the [hillslope performance budget](docs/work-packages/20261227_subsurface_hydrology/controls.md#d6-performance-requirement).

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Before proposing new processes | Retain the current model and project settings. Use the [Cedar conclusions](docs/work-packages/20261227_subsurface_hydrology/d7b/factorial/cedar.html#conclusions) and [Blackwood comparison](docs/work-packages/20261227_subsurface_hydrology/d7a/blackwood.html) as references for broader assessment. | Consider a separate campaign if consequential errors recur across watersheds and independent observations can distinguish their causes. |

D8 remains waived. Defer Cedar storm attribution, additional fitting, fire effects, sediment qualification and [S14–S16](docs/work-packages/20261223_blackwood_snow/package.md). Reopen [U6–U8](docs/work-packages/20261227_subsurface_hydrology/coupling.md#execution-sequence) only for a specific timing question.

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
