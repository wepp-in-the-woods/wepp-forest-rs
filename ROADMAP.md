# Campaign roadmap

## Stage 2A.1 — Distributed hydrology hardening

**Branch** `feature/distributed-hillslope-hydrology` · [Work package](docs/work-packages/20261221_hydrology_hardening/package.md) · [Requirements](docs/requirements/distributed-hydrology-performance.md)

**Goal** — Target 2× native Forest runtime with a 4× limit. Check water and sediment conservation to 10⁻⁷ relative per event.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | Establish matched baselines and trace layer stock rounding and deep drainage on 1641 using the [A05 evidence](docs/work-packages/20261221_hydrology_architecture/decision.md). | Independent water budgets meet the event target and inherited controls remain accounted for. |
| In parallel | Resolve mesh sensitivity on 925, P11 and P395. Measure the remaining P11 chemistry cost. | Refinement supports erosion and peak decisions with all consumers and sources intact. |
| Held | A06 requires a separately authorized frozen candidate. | Both physical and cost gates support final verification. |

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
