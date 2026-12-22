# Manual Stage 2A.3 replay

From the root on Linux with the local December archive, adjacent Forest
objects and the project Python environment, run

```sh
uv sync --locked
s=docs/work-packages/20261221_spatial_convergence
TMPDIR=/home/workdir bash "$s/replay.sh"
```

[Replay](replay.sh) consolidates the commands run in stages. It creates
fresh scratch, prints its path and checks the [A05 manifest](../20261221_hydrology_architecture/cases.csv).
Use that manifest for inputs, soil versions, sidecars and digests. The
measured root was `/home/workdir/spatial-F5TUXgFZ` on Linux
6.8.0-155-generic, Xeon E5-2697 v2, Rust 1.92.0, Python 3.12.3.
The archived runs, input copies and raw logs stay there. The CSVs here
are reductions and raw benchmark records. For reduction alone use
a fresh destination under the measured root.

```sh
w=/home/workdir/spatial-F5TUXgFZ
out=$(mktemp -d "$w/recheck.XXXXXXXX")
for script in study products check; do
    .venv/bin/python -B "$s/$script.py" "$w" "$out"
done
```

The products step repeats seven harvest views on deck 1. All other
reductions read completed histories. Keep Python assertions enabled.
The analytical matrix is a separate manual Rust test, included in replay.

## Models and evidence

Use 716195208cb3180badb45b9b36b46099d9d30dee for every Rust run.
[Builder](build_mesh.py) uses separate Git archives and independent
locked release targets. Forest b96bfced25b7388e930100693f5549df93375a99
supplies the native hourly executable. Binary digests may depend on
build paths. See [diagnostics](diagnostics.csv) and [raw timings](final.csv).
Only the scratch copies read WEPP_TEST_DX. A05 clears inherited WEPP
settings and selects the existing trial via WEPP_DISTRIBUTED=1.

- Plain and fixed are the unmodified binary, unselected and selected.
  Control is the unselected scratch executable. Mesh is the clean
  selected scratch executable. Numeric suffixes are targets in metres.
  No suffix on a probe means 32 cells per OFE. [Nested](nested.py)
  uses 8, 16, 32 and 64 on 925, 1143 and both P11s. Stop at 32 on 485
  where the 1 m grid already gives 29 per reach and the profile grid
  tests 59 on OFE 2. All cases include every day from the first year.
- [Mesh](mesh.rs) uses the existing equal-strip count. Profile takes
  max(ceil(L / 2 m), ceil(x_last / min Δx)). All profiles here start
  at zero. This resolves the shortest tabulated interval with a center
  sample even when distances are normalized. No added count floor or
  regridding. Identical count vectors are replicates. The scratch tests
  exercise both transitions at adjacent representable inputs.
- [Probe](observe.py) extends the [W06 observer](../20261221_conservative_water_state/build_water.py).
  [Pulse](pulse.py) separately traces simultaneous direct and return
  arrivals at the start of the first step attaining the daily maximum.
  It reports first-strip mobile volume after local sources and before
  discharge. For an interior maximum that volume is still at strip 1.
  No peak means strip 0. [Targeted repeats](pulse_runs.py) include a
  follow-up on 1641. Observe and pulse binaries never enter timing.
