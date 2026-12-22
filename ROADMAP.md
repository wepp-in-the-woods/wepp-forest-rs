# Campaign roadmap

## Distributed hydrology · Coupled performance and fidelity

**Branch** `feature/distributed-hillslope-hydrology` · [2 m baseline](docs/work-packages/20261222_depth/package.md) · [Requirements](docs/requirements/distributed-hydrology-performance.md) · [Decks](docs/work-packages/20261221_hydrology_architecture/cases.csv)

**Goal** — Qualify the [S6 Wave-1 candidate](docs/work-packages/20261222_s6_station/package.md#handoff) within the 2× development median and 8× per-history budgets. Preserve S0 water limits of 2× and 4×.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Next · S7 | Qualify one coupled implementation on the authorized scope. | Verify stability, conservation, consumer compatibility and fresh release timings against S6. |
| Before promotion | Resolve mineral-dependent friction in the time-of-concentration report. | Keep the two 1143 dates and the [tributary switch](docs/work-packages/20261222_s6_station/package.md#watershed-timing) as regression cases. |
| Field | Obtain synchronized direct and toe discharge with saturation and drain state. | The measured duration distinguishes competing onset predictions. |
| Held | A06, the archive, H2637 and P181. | Separate authorization is required. |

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
