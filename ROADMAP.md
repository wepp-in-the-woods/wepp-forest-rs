# Campaign roadmap

## Hourly subsurface hydrology for forest hillslopes

**Branch** `feature/distributed-hillslope-hydrology` · [D1–D8 work package](docs/work-packages/20261227_subsurface_hydrology/package.md) · [Controls and qualification](docs/work-packages/20261227_subsurface_hydrology/controls.md)

**Goal** — Qualify one conservative drainage and lateral flow calculation that captures Cedar’s autumn response, preserves summer water availability and protects Blackwood snow and discharge.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · D1 | Define state and flux ownership. Reproduce the [contact, clock and antecedent water checks](docs/work-packages/20261227_subsurface_hydrology/controls.md#first-checks). | The versioned control manifest and independent water ledger reproduce the reference histories. |
| Parallel · Evidence | Reserve independent D8 basins. Keep [N5 snowpack and numerical review](docs/work-packages/20261226_hourly_snowpack/n5/README.md) open. | Record observation coverage, prior use, masks and uncertainty before scoring. |
| D2–D4 · Drainage | Isolate the [95% conductivity rule](docs/work-packages/20261226_hourly_snowpack/surface/README.md#why-october-jumps), then test directional conductivity, competing fluxes and hourly integration. | Explain contact behavior and pass analytical and time-refinement checks. |
| D5–D6 · Hillslopes | Separate physical routing from OFEs and couple the candidate to [fixed hillslope controls](docs/work-packages/20261227_subsurface_hydrology/controls.md#development-panel). | Close volumes, verify regrouping, resolve grid sensitivity and freeze one candidate. |
| D7–D8 · Watersheds | Evaluate [Cedar, Blackwood and independent watersheds](docs/work-packages/20261227_subsurface_hydrology/controls.md#watershed-qualification). | Review physical outcomes, uncertainty and transferability before adoption. |

**Stop here** — Preserve defaults, Cedar Kcb 0.80, Blackwood Kcb 0.95 and S12 precipitation ×1.20. Hold fitting, fire effects, sediment qualification and [S14–S16](docs/work-packages/20261223_blackwood_snow/package.md) for review.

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
