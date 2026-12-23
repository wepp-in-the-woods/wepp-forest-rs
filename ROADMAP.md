# Campaign roadmap

## Blackwood flood performance and discharge attribution

**Branch** `feature/distributed-hillslope-hydrology` · [S9–S12 work package](docs/work-packages/20261223_blackwood_diagnosis/package.md) · [Requirements](docs/requirements/distributed-hydrology-performance.md)

**Goal** — Improve flood routing and identify where the uncalibrated Blackwood discharge fit diverges from Fortran 260430.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · S9 | [Test MC4 short-reach delay and storm duration separately](docs/work-packages/20261223_blackwood_diagnosis/package.md#s9--flood-performance). | Compare timing, volume, stability and runtime against pulse tests, fine routing and observed floods. |
| Then · S10 | [Resolve the experimental Reynolds ambiguity](docs/work-packages/20261223_blackwood_diagnosis/package.md#s10--reynolds-ambiguity). | Demonstrate a defensible branch choice or document the hold. Keep Forest resistance in S7. |
| S11 | [Fix zero-flow export in standard S7](docs/work-packages/20261223_blackwood_diagnosis/package.md#s11--restore-the-standard-rust-control). | Check 590 successful hills against released 1.3.3 and complete all 601 plus routing in both Rust modes. |
| After S11 · S12 | [Compare 260430, S7 standard and S7 distributed](docs/work-packages/20261223_blackwood_diagnosis/package.md#s12--explain-the-uncalibrated-fit-gap) on original inputs. | Account for seasonal and event gains and losses, starting with April–July. |
| Deferred | [Snow and follow-up studies](docs/work-packages/20261223_blackwood_diagnosis/package.md#deferred-work). | Review attribution before scoping snow. A06, the archive sweep and P181 remain held. |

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
