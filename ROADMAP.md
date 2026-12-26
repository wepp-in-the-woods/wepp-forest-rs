# Campaign roadmap

## Hourly single-layer snowpack and Blackwood discharge

**Branch** `feature/distributed-hillslope-hydrology` · [Snowpack implementation](docs/work-packages/20261226_hourly_snowpack/package.md) · [Blackwood S13–S16](docs/work-packages/20261223_blackwood_snow/package.md)

**Goal** — Determine how well one hourly snowpack transfers across climates and gauged watersheds before considering more physics.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · N4 follow-up | Isolate the [first frost water gains](docs/work-packages/20261226_hourly_snowpack/n4/README.md#water-balance-failures-and-verification) at Niwot, CSS Lab and Snowbird. | Preserve the [station results](docs/work-packages/20261226_hourly_snowpack/n4/stations.html). Verify conservation before repeating the failed distributed comparisons. |
| Next · N5 | Replay [multiple gauged watersheds](docs/work-packages/20261226_hourly_snowpack/qualification.md#watershed-panel) with the same fixed-albedo pack. | Review transfer, storm response, seasonal discharge, balances, sediment and cost together before deciding on further physics. |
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
