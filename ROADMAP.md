# Campaign roadmap

## Stage 2A.1 — Distributed hydrology hardening

**Branch** `feature/distributed-hillslope-hydrology` · [Work package](docs/work-packages/20261221_hydrology_hardening/package.md) · [Requirements](docs/requirements/distributed-hydrology-performance.md)

**Goal** — Target 2× native Forest runtime with a 4× limit. Check water and sediment conservation to 10⁻⁷ relative per event.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | Follow the [H08 handoff](docs/work-packages/20261221_hydrology_hardening/decision.md#conditions-for-reconsideration) to investigate liquid stock and flux precision across days on 1641 and 485. | Independent event, week and union water budgets meet 10⁻⁷. |
| In parallel | Refine short reaches and shear gradients. Profile P11 sediment replay, memory and ledger output separately. | Physical evidence supports erosion and peak decisions and the selected grid meets cost requirements. |
| Held | A06 requires separate authorization and a frozen candidate. | The physical, product and cost gates support final verification. |

**Stop here** — Reserve full H2637 and P181 for A06. Keep solver comparisons and production defaults separate.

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
