# Channel timing and furrow sediment in 1.1.0

**[Merged in PR 4](https://github.com/wepp-in-the-woods/wepp-forest-rs/pull/4) · [Approved report](../../release-notes/wepp_forest_rs_261216/README.md)** · [Science contract](science.md) · [Independent review](../20261216_midnight_review/package.md)

The pre-PR baseline is `36c3c575b8b848a145ccd7053966f1e44487f023`.
The 1.0.0 behavioral baseline is `122577e`. Keep the simpler mixed
furrow method by default, as selected by the owner. The spatial option
is experimental. Use causal MC4 for all reaches. The owner approved the
scientific report. The native candidates remain unpublished.

## Where to choose furrow transport

Use the [TOML hillslope run file](../../run-files/v1/hillslope.md).
Leave the field out for the default. The explicit choices are
`"mixed"` and `"spatial"`. This setting applies to furrows alone.
The CLI and legacy positional control are unchanged.

```toml
[inputs.irrigation]
system = "furrow"
fixed = "furrow.fix"
furrow_transport = "mixed"
```

## How much soil leaves P2?

![The same runoff produces 3.67 US short tons per acre with mixed transport and 5.46 with spatial transport.](irrigation.png)

This is a synthetic late irrigation on the archived P2 barley deck.
The plane is 135.9 m long and 894 m wide (30.02 acres), with 1.2 m
furrow spacing and Walla Walla silt loam. Its slope falls from 14.92%
through 10.69% to 1.53%. The hydraulic calculation uses 9.4575%.
Preserve V7778 soil, initial saturation 0.75, footer and management,
weather and sidecars from the [original replay](../20261216_mr03_mr04_irrigation/replay.py).

Both methods receive 3 L/s per furrow from 23:00 on day 150 through
midnight. That is 10.8 m³ per furrow, 66.22517 mm (2.61 inches)
applied over the field. The first water reaches the toe at 23:34:11.
About 60.0413 mm enters the soil. Runoff is 4.412598 mm before
midnight plus 1.771286 mm during recession through 00:10:22, or
9.34% of applied water. There is no rain or saturation return during
this event. Total runoff is 751.31 m³. FURRUN supplies a rectangular
equivalent outlet hydrograph. The timing is simulated.

| Method | Detached | Deposited | Exported | Export (kg/m) | Flow-weighted concentration (g/L) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1.0.0 hourly |  |  | 0.66 | 20.24 | 24.1 |
| Mixed | 3.84 | 0.17 | 3.67 | 111.91 | 133.2 |
| Spatial | 25.65 | 20.19 | 5.46 | 166.32 | 197.9 |

The first three quantities are **US short tons per acre per irrigation**.
Multiply kg per meter of field width by 4046.8564224 m²/acre and divide
by length in meters and 907.18474 kg/short ton. Export is the mass
leaving the field. Deposited material stays on the field. The
[historical method](../20261216_midnight_acceptance/package.md#matched-furrow-experiments)
completed its calculation on the first date. Its internal exchanges
are on a different time basis.

### Why the increase?

The mixed method uses one suspension inventory per application. It
evaluates shear at mean discharge and slope. The spatial calculation
moves water and load through 32 strips in order. Each strip sees its
own discharge and soil shear. Clean inlet water can detach more soil
before it mixes with the downstream load. Lower flow and grade near
the toe promote settling. Peak shear increases from 8.87 to 15.46 Pa
against a day-150 critical shear of 4.10 Pa.

With the same water, applying the mean slope in **every strip** gives
214.093775 kg/m (7.03 tons/acre). Restoring the real flatter toe
reduces that to 166.316804 kg/m. Reversing just the erosion grades gives
242.722902 kg/m (7.97 tons/acre). Thus the local transport and discharge
calculation drives the increase. The actual slope pattern moderates it.
To repeat, in separate scratch archives replace only `slope: p.slopes[i]`
in `State::spatial_furrow` with `p.slopes.iter().sum::<f64>() / CELLS as f64`
or `p.slopes[CELLS - 1 - i]`, rebuild and run the late spatial control.
The prior code gave exactly 10.31434666 kg for either orientation of
the [two-grade test](../../../src/continuous/erosion/timed/tests.rs).

Across 60, 30 and 15 s steps, late spatial export is 166.317, 168.097
and 170.039 kg/m. At 16, 32, 64 and 128 strips with 60 s steps it is
159.965, 166.317, 171.802 and 175.157 kg/m. Rebuild scratch copies
changing only `MINUTE` in furrow.rs or `CELLS` in wave.rs. For arrays
above 32, supply zero and empty defaults explicitly for FurrowProfile,
State and WQ Runon. This sensitivity remains relevant. No coefficients
were fitted to these results. [Interval masses](p2.csv) · [18 schedules](comparisons.csv)

## Independent field comparison

![Conditional corn irrigation estimates with published Portneuf parameters overpredict the 21 late-period loads. Both baseline calculations predict zero.](field.png)

[USDA-ARS Kimberly data, 1998–2016](https://catalog.data.gov/dataset/usda-ars-kimberly-id-furrow-infiltration-and-erosion-data-1998-to-2016)
contain 443 bottom records with zero PAM code, including 144 with a
matched middle station. In 121 of those pairs the bottom carries less
mass per meter of width. The median flow-weighted concentration is
1.99 g/L and maximum 29.98 g/L. Slopes span 1.25–4.7% and applications
last 8–35 hours. P2 lies outside both ranges. The maximum observed
concentration is not a physical cap.

The [conditional experiment](science.md#conditional-test-with-independent-inputs)
uses 283 corn silage records with measured water inputs, outlet totals
and advance times. No observations were used to fit either calculation.
On 21 held-out records from 2005 onward the published Portneuf pair
gives median absolute errors of 56.61 kg/m mixed and 77.75 kg/m spatial.
The published baseline pair gives zero export on all 21 for both models.
These two parameter sets bracket very different results. The field
data support neither a switch in defaults nor a claim of accurate absolute
P2 yield. The [score table](summary.csv) includes earlier runs and worst
event keys. Obtain comparable steep-field hydraulics, cover, soil
parameters, sediment sampling uncertainty and recession loads before
using either prediction for treatment decisions.

## MC4 discharge before a later pulse

[Reach routing](../../../src/channel.rs) now updates the reference from
the trailing 144 known inlet proxies, including the current step. Use
half of the highest admitted head plus half-weighted lateral rate.
A cold start includes the external opening flow. A freely draining reach
keeps its current reference. Clear the history at complete drainage.
An outlet peak from the previous calendar day no longer feeds back
into the next grid. WSHCHR's daily peak and the pinned openWEPP
`ce22bcd` hourly implementation provided the comparison. Neither
implements this trailing window.

For 600 m³ in the first interval, adding 1,200 m³ at 23:50 formerly
changed the 00:10 head-fed endpoint from 0.63442785 to 0.7865312 m³/s.
Both now give 0.63442785. The lateral control changed from 0.98350596
to 1.0 on the parent. All first 143 rates and stocks now agree exactly
for both inlet positions and reach lengths 894 and 5,000 m. A rising
pulse shifted across midnight preserves water and all five class
deliveries. These tests hold accepted supplies constant. Reconstruction
of daily inputs still lacks true clocks.

Two reference results changed. In the Subtle Shipowner confluence,
1986 day 2, step 4 rises from 0.001656414 to 0.001712677 m³/s before
the full peak. The daily export stays 191.73523 m³. In the two-date
subsurface control, second-date export falls from 1,797.2936 to
1,794.6033 m³. Storage gains 0.29355 m³. Uniform inflow now selects
its own reference and reaches the independent steady net flux. The
0.02075 m³/s crossing moves from 600 to 1,800 s.

The Grand Lake midnight run preserves the inlet, no early sediment and
the first positive interval ending at 23:50. Annual water residual changes
from +0.00005866 to +0.00009537 m³. Annual outflow changes from
6065.647177 to 6065.647140 m³, with the largest daily change on day 59
(105.78149 to 95.83398 m³). Sediment changes from 5490.365 to
5506.897 kg, largest on day 60 (5453.254 to 5471.213 kg). Both sampling
modes agree. The independent audit also exposed a 2.4663 × 10⁻⁴² m³
water remainder when every projected cell rounded to zero. The solver
now accepts the representable combined endpoint and retains the
unrepresentable fraction. The terminal inventory is 7.1746 × 10⁻⁴³ m³.

### A rejected crest can suppress the falling limb

A second check used the [560-channel network](../20261214_watershed_scale/package.md)
and all 1,349 daily passes from 1990 through 2010. The archived deck
and pass manifests matched. Both the parent and first causal build
(`f30479e`) showed periods with a full day of water concentrated in
one ten-minute endpoint. The first causal build raised the peak at
element 1909 from 3,742.99 to 5,384.39 m³/s.

On day 50 of 1990 at 00:10, the first causal build proposed
1,288.5117 m³/s and could fund only 780.4005 m³/s. It fed the larger
value into the next step, producing −280.05087 m³/s. Subsequent flow
paid off this numerical deficit while real water accumulated until
the next projection. The corrected solver projects from the accepted
outlet and physical volume after each supply cap. It retains signed
undershoot recovery for an ordinary unbounded profile. Projecting every
negative sample as well changed the verified short trace and flat pulse.

The [one-cell regression](../../../src/channel_confluence_tests.rs)
isolates a 677.7547 m³/s upstream endpoint. Each adjacent interval
delivers half the pulse. With the tested travel time, the implied
recession coefficient is negative and both positive endpoints are
supply limited. The second endpoint rose from 197.29889 to the
independently funded 338.87735 m³/s. The third is zero. Moving this
pulse across midnight preserves the result. The same check passes
at 29.192394 m³/s.

![Daily outlet peak and peak to mean ratio for 21 years.](network.png)

At the outlet the peak was consistent with the entire day's water in
one endpoint (peak divided by daily mean of 144, within single precision)
on 2,694 of 7,670 parent dates and zero corrected dates. The largest
ratio is now 6.795. The largest peak is 771.42 m³/s on day 323 of 1996.
On day 25 of 2006 the peak changes from 3,742.99 to 7.83 m³/s.
Over 21 years water export rises from 3.52646 to 3.54770 billion m³
and sediment from 2.56629 to 2.86989 billion kg.

The [full-precision comparisons](network.csv) include both selected
elements, with the date of each largest absolute change. EBE daily
runoff equals channel outflow on all 15,340 rows per build. A change
in delivery timing also changes channel infiltration and sediment
routing. This case tests numerical behavior on a large network.
Observed discharge and sediment were unavailable.

To reproduce, follow the linked network staging instructions through
the two manifest checks, then return to the repository. Use `net` for
the scratch directory. Preserve the legacy pass files. Use the same
TOML control and eight threads in both builds.

```bash
python3 tools/convert_run.py "$net/runs/pw0.run"
"$old" watershed "$net/runs/pw0.run.toml" "$net/old" --threads 8 --parquet
"$bin" watershed "$net/runs/pw0.run.toml" "$net/corrected" --threads 8 --parquet
"$PYTHON" -B "$p/network.py" "$net/old" "$net/corrected"
"$PYTHON" -B "$p/network_plot.py" "$net/old" "$net/corrected"
```

### How much water crossed the outlet in ten minutes?

![Day 50 of 1990. The parent delivered all 541,935 cubic meters in twenty minutes. The corrected model spread 402,935 cubic meters over the day.](outlet.png)

A daily peak is an endpoint. Each interior endpoint contributes to
two intervals. For consecutive rates in m³/s the physical volume in
one ten-minute step is 300 s times their sum. On 1990/050 the parent
reported 0, 903.22424 and 0 m³/s at midnight, 00:10 and 00:20 and
zero thereafter. The first two intervals each carried 270,967.27 m³.
The [corrected trace](outlet.csv) carried 2,737.68–2,922.76 m³
per step throughout that date. Upstream timing, losses and stocks
can change the daily volume even with identical input passes.

Across 1,104,480 ten-minute intervals per revision, every shared
midnight rate agreed. Integrated daily volumes and peaks matched the
original daily records at stored precision. Both observer runs also
matched the uninstrumented EBE and channel balance files byte for byte.

| Maximum share of daily water at outlet 1909 | Parent 36c3c57 | Candidate 0df6466 |
| --- | ---: | ---: |
| Ten minutes | 52.56% on 2009/002 at 00:00 | 4.71% on 1992/267 at 04:00 |
| Twenty minutes | 100% first on 1990/044 at 00:00 | 9.36% on 1992/267 at 04:00 |

All dates had positive volume. Neither build passed a whole day's
water in one ten-minute interval. The parent had 2,722 dates with
every positive interval confined to twenty minutes, compared with
zero in the candidate. This direct count includes 28 dates missed
by the 2,694-date peak proxy above. The proxy requires one dominant
endpoint. The direct count uses the span of all positive volumes
within each date.

To repeat the [interval audit](outlet.py), use the same `net` as above
and run from a checkout containing this review. The [observer](outlet.inc)
prints accepted ordinates only in scratch copies after each day's solve.
For each revision, compare the observer's EBE and balance files with
the uninstrumented output. Keep the staged deck, pass files and local
Python with PyArrow, NumPy and Matplotlib.

```bash
p=docs/work-packages/20261216_science_110
for v in 36c3c57 0df6466; do
    dir="$net/src-$v"
    mkdir "$dir"
    git archive "$v" | tar -x -C "$dir"
    sed -i "/let element = topology.rows\[index\].element_id;/,+1 { /let channel_id = index + 1;/r $PWD/$p/outlet.inc
}" "$dir/src/channel.rs"
    (cd "$dir" && cargo build --release --locked --bin wepp-forest-rs)
    "$dir/target/release/wepp-forest-rs" watershed "$net/runs/pw0.run.toml" \
        "$net/proof-$v" --threads 8 --parquet 2>"$net/end-$v"
    original=old
    if [ "$v" = 0df6466 ]; then original=corrected; fi
    for file in ebe_pw0.parquet chanwb.parquet; do
        cmp "$net/$original/interchange/$file" "$net/proof-$v/interchange/$file"
    done
done
"$PYTHON" -B "$p/outlet.py" "$net/end-36c3c57" "$net/old" \
    "$net/end-0df6466" "$net/corrected"
"$PYTHON" -B "$p/outlet_plot.py"
```

## Verification and reproduction

The locked workspace passed 541 tests with four external checks ignored.
All 23 tool tests passed. All 25 outputs for five histories (25,567
OFE-days) matched the parent byte for byte. Every default P2 comparison
matched. Only sediment changed on switching methods. Class closure
in the spatial controls was within 2.19 × 10⁻¹¹ kg. Three seeded stress
years reconciled 157,680 intervals. The pinned Forest
`b96bfced25b7388e930100693f5549df93375a99` probes reproduced the
[matched FURRUN](../20261216_midnight_acceptance/package.md#matched-furrow-experiments)
and [known cold WSHCHR](../20261216_mr10_mr12_channel/package.md) results.
Native Forest is unchanged.

Run from the checkout with the [local prerequisites](../20261216_midnight_acceptance/package.md#reproduce-the-controls),
openpyxl, NumPy and Matplotlib. Put the locked release executable from
the direct parent in `$old`. Use a separate parent target directory.

```bash
set -euo pipefail
p=docs/work-packages/20261216_science_110
ch=docs/work-packages/20261216_mr10_mr12_channel
work=$(mktemp -d)
export PYTHON=/workdir/wepppy/.venv/bin/python
cargo test --workspace --locked
cargo build --release --locked
bin=$PWD/target/release/wepp-forest-rs
WEPP_FOREST_TEST_BIN="$bin" python3 -B -m unittest discover -s tools
bash docs/work-packages/20261216_midnight_acceptance/compare.sh "$old" "$work/full"
"$PYTHON" -B "$p/transport.py" "$work/transport"
bash "$p/field.sh" "$work/field"
cmp "$work/field/summary.csv" "$p/summary.csv"
cmp "$work/transport/p2.csv" "$p/p2.csv"
"$PYTHON" -B "$p/figures.py"
python3 -B "$ch/grand_lake.py" "$work/base" --binary "$old" --check-onset
python3 -B "$ch/grand_lake.py" "$work/new" --binary "$bin" --check-onset
"$PYTHON" -B "$p/reach.py" "$work/base" "$work/new"
"$PYTHON" -B docs/work-packages/20261216_midnight_review/stress.py "$work/stress" "$bin"
bash "$ch/native.sh" /workdir/wepp-forest
bash docs/work-packages/20261216_mr03_mr04_irrigation/check-irrigation.sh /workdir/wepp-forest
```
