# Midnight rollover compared with 1.0.0

**Independent scientific and implementation review · 16 December 2026**

[Four figures as a PDF](midnight-rollover.pdf) · [Acceptance evidence](../20261216_midnight_acceptance/package.md) · [Pull request 3](https://github.com/wepp-in-the-woods/wepp-forest-rs/pull/3)

**Recommendation** — Proceed to protected-main review for the supported
timed hillslope and controlled MC4 cases. The receiving-hour, storage and
mass checks passed. Regenerate hourly passes to get subhourly timing.
Two results limit what users can infer from these simulations.

- **Furrow erosion needs field validation.** Sediment export rose more than
  fivefold even for an application that finished early in the day.
- **MC4 timing depends on later inflow.** Adding a pulse at 23:50 raised
  the modeled discharge at 00:10 by 24% in a controlled experiment.
  This inherited behavior limits claims about travel time even on a fixed grid.

I compared the designated [1.0.0 source](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/122577e229dd88acdc4f02e86d008949a79e5936)
with the [campaign at acceptance](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/aefa586387a79ae64a8b5d00c98b5e12cb9e210e).
A separate review of the code and synthetic experiments tested the
implementation independently of the acceptance tables. I also rebuilt
the models and repeated the full-history comparisons. All plots show
simulations. No field measurements enter these comparisons.

## 1. Which day receives the precipitation?

![Hourly winter liquid and final snow water under cooling and warming. Rollover moves one of three millimetres to the receiving date.](winter.png)

On bare ground at Grand Lake, 1 mm/h from 22:00 on day 24 to 01:00 on
day 25 gives two hours on the first date and one on the second.
With air cooling from −0.5 to −2 °C across the −1 °C threshold, the
last millimetre must become snow. Reverse the temperatures and only
that last millimetre is liquid. Both predictions hold. The separate
two-hour storm ending exactly at midnight puts all 2 mm on day 24.

[The baseline start clamp](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/122577e229dd88acdc4f02e86d008949a79e5936/src/continuous/winter.rs#L45-L49)
used slot 21 for the three-hour storm. Slots begin at one, so this
advanced the start by two hours. [Winter allocation](../../../src/continuous/winter.rs)
now carries the unfinished part into the next date. The heatmaps use
hourly liquid traces. The bars use snow water equivalent at the end of
day 25. The [extraction](review_data.py) checks hourly sums, daily
water accounting and identical daily output with tracing on and off.
[Hourly and daily data](winter.csv)

## 2. Does sediment leave before rain starts?

![Grand Lake sediment before rain begins at 23:30 falls from 39.67 kg to 24.26 kg with the same hourly pass and to zero with a regenerated 600-second pass. Discharge is shown in ten-minute intervals.](channel.png)

A synthetic 80 mm storm runs from 23:30 on day 59 to 00:30. The
1.0.0 executable cannot generate this timed forcing. To isolate the
router, I used the [paired-pass producer](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/0a4eebb43e1cef980f8bd1630806c362c2eaa514)
to supply **identical HBP 2.1 bytes** to both routers. The third run
regenerated HBP 2.2 from the same deck with the campaign executable.
It measures the combined producer and router result. Each run starts
on day 1 and includes the preceding showers.

| Router and pass | First interval with sediment ends | Export through 23:30 (kg) | Annual export (kg) | Annual water residual (m³) |
| --- | --- | ---: | ---: | ---: |
| 1.0.0 with hourly 2.1 | 23:20 | 39.669326 | 4,921.875822 | −20.716832 |
| Rollover with hourly 2.1 | 23:10 | 24.264637 | 5,098.787671 | −0.000067 |
| Rollover with 600 s 2.2 | 23:50 | 0 | 5,490.365247 | +0.000059 |

With the same hourly pass the water budget nearly closes, yet the first
sediment appears **ten minutes earlier** than in 1.0.0. Distributing an
hourly total across six steps loses the start time. Only the regenerated
pass removes export through onset here. The first positive ten-minute
interval bounds the simulated arrival time. Annual export
also changes. The three runs cannot establish which yield is most accurate.

The [writer](../../../src/continuous/hbp.rs) retains the hourly arrays and
adds 144 rows of water and five class amounts for each 2.2 surface event.
The [reader](../../../src/pass_store.rs) distinguishes those rows from
the older layouts. I summed the five outlet classes in all 52,560
intervals per run and reconciled them to 365 daily outlet records.
The water column sums reported daily residuals.
[Event window](channel.csv) · [Annual results and pass hashes](budget.csv)

## 3. What changes even when the event finishes early?

![Late furrow runoff now splits across two dates and sprinkler delivery reaches 20 mm over three. Both early and late furrow sediment exports rise to about 112 kg per metre.](irrigation.png)

P2 received 0.003 m³/s for one hour, equivalent to 66.22517 mm. For
the 23:00 application the water supply ends at midnight and the
recession continues. Irrigation runoff changes from 6.182743 mm on day
150 to 4.412598 and 1.771286 mm on days 150 and 151. The separate
long sprinkler request delivers 8.64 + 8.64 + 2.72 mm, reaching 20 mm
once. The baseline stops after the first 8.64 mm.

Late furrow sediment changes from 20.24 to 111.91 kg/m. The 00:00
control changes from 19.04 to 112.17 kg/m. Moving a tail across
midnight cannot account for the increase in both cases. The
[timed transport calculation](../../../src/continuous/erosion/timed.rs)
uses the mean of head and toe flows for furrows. In the
[acceptance sensitivity runs](../20261216_midnight_acceptance/package.md#matched-furrow-experiments),
the late finer-step estimate was 111.32 kg/m and using toe flow alone
gave 56.88 kg/m. The hydraulic assumption matters more here than time
resolution. Keep [field validation](../../backlog/20261216-furrow-sediment-validation.md)
open before using absolute yields for management decisions.
[Daily irrigation data](irrigation.csv)

## 4. How much can a full history change?

![Full-history surface volume changes range from a 46.23 percent decrease for the sprinkler history to a 7.52 percent increase for the crop rotation. McCall increases by 0.01 percent.](histories.png)

These are **surface volumes delivered at the hillslope boundary**.
They exclude lateral and tile water. The sprinkler history here is
a production control separate from the P2 request above. The
five complete histories cover 25,567 overland flow element (OFE) days.
For the figure I joined boundary rows by simulation year and day,
checked unique keys and summed the round-trip CSV values. The
[underlying table](histories.csv) retains each largest signed daily
change and its date. At McCall the period gains 17.09 m³ while year
4 day 123 loses 787.067 m³ relative to 1.0.0.

The repeated histories and all 18 P2 comparisons reproduce the
[accepted history](../20261216_midnight_acceptance/candidate-histories.csv)
and [irrigation](../20261216_midnight_acceptance/candidate-irrigation.csv)
tables byte for byte. The [intermediate revisions](../20261216_midnight_acceptance/package.md#attribution-by-revision)
separate winter-state changes from corrections to what enters a pass.
These totals combine both effects.

## Implementation findings

**Event ownership and reporting.** The [timed cursor](../../../src/continuous/precipitation.rs)
advances to the next source boundary or requested stop. Each pending
source retains its end time and remaining depth. The last interval
consumes the remainder and removes that source. A report can therefore
cut a storm without rescheduling it. Generated winter arrivals have
their own receiving-hour path. [Reach routing](../../../src/channel_interval.rs)
and [sediment storage](../../../src/channel_storage.rs) keep water and
suspended mass available to the next interval. This covers continuous
execution. A saved restart and clocks for untimed inputs remain outside
the evidence.

**Independent continuity check.** [Three synthetic years](stress.py)
used seeds 112233–112235 with two storms per day, one starting at or
after 22:30. Across 157,680 intervals and 1,095 dates, all adjacent
water and daily suspended stocks matched exactly. The maximum absolute
difference in opening water plus supply less 600 s times mean discharge
and closing water was zero at CSV precision. The maximum daily sediment
imbalance was 2.87 × 10⁻¹¹ kg. The five class sums agreed with daily
export within 7.28 × 10⁻¹² kg. These checks reconcile reported terms.
They do not independently measure the rainfall-to-outlet water balance.

### A future pulse changes earlier discharge

**Medium priority · inherited.** In a cold Grand Lake reach I prescribed
600 m³ in the first 600 s, zero through 23:50 and either zero or
1,200 m³ in the final 600 s. Both runs use one 894 m cell.

| Final supply (m³) | Reference flow (m³/s) | 00:10 endpoint (m³/s) | Day export (m³) | Closing water (m³) |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 0.5 | 0.63442785 | 600 | 0 |
| 1,200 | 1.0 | 0.78653120 | 1,059.8801 | 740.119922 |

[MC4](../../../src/channel.rs) scans the entire day's inlet rates
before choosing a reference flow, wave speed and routing coefficients.
The [1.0.0 code](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/122577e229dd88acdc4f02e86d008949a79e5936/src/channel.rs#L358-L377)
already uses that rule. Each run conserves the supplied volume to
output precision. The changed early endpoint demonstrates that fixing
cell count alone cannot guarantee unchanged earlier discharge. The
[isolated probe](probe.sh) adds a test in a scratch archive and leaves
the production calculation intact. Retain the controlled rollover
checks and investigate [causal routing coefficients](../../backlog/20261216-mc4-daily-reference.md)
separately. No coefficient was tuned in review.

### Verification fixes and remaining scope

The [first PR run](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/49940758748)
exposed two verification defects. The connected example omitted
suspended storage from its validation equation. On day 1 the apparent
0.000335303143 kg gap was closing suspension. The Windows test
inserted absolute paths with backslashes into quoted TOML.
[The fixes](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/f638b8840ff02cb1cc36e9fb52b01c2784f6391e)
use relative fixture names and check opening suspension against the
prior close. Opening plus hillslope input, fresh detachment and release
must equal deposition, outlet and closing suspension. The same budget
file passed with a maximum reported residual of 6.71 × 10⁻¹² kg.
Production equations were unchanged. Local results were 534 workspace
tests passed, four external tests ignored and 23 tool tests passed.

Keep the [agricultural date and tile parity discrepancies](../20261216_midnight_acceptance/package.md#external-fixtures)
visible. Both predate integration. Pond evidence covers the library.
The [reader comparison](../20261216_wepppyo3_hbp22/package.md#verified-reader)
is prior evidence. Refresh the packaged Python 3.12 extension before
distributing HBP 2.2. This review does not qualify a release.

## Reproduce the figures and probes

From the campaign root use the [local replay prerequisites](../20261216_midnight_acceptance/package.md#reproduce-the-controls)
and a Python environment with NumPy and Matplotlib. The standalone
figures can be rebuilt directly from the checked-in CSVs with
`python3 -B docs/work-packages/20261216_midnight_review/plots.py`.
For the full replay, use an empty scratch directory and distinct Cargo
targets. The current branch includes the verification fixes above.

```bash
set -euo pipefail
work=$(mktemp -d)
p=docs/work-packages
pkg=$p/20261216_midnight_acceptance
rev=$p/20261216_midnight_review
export PYTHON=/workdir/wepppy/.venv/bin/python
build_review_model() (
    mkdir "$work/$1"
    git archive "$2" | tar -x -C "$work/$1"
    cd "$work/$1"
    cargo build --release --locked --target-dir target
    cp target/release/wepp-forest-rs "$work/$1/model"
)
build_review_model old 122577e229dd88acdc4f02e86d008949a79e5936
build_review_model paired 0a4eebb43e1cef980f8bd1630806c362c2eaa514
bash "$pkg/checks.sh" "$work/new"
bash "$pkg/compare.sh" "$work/old/model" "$work/trial"
cmp "$pkg/candidate-histories.csv" "$work/trial/histories.csv"
cmp "$pkg/candidate-irrigation.csv" "$work/trial/p2/comparisons.csv"
"$PYTHON" -B "$rev/review_data.py" "$work/data" "$work/trial" \
    "$work/old/model" "$work/paired/model" "$work/new/model"
for f in "$rev"/*.csv; do cmp "$f" "$work/data/${f##*/}"; done
"$PYTHON" -B "$rev/plots.py" "$work/data"
bash "$rev/probe.sh" "$work/probe"
"$PYTHON" -B "$rev/stress.py" "$work/stress" "$work/new/model"
```
