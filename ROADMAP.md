# Campaign roadmap

## Hourly subsurface hydrology for forest hillslopes

**Branch** `feature/distributed-hillslope-hydrology` · [D1–D8 work package](docs/work-packages/20261227_subsurface_hydrology/package.md) · [Controls and qualification](docs/work-packages/20261227_subsurface_hydrology/controls.md)

**Goal** — Qualify one conservative drainage and lateral flow calculation that captures Cedar’s autumn response, preserves summer water availability and protects Blackwood snow and discharge.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · D5 operator review | Review [resolution and response rankings](docs/work-packages/20261227_subsurface_hydrology/d5_sensitivity/README.md) and [thaw of surface ice without a front](docs/work-packages/20261227_subsurface_hydrology/d5_sensitivity/winter.md). | Resolve the winter question and agree on acceptable component, event and peak sensitivity. Keep the standing screens until a formal decision. |
| Blocked · D6 | Couple one qualified grid to [fixed hillslope controls](docs/work-packages/20261227_subsurface_hydrology/controls.md#development-panel). | Verify both modes, close all volumes and freeze the candidate and regression criteria. |
| Blocked · D7–D8 | Evaluate [Cedar, Blackwood and independent watersheds](docs/work-packages/20261227_subsurface_hydrology/controls.md#watershed-qualification). | Check gauge support for the [reserved sites](docs/work-packages/20261227_subsurface_hydrology/d1/README.md#d8-reservation) before scoring. |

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
