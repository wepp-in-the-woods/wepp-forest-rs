# Can normalized shear distinguish sediment events?

[Blackwood event flow and peak distributions with outlet Yalin capacity](flow/README.md) separate the sharp hillslope pulses from the longer spring events.

**Evaluated 15 December 2026. Keep the existing channel controls and combined discharge.** The extra armoring coefficient did reduce Blackwood's export between observed events. It also reduced loads during floods that the model already underestimated. None of the seven positive settings at fixed erodibility improved the later event count across the two gauges. Fitting erodibility with armoring yielded no more successful events at either site than fitting erodibility alone. Leave the coefficient out of the user interface.

![Detachment-weighted shear ranges, later events within ±50%, and tonnes exported outside observed windows for both gauges](comparison.png)

## What the two gauges tell us

The [event comparisons](events.csv) use fixed USGS windows. A hit means the simulated mass falls between 0.5 and 1.5 times the measured mass, inclusive. All loads in the table are metric tonnes in the later years. Outside includes every scored day outside the observed windows. WEPP predicts total sediment and the gauges report suspended load. The observations do not independently constrain bed load, bed inventory or the fraction of each particle class in suspension.

| Armoring α | Blackwood hits / 17 | During | Outside | South Fork Bull Run hits / 15 | During | Outside |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| USGS | — | 6,655 | 831 | — | 1,770 | 343 |
| 0, reference | 8 | 1,371 | 5,250 | 6 | 518 | 344 |
| 0.25 | 7 | 1,334 | 4,914 | 7 | 446 | 259 |
| 1 | 7 | 1,248 | 4,228 | 6 | 325 | 159 |
| 4 | 6 | 1,057 | 2,963 | 2 | 166 | 66 |
| 16 | 1 | 817 | 1,666 | 0 | 63 | 20 |

The mildest setting retained 14 of 32 hits. Blackwood's 21 April 1986 event fell from 51.3% to 47.4% of the gauge load. Bull Run gained 5 June 1985 and 4 February 1986, and lost 14 November 1985. Median absolute log error rose at both sites. The [complete scores](scores.csv) include the other settings and the number of misses in each direction.

**The clearest separation is on days without new surface input.** Outside observed events, Blackwood exported 1,392 t against 182 t measured on 1,614 such days. With α = 4 that fell to 535 t. Bull Run already exported only 23 t against 118 t measured on its 241 such days. The same setting reduced it to 2.4 t. These days have zero new hillslope surface runoff and zero local channel runoff anywhere in the network. Stored water, lateral drainage and groundwater can still reach the outlet.

**Blackwood's false alarms and observed events occupy almost the same range of shear.** We weighted applied shear divided by critical shear by the mass detached at the reference settings. Parentheses give the 10th to 90th percentiles.

| Later dates | Blackwood median and range | Bull Run median and range |
| --- | ---: | ---: |
| No new surface input outside observed windows | 3.44 (1.85–5.74) | 1.50 (1.18–1.72) |
| Simulated windows with no observed overlap | 7.00 (3.21–12.48) | 2.01 (1.49–3.41) |
| Observed windows | 7.43 (3.15–13.81) | 2.75 (1.69–4.17) |
| Largest two observed windows | 5.66 (2.78–11.30) | 3.05 (1.72–4.32) |

Stream order gives little additional separation. Blackwood's fourth-order reaches supplied 33% of gross channel detachment during unmatched windows, 37% during observed windows and 56% during the two largest observed floods. In Bull Run, orders four and five together supplied 89% during unmatched windows and 88% during observed windows. These are local sources before downstream deposition. See the [stress distributions by order](stress.csv).

**The large floods need a separate explanation.** For 13–22 February and 6–11 March 1986 at Blackwood, the model delivered 357 t from hillslopes and detached 87 t in channels. The gauge recorded 5,228 t. Suppressing local detachment can do little to recover the missing 4,784 t. Across all later days the reference exported 6,621 t against 7,486 t measured. That total hides the offsetting errors.

## Calibration and transfer

We selected on the earlier events and [transferred the chosen settings](transfer.csv) in both directions. Each recipient kept its own hydrology, widths and critical shear. K multipliers are relative to 10⁻⁶. Each row applies the same α and multiplier at both sites.

| Selected on | α | K multiplier | Earlier hits at source | Later Blackwood / 17 | Later Bull Run / 15 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Blackwood, K fixed | 0 | 1 | 7/19 | 8 | 6 |
| Bull Run, K fixed | 0.25 | 1 | 7/14 | 7 | 7 |
| Blackwood, K refitted | 0.5 | 2.344 | 9/19 | 8 | 2 |
| Bull Run, K refitted | 0 | 0.891 | 7/14 | 7 | 8 |

At Blackwood, fitting K alone gave 9/19 earlier and 8/17 later, the same counts as the selected pair. The pair won the earlier tie on median absolute log error (0.565 versus 0.586). Later it exported 10,080 t outside observed windows, close to the K-only result of 10,092 t and nearly twice the reference. Four later events exceeded 150% of measured load, up from zero. Transferring the pair to Bull Run produced seven high misses and six low misses.

