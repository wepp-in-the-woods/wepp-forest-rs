# Campaign roadmap

## Surface and soil coupling for forest hillslopes

**Branch** `feature/distributed-hillslope-hydrology` · [D6 handoff](docs/work-packages/20261227_subsurface_hydrology/package.md#current-handoff) · [Performance requirement](docs/work-packages/20261227_subsurface_hydrology/controls.md#d6-performance-requirement) · [Coupling sequence](docs/work-packages/20261227_subsurface_hydrology/coupling.md#execution-sequence)

**Goal** — Keep watershed runs practical while improving drainage and preserving causal, conservative surface exchange.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · D6 review | Retain compact D6 on source OFEs. Review [storage and slope sensitivity](docs/work-packages/20261227_subsurface_hydrology/d6_volumes/README.md) alongside the [six-hill layer audit](docs/work-packages/20261227_subsurface_hydrology/d6/closure.csv). | Decide whether source-grid flux traces on Blackwood 101 and 561 could change the drainage decision. |
| Before adoption | Review flux attribution, cost, unsupported configurations and the effect of source geometry on runoff and ET. | Operator accepts the physical limitations and supported use cases. |
| U6–U8 blocked | Reconsider exchange spacing, frost ordering and migration only after performance review. | Operator accepts feasibility and identifies a practical reason for finer timing. |

**Stop here** — Hold new simulations for review. Preserve defaults, Cedar Kcb 0.80, Blackwood Kcb 0.95 and S12 precipitation ×1.20. Hold adoption, fitting, fire effects, sediment qualification and [S14–S16](docs/work-packages/20261223_blackwood_snow/package.md). D7 and D8 remain waived.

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
