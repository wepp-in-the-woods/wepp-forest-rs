# Campaign roadmap

## Distributed hydrology · Water performance before sediment

**Branch** `feature/distributed-hillslope-hydrology` · [2 m baseline](docs/work-packages/20261222_depth/package.md) · [Requirements](docs/requirements/distributed-hydrology-performance.md) · [Decks](docs/work-packages/20261221_hydrology_architecture/cases.csv)

**[S0 passed](docs/work-packages/20261222_s0_water/package.md).** Keep the water-only limits of ≤2× native for the five-deck median and ≤4× for each of the eight histories. Set coupled requirements after S4.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Next · S1–S2 | Drive [Wave-1](src/continuous/erosion.rs) with [accepted distributed flows](docs/work-packages/20261222_s0_water/package.md#handoff). Compare hourly, 30, 15, 10, 5 and 1 minute intervals with the transient reference. | Identify the resolution needed for stable event and period loads, peaks and recession. |
| S3–S4 | Reduce the hydrograph while preserving consequential changes. Resolve storage and transfer errors exposed by the comparison. | Preserve WEPP relationships, accepted water timing, five-class and source balances, and downstream delivery. |
| S5 | Measure the complete model against native, including P11 chemistry and reports. | Set new coupled runtime requirements from the measured costs and fidelity. |
| S6–S7 | Optimize against those requirements, then qualify the coupled model. | Verify performance, stability, conservation and compatibility on the authorized scope. |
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