At Bull Run the selected K-only fit raised the later count from 6 to 8. Its median absolute log error rose from 0.556 to 0.656 and its observed-window export fell from 518 to 466 t. The small samples, reused gauges and different load definitions make this an exploratory comparison. They cannot establish a transferable calibration.

Other controls gave the following later hit counts for Blackwood and Bull Run respectively. Halving K gave 4 and 6, doubling it gave 8 and 4, raising critical shear 50% gave 6 and 4, and increasing critical shear with area gave 6 and 0. Scaling K to approximately restore earlier gross channel detachment at α of 1, 4 or 16 never beat the reference at either site.

## Experiment

* [Scratch build](build.py) from Rust `fa2d8a371cdccb4abfd1366c36e5608a3b18e50b`. Reviewed pinned openWEPP `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`, `crates/openwepp-watershed-orchestrator/src/lib_mod/kernel/routing/01_ws22_ws23_ws26_detachment.rs`, function `ws26_dcap_with_input_clock`. No production changes. The reference uses hourly hillslope HBP histories, combined MC4 channel water at 600 seconds and **daily channel sediment**. No new transmission loss or partition of outlet discharge.
* In [Bed::rate](../../../src/channel.rs) keep the existing gates. Above threshold let r = τ/τc and multiply K by [f = (r − 1)/(r − 1 + α)](factor.rs) for incision and side growth. At α = 0 the multiplier is one. For positive α the multiplier is half at r = 1 + α and approaches one at high shear. This represents a smooth response to current stress with no extra state. It cannot simulate selective depletion or replenishment of fines. At α = 1 the factor equals the daily exposure fraction already in the solver, 1 − τc/τ. This gives near-threshold stress extra weight.
* [Blackwood Creek](../20261215_blackwood_sources/forest/README.md), USGS 10336660, uses the five forest assignments in throbbing-sylvan, corrected Bieger widths, [rock25 hydrology](../20261215_blackwood_calibration/package.md), 586 hillslopes, 306 channels and 19 Pa. [South Fork Bull Run](bull.py), USGS 14139800, uses mdobre-accredited-gumdrop, archived widths, V7778, GridMetPRISM, Kcb 1, restrictive-layer conductivity ×0.25, 783 hillslopes, 378 channels and 160 Pa. Preserved PM, frost and snow inputs. Each history starts 1 January 1980 and runs through December 1992 or December 1986 respectively.
* [Gauge data and windows](../20261214_sediment_calibration/package.md) start scoring in 1982. Earlier periods end in December 1985 and December 1984 respectively. Later periods run through 29 September 1992 and 29 September 1986. We retained the existing threshold, the 95th percentile of measured daily load across the scored record. Pad exceedances by one day each side and merge touching windows. [Grouping](data.py) checks these dates against the saved gauge records. The eight and seven unmatched reference windows are fixed for comparing loads. The redetected columns reapply the same cutoff to each simulation and count windows without observed overlap.
* [Stress sampling](stress.py) assigns each accepted segment's positive class exchange to its downstream endpoint stress and reconciles the mass to daily gross detachment. The endpoint is a proxy. Both ends contribute, so some mass receives a ratio ≤1 (see below_kg). Order zero pools all reaches. The retained columns estimate the local multiplier on fixed reference masses. All outlet scores come from full rerouting.
* [Fixed settings](cases.py) span α of 0, 0.25, 0.5, 1, 2, 4, 8 and 16. [Controls](sweep.py) edit both channel records. The area control scales local critical shear by (50/19) raised to the normalized log upstream area, spanning 0 to 1 in the exponent. Strahler order comes from pw0.str. [Blackwood](black_network.csv) uses corrected WBT areas and checks orders against the previous study. [Bull Run](bull_network.csv) accumulates slope-file width times length for hillslopes and channels. This is a sensitivity control, particularly at Bull Run where the outlet reaches 421 Pa.
* [Fitting](fit.py) proposes one K per α using 401 logarithmically spaced multipliers from 0.01 to 100. For this proposal only, scale the earlier event's net channel contribution (outlet minus hillslope input) and add hillslope input back. Maximize hits, then minimize median absolute natural log ratio, then prefer K nearest its original value on a log scale. Nonpositive predictions count as misses with infinite log error. [Proposals](proposals.csv) include a separate restoration multiplier from the ratio of reference to trial gross detachment on earlier observed dates. [Selection](score.py) uses actual rerouted earlier hits, then median absolute log error, then smaller α. This bounded search gives candidate fits without claiming a global optimum.

## Verification and reproduction

We ran 24 full histories per gauge and [six Topanga histories](topanga.csv). All 54 matched their production reference channel water files byte for byte. The four α = 0, original-K controls also matched water_events.csv byte for byte. The [checks](checks.csv) give full-history totals, five class exports, and the date and both masses for the largest daily outlet difference from the reference. [Annual totals](annual.csv) distinguish complete years from measurements paired by date. Reported masses use kg and volumes use m³. Summary CSVs use 12 significant digits.

