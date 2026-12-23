# Campaign roadmap

## Blackwood snow and seasonal discharge

**Branch** `feature/distributed-hillslope-hydrology` · [S13–S16 work package](docs/work-packages/20261223_blackwood_snow/package.md)

**Goal** — Explain excess winter liquid and missing spring discharge. Test precipitation adjustment after identifying where the water goes.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · Operator review | Review [S13 findings and proposed experiments](docs/work-packages/20261223_blackwood_snow/package.md#operator-review). Prioritize the [pre-March 2022 snow deficit](docs/work-packages/20261223_blackwood_snow/spatial/README.md) alongside the 2017 and 2018 flood responses. Check [wepp_260430 balance gaps](docs/work-packages/20261223_blackwood_snow/forest/README.md#physical-checks) and [in-basin evidence](docs/work-packages/20261223_blackwood_snow/observations.md) before choosing a mechanism. | Operator selects the next investigation or closes it. |
| On hold · S14 | If authorized, test the smallest supported mechanism at fixed S12 inputs. | Independent observations and water accounting support the change, or close the hypothesis. |
| Later · S15–S16 | Isolate precipitation adjustment, then [qualify both Rust modes](docs/work-packages/20261223_blackwood_snow/package.md#s16-qualification). | Separate forcing and model effects on snow, discharge, sediment and cost. |

**Stop here** — Hold physics and precipitation fixed pending operator review. Distributed remains opt-in.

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
