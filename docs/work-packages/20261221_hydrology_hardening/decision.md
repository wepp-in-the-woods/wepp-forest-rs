# H08 decision · 21 December 2026

**Stop before A06.** Keep the structural changes through
`5cc787533eee7746b763102e0e27f1aab820777d` in the opt-in trial.
No precision or spacing change qualifies. All eight water histories
miss 10⁻⁷, mesh changes reverse erosion decisions, and both P11 decks
exceed 4× native with the ordinary 32 strips per OFE. No production
default, run file, output contract or independent reporting grid changed.

## Cost with all consumers

Wall time divided by native hourly Forest. Each deck uses the median of
three within-round ratios. With five decks nearest-rank p95 is the
largest deck median. Worst is any single scored pair. Pooled divides
summed times. All 180 runs including warm-ups completed.

| Build | 1 | 925 | 1641 | 1617 | 1660 | Median | p95 | Worst | Pooled |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Unselected | 0.488 | 0.164 | 0.740 | 1.669 | 1.934 | 0.740 | 1.934 | 2.007 | 0.591 |
| A04 fixed | 2.524 | 1.960 | 3.640 | 49.707 | 57.119 | 3.640 | 57.119 | 61.540 | 7.890 |
| H06 fixed | 2.467 | 1.411 | 3.203 | 47.600 | 55.663 | 3.203 | 55.663 | 58.198 | 7.300 |
| A04 20 m | 0.980 | 0.441 | 1.010 | 2.796 | 3.292 | 1.010 | 3.292 | 3.325 | 1.010 |
| H06 20 m | 0.970 | 0.357 | 0.958 | 2.416 | 2.831 | 0.970 | 2.831 | 2.944 | 0.917 |
| A04 5 m | 2.284 | 0.809 | 1.099 | 3.001 | 3.302 | 2.284 | 3.302 | 3.347 | 1.512 |
| H06 5 m | 2.264 | 0.581 | 1.013 | 2.509 | 2.855 | 2.264 | 2.855 | 2.958 | 1.359 |

[Raw scores](final.csv) include CPU, RSS, hashes and order.
[Deck summaries](scores.csv) include the unselected Rust control and
[baseline repeat](precision.md). [Matched pairs](pairs.csv) isolate the
architecture changes. On 925 the candidate took 74%, 75% and 72% of
A04 time at fixed, 20 m and 5 m. At 20 m the P11s took 86% and 87%.
Small differences on deck 1 overlap run variation. The 2× goal still
fails on both P11s at both spacings and on 1 at 5 m. Both diagnostic
spacings meet 4× on these decks.

**Keep** explicit soil posting and transfer clocks, separate advance
and recording policies, reusable buffers, contiguous history and the
empty intercepted minute skip. [Isolated trials and profiles](cost.md)
show why. At 20 m on 925, advances fell from 1,261,318 to 759,709 with
5,494 records throughout. On 1617 allocations fell from 1,703,508 to
427,026. This does not guarantee smaller peak memory. Fixed 1617 peak
RSS rose from 60,868 to 84,204 KiB. Measure capacity growth on long
wet days before extending buffer lifetime.

[Work counts](work.csv) explain the large fixed cost. A 3.6 m P11
reach has 0.1125 m strips. On 1617 there were 484,401 CFL cuts, 60,433
arrival splits and 20,854,784 strip visits in retained records. Erosion
took 7.04 s in the instrumented process. On 1660 it took 7.32 s for
20,208,640 visits. At 20 m the P11 species writer alone took 0.080 and
0.078 s, with another 0.088 and 0.093 s inside chemistry. These timers
include probe overhead. Profile exact source traversal on fixed P11 and
buffered formatting at physical spacings independently. Check bytes and
carrier attribution after each change.

**Reject** streaming before the day's growth and erosion are resolved,
merging source records and skipping retained tails. [Activity](activity.csv)
shows 2,901,462 dry stationary advances on 485 at 20 m, but at most
10,399 on a scored deck. A future skip would have to preserve changing
soil room, front state, mixing, final settling and incoming packets.
On 1143 at 5 m there were 104,923 CFL cuts and 56,949 arrival splits.
Keep the two clocks distinct.

