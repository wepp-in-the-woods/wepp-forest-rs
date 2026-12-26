# WEPP-Forest modeling philosophy for working agents

**Seek the simplest representation that meets the scientific need. Use
the capacity to implement alternatives to test more explanations. Keep
only the complexity that earns its place in the evidence.**

Read [AGENTS.md](AGENTS.md), the [campaign board](ROADMAP.md) and the
[owning work package](docs/work-packages/README.md) before changing a
model. Use this guide to choose and explain an investigation within the
authorized scope. A promising result leaves the operator's decisions on
calibration, adoption, publication and defaults intact.

## Before writing code

Write down the decision the investigation should inform. Name the quantity,
place, scale, conditions and consequence of error. For a flood study, a
credible annual water yield still leaves peak magnitude, timing and sediment
delivery open.

Keep these questions separate in every comparison.

| Question | What to record |
| --- | --- |
| How much physical detail is represented? | States, mechanisms, closures, effective parameters and spatial and temporal resolution |
| Does the implementation solve its equations? | Analytic cases, independent balances, convergence and numerical uncertainty |
| Does it reproduce the system? | Observed internal processes and outputs, observation error, failures and transfer to other conditions |
| Is it practical to investigate and deploy? | Turnaround, total compute, memory, throughput, input burden and maintenance |

Reserve **fidelity** for agreement with a stated reference. Name the observations
and domain behind a physical claim. A match to native Forest establishes
implementation agreement. Two implementations can share the same physical
error. The [essay and references](papers/ai-accelerated-hydrological-modeling/README.md)
explain these distinctions.

## Run an adaptive investigation

1. **Reproduce the discrepancy.** Reuse matching archives. Identify the
   revision, inputs, observation mask, units, clock and first divergence.
   Check entering stocks, forcing, measurement support and numerical error
   before attributing a discrepancy to missing physics.
2. **Propose competing explanations.** Include the current model and the
   strongest simple alternative. For each candidate, predict a measurable
   difference and say what would count against it. If two explanations
   predict the same available measurements, identify the missing observation.
3. **Define the comparison before seeing the scores.** Fix histories,
   warmup, controls, evaluation dates, exclusions, metrics and material
   tradeoffs. Record previous exposure to the evaluation data. Reserve
   independent observations for stronger claims. When an unexpected pattern
   suggests a new test, keep the original result and label the new analysis
   exploratory.
4. **Implement only what the comparison needs.** Keep experimental variants
   isolated. Share forcing and scoring where appropriate. Check shared code
   against an independent calculation. If parallel work is authorized,
   separate candidate construction, verification and critique. Record
   substantive AI contributions and unresolved disagreements. Count shared
   assumptions when assessing independence.
5. **Test the mechanism before the outlet.** Compare on identical arrivals
   first, then check feedbacks through complete stateful histories. Report
   opposing changes in bias, timing, extremes and storage even when a pooled
   score improves. Include failed runs and explain every changed denominator.
6. **Make a decision within scope.** Recommend retaining, testing, revising
   or retiring each candidate. If the evidence is insufficient, state the
   limit on use and the next observation or experiment that could resolve it.
   Stop at the work package's review boundary.

### Example from snow modeling

An aging surface may absorb less sunlight simply because its average
albedo is higher. Compare the aging model with the inherited constant
and a constant estimated on the same training observations. Check
reflected sunlight, partition by season, then examine implications for
melt and discharge only in an authorized coupled study. The
[albedo investigation](papers/ai-accelerated-hydrological-modeling/README.md#42-snow-albedo)
shows why the choice of baseline changed the conclusion.

## Budget the whole experiment

Prefer an analytic update when its assumptions hold. Check sensitivity
before adding layers, shorter steps or iterations. A finer grid can also
require more steps per simulated hour. Measure the affected routine and
the whole workload on stated hardware with comparable outputs and workers.

Report elapsed time from hypothesis to checked result, the cost of the
planned ensemble and the expected deployment load. Parallel runs can
reduce elapsed time while consuming more resources. Preserve the ability
to rerun complete histories and investigate anomalous events.

## Leave evidence another person can challenge

Update the owning package and its index entry. Keep the board forward
looking. Preserve dated results, including negative findings and later
corrections. A reader should be able to find the chain from a claim to
a figure, the underlying rows, the scoring method, the exact run and
the source observations.

For an interactive study, give readers a human-readable HTML report
with a useful initial view, observed and simulated values in common
units, coverage, uncertainty, adverse cases and links to methods and
data. Check that the displayed numbers match the archived tables.
Follow the [viewer guide](docs/work-packages/20261223_pages_viewer/package.md).
Distinguish exploratory findings, independent checks and human decisions.
Leave the strongest unresolved objection visible.
