# Campaign roadmap

## Hourly subsurface hydrology for forest hillslopes

**Branch** `feature/distributed-hillslope-hydrology` · [D1–D8 work package](docs/work-packages/20261227_subsurface_hydrology/package.md) · [Controls and qualification](docs/work-packages/20261227_subsurface_hydrology/controls.md)

**Goal** — Adopt synchronized integrated drainage at 1 m soil spacing and 8 intervals/hour after the remaining hillslope checks. The operator accepted the [D5 numerical tradeoff](docs/work-packages/20261227_subsurface_hydrology/package.md#current-handoff) and waived routed and independent watershed stages D7 and D8.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · Melt | Review the [surface-only thaw results and peak changes](docs/work-packages/20261227_subsurface_hydrology/d5_thaw/README.md). | Agree on the melt treatment to apply from the first hour of both histories. |
| After melt · D6 | Couple the selected calculation to the [75 hillslope pairs](docs/work-packages/20261227_subsurface_hydrology/d6/README.md). | Verify both modes, layer fluxes, management invariance, physical balances and cost. |
| After melt · Report | Author [one interactive lateral flow investigation](docs/work-packages/20261227_subsurface_hydrology/d6/README.md#one-interactive-report-after-melt-resolution) alongside D6. | Include matched layer comparisons, numerical limits, source data and offline checks. |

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
