# Bounded replay and independent reduction

Run `bash docs/work-packages/20261221_conservative_water_state/replay.sh`
from the repository root after `uv sync --locked`. Use the local archive
and adjacent Forest checkout. The script prints a new scratch directory.
Keep that directory outside version control. The recorded run used
`/tmp/water2a2`, Linux 6.8.0-155-generic, Xeon E5-2697 v2, Rust 1.92.0
and Python 3.12.3. The [manifest](../20261221_hydrology_architecture/cases.csv)
pins the inputs, sidecars, control settings and coverage. Stage from day one.
No extrapolation to other controls.

## Build and product identity

[Replay](replay.sh) checks the manifest and native SHA-256 and builds
locked release archives in independent target directories. Native is the
hourly hill executable from Forest b96bfced. Historical H02 matches use
beda8975 and the frozen observer. Parent 0269870a uses `control` unselected
and the identical `base` selected. Candidate 71619520 uses `plain` unselected
and the identical `fixed` selected. Only the existing trial uses
`WEPP_DISTRIBUTED=1`. The unmodified driver uses 32 cells.

Use H08's checked spacing substitution for `parent` and `candidate`, and
add scratch probes for `prior` and `audited`. Suffixes indicate target
metres. [Grid](grid.csv) checks ceil(length / target) or fixed 32 and
verifies the actual erosion strip counts every day in both revisions.
[Diagnostics](diagnostics.csv) records the binary hashes and successful
completion of the 112 full report runs. Concurrent diagnostic jobs include
launcher memory and are excluded from cost estimates. [Consumer checks](consumers.py)
compare the bytes of every observation run to its clean equivalent, including
HBP, all interchange files and requested WQ. Compare unselected revisions
including separate daily CSV. Require agreement across clean repetitions.
The [paired run](pair.py) stops after the first hour on 485. It feeds the
same H02 supply and layer vector to both production kernels, then resets
both to the earlier percolation result before drainage. Only scratch runs
use substitution or early termination.

## Balance reconstruction

[Observer](build_water.py) publishes raw daily state in plane order
at opening and close. [Reducer](balances.py) checks exact next-day
continuity of every component across all year boundaries and independently
sums layer liquid, ice, dry-point offset, mobile and retained water,
carry, SWE, pending snow-model input, pending rain and held thaw in metres
times OFE area. Add transit directly in m³. Read daily mm from staged
CLIGEN and convert once. Sum tile, deep, transpiration, soil and residue
evaporation and screened winter traces before report conversion. Only
terminal hourly discharge and terminal lateral flux leave the hill.
Check the result against observed postings. Groundwater recharge exits at
the deep boundary. Counting internal runon, infiltration, toe release or
delayed groundwater discharge again would double count a transfer.

Reuse [A05](../20261221_hydrology_architecture/audit.py) for calendar,
mobile and transit stocks, five class sources and sinks, bed growth and
links. Sum interrill and rill generation, subtract deposition, terminal
export and change in suspended and in-flight mass. Verify total and each
class. [Species](chemistry.csv) use the Stage 1 independent kg reconstruction
including queued dissolved and attached mass and lateral transfers. Match
operation counts and keys per OFE, date and species. [Harvest](harvest.csv)
checks every crop, OFE, date and operation and retains the actual mass.

For each day and window use compensated summation and check absolute
residual against the sum of daily bounds. With unit roundoff u = 2⁻⁵³,
use γ(n) = nu / (1 − nu). Replace the historical water bound with
γ(24 × (8 + 12) + 12 + planes + state fields) times opening plus closing
and absolute forcing and losses. This covers soil, snow and frost updates,
unit conversion and endpoint summation. Add a wave allowance per plane
with n = (actual advances + 24) × (strips + 32) for strip reduction, face
updates, splitting and conversions. Use the inventory and flux magnitude
above plus upstream, outlet, entry and return as a conservative volume
scale. The runtime checks [local balances](absolute.csv) against their
own actual throughput. For sediment retain A05's 16 operations per
strip update per possible source key, scaling by daily stocks and fluxes.
At zero scale require the absolute bound. At positive scale always test
10⁻⁷ even where the conservative bound is larger.

[Budgets](budgets.csv) include the worst adjacent week by relative
error, count including partial weeks, zero scales, misses, bound-limited
positive windows and signed sum of weekly errors. Focus spans one day
before through six days after each [frozen date](../20261221_hydrology_architecture/protocol.md).
The union uses just the first opening and final closing stocks. Relative
error divides absolute residual by max(supply plus generation, sinks plus
exports, absolute stock change). [Misses](misses.csv) retains every miss.
Class and bed quantities are kg. Water quantities are m³.

## Comparisons and costs

[Differences](differences.csv) pair parent and trial at equal mesh by
calendar day and OFE. Both values accompany each maximum. Terminal
sums of stocks and peaks are diagnostics only. [Events](events.csv)
use the original focal dates and hourly L1 differences. [Clocks](clocks.csv)
retain both peak hours and magnitudes for all changes and focal dates.
Hour zero is dry and arrival −1 means no intake. [Timing](timing.csv)
counts changed OFE-days and reports worst shear. [Switches](switches.csv)
retain all wet, shear exceedance and detachment onset changes.
[Native comparison](native.csv) uses cumulative-area runoff mm at WAT
precision and round-trip Rust daily output.

[Full](final.csv) and [common](common.csv) series use the frozen serial
bench on CPU 6, one worker, fresh outputs, warm-up 0 discarded and order
reversed between repetitions 1–3. Diagnostics ran separately on other CPUs.
Rust writes Parquet and HBP with WQ on both P11s. Common work omits the
extra WQ table. Native writes the archived text and pass products.
Build, staging and instrumentation are outside timing. [Scores](scores.csv)
use median within-round wall ratios, nearest-rank p95 over decks, worst
pair and pooled ratio of sums. CPU and wall seconds are medians and RSS
is maximum scored wait4 KiB including the launcher floor. Only the five
development histories contribute.
