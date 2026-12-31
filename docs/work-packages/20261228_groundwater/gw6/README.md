# GW6 · Groundwater in the connected watershed

28 December 2026 · [Groundwater campaign](../package.md#gw6) · [Equations](../../../requirements/groundwater.md) · [HBP 3.0](../../../requirements/hbp-recharge.md) · [GW5 producer](../gw5/README.md)

**GW6 passed the connected checks.** Regional gain changed dilution at
the gauge while preserving upstream sediment transport. The synthetic
benchmark met the wall-time budget. Storm-scale interpretation still
depends on when shallow water returns to the channel.

## What runs

The isolated build combines Forest-RS 1.3.3 at `25c48186`, the GW5
writer and the [connected patch](connect.patch). The production build
still reads v1 controls. No channel sediment parameter, management input
or hillslope lower boundary was fitted.

The [connected driver](connected.rs) reads v2 controls and the GW2
channel table. It joins one-based reach IDs to slope rows and channel
hydraulics. Each hill contributes exactly once. The regional area sums
the HBP catchments, without adding channel area. Routing keeps its
original contributing-area convention. Reach capacity uses the supplied
length and width. Actual soil debits use the channel column's own area
after the existing single-precision geometry calculation.

1. At day opening release shallow water according to GW4. Spread the
   spring and all previously pending spill over 144 intervals at this
   reach. Add local water without adding sediment. Use the final interval
   for the floating-point remainder.
2. On a dry day, an incoming volume now activates WSHIRS even with zero
   local spring. The existing transmission-loss calculation uses the
   receiving soil, incoming duration and water available at each step.
   The legacy path keeps its original weather and baseflow decision.
3. Each hour, compute the native potential bottom flux. Limit it by
   available receiver volume before changing the REAL soil stock. Credit
   only the representable debit. Advance the receiver on zero-potential
   hours too. Excess water remains available to the channel column.
4. Route water and both R3 updates on their existing MC4 intervals.
   Close shallow storage with the local hills' actual bottom volumes.
   Only that final admission can create pending spill. Transfer deep
   seepage to the regional store after its opening-stock recession.
5. The [gauge and reach reports](groundwater_reports.rs) use terminal
   trapezoidal water volumes and the accepted R3 class exports. Add
   regional gain after the terminal reach. Report both peaks on the
   original endpoint support. Divide summed mass by summed volume for
   daily concentration. A dry interval receives null concentration.

The basin ledger starts with hill exports and local channel liquid supply.
It includes channel liquid and ice, MC4 storage, both groundwater stores
and pending spill. It subtracts soil evaporation, plant uptake, terminal
channel-soil lateral export and gauge volume. The terminal subsurface
export has no receiving column. It is accounted separately from gauge
discharge. Snow and interception upstream of the liquid boundary remain
in their existing water balances. No residual feeds back into the model.

## Does a dry reach admit upstream water consistently?

Yes on the connected path. The [intake experiment](dry-limit.csv)
reproduced all 90 [GW1 results](../gw01/dry.csv) including both fixed
branches. It added 30 connected cases at the same opening soil state.
The quantities below are volumes remaining for routing before MC4.

| Incoming m³ | Local spring m³ | Legacy m³ | Connected m³ | Connected intake m³ |
|---:|---:|---:|---:|---:|
| 1 | 0 | 0 | 0.444325 | 0.555675 |
| 1 | 10⁻¹² | 0.444325 | 0.444325 | 0.555675 |
| 10 | 0 | 8.518947 | 9.444325 | 0.555675 |
| 10 | 10⁻¹² | 9.444325 | 9.444325 | 0.555675 |

With runon present, the receiving soil now gets the same intake
calculation on both sides of the zero-spring limit. There is no minimum
spring flux. The [focused tests](probes.rs) retain the GW1 diagnostic
soil. A second test held the receiver full with effectively zero release.
Across 24 positive drainage opportunities it left bottom water unchanged
and produced zero recharge and spill. With room available the credited
volume equalled the actual stock reduction times column area.

## What moves across a day or year boundary?

[Deck construction](stage.py) starts with the GW0 connected D2 inputs.
The small network assigns hills 1–3 and 4–6 to separate tributaries.
Both enter a terminal reach with hills 7–8. All cases run from 1 January
0001 through 31 December 0003, including all 1,095 days. These are
synthetic model years. Each 30 m × 1.2 m reach has 0.6 m drainable
depth, 21.6 m³ capacity and 18 m³ initial water. The turnover time is
10 days with 80% local return. Regional storage starts at 6 mm with
recession coefficient 1/6 mm⁻¹ d⁻¹. These illustrative settings
exercise both outlets. Hills use distributed D6 with the benchmark's
legacy RST and snowpack settings.

On [day one in reach 1](control-spill.csv), 1.370341 m³ surfaced and
0.342585 m³ moved deeper. The reach accepted 0.308301 m³ from its
bed and 6.803842 m³ from its hills. It filled and queued 1.799216 m³.
Day two admitted that queue plus 1.644409 m³ of new spring water.
The three reaches received 1,017.656 m³ of hill recharge and 56.352 m³
of bed recharge over the full history.

The [year-end stress case](pulse-spill.csv) used dry, uniform hill soil,
empty stores, 0.036 m³ reach capacity, zero local return and 25 mm in
six hours each day from 24 through 31 December. The three queues
carried **18.133286 m³** across the first year boundary. They entered
once on 1 January. Water queued at that day's close waited until
2 January. The equivalent rainless case had zero delivery and mass,
null concentrations and no mass-without-water flags for all 157,680
intervals.

### Timing remains consequential

The [clock comparison](timing.csv) replays the actual hourly drainage of
hills 1–3. The instrumented hill runs reproduced the GW5 passes byte for
byte. [Two independent calculations](diagnostics.py) release and refill
once a day or hourly, omitting bed recharge from both. Otherwise a
change in release time could claim capacity already used in the coupled
soil calculation. These columns isolate timing from bed feedback.

| Date in year 1 | Hill supply m³ | Daily admission m³ | Hourly admission m³ | Coupled daily with bed m³ |
|---|---:|---:|---:|---:|
| 1 January | 6.804 | 1.370 | 2.607 | 1.370 |
| 2 January | 6.804 | 3.135 | 6.373 | 3.444 |
| 2 February | 6.804 | 6.393 | 6.373 | 6.393 |
| 3 February | 0.249 | 6.393 | 1.849 | 6.393 |

Daily release initially delayed admission and sustained it after supply
fell. Keep the daily HBP contract for integration. Check storm coincidence
on both basins before interpreting sediment changes. The hourly comparison
does not establish observed spill timing.

## Which water changes sediment transport?

Changing only initial regional storage from zero to 6 mm gave this
first-day result. Both runs exported **0.606588 kg** through the
terminal reach.

| Initial mm | Routed m³ | Gauge m³ | Routed peak m³/s | Gauge peak m³/s | Gauge mg/L |
|---:|---:|---:|---:|---:|---:|
| 0 | 1,416.047 | 1,416.047 | 0.016490 | 0.016490 | 0.428367 |
| 6 | 1,416.047 | 3,640.615 | 0.016490 | 0.042237 | 0.166617 |

Regional discharge diluted the sample downstream of the bed. Across
three years, accepted interval water and all five class exports, channel
soil, reach ledgers, sediment budgets and bed histories stayed identical.
The [source balance](sources.csv) accounts for 430,692.334 kg from hills
and 9.136 kg of fresh channel sediment. Of these, 15,699.141 and 2.501 kg
remained on the bed. Final suspension was zero. The maximum daily
class-by-source residual was 3.81 × 10⁻¹¹ kg or less.

The fixture's CHNEDM of 900 enters the existing calculation as metres.
Even charging all fresh loss to one reach leaves over 49 million kg.
The focused Rust test `finite_substrate_is_debited_once_even_after_the_bed_refills`
covers exhaustion. This deck alone cannot qualify erodible depth.

## Can we afford the connected watershed?

Both comparisons passed the [D2 runtime budget](../../../requirements/groundwater.md#watershed-runtime-budget).
The [timing harness](bench.py) pinned eight workers to CPUs 16–23 with
512 MiB of pass memory on the [GW0 host](../gw01/controls.md#watershed-benchmark).
It timed launch through publication, including validation, R3 and all
required reports. Each series used one warmup pair and five alternating
measured pairs. Hill generation and verification ran outside the timer.

| Three years, 1,000 hills, 400 reaches | Control median s | GW6 median s | Median paired change | Worst pair | Max measured RSS KiB, control / GW6 |
|---|---:|---:|---:|---:|---:|
| Frozen archive, HBP 2.2 on both | 14.45 | 14.42 | −0.07% | +5.46% | 166,248 / 169,536 |
| Regenerated, HBP 2.2 versus 3.0 | 14.57 | 14.19 | −2.61% | −0.49% | 167,112 / 129,488 |

[Individual measurements](samples.csv) · [Hashes and ratios](verification.txt) · [Outlet totals](comparison.csv) · [Balances](balances.csv)

Archive pair four combined the fastest control (14.09 s) with the slowest
measured candidate (14.86 s). Total CPU rose from 93.76 to 95.06 s in
that pair. The wall-time increase exceeded 5% once. It did not persist
across execution orders. All 12 archive outputs and stderr matched GW0
byte for byte. The prespecified statistic is the median of within-pair
ratios. Both medians met the +2% target and +5% ceiling. Output grew
from 2,327,165 to 8,074,551 bytes on the regenerated pair. Larger basin
timings remain open.

The archive tests compatibility. For the second comparison we regenerated
**both** pass sets from the original zone inputs. The [pass check](passes.py)
matched event type and shared water and sediment fields on 1,095,000
real hill-days, including 3,000 storm records and their 144 interval
bins. Each hill had positive total recharge. All new daily debits matched
their GW5 projections. No recharge was inferred from previous baseflow.

| Regenerated case | Terminal m³ | Gauge m³ | Terminal peak m³/s | Sediment kg |
|---|---:|---:|---:|---:|
| 2.2 | 17,639,583.62 | — | 1,269.592407 | 50,894,036.42 |
| 3.0 | 17,760,897.27 | 18,327,882.90 | 1,269.594238 | 50,894,879.03 |

The table uses legacy event output for terminal totals in both rows.
Summing accepted intervals in double precision gives 17,760,897.273 m³
in GW6. Regional gain added 566,985.629 m³. The combined peak was
1,269.594247 m³/s. Both routed peaks occurred in year 3 on day 189.
The opening aquifer supplied most of the gain. The regenerated legacy
hills use their default groundwater settings. Initialization, channel soil
footer, return location, timing and intake all differ between generations.
These totals cannot isolate a sediment benefit or establish calibration.

Across 438,000 reach-days we verified each hill contribution against its
projection, each actual bed debit against the channel water report and
each daily stock against the preceding close. The largest absolute daily
residuals were 4.45 × 10⁻¹⁵ m³ or less for shallow storage, 1.46 × 10⁻¹¹
for the aquifer and 2.52 × 10⁻⁸ for gauge addition. Including existing
single-precision soil and routing operations, the largest absolute daily
basin residual was **0.02592 m³**. Its signed sum was **+0.03759 m³**
over three years. The [independent checks](analyze.py) also verify GW2
schemas, day and interval sums, concentration, flags and class closure.

## Restart and handoff

The [restart implementation](groundwater_restart.rs) supports a verified
year-boundary continuation within the original history. Forest lacks a
complete serialized channel state. The scratch command
`watershed-resume DECK CHECKPOINT OUTPUT --threads N` replays the prefix
from day one, compares a channel signature and restores the exact
binary64 shallow, pending and regional volumes at the saved next date.
The signature covers channel water stock, MC4 storage and nodes, previous
outlet, bed geometry and sediment inventory. The replay binds executable,
run file, watershed inputs and pass receipt. It costs a full prefix replay
and cannot start from a groundwater file alone.

The [integration matrix](cases.py) reproduced all output files across
one and four workers and after restarting control, dry and pulse runs at
`interchange/0002-01-01.groundwater.restart.json`. All 28 invalid cases
failed without publishing data. These include mixed pass generations,
a substituted valid pass under its old receipt, changed tributary
assignment, missing channel signature, altered date or storage, an active
restrictive footer with zero conductivity and invalid control values.

**Recommendation** — Review for [GW7](../package.md#gw7) with the daily
exchange and explicit timing caveat. GW6 uses a [scratch receipt](receipt.py)
and isolated executable. WEPPpy still needs to own publication, preflight,
migration and rollback. Keep 3.0 out of production capabilities. The
Blackwood and Cedar histories and attribution tests belong to GW8.

## Replay

Use the [GW0 archive](../gw01/controls.md#watershed-benchmark) including
its second baseline benchmark output, the [GW5 build](../gw5/README.md#reproduce)
and the [project Python environment](../../../python.md). From the
repository root, on the same CPU set and with a quiet machine, run

```sh
G=docs/work-packages/20261228_groundwater/gw6
F=/workdir/scratch/forest-gw01.cguKnTJ9
A=/home/workdir/scratch/forest-gw5.NpNRgCgF
T=$(mktemp -d /home/workdir/scratch/forest-gw6.XXXXXXXX)
bash "$G/replay.sh" "$F" "$A" "$T"
```

The [manual replay](replay.sh) builds in scratch, verifies the archived
profile, compares all seven scientific CSVs and writes new timing samples
under `$T/bench`. For the original run use
`/home/workdir/scratch/forest-gw6.j4083HpG`. Rebuilding at a different
path can change binary and checkpoint hashes. The isolated workspace
passed formatting, 748 Rust tests (six ignored) and 59 Python tests.
A second reduction and fresh small-network runs reproduced all seven
tables. No full-basin run or CI gate was added.
