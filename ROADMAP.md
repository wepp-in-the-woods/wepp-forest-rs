# Campaign roadmap

## Surface and soil coupling for forest hillslopes

**Branch** `feature/distributed-hillslope-hydrology` · [D6 work package](docs/work-packages/20261227_subsurface_hydrology/package.md) · [U1–U8 sequence](docs/work-packages/20261227_subsurface_hydrology/coupling.md#execution-sequence) · [Fixed controls](docs/work-packages/20261227_subsurface_hydrology/controls.md)

**Goal** — Establish one causal exchange between distributed surface routing and integrated soil drainage. Preserve historical standard for paired replay.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · U4 review | Review the [live water transfers and timing comparison](docs/work-packages/20261227_subsurface_hydrology/u4/README.md). | Decide whether to retain the original wave for parity and carry the fixed forcing window as a separate numerical test. |
| U5 after review | Match the shipped distributed driver with its own soil law, then verify the integrated path against D6. | Check deterministic histories, event budgets and consumer timing, including daily normalization of hourly output. Measure long-profile cost before expanding coverage. |
| After hourly parity · U6 → U7 | Vary exchange spacing with drainage fixed at 450 s. Then test frost ordering at the selected spacing. | Quantify event, storage, thermal and runtime effects separately. Recheck spacing if frost changes the decision. |
| After qualification · U8 | Review D6 coverage, historical replay and consumer compatibility. | Decide whether to migrate, revise or retain the experiment. |

**Stop here** — Review U4 before starting U5. Preserve defaults, Cedar Kcb 0.80, Blackwood Kcb 0.95 and S12 precipitation ×1.20. Hold adoption, fitting, fire effects, sediment qualification and [S14–S16](docs/work-packages/20261223_blackwood_snow/package.md). D7 and D8 remain waived.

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
