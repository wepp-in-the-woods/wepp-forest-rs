# Stage 2A · Distributed hydrology architecture

**A01–A05 complete · A06 held · 21 December 2026** · `feature/distributed-hillslope-hydrology`

[Performance requirements](../../requirements/distributed-hydrology-performance.md) ·
[Stage 1 handoff](../20261221_distributed_hydrology/qualification.md) ·
[Campaign board](../../../ROADMAP.md)

[A05 decision and evidence](decision.md) · [Frozen protocol and reproduction](protocol.md)

**Hold before A06.** Sparse replay at 20 m achieved 0.975× median native
cost and 3.315× at p95. Two decks exceeded 2×. Water failed the event
criterion even at fixed resolution, and coarsening changed detachment.
Keep sparse replay in the opt-in trial. No spacing qualifies.

**Next investigation** — Isolate soil precision on 1641, then repeat the
independent budgets. Resolve shear and peak sensitivity on 925, P11 and
P395 before freezing a mesh. The [handoff](decision.md#handoff) lists
the conditions for reconsideration.

## Starting point

Freeze the [Stage 1 evidence](../20261221_distributed_hydrology/pairs.csv)
at `8b3ef644d34a409b620241dbf26dfcbb082f8b45`. Of 424 hourly multi-OFE
cases, 423 finished. Median paired slowdown was 91.7× versus unselected
Rust. All 459 completed unselected comparisons matched. The independent
daily checks passed. Stage 1 left event-scale precision and production cost
open for A01–A05.

| Role | Pin and selection |
|---|---|
| Production timing baseline | Forest `b96bfced25b7388e930100693f5549df93375a99`, `release/wepp_261207_hill`, SHA-256 `3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7` |
| Rust control | `173f487f5c79a608865d7c9fc9c0956d915071c7`, selector unset |
| Measured 32-strip trial | `beda897596924df721f208acbde3e44b3494c27a`, `WEPP_DISTRIBUTED=1` |
| A03 mesh | `90d41576`, locked release builds, five scratch spacings and 32-strip control |
| A04 sparse replay | `af763c8e`, locked release builds at 20 m and 5 m, ordinary release compatibility checked with selector unset and fixed 32 |

**Reserve H2637 and Hangman P181 (1536) for final verification.** Their
[stopped prefixes](../20261221_distributed_hydrology/prefixes.csv) end
at 2006/358 and 2017/077. Neither is a restart checkpoint. Keep the
Stage 1 full driver and default archive sweep out of the development loop.

## Development cases

From the repository root, verify the archived manifests and reproduce
[the case list](cases.csv) without launching any model.

```bash
pkg=docs/work-packages/20261221_hydrology_architecture
python3 -B "$pkg/plan.py" | diff -u "$pkg/cases.csv" -
```

The planner uses the [inventory](../../../diagnostics/hillslopes/inventory.csv)
and [staging checks](../../../tools/stage_hillslope.py). Times in the list
are Stage 1 measurements only. Use fresh scratch directories for each
binary and repetition, particularly for create-only chemistry ledgers.

| When | IDs or fixture | Question |
|---|---|---|
| Each iteration | 1, 925 | Do the single agricultural OFE and two-OFE eroding hillslope retain their behavior? |
| Each iteration | 1641 | Does retention still produce a dry outlet without deleting stored water or sediment? |
| Each iteration | 1617, 1660 | What do tile drainage, suspended sediment and dissolved and attached source tracking cost? |
| Architecture milestones | 459 on 2009/001, 485 on 2011/105 | How do winter release, depression storage and return affect runoff and peak timing? |
| Architecture milestones | 1143 on 2025/074 and 2025/352 | Does P395 retain its shear and erosion response with direct flow and upstream return? |
| Focused tests | Uniform plane, 1–40 subdivisions, 19 unequal widths, late pulse, dry receiver, freeze and thaw, tagged pass | Separate physical resolution from OFE count. Exercise common faces, recession, rollover, deposition and reception. |

Use the complete preceding history for each measured event. A shorter
fixture may use a verified restart only after reproducing uninterrupted
stocks, forcing, arrivals and exports. For a mesh change, regenerate the
history on that mesh. Synthetic stress fixtures can combine short reaches,
many wet days and source tags without replaying either stopped deck.

## Work sequence

| ID | Work | Evidence needed to proceed |
|---|---|---|
| A01 | Establish cost and prediction baselines. | Reproducible native, Rust control and frozen trial timings. Freeze workloads, event windows and scoring. Document any unsupported features. |
| A02 | Profile the same inputs in scratch. | Partition wave, soil, erosion, source mixing, constituent and reporting time. Count active cells, steps limited by CFL or arrivals, source records, allocations and history bytes. Reconcile instrumented results with clean runs. |
| A03 | Replace fixed strip count in the trial with a physical mesh. | Compare fixed 32 and the target lengths below. Demonstrate seam conservation, stable stocks, matched consumers and refinement. Report time and memory per deck. |
| A04 | Address the largest remaining measured cost. | Compare one change at a time with A03. Keep or reject each on physical checks and end-to-end time. |
| A05 | Decide whether to retain the architecture. | Publish timing distributions, prediction changes, independent event budgets and unresolved cases. If the 4× limit is missed, identify the next structural change. |
| A06 | Final verification of a frozen candidate only. | Run the Cargo gates, archive and long histories below. Record a decision on eligibility for a later solver comparison. |

### A03 · Physical cell size

For each OFE of length L, try target spacings of 1, 2, 5, 10 and 20 m.
These are exploratory points. Choose no default from this list.

```text
N = max(1, ceil(L / target_spacing))
dx = L / N
cell area = width × dx
```

Keep each soil and management boundary. Give a short OFE one full-length
cell. Test lengths immediately below, at and above spacing multiples.
Include one-cell donors and receivers with different widths. Report the
actual spacing distribution, effective CFL steps and measured work.
Rediscretize slope samples at the new cell centers. Repeat subdivision
checks with matched physical dx and then refine dx independently.

[Wave and step records](../../../src/continuous/wave.rs),
[soil room](../../../src/continuous/hourly.rs),
[timed sediment](../../../src/continuous/erosion/timed.rs) and
[runon chemistry](../../../src/continuous/wq/runon.rs) share strip indices.
Give them one consistent mesh per OFE. Check the [peak estimator](../../../src/continuous/peakflow.rs)
where it reads the timed strips. Preserve its own grid and the independent
[furrow control](../../../src/continuous/furrow.rs). A global change to
`CELLS` would change unrelated controls.

### A04 · Alternatives to investigate only when indicated

- If dry work dominates, schedule inactive reaches at their next physical
  change. Include upstream arrivals, toe return and stored water.
- If upstream arrivals dominate, test conservative local stepping. Keep
  release and acceptance clocks, transit and the effects of pulse shape
  on entry and shear. The existing solver already takes local CFL steps.
- If erosion or storage dominates, test reusable buffers, streamed accepted
  steps or sparse source records. Compare five classes and source-day
  chemistry. Merging source days previously changed reported sediment.
- If explicit recession dominates, test conservative recession shortcuts
  against overlapping storms. If reach resolution still dominates, evaluate
  a reduced-order reach separately against the same physical checks.

### A06 · Final verification and stop (held)

Freeze the selected architecture and decision tolerances before the expensive
runs. Run `cargo test --workspace --locked` and `cargo build --release --locked`.
Replay the [Stage 1 matrix](../20261221_distributed_hydrology/package.md#acceptance-matrix)
with explicit candidate selection, including H2637 through 2020 and P181
through 2024 from day one. Check the three H2637 events and common prefix
dates. Record complete totals and endpoint inventories separately from
the historical partial reference. Never label a candidate run as a completed
32-strip baseline. Preserve the unsupported controls and reader checks.

Stop at the architecture decision. TVD–MacCormack and MUSCL comparisons,
a default change, publication and deployment remain separate decisions.
