# Campaign roadmap

## Distributed hydrology · Watershed evaluation

**Branch** `feature/distributed-hillslope-hydrology` · [S7 qualification](docs/work-packages/20261222_s7_wave1/package.md) · [Requirements](docs/requirements/distributed-hydrology-performance.md)

**Goal** — Evaluate the opt-in distributed model against observed watershed discharge and sediment. Keep the same inputs, parameterizations and channel model in the first comparison.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Next · S8 | Trace [Blackwood winter retention](docs/work-packages/20261222_s8_blackwood/calibration/storm/README.md) by elevation and snow state. | Separate precipitation timing, pack storage and surface and lateral delivery against individual storms. |
| Channel routing | Test an efficient conservative MC4 update against the [pulse and watershed results](docs/work-packages/20261222_s8_blackwood/calibration/mc4/README.md). | Resolve short reaches, keep accepted water and sediment intervals consistent, and check runtime before promotion. |
| Numerical stability | Qualify [deposition arithmetic at nearly steady flow](docs/work-packages/20261222_s8_blackwood/calibration/enhanced/h180.md). | Reproduce H180 with unchanged limits, check boundary cases and replay affected histories. |
| Sediment | Trace the Blackwood export deficit through hillslope supply, retention, remobilization and residence in the channel network. | Compare the observed event loads on dates with adequate runoff. Keep new sediment process assumptions separate. |
| Other watersheds | Inventory South Fork Bull Run and Cedar observations. Document geometry, forcing, coverage, score definitions and exclusions before the paired histories. | Outlet skill and uncertainties are reported separately for each watershed. |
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
