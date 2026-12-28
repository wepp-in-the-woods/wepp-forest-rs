# Campaign roadmap

## Forest hillslope hydrology

**Branch** `feature/distributed-hillslope-hydrology` · [D6 decision](docs/work-packages/20261227_subsurface_hydrology/package.md#current-handoff) · [Interactive D6 report](docs/work-packages/20261227_subsurface_hydrology/d6/lateral-flow.html)

**Goal** — Evaluate distributed hydrology with D6 on Blackwood and Cedar while preserving the [hillslope performance budget](docs/work-packages/20261227_subsurface_hydrology/controls.md#d6-performance-requirement).

| When | Next action | Ready to move on when |
| --- | --- | --- |
| D7 · next | Freeze [observation masks and Blackwood protection limits](docs/work-packages/20261227_subsurface_hydrology/controls.md#watershed-qualification) before scoring. Use the [branch defaults](docs/work-packages/20261227_subsurface_hydrology/integration/defaults.md) for both full histories. Pin hourly Harder–Pomeroy and the single-layer pack in every arm. Compare with the previous distributed executable and explicit standard hydrology. | Review outlet flow, snow, ET, groundwater, event timing, physical balances and cost under fixed calibration. Document regressions separately by basin. |

Hold D8, fitting, fire effects, sediment qualification and [S14–S16](docs/work-packages/20261223_blackwood_snow/package.md). Reopen [U6–U8](docs/work-packages/20261227_subsurface_hydrology/coupling.md#execution-sequence) only for a specific timing question.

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
