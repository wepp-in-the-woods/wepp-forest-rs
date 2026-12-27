# Campaign roadmap

## Surface and soil coupling for forest hillslopes

**Branch** `feature/distributed-hillslope-hydrology` · [D6 work package](docs/work-packages/20261227_subsurface_hydrology/package.md) · [U1–U8 sequence](docs/work-packages/20261227_subsurface_hydrology/coupling.md#execution-sequence) · [Fixed controls](docs/work-packages/20261227_subsurface_hydrology/controls.md)

**Goal** — Establish one causal exchange between distributed surface routing and integrated soil drainage. Preserve historical standard for paired replay.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · U2 review | Review the [local winter schedule and arrival timing](docs/work-packages/20261227_subsurface_hydrology/u12/README.md) in the [interactive replay](docs/work-packages/20261227_subsurface_hydrology/d6/lateral-flow.html#winter-clock). | Decide whether to preserve the distributed supply rule, reproduce the existing wave first and test the fixed forcing window separately. Hold U3 pending review. |
| In parallel | Verify physical mapping, reporting overlap, reference histories and independent water ledgers. | Equivalent subdivisions preserve geometry. Real boundaries and transferred volumes survive mapping before U4. |
| After timing review · U3 → U4 → U5 | Resume the wave, connect soil at hour close, then reproduce both distributed references. | Accepted histories are causal, deterministic and balanced. Review cost on a long profile before expanding coverage. |
| After hourly parity · U6 → U7 | Vary exchange spacing with drainage fixed at 450 s. Then test frost ordering at the selected spacing. | Quantify event, storage, thermal and runtime effects separately. Recheck spacing if frost changes the decision. |
| After qualification · U8 | Review D6 coverage, historical replay and consumer compatibility. | Decide whether to migrate, revise or retain the experiment. |

**Stop here** — First review after U2. Preserve defaults, Cedar Kcb 0.80, Blackwood Kcb 0.95 and S12 precipitation ×1.20. Hold adoption, fitting, fire effects, sediment qualification and [S14–S16](docs/work-packages/20261223_blackwood_snow/package.md). D7 and D8 remain waived.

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
