# Campaign roadmap

## Blackwood snow and seasonal discharge

**Branch** `feature/distributed-hillslope-hydrology` · [S13–S16 work package](docs/work-packages/20261223_blackwood_snow/package.md)

**Goal** — Explain excess winter liquid and missing spring discharge. Test precipitation adjustment after identifying where the water goes.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · Operator review | Review the [fitted watershed comparison](docs/work-packages/20261223_blackwood_snow/watershed/watershed.html) and [findings](docs/work-packages/20261223_blackwood_snow/watershed/README.md) alongside [station sensitivity](docs/work-packages/20261223_blackwood_snow/calibration/README.md). | Operator selects the next diagnostic. Hold adoption and further calibration. |
| Now · Spring retention | Review the [dry spells and wet-day replays](docs/work-packages/20261223_blackwood_snow/retention/retention.html) and [physical checks](docs/work-packages/20261223_blackwood_snow/retention/README.md). Keep smoothed daily temperature and S12 settings. | Operator reviews the [single-layer design](docs/work-packages/20261223_blackwood_snow/retention/architecture.md) before a station experiment with zero storage and a 1% pore-space reference. |
| On hold · S14 basin attribution | On connected hillslopes, separate hourly rain and snow from liquid held in the pack on identical starting states, including the 2005, 2017 and 2018 floods. | Independent phase and outflow evidence explains excess retention or closes the hypothesis. |
| Later · S15–S16 | Isolate precipitation adjustment, then [qualify both Rust modes](docs/work-packages/20261223_blackwood_snow/package.md#s16-qualification). | Separate forcing and model effects on snow, discharge, sediment and cost. |

**Stop here** — Keep the default phase rule and precipitation unchanged pending review. Distributed hydrology and hourly Harder–Pomeroy remain opt-in.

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