## Independent balances

Counts below are water misses at 10⁻⁷. The 1, 2 and 10 m refinements
cover only the five development decks. Other rows include 459, 485 and
1143. All histories start on day one.

| Grid | Focus events | Weeks | Full histories |
|---|---:|---:|---:|
| Frozen 32 | 10/12 | 3,090/3,708 | 8/8 |
| H06 fixed 32 | 10/12 | 3,090/3,708 | 8/8 |
| 20 m | 12/12 | 3,090/3,708 | 8/8 |
| 10 m | 8/8 | 1,457/1,724 | 5/5 |
| 5 m | 12/12 | 3,090/3,708 | 8/8 |
| 2 m | 8/8 | 1,466/1,724 | 5/5 |
| 1 m | 8/8 | 1,484/1,724 | 5/5 |

[Budgets](budgets.csv) reconstruct boundary expenditures and endpoint
changes, including transit, held water and pending supply. The absolute
checks at step, OFE, link, day and run scale passed. [Local maxima
and signed drift](absolute.csv) retain the dates and roundoff bounds.
These bounds can exceed the relative target. On fixed 485 the union
residual was −5.511405 m³ on 172,643.808 m³, or 3.1924 × 10⁻⁵.

**Reject partial f64 percolation.** The [matched-layer experiment](precision.md)
accounted for 95.8% of the 1641 week discrepancy in hours 1–23.
Hour 24 contributed another −6.46 × 10⁻⁶ m³. Wider arithmetic closed
the isolated postings to 5.43 × 10⁻¹⁴ m³, yet the committed week
still missed at 1.10 × 10⁻⁶ and absolute union drift increased on
1641. Drainage also contributes materially on 485. No correction flux,
extra inventory or denominator change was used.

All five classes and total sediment passed. Maximum relative error was
4.18 × 10⁻¹⁵. Maximum bed and link discrepancies were 5.36 × 10⁻¹²
and 1.71 × 10⁻¹³ kg. [Species ledgers](chemistry.csv) closed within
1.92 × 10⁻¹⁴ kg per history, 5.59 × 10⁻¹⁵ kg locally and 5.43 × 10⁻²⁰ kg
between OFEs. No terminal pending mass remained. Operations matched
by day, OFE and species. The harvest repeat matched all 91 cut records.

## H06 resolution decision

Keep spacing unresolved. Uniform-plane storage improved with refinement.
Matched spacing across subdivisions preserved the hydraulic solution.
Independent refinement, 19 unequal widths, a one-cell reach, slope
sampling, recession and return pulses passed their focused checks.
[Actual spacing](grid.csv) uses the physical length divided by the
verified strip count on each OFE. Short OFEs can collapse to one cell
under several targets. A fixed count also gives different physical
resolutions on different lengths. Neither provides an observed truth.

The following [event values](events.csv) are ordered fixed, 5 m, 20 m.
[Full-period differences](differences.csv) retain daily maxima and
terminal sums. [Threshold changes](switches.csv) give both shear and
detachment values, including tiny nonzero losses.

- **925, 2025/075.** OFE 1 peaked in hour 9 near 80.126 m³/h on all
  three grids. Shear was 2.257, 2.170 and 1.926 Pa against 2 Pa.
  Detachment was 1.519, 1.918 and 0 kg. Terminal export over the full
  history was 615.031 kg fixed. Refining from 20 through 10, 5, 2 and
  1 m gave 780.654, 673.845, 643.907, 618.129 and 608.543 kg.
- **P11.** Even 1 m changed two detachment decisions on 1617 and one
  on 1660. On 2001/348 OFE 3 the fixed 3.817 and 5.173 Pa became
  1.071 and 1.340 Pa at 1 m, below the 3 Pa threshold. The fixed
  losses were 2.49 × 10⁻⁸ and 8.21 × 10⁻⁸ kg.
