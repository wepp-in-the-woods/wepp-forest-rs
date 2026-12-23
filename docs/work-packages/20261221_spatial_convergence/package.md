# Stage 2A.3 · Spatial convergence and mesh selection

Started 21 December 2026 on `feature/distributed-hillslope-hydrology`
at eb877094c7fc7b7aa003906edee97cd20aba523e. **Complete locally. Mesh selection held.**
[Decision and next experiment](decision.md) · [Methods](methods.md).
A06 held.

Use [W06](../20261221_conservative_water_state/decision.md) model
716195208cb3180badb45b9b36b46099d9d30dee. Later changes through handoff
are tests and documentation. Compare **within** the corrected f64 model.
Keep [H08](../20261221_hydrology_hardening/decision.md) and W06 precision
pairs historical. Follow [DH](../../requirements/distributed-hydrology.md),
[performance](../../requirements/distributed-hydrology-performance.md)
and the [A05 protocol](../20261221_hydrology_architecture/protocol.md).
Use only the [eight histories](../20261221_hydrology_architecture/cases.csv)
from day one and independent fixtures. No changes to production defaults,
selectors, physics, precision, sources, reporting, furrows or Forest. No
optimization, archive, H2637, P181, solver comparison or publication.

## Frozen comparisons

1. S01 verify input digests, builders, binary identities and realized cells.
   Repeat 32 per OFE, 5 and 20 m. Keep the ordinary trial as a reproducible
   decision comparator. No reference run is field truth.
2. S02 test analytical rise, equilibrium and recession, common-clock
   subdivision and unequal-width transfers. Hypothesis: a seam can delay
   intake relative to an interior face. Separate the release clock from
   local infiltration, transit, mixing and different soil owners.
3. S03 compare equal strips with N = max(1, ceil(L / target)), targets
   20, 10, 5, 2 and 1 m. Refine actual counts by doubling on sensitive
   reaches. Require three distinct grids and inspect both successive
   differences, sign, shrinking error against analytical solutions where
   available and remaining spread. Record CFL and arrival splits. Vary dt
   alone on fixtures. Compare integrated volumes, masses and hourly bins
   over identical physical extents. Locate local maxima separately.
4. S04 retain all A05 windows plus diagnoses on 1 year 4/006, P11
   2001/348 and 1143 2022/129. Hypothesis: a similar hourly hydrograph
   can hide short shear pulses, missed slope variation or shifted mass
   between deposition and export. Check throughfall and winter stocks
   separately from mesh effects.
5. S05 compare uniform 2 m (second finest sweep level with a finer check)
   to a static alternative. Keep that upper bound and also require dx
   no larger than the shortest mapped slope segment on that OFE, so each
   segment has at least one center sample on the normalized profile.
   Use equal strips throughout. This is a sampling hypothesis, with no
   claim of resolving hydraulic fronts. Freeze before confirmation on 459,
   485 and 1143. Test count transitions. No tuning to timings.
6. S06 reconstruct all W06 ledgers, consumer bytes, operation keys and
   harvest. Score the five development decks in isolation on one CPU,
   warm-up plus three alternating rounds against native, plain Rust and
   corrected fixed 32, with P11 common work separate. Report 2× goal,
   4× limit, variation and RSS. Cost alone cannot select a grid.

## Decision rule

Require the independent [W06 budgets](../20261221_conservative_water_state/methods.md)
including local checks, links, stocks, bed and species. For all seven
quantities require relative error ≤10⁻⁷ against max(inputs plus generation,
exports plus sinks, absolute stock change) on adjacent weeks including
partial, focal windows and unions. Require derived absolute bounds at zero.
No balancing terms. Keep exact OFE-day wet/dry, shear above local critical,
positive gross detachment, management actions and focal peak hours against
fixed and inspect stability under refinement. Count ties with earliest
maximum and report margins. No matched field data here justify any
continuous tolerance for timing, loads, shear or chemistry. Report both
values and bound observed sensitivity only. Hold if decisions reverse
without independent resolution or important tails remain unresolved.
Distinguish scientific support from cost qualification. End with the
narrowest discriminating experiment or a supported mesh for 2A.4.

### S01–S02 observations

Manifest regeneration and native SHA-256 passed. Fresh fixed, 5 and 20 m
replays on all five development decks matched the archived W06
`/tmp/water2a2/hist` audited records (A05 daily reader) and product
bytes. Both scratch driver specializations passed the count boundaries.
The expanded wave and hourly suite passed 30 tests with the manual
[refinement matrix](plane.csv) included. The three routine seam, pulse
and width checks took 0.67 s together and catch early transfer, duplicate
admission or erroneous receiver area. Same dx and dt gave matching faces
across every subdivision count from one through forty. Recession error
decreased with spatial refinement at each dt. See the [packet analysis](decision.md#consequential-cases) for the deck results.

### S03–S05 measured

[Reproduction and evidence definitions](methods.md). Ran the full physical
sweep, profile and fixed on eight histories, plus 14 nested histories.
Added 27 peak-start traces, including 1641 after the first reduction.
The profile sampled every segment yet missed exact decisions. The policy stays in scratch.

### S06 complete

[Selection held](decision.md#qualification-and-handoff). Evidence at
2c2fa663 followed the scaffold 4dae8862, analytical controls d0dc9a79
and scratch study d1154d91. Independent repeat reduction matched all
26 CSVs byte for byte. All 120 W06 absolute rows, 108 event rows
excluding parent distance, 588 budget rows and 69 geometry records
reproduced. The initial species reduction assumed that both P11
files had a tile column. Verified its absence on 1660 and presence on
1617 and repeated the reduction. No run was discarded.

Reviewed the aggregate diff. Changes under `src/` are confined to tests. The manual replay script was syntax checked and executed in
stages. These gates passed. The workspace had 642 passes and five
ignored including the separately executed analytical matrix.
Both selected Parquet tests, 59 Python discovery tests, four clock
tests and seven manual harness tests passed.

```sh
cargo fmt --all -- --check
cargo test --workspace --locked
cargo build --release --locked
WEPP_DISTRIBUTED=1 cargo test --locked --test parquet -- pollutant_confluence two_headwaters
WEPP_FOREST_TEST_BIN="$PWD/target/debug/wepp-forest-rs" uv run --locked python -B -m unittest discover -s tools
cargo test --locked --test subhourly_clock
python3 -B tools/test_subhourly.py -v
```
