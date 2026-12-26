# Campaign roadmap

## Hourly single-layer snowpack and Blackwood discharge

**Branch** `feature/distributed-hillslope-hydrology` · [Snowpack implementation](docs/work-packages/20261226_hourly_snowpack/package.md) · [Blackwood S13–S16](docs/work-packages/20261223_blackwood_snow/package.md)

**Goal** — Determine how well one hourly snowpack transfers across climates and gauged watersheds before considering more physics.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · N1 | Implement the [analytic column](docs/work-packages/20261226_hourly_snowpack/package.md#hourly-contract) and verify the [four controls](docs/work-packages/20261226_hourly_snowpack/controls.md). | Hourly and winter balances close in both precisions. Col de Porte histories reproduce under supplied fluxes. |
| In parallel · N2 | Qualify [operational radiation](docs/work-packages/20261226_hourly_snowpack/package.md#radiation-boundary) and prepare the [observation panels](docs/work-packages/20261226_hourly_snowpack/qualification.md). | The estimator uses deterministic project inputs. The station and gauge samples are documented. |
| Next · N3 | Integrate the opt-in pack on hillslopes and channels. | Legacy decks reproduce. Candidate settings and evaluation protocol are frozen. |
| Then · N4–N5 | Evaluate [expanded SNOTEL sites](docs/work-packages/20261226_hourly_snowpack/qualification.md#station-panel) and [multiple gauged watersheds](docs/work-packages/20261226_hourly_snowpack/qualification.md#watershed-panel). | Review transfer, storm response, seasonal discharge, balances, sediment and cost together. |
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