- [Study](study.py) calls W06 history, windows and changes, A05 predictions
  and the frozen [budget math](../20261221_conservative_water_state/methods.md#balance-reconstruction).
  It checks the calendar, adjacent endpoints, daily fluxes, bed growth
  and links before reducing weeks, A05 focus and unions. A positive
  relative miss is retained even below the absolute bound. Check the
  [miss file](misses.csv) before reading [worst weeks, signed drift
  and unions](budgets.csv) or [runtime maxima](absolute.csv).
  [Check](check.py) verifies all W06 anchor budgets, geometry, local
  and event records, excluding the old parent-relative hourly distance.
- The [source ledger](source.csv) independently reconciles opening
  suspension plus generation and actual admission against settling,
  export and closing suspension for each origin OFE, generation day
  and class. Reconcile donor export plus prior pending against actual
  admission and next pending by the same keys. Apply A05's operation
  count per OFE, with one minimum subnormal per rounded operation for
  source tails. This additional absolute check has no effect on the
  event denominator. [Origins](origins.csv) enumerates nonempty P11
  loads. Kinds 0–5 are opening, accepted, deposited, exported, closing
  and pending. Days are one-based from the first climate record.

## Geometry and clocks

[Driver](../../../src/continuous/driver.rs) integrates the piecewise
linear slope from toe to divide in f32 and divides by the last abscissa.
The accepted distributed path uses the local length and Forest friction
to compute alpha. [Wave](../../../src/continuous/wave.rs) uses promoted
f32 length divided by N. Surface area in water and erosion is promoted
f32 length times width with product rounded in f32. [Grid](grid.csv)
reports deck lengths, widths and nominal dx in metres. Compare observed
mean grade and area within the accumulated f32 arithmetic bound. Sample
all erosion centers independently in physical metres by barycentric
interpolation. Allow γ(16) at binary64 scale times maximum grade times
length over local segment length for coordinate conversion and
interpolation. The maximum observed discrepancy was 5.00e−16.
Daily mass rows confirm actual counts. Driver passes the same count
to surface, sediment and species. Soil room follows the surface.
P6b and furrow grids retain their own constants.

An interior discharge enters after the next strip advances. [Hourly](../../../src/continuous/hourly.rs)
admits the same volume at the beginning of the next receiving step,
including zero on the next day for midnight transit. Depth increments
by volume divided by receiving area per strip. Return bypasses the
producer's erodible surface at hour end. [Timed erosion](../../../src/continuous/erosion/timed.rs)
uses local center slope, transferred depth × strip area / dt in m³/s,
then divides by width and multiplies by rill spacing. Wetted area is
strip area × hydraulic rill width / spacing. A crossing first updates
the receiving top width with the donor end slope and packet rate per
receiving rill. Hourly width changes apply at hour close. [Solutes](../../../src/continuous/wq/runon.rs)
use those accepted steps and withdrawals. No new soil or management
owner is introduced by a strip. A common-clock fixture removes soil
and management exchange altogether.

[Work](work.csv) counts water steps, retained records, CFL cuts inside a
proposed interval and incoming splits strictly before interval end.
Mean dt uses elapsed hydraulic seconds over actual steps. [Contacts](contact.csv)
give local center metres, time from midnight in seconds, quantities
at maximum shear, daily stocks and water terms plus hourly m³. Soil
and top ice are measured before entry. Winter marks the melt clock,
which can also carry rain. [Pulses](pulse.csv) use the same local day.
[Events](events.csv) include all focus dates and the requested additional
dates plus explanatory traces on 1641, 485 and 1143. These extra rows
do not expand the frozen event or budget screens. Hour 0 means dry,
arrival −1 means none. Classes follow PRTCMP order.

[Differences](differences.csv) and [switches](switches.csv) compare to
corrected fixed 32 by OFE and calendar day. Terminal sums of stocks and
peaks are diagnostic. [Successive](successive.csv) uses after minus
before for period integrals on each OFE and sums absolute hourly changes.
Inspect upstream counts even when the local count repeats. [Onset](onset.csv)
sums detachment and export on OFE-days where onset changes. This is
affected throughput, which can include incoming mass and repeated
internal transfers. [Clock changes](clocks.csv), [counts](timing.csv)
and [margins](margins.csv) retain earliest maxima and top-two gaps.
A changed wet peak with zero gap in either run counts as a tie.

[Products](products.py) compares every HBP, interchange and requested
WQ file byte for byte against clean runs, including repetitions. Check
unselected daily files separately. Reuse the Stage 1 species reconstruction
and W06 operation and cut keys. [Tile](tile.csv) leaves the absent 1660
tile field empty. [Chemistry](chemistry.csv) counts terminal exports and
stocks in kg. [Harvest](harvest.csv) uses kg/m².

## Timing

The frozen [A05 runner](../20261221_hydrology_architecture/bench.py)
pins each serial series to logical CPU 6 via taskset, sets OMP, Rayon
and OpenBLAS to one thread and requests one hillslope worker. Each deck
has warm-up 0 and three scored alternating rounds. The [full](final.csv)
and [common](common.csv) records include order, hash, elapsed and CPU
seconds, wait4 peak KiB including launcher, exit and completion. Native
writes archived text and pass products. Rust writes HBP and Parquet with
WQ on P11. Common omits the extra Rust WQ table. Compilation and staging
are excluded. Independent diagnostics were concurrent on other CPUs
during measurement. Background load and shared hardware contributed
variation. The script serializes the groups for simpler reproduction.

[Scores](scores.csv) give median within-round wall ratios, per-deck wall
ranges, CPU medians, peak RSS, nearest-rank p95 of deck medians, worst
pair and ratio of sums. [Historical speedup](historical.csv) pairs trial
times from A05 base.csv with the same repetition numbers here in separate
series. Only current within-round pairs determine cost qualification.
