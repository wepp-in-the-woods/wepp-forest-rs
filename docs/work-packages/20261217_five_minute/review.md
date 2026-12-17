# Interval clock and harness review

An independent review on 17 December 2026 covered the scratch harness at
`f8b3a719de1ab782885bea087ce1df675469c5c6` and reran the corrected clock.
The production model is unchanged from 1.1.1 at `5312a05`. All implementation
findings are closed. Field validation remains open in the [study](package.md).

## Hourly control correction

The original 60-minute diagnostic summed one-minute depths back into hours.
Rounding changed 485 of 597 peak values and moved one hydraulic input across
a single-precision rounding midpoint. Replay the entire [P4 history](../../../diagnostics/hillslopes/disturbed/p4/p4.run)
from the repository root to see the affected event.

```sh
work=$(mktemp -d)
python3 tools/subhourly.py diagnostics/hillslopes/disturbed/p4/p4.run \
    --minutes 60 -o "$work/control"
grep '^2092,102,1,' "$work/control/comparison.csv"
```

| P4, OFE 1, year 2092, day 102 | Hourly reference | Original control | Corrected control |
| --- | ---: | ---: | ---: |
| Generation peak (mm/h) | 14.722113963216543 | 14.72211396321654 | 14.722113963216543 |
| Export (kg/m) | 8.694127828660509 | 8.694127734875208 | 8.694127828660509 |

The [clock](../../../tools/subhourly/clock.rs) now passes the original hourly
water, excess and rain directly to the 60-minute solve. A control mismatch
stops the run. [CLI tests](../../../tools/test_subhourly.py) cover all 36,525
P4 days and check five-minute rainfall, direct runoff and return separately
for every hour of this mixed event. All three five-minute P4 output CSVs
matched the pre-review run byte for byte.

## Remaining findings and decisions

| Finding | Disposition and check |
| --- | --- |
| Edited cached source could run with its former build identifier. | Hash freshly assembled source paths and contents. Check cached sources before Cargo runs. Reject edits, added files and symlinks. The cache test exercises edits and extra files. |
| Inherited chemistry options could affect the reference executable or historical replay. | Clear `WEPP_WQ_*` for each model invocation. Verified the test suite and replay with an inherited budget path. Neither wrote that file. |
| Hard-coded executable paths broke configured Cargo targets. | Both harnesses read the executable path from Cargo's artifact message. Setting `CARGO_BUILD_TARGET` to the host triple produced the same example comparison. The test baseline also accepts `WEPP_FOREST_TEST_BIN`. |
| The clock depended on a dated report and lacked independent boundary checks. | Both experiments now use one clock under `tools/subhourly`. [Rust tests](../../../tests/subhourly_clock.rs) exercise the five-minute boundary, hour crossing, mixed return, midnight, supported steps and invalid inputs. |
| Three five-minute peaks were one representable value below hourly. | Retain the raw values. Treat P4 years and Julian days 2029/28, 2039/313 and 2079/307 as peak ties. No cutoff or adjustment is applied. |
| The two year conventions, peak precision and eligible-day labels were hard to find. | The [guide](../../subhourly.md) documents joins, units, scope and exact comparisons. The CLI help, agent instructions and archive link to the guide. |

## Ten-deck verification

Run both steps on every archive path in [histories.csv](histories.csv).
Use the paths only. The other columns describe the earlier 1.0.0 experiment.

```sh
work=$(mktemp -d)
tail -n +2 docs/work-packages/20261217_five_minute/histories.csv |
while IFS=, read -r id deck rest; do
    for step in 60 5; do
        python3 tools/subhourly.py "diagnostics/hillslopes/$deck" \
            --minutes "$step" -o "$work/$id/$step" || exit 1
    done
    cmp "$work/$id/60/hourly.csv" "$work/$id/5/hourly.csv" || exit 1
done
```

The reviewed build used source digest
`0e5120e52b48f061f746f37a03489905126da8f74c9633c595055f6b02d656a9`.
The two steps produced identical daily hourly histories across 276,126 days.
All 597 selected days matched both control values exactly at 60 minutes.
Across 171,936 five-minute intervals, direct runoff never exceeded net rain.
Reaggregating by deck, year, Julian day, OFE and hour gave maximum absolute
differences of 2.14 × 10⁻¹⁴ mm or less for direct runoff, 3.56 × 10⁻¹⁵ mm
for return and 9.95 × 10⁻¹⁴ mm for net rain. The absolute daily sum of
interval detachment minus deposition minus export stayed below 3.70 × 10⁻¹⁵ kg/m.

Full histories summed to 84,408.777 mm of runoff. Export summed to
11,859.413 kg/m hourly and 11,927.200 kg/m with five-minute substitutions.
These sums check paired calculations across different profiles and periods.
P4, year 2079 day 197, had both largest daily changes, from 50.86636 to
110.86772 mm/h and from 31.59788 to 37.13619 kg/m.

The separate [pinned replay](package.md#verification-and-replay) reproduced
all four 1.0.0 study CSVs byte for byte, including its original 624 selected
days. Neither replay measures the accuracy of the assumed storm timing.
