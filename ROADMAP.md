# Campaign roadmap

## Distributed hydrology · Watershed evaluation

**Branch** `feature/distributed-hillslope-hydrology` · [S7 qualification](docs/work-packages/20261222_s7_wave1/package.md) · [Requirements](docs/requirements/distributed-hydrology-performance.md)

**Goal** — Evaluate the opt-in distributed model against observed watershed discharge and sediment. Keep the same inputs, parameterizations and channel model in the first comparison.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Next · S8 | Confirm [Blackwood Creek](docs/work-packages/20261222_s8_blackwood/package.md) outlet geometry and inventory South Fork Bull Run and Cedar observations. Freeze gauge coverage, scoring windows, metrics and exclusions. | Comparable forcing, evaluation periods, outlet locations, measurement types and observation frequencies are documented. |
| S8 comparison | Regenerate both sets of passes and route complete histories. Compare volume, peaks, timing, event sediment and missed events before fitting. | Outlet skill and uncertainties are reported separately for each watershed. |
| Later | Calibrate where warranted and evaluate on independent observations. | Changes address demonstrated deficiencies. Revisit the optional TOC report only if needed. |
| Held | A06, the archive sweep and P181. | Separate authorization is required. |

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