* The daily network residual sums hillslope input and gross detachment, subtracts deposition, adds the difference between downstream handoff and local export at non-outlet reaches, then subtracts outlet export. The largest absolute daily residual across the gauged runs was 0.110 kg or less. Maximum absolute reach error by class was below 0.018 kg. Absolute full-history network residuals stayed below 0.395 kg. Rounding remains in the routed mass calculations.
* [Topanga](topanga.py) used both [archived covers](../20261214_topanga/package.md) for hand-to-mouth-drought with fresh hourly passes, 140 hillslopes and 61 channels, 1980–2024. At α = 4, gross detachment fell 47.6% burned and 43.7% undisturbed. Outlet export fell just 1.94% and 2.99% respectively. The maximum absolute daily network and reach-class residuals were below 0.470 and 0.219 kg. This checks response in hillslope-dominated watersheds without scoring against observations.
* All 48 focused scratch channel tests passed, including values immediately below, at and above the two critical shears, half response, bounds and monotonic incision. The [independent check](verify.py) rereads the channel deck overrides and production-format exports, recomputes all 1,560 event comparisons and checks water, class sums and annual totals.
* Use the [forest assignment run](../20261215_blackwood_sources/forest/run.sh) directory with runs, output and routed subdirectories as the first argument. The second argument must be a new scratch directory. The [runner](run.sh) uses the local /wc1/runs archives for Bull Run and Topanga, Cargo and the wepppy Python environment with NumPy, pandas and Matplotlib. It compares the new CSVs to this package. The original study ran the component commands in batches.

```sh
bash docs/work-packages/20261215_channel_armoring/run.sh "$BLACKWOOD_FOREST_RUN" "$NEW_WORK"
```

## Next investigation

Use the existing gauges before introducing another control. Compare observed and modeled **water volume, peak day and sediment mass on the same dates** for the two Blackwood winter floods, the largest Bull Run misses and the unmatched Blackwood spring windows. Pair the rising and falling limbs at comparable discharge and compare sediment per unit water. A weak hydrograph points first to the forcing or routing. If the hydrograph is credible, test whether sediment availability declines over the course of the event. Keep total versus suspended load explicit throughout.

## Comparison with the Lake Tahoe observed Blackwood run

The [Yalin capacity experiment](capacity.md) separates water volume, sediment supply and transport capacity on these dates.

The July 2020 [lt_obs archive](../20261214_blackwood_hydrology/tahoe/README.md) and the current forest-assignment reference overlap the measured sediment series on 1,003 days, 1 January 1990 through 29 September 1992. The current run was closer on all four observed event loads. Mean absolute error fell from 44.24 to 20.91 t per event. Only the March event fell within ±50% for Rust. The archive missed all four. These are different watershed configurations and forcing records, so the comparison cannot isolate the executable.

| Dates | Gauge (t) | July 2020 (t) | Rust (t) |
| --- | ---: | ---: | ---: |
| 3–6 March 1991 | 103.79 | 14.87 | 76.77 |
| 6–8 May 1991 | 19.96 | 3.99 | 9.22 |
| 22–26 May 1991 | 55.34 | 12.46 | 25.01 |
| 16–18 April 1992 | 30.54 | 1.34 | 14.99 |
| Observed events | 209.62 | 32.66 | 125.98 |
| All other days | 316.88 | 261.78 | 1,711.21 |
| Full overlap | 526.50 | 294.44 | 1,837.19 |

Using the same 8,346.10 kg/day observed threshold and one-day padding, each simulation detected only the March window. Rust produced five additional windows without observed overlap and the archive produced one. The Rust window of 27 May–17 June 1991 started the day after an observed event ended and exported 321.7 t against 57.0 t measured. Timing could explain part of that mismatch. Dropping the first two years of the July archive leaves only April 1992. Rust still came closer on that event, but exported 389.9 t for January–September 1992 against 96.6 t measured and 42.0 t archived. Neither simulation detected April as a high-load event.

[All windows and masses](tahoe.csv) use observed_event 0 for no overlap. The [comparison script](tahoe.py) uses the first entry in [archives](../20261214_blackwood_hydrology/tahoe/archives). On 15 December 2026 at 10:00 PST, read-only SSH commands on wepp1 checked hostname, pwd and date -Is, then streamed ebe_pw0.txt and chanwb.out with tar from /geodata/weppcloud_runs under the archived project's wepp/output directory. No production job ran. The archived channel water digest matched [sources.txt](../20261214_blackwood_hydrology/tahoe/sources.txt) and the daily volumes matched the event file for all 9,862 days. Run the following from this package with that output directory and the current Blackwood forest replay.

```sh
/workdir/wepppy/.venv/bin/python -B tahoe.py "$ARCHIVE_OUTPUT" "$BLACKWOOD_FOREST_RUN" > /tmp/blackwood-tahoe-events.csv
diff -u tahoe.csv /tmp/blackwood-tahoe-events.csv
```