- **1641.** The outlet stayed dry on every grid. On year 8 day 130
  OFE 3 still deposited 84.493, 119.165 and 109.659 kg. Terminal
  runoff alone misses changes to internal retention and deposition.
- **459, 2009/001.** Both diagnostic grids used one cell on OFE 1.
  Winter runoff fell from 59.201 to 58.901 m³ while entry rose from
  139.474 to 139.774 m³.
- **485, 2011/105.** OFE 1 returned 4.09309 m³ throughout. Closing
  retention was 54.205, 54.284 and 54.441 m³ and hour 2 peaks were
  10.114, 9.956 and 9.528 m³/h. OFE 3 crossed below 3 Pa at both
  spacings. Across the history 1,072 and 1,074 detachment decisions
  changed at 5 and 20 m.
- **P395, 1143.** On 2025/074 terminal hour 6 peaks were 163.157,
  163.156 and 163.129 m³/h. Shear was 46.732, 30.031 and 11.847 Pa
  and export was 70,993, 73,426 and 77,503 kg. At 20 m the first
  two OFEs peaked in hour 6 instead of 5. On 2025/352 first terminal
  intake shifted from 2,074.031 to 2,100 s at both spacings. Terminal
  peaks were 606.247, 605.499 and 600.852 m³/h.

## Regression checks and handoff

The [reduction](methods.md) reproduced byte for byte on a second pass
over the completed runs. All 45 scored same-mesh comparisons matched
A04 HBP, Parquet and applicable WQ products and repeated deterministically.
Daily files matched on the five scored decks and the three challenges.
The fixed candidate had zero difference from the frozen reference on
every reported physical field. Retained history hashes before and after
H05 matched at 5 and 20 m across all eight histories. These checks cover
the bounded manifest only.

Unselected daily results matched `173f487f`. Unselected consumer products
matched A04. [Native WAT differences](native.csv) persist. For example,
925 OFE 2 on 2025/075 was 0 versus 46.358498 mm unselected, with period
totals of 30.483349 and 143.14587648 mm. This inherited difference
does not establish a Forest defect.

The aggregate source review and these checks used the committed H06
model. H07 updated scratch instrumentation and the opt-in subhourly
adapter. The following commands passed.

```sh
cargo fmt --all -- --check
cargo test --workspace --locked
cargo build --release --locked
WEPP_DISTRIBUTED=1 cargo test --locked --test parquet -- pollutant_confluence two_headwaters
WEPP_FOREST_TEST_BIN="$PWD/target/debug/wepp-forest-rs" uv run --locked python -B -m unittest discover -s tools
cargo test --locked --test subhourly_clock
python3 -B tools/test_subhourly.py -v
```

Workspace tests had 631 passes and four ignored. Both selected Parquet
checks, 59 Python tests, four clock tests and seven opt-in Python checks
passed. The [manual script](replay.sh) consolidates the commands run
in separate stages. It was syntax checked. Its serial sequence was
not timed again as one job.

### Conditions for reconsideration
See [Stage 2A.2](../20261221_conservative_water_state/package.md) for the water investigation.

1. In a separate numerical study, carry a single authoritative liquid
   stock across days through frost, ET, drainage and lateral exchange.
   Account for boundary fluxes before conversion to report precision.
   Repeat matched inputs on 1641 and 485, then all event, weekly and
   union checks. Preserve management and source clocks.
2. Refine short reaches and steep gradients with matched physical
   spacing across OFE boundaries. Check convergence of local shear,
   detachment, deposition, arrival and peak hour against independent
   physical evidence. Define defensible prediction tolerances before
   selecting a spacing. No tolerance was inferred from these differences.
3. Measure the P11 work and memory opportunities above with every
   consumer active. Repeat the paired cost gates on the physically
   supported grid. Recheck all products and retained histories after
   any scheduling or ownership change.

Only reconsider A06 with a separately authorized frozen candidate
meeting the physical and cost requirements. The archive, H2637, P181,
solver comparisons, release and deployment remain outside this package.
