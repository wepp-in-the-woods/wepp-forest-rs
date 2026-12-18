# Short-storm peak accuracy · 18 December 2026

**Reach and wet-plot checks complete. Watershed validation open.** [Run the tool](../../short-storms.md) · [Phase sweep](phase.csv) · [Balances](changes.csv)

Use the [paired diagnostic](../../../tools/short_storm.py) to test the
effect of timing on outlet peaks. For these two-minute pulses start at 10 s
and set `check_spacing = true` under `[short_storm]` in the watershed TOML
to test the MC4 cell limit. At 10 s the outlet responds to a one-minute
change in start time and the isolated channel test recovers the analytical
crest within 0.26%. This result is specific to the tested forcing and
geometry. Retain HBP 2.2 and 600 s in production. The [spacing and field checks](field-and-spacing.md)
found a 3.2% sensitivity to the cell limit at 5 s for separate pulses.
On measured wet plots, 10 s improved peak magnitude but often located
the first maximum late. Check the intended network against recorded
forcing and outlet hydrographs before changing defaults.

## What was tested

The [previous comparison](../20261218_hydrograph_routing/package.md#resolution-decision)
found a large change between 600 and 60 s. Test convergence beyond 60 s,
vary onset independently and check wave propagation against an analytical
solution. Preserve every ten-minute hillslope delivery by date, water
and class. Disconnect rainfall and soil physics from the channel test
by imposing a known inflow. Check field sampling separately.

The model parent is d550d20d518a6c5d84fff16825f792587ea8f17c.
The single [interval definition](../../../src/pass_day.rs) at
dfe3084fb631cded0d71674dfc80c987e20af8ad drives export, loss allocation,
pass storage and MC4. The [driver](../../../tools/short_storm/main.rs)
and comparison command were committed at d8dccf45ac02769306a07decf7a1134d1769c24f.
Each private build uses its own pass signature and count. A 600 s input
deck is checked as usual. Only the diagnostic clock changes. Keep the
hourly soil solution, accepted hillslope waves, hourly peak and equivalent
duration, two R3 exchanges per water step and reporting-only P6b. The
method extends the Rust [routing decision](../20261218_hydrograph_routing/package.md#model-decision).
Native Forest 3ac8e81 src/wshchr.for and openWEPP ce22bcd kernel/hourly.rs
provide routing context. This is a resolution experiment.

## Independent reach check

Route a 1 m³/s head inflow from 600 to 720 s through a cold 894 m
parabolic reach without lateral flow, rainfall or loss. Slope 0.03,
Manning n 0.04, width parameter 0.7 m and focal length 0.7 × 19.99 / 8 m.
Use the [actual MC4 solver](rectangle.rs) with interval-integrated supply.
The continuous forcing makes the causal reference 0.5 m³/s during
the pulse and free recession. The 600 s bin dilutes that input to
0.2 m³/s and its reference to 0.1 m³/s.

Independently solve the linearized convective diffusion equation with
a prescribed boundary and a semi-infinite downstream domain. See the
[HEC-HMS technical reference, equations 87–89](https://www.hec.usace.army.mil/software/hec-hms/documentation/HEC-HMS_Technical%20Reference%20Manual_%28CPD-74B%29.pdf#page=95).
[reference.py](reference.py) bisects the Manning rating, differentiates
it numerically and subtracts two analytical step responses separated by
120 s. Wave speed is 1.781727 m/s and diffusivity 3.246947 m²/s. The
reference centroid is the inlet centroid plus length divided by wave
speed. Search for the peak on whole seconds. This reference applies only
to the constant-coefficient test.

| Step s | Crest m³/s | Peak s | Centroid s |
| ---: | ---: | ---: | ---: |
| Analytical | 0.939609 | 1162 | 1161.760 |
| 600 | 0.123274 | 1800 | 1716.309 |
| 120 | 0.525927 | 1200 | 1159.547 |
| 60 | 0.851818 | 1140 | 1161.335 |
| 30 | 0.924435 | 1170 | 1161.760 |
| 15 | 0.928954 | 1155 | 1161.761 |
| 10 | 0.937201 | 1160 | 1161.761 |
| 5 | 0.938565 | 1160 | 1161.760 |

Every grid returned 120 m³ to REAL report precision. The 120, 60 and
15 s rows use the preliminary disposable grid builds from the parent.
The remaining rows also passed through the committed clock definition.

## Connected Grand Lake

Use the [previous inputs](../20261218_hydrograph_routing/methods.md#inputs-and-builds)
and cold stocks. Zero day-one CLIGEN rain for both hill and channel.
On year 1 day 1 schedule 20 mm on the hill from 540 to 660 s. Keep all
365 days. The same 519.768066 m³ and 1861.536364 kg reach the channel.
The maximum hillslope interval mean rises from 0.569684 to 0.793655 m³/s
and moves from the interval ending 1200 to 680 s. The maximum outlet
interval mean rises from 0.336943 to 0.738352 m³/s, ending at 1800 and
1260 s. The following are solved endpoint peaks.

| Step s | Peak m³/s | Peak s | Year outlet m³ | Net loss m³ | Outlet kg |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | 0.399424 | 1800 | 3307.298 | 88.719 | 652.558 |
| 120 | 0.615200 | 1320 | 3308.002 | 88.008 | 655.530 |
| 60 | 0.712606 | 1260 | 3308.072 | 87.938 | 656.016 |
| 30 | 0.724251 | 1260 | 3308.090 | 87.920 | 654.005 |
| 15 | 0.735902 | 1260 | 3308.104 | 87.905 | 654.027 |
| 10 | 0.738918 | 1250 | 3308.113 | 87.897 | 654.026 |
| 5 | 0.739934 | 1250 | 3308.113 | 87.897 | 653.635 |

The 120 and 60 s rows reproduce the earlier probes. The 15 s row is
from the preliminary parent study. At 120 s with the old input held
flat the earlier peak was 0.589743 m³/s at 1560 s. Both the channel
step and input resolution matter. The differences across grids are
not errors against observations.

**Phase and boundaries.** Move the onset from 0 through 540 s in
60 s increments. In [all ten cases](phase.csv) the fine crest occurs
710 s after onset, spanning 0.738292–0.738918 m³/s. The 600 s delay
ranges from 840 to 1380 s and peaks range from 0.352884 to 0.399424.
A separate 3540 s start shifts the 10 s peak to 4250 s. A start at
86280 s moves it to day 2 at 590 s. Both 80 mm rectangles retain a
600 s difference in peak time, 5100 to 5700 s. The breakpoint control
matches the shifted rectangle on day one. Ordinary rain gives 2.727300
m³/s at 1300 s using estimated departure timing.

One sensitivity remains in recession. At onset 480 s, day-one closing
water is 1.832375 m³ versus 0.717416 at 420 and 540 s. With
`WEPP_MC_TRACE=1`, only the middle case resets the reference to zero
after the crest. The exact empty-state branch changes subsequent slow
flow routing. Day-two export rises from 149.30125 to 150.41621 m³ and
the three closing stocks agree within 0.000003 m³. No cutoff was added.

**Spatial limit.** For two 10 mm pulses of 60 s at 60 and 1620 s,
the 10 s peak is 0.256993 m³/s at 2450 s. At 5 s it drops to 0.249534
at 2460 s. At reference 0.146105 m³/s the speed is 1.22884 m/s.
The ideal count is about 145 cells. MC4 caps it at 101 and limits the
weight for positivity. Holding the 5 s passes fixed and doubling only
the cell cap to 202 in scratch gives 0.257530 at 2455 s. For the single
pulse the same trial gives 0.740384 at 1250 s. This isolates a spatial
sensitivity. It does not justify removing the cap. The two pulses at
60 and 420 s give 0.225986 at 600 s spacing and 0.499043 at 10 s spacing.

## Accounting and cost

The [daily extremes and period totals](changes.csv) compare 600 with
10 s on the 540 s start. All 23 paired runs preserved all seven
hillslope tables byte for byte. Maximum ten-minute reaggregation errors
were below 3.9 × 10⁻¹² m³ and 1.6 × 10⁻¹¹ kg per class. The tool
uses the existing admission bound for reordered sums of a day's six
nonnegative fields, proportional to the number of terms and binary64
epsilon. The 600 s reports also match the production replay exactly.

Day-one inflow remained 635.068665 m³. At 10 s closing storage fell
from 0.801638 to 0.717416 m³. On day 18 outlet volume rose by 1.901077
m³ with the same inflow and net return. Opening storage rose by 0.013641
and closing storage fell by 1.887434 m³. Over the year, finer sampling
changes the opportunities for withdrawal and later local water supply.
Total inflow decreases by 0.007204 m³ and net loss decreases by 0.822261 m³.
Both runs end with negligible storage. Maximum 10 s step and daily water
residuals are below 10⁻¹⁶ and 8.2 × 10⁻⁶ m³.

At 10 s gross deposition falls by 0.899143 kg, pickup rises by
0.643892 kg and fresh cut falls by 0.075765 kg. Together these explain
1.467271 kg more outlet export. Class and origin residuals remain below
8.2 × 10⁻¹² kg. The daily ledger and decoded class arrivals agree
within 4.6 × 10⁻¹³ kg. The 10 s year with step output took 20.3 s
versus 0.25 s for 600 s. With step CSV omitted, 30, 10 and 5 s took
4.1, 16.4 and 72.4 s respectively. Single wall times on a shared host
exclude compilation. These are manual checks for small networks.

## Independent observations and next action

The [Vallon de Nant record](https://zenodo.org/records/3613841) provides
two-minute areal rain and outlet discharge in 2017 and 2018. The
[observation check](observations.py) keeps every complete calendar day
with positive catchment rain and 720 finite discharges. In the recorded
clock, compare the highest discharge sample with the largest mean of
five samples grouped from midnight. Over 94 days the median reduction
is 3.94%. On 24 August 2018 it reaches 20.80%, from 2.24 m³/s at 05:28
to 1.774 m³/s in the group starting at 05:20. This measures aggregation
alone, including baseflow and measurement variability. Those data do
not represent Grand Lake. The two-minute observations cannot resolve
a two-minute forcing pulse internally.

Next obtain collocated rainfall, hillslope departure and outlet hydrographs
with a known clock, surveyed reach, initial states and matching management.
Reserve independent events to score magnitude, timing and volume at the
measurement support. Check the recession reset and space refinement
on those reaches before proposing a production grid or format change.

## Replay

Run from the repository root in Bash. The manual staging and audits
use Python with PyArrow, pandas and NumPy. The comparison tool itself
uses the standard library. The commands below use fresh scratch space.

```bash
set -euo pipefail
p=docs/work-packages/20261218_hydrograph_routing
q=docs/work-packages/20261218_short_storm_peaks
py=../wepppy/.venv/bin/python
mkdir -p target
s=$(mktemp -d "$PWD/target/storm.XXXXXXXX")
PYTHONPATH="$p" "$py" -B -c 'from pathlib import Path; import sys,replay; replay.stage(Path(sys.argv[1]),"edge")' "$s/edge"
deck="$s/edge/examples/run-files"
cat >> "$deck/pw0.run.toml" <<'TOML'

[short_storm]
seconds = 10
output = "../../../pair"
TOML
python3 -B tools/short_storm.py "$deck/pw0.run.toml" "$deck/p1.run.toml"
"$py" -B "$q/check.py" "$s/pair" 10 "$s/changes.csv"
python3 -B "$q/reference.py"
bash "$q/rectangle.sh" "$(awk '/^step_s=10 / {print substr($2,7)}' "$s/pair/run.txt")"
"$py" -B "$q/phase.py" "$s/sweep"
for y in 2017 2018; do
    curl -fsSL "https://zenodo.org/records/3613841/files/data_$y.csv?download=1" \
        -o "$s/data_$y.csv"
done
"$py" -B "$q/observations.py" "$s"
```

The pulse probe expects a local native build with a single matching
rlib per dependency. Repeat with the other steps and new destinations.
For the other storms replace `edge` in the stage call with `hour`, `same`,
`two`, `midnight`, `ordinary`, `t0`, `t600` or `breakpoint` from
[replay.py](../20261218_hydrograph_routing/replay.py).
Omit the optional steps CSV for the sweep and other runs that only need
the daily peaks. For the cell test add `check_spacing = true` to the
`[short_storm]` table above. See the
[seven-case replay](field-and-spacing.md#replay) for matching inputs and
the daily and full-period budgets. The original trial reused fixed
passes. Never mix private passes with production decks.

### Verification

The 600 s release after consolidating the clock reproduced all ten
previous Grand Lake output trees byte for byte, including daily mode.
The original nine hourly cases were paired at 10 s. The edge and separated
pulse cases also ran at 30 and 5 s. The ten phase runs omit step reports.
The 540 s start was repeated after committing the driver with identical
outputs. The manual observer emits REAL fields using round-trip decimal
display. The [changes table](changes.csv) uses Parquet values and shows
12 significant digits. Exact diagnostic build keys are in run.txt.

| Executable | SHA-256 |
| --- | --- |
| Parent routing code b931c43 used for the archived control | 3dc056c3c8ed8ada79bdeef5fa6839e08868661df5b05a86dff753cd66458294 |
| Release dfe3084 | 808d2163a7d7c07424e537cb072299b8dce656b04a660bb26d4f17cee7bd7278 |
| Diagnostic 600 s | 5311ddeb7928727326b6badc9990e83d9c3c3fb989bbb7616020a98b8bd53d26 |
| Diagnostic 30 s | c532cf069ace93fce23329ec50817cc87b0553c000c4fa8977f25aae66aeb4ef |
| Diagnostic 10 s | cf71f15972fdc95e75b8393fcf1df3eb921a3ecc390b0c7f81e930ddea7883a4 |
| Diagnostic 5 s | 84ff7a74c149b97545024ce6f27db7ceda89d45ad52669aa848e7bf309ad610f |
| Preliminary 15 s | 1964778c7838bafff67f671b50fc315f576427a4cd3936238a0b7332e127ee74 |

```sh
cargo fmt --all -- --check
cargo test --locked --test timed_rain --test breakpoint --test parquet --test run_files --test subhourly_clock
cargo test --workspace --locked
cargo build --release --locked --bin wepp-forest-rs
WEPP_FOREST_TEST_BIN="$PWD/target/debug/wepp-forest-rs" python3 -B -m unittest discover -s tools
```

34 focused checks, 572 workspace tests with four ignored and 42 Python
tests passed. Counts overlap. The large peakflow campaigns were excluded.

### Run file reproducibility

From 4ced8f9b63257a89e4d34a5890791dfb998c9a38 the watershed
[`short_storm` table](../../run-files/v1/watershed.md#short-storm-comparisons)
owns the comparison settings. Preserve this file with the hillslope
inputs. The launcher takes only file paths and reads the settings through
the control build's Rust parser. The ordinary watershed command accepts
the table and keeps its existing 600 s routing. The next scientific
check remains a mapped watershed with synchronized observations.

For the 540 s onset, run [the spacing replay](spacing.py) with the
10 s step. All 365 days of the 600 s, 10 s and doubled-limit directories,
including arrivals and water and sediment outputs, matched the earlier
5231383 study byte for byte. Both comparison CSVs matched too. The
run log records the new source, build keys, settings and timings.
Omitting the table and launching from outside the checkout produced
the same two-grid comparison in the default directory beside the
watershed file. A repeated run refused to replace that directory.
An unsupported 11 s step failed before simulation.

The [replay above](#replay) with step reporting reproduced changes.csv
byte for byte. With `seconds = 30`, `check_spacing = false` and an
absolute output path containing spaces, both grid directories and
comparison.csv matched the dfe3084 replay of the same pulse. Neither
two-grid case created a spacing report. The production connected storm
test also compared Parquet output with the diagnostic table enabled.

At 4ced8f9 the workspace passed 573 tests with four ignored. All 46
Python tool tests passed, including rejection of the former overrides.
The focused run-file, clock and subhourly tests overlap those totals.
The release executable rebuilt with Cargo. No large campaign was run.
