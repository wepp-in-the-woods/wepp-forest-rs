# Campaign roadmap

## Distributed hydrology · Mesh selection held

**Branch** `feature/distributed-hillslope-hydrology` · [Study decision](docs/work-packages/20261222_finite_release/decision.md) · [Requirements](docs/requirements/distributed-hydrology-performance.md)

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Sediment | [Test selective recovery](docs/work-packages/20261222_finite_release/decision.md#next-experiment) with contrasting tagged deposits and reversed feed order. | Class and source differences survive changes in contact, accessibility, rate and resolution. |
| Evidence | Seek synchronized discharge, class concentrations and retained masses across feed switches. | An independent sequence discriminates between release rules. |
| Field | Obtain synchronized direct and toe discharge with saturation and drain state. | The measured duration distinguishes competing onset predictions. |
| 2A.4 | Measure P11 work during rain and test skipping inactive regions against fixed 32. | Preserve consumer bytes and budgets, reach 2× native median and 4× per deck. |
| Held | Reserve A06, the archive, H2637 and P181 for separate authorization. | A frozen candidate passes the bounded gates. |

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
