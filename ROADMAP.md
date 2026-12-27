# Campaign roadmap

## Hourly single-layer snowpack and Blackwood discharge

**Branch** `feature/distributed-hillslope-hydrology` · [Snowpack implementation](docs/work-packages/20261226_hourly_snowpack/package.md) · [Blackwood S13–S16](docs/work-packages/20261223_blackwood_snow/package.md)

**Goal** — Determine how well one hourly snowpack transfers across climates and gauged watersheds before considering more physics.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · Operator review | Review the [paired watershed and station report](docs/work-packages/20261226_hourly_snowpack/n5/transfer.html), [evidence](docs/work-packages/20261226_hourly_snowpack/n5/README.md) and [numerical sensitivity](docs/work-packages/20261226_hourly_snowpack/n5/precision.md). | Decide whether to qualify a separate numerical repair and select a snow-dominated holdout basin. Keep defaults and calibration fixed. |
| Review · Cedar timing | Review the [spacing evidence](docs/work-packages/20261226_hourly_snowpack/spacing/README.md) and [interactive profiles](docs/work-packages/20261226_hourly_snowpack/spacing/spacing.html). Keep Cedar Kcb 0.80 and Blackwood 0.95. Test coupled soil cells independent of management boundaries, including uptake, surface return and reinfiltration. Check wet Blackwood storm timing and Cedar hills 341, 601 and 421. | Require stable seasonal ET, water stocks and event pathways under regrouping and grid refinement before [routed qualification](docs/work-packages/20261226_hourly_snowpack/qualification.md#shared-melt-physics-and-blackwood-protection). Check winter activation, [management discrepancies](docs/work-packages/20261226_hourly_snowpack/roots/README.md) and standard rounding separately. Defer fire effects. |
| On hold · S14–S16 | Return to [connected attribution](docs/work-packages/20261223_blackwood_snow/package.md#s14-fixed-input-attribution), precipitation adjustment and final qualification. | Operator reviews the generalization study and selects the next investigation. |

**Stop here** — Preserve production defaults, legacy albedo 0.50 and Blackwood S12 precipitation ×1.20. Hold further fitting, added physical processes and adoption for review.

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
