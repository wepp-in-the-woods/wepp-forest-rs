# Blackwood sediment sources by stream order

**All four Strahler orders generated sediment in every unmatched event.** In the reference case 298 of 306 channels detached sediment at least once in those windows. Orders 3 and 4 account for 16.0% of modeled length and 59.5% of gross channel detachment. First-order reaches account for 57.7% of length and 10.1% of detachment.

## Which simulated peaks lacked an observed event?

Use the same absolute threshold for both daily series, 8,346.10 kg/day, the 95th percentile of observed suspended load over 1982 through 29 September 1992. Expand each qualifying day by one day on each side and merge contiguous days within each series. The procedure reproduces all 36 original observed windows. In the validation period starting January 1986, 35 simulated windows (161 days) had **no overlap** with any observed window. A below-threshold gauge record can include measurable sediment. WEPP reports total export and USGS 10336660 reports suspended load. The comparison does not establish the true source of gauge sediment.

The [unmatched events](events.csv) exported 2,174.8 t versus 205.6 t measured. Hillslopes supplied 1,450.6 t and channels detached 724.2 t. Modeled channel deposition was zero in these windows. Hillslopes supplied more than half the generated mass in 30 events. Five bare outcrop hills supplied 1,177.7 t, including 943.3 t from H334 and H535. See the [individual hillslope contributions](hills.csv), where omitted combinations delivered zero.

| Strahler order | Reaches detaching / total | Length (km) | Detached (t) | Share of channel detachment | t/km over 161 days |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 151 / 158 | 48.39 | 72.9 | 10.1% | 1.51 |
| 2 | 69 / 70 | 22.00 | 220.3 | 30.4% | 10.02 |
| 3 | 33 / 33 | 7.28 | 188.8 | 26.1% | 25.92 |
| 4 | 45 / 45 | 6.14 | 242.2 | 33.4% | 39.45 |

The five channel-dominated events occurred in April through June. They contributed 459.0 t of channel detachment. The largest was 27 May–17 June 1991 with 275.9 t detached and 39.3 t of hillslope input. By contrast, hillslopes supplied 237.3 of 249.6 t exported on 20–24 October 1989 and 207.1 of 218.5 t on 24–27 October 1991.

The group definition matters. On **all 2,375 days outside observed events**, including days of low modeled export, channels generated 4,678 t of 7,219 t exported. On the 1,730 of those days without surface runoff the channel contribution was essentially the entire 1,459 t. Orders 1–4 contributed 7.8%, 31.3%, 30.0% and 30.9% respectively. These shares are for the full day groups, without dividing by the number of active reaches. [Order totals](orders.csv) and [reach totals](reaches.csv) also report length and participation.

## Sensitivity and checks

The [uniform and gradient comparison](summary.csv) uses the same dates for both trials. At K = 10⁻⁶, increasing critical shear from 19 to 50 Pa with log upstream area reduced channel detachment from 724 to 477 t on the reference unmatched dates. Order 4 fell from 242 to 87 t. Orders 2 and 3 then contributed 67% of the remaining channel detachment. Outlet export still reached 1,928 t. This diagnostic holds precipitation and the 586 hillslope passes fixed. A useful follow-up is to repeat the spring and autumn comparisons after adjusting precipitation and testing channel underflow.

Rust `fa2d8a371cdccb4abfd1366c36e5608a3b18e50b`, daily channel sediment, corrected Bieger widths, rock25 with hourly HBP 2.1 hillslopes and 0 °C snow threshold. Both instrumented simulations replayed 1 January 1980 through 31 December 1992. All three standard output files for each matched the [calibration runs](../../20261215_blackwood_calibration/package.md) byte for byte. Each trace contains 1,453,194 unique reach-days in deck order. The analysis sums local segment detachment and deposition. Summing reach exports would count the same sediment repeatedly. After accounting for rounding of downstream class transfers, the largest daily network residual was under 0.077 kg in each run. Tables display 12 significant digits.

In summary.csv, outside_high selects individual reference days above or equal to the threshold outside observed events, even if the surrounding simulation window overlaps one. The other outside groups filter all outside days. The observed group contains the 17 validation windows. The two floods are February and March 1986. The May check uses corrected widths. Event IDs in events.csv and hills.csv refer to the simulated series.

From the Rust root, use a fresh WORK directory and the existing CAL directory produced by the calibration runner. The observer edits only a scratch source copy.

```sh
pkg=docs/work-packages/20261215_blackwood_sources/orders
calibration=docs/work-packages/20261215_blackwood_calibration
py=/workdir/wepppy/.venv/bin/python
"$py" -B "$pkg/replay.py" "$PWD" "$CAL" "$WORK"
"$py" -B "$pkg/analyze.py" "$CAL" "$WORK" "$calibration"
```
