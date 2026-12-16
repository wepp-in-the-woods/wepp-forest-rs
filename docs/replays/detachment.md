# Channel sediment comparisons

[Comparison index](README.md) · [Current CLI](../user-guide.md)

These results apply to the revisions identified below. Run commands from the repository root.

- [CASE34 III in the fractious-injustice watershed](#case34-iii-in-the-fractious-injustice-watershed)
- [P23 shallow floor and widening](#p23-shallow-floor-and-widening)
- [Low-gradient P23 channel deposition at `f67ef2d`](#low-gradient-p23-channel-deposition-at-f67ef2d)
- [Fixed-parameter routing width](#fixed-parameter-routing-width)
- [M5 capacity-limited channel detachment](#m5-capacity-limited-channel-detachment)
- [M5 detachment ending inside a channel segment](#m5-detachment-ending-inside-a-channel-segment)
- [M5 constant discharge with top-fed P23 sediment](#m5-constant-discharge-with-top-fed-p23-sediment)

## M5 channel bed detachment

The watershed command routes deep, erodible natural channel beds through ten segments. The P23 sensitivity deck changes critical shear from 19.0 to 0.5 Pa in both channel and soil input. Start with fresh directories. The first command stages both control decks and produces their real passes from the pinned sources. The second copies the P23 inputs and passes, checks the two input substitutions, and runs the sensitivity case from day one. The dated Forest release is the default reference. Supply the candidate on both commands for the corrected comparison.

```bash
python3 tools/replay_m4.py ../wepp-forest /tmp/bed-m5/final --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py /tmp/bed-m5/final /tmp/bed-m5/final-m5 --candidate-watershed /tmp/rec-fix-both
```

Three-year sums below use the 1,095 daily outlet exports rounded to 0.01 kg before summation. The dated pair comes from Forest `b96bfced`. Candidate `2219599f` consumes identical Forest hillslope passes.

| Deck and pass producer | Rust outlet (kg) | Dated Forest (kg, Forest passes) | Candidate (kg, Forest passes) |
| --- | ---: | ---: | ---: |
| Baseline, Forest passes | 0.00 | 0.00 | 0.00 |
| P23 control, Forest passes | 9,596.62 | 9,596.61 | 9,596.62 |
| P23 low shear, Forest passes | 10,054.83 | 10,054.82 | 10,054.83 |
| P23 low shear, Rust passes | 10,055.36 | | |

All daily keys match. Baseline and control match the candidate on every printed sediment value. In the eroding same-pass lane, eight daily masses differ from the candidate by 0.01 kg. The first largest difference is year 1/day 45 at 2.87 versus 2.86 kg. Five of the eight differences cross the printed zero threshold (1/352, 2/25, 2/89, 3/327 and 3/328). Against the dated release, 31 masses differ and the largest discrepancy is 0.02 kg, first on 1/201 at 43.04 versus 43.02 kg. With Rust passes the largest candidate difference is 0.71 kg on 2/242.

On day 1 the hillslopes deliver zero sediment. Rust and candidate export 13.73 kg at 1,764.82 m³ and export 13.91 kg the next day. A scratch candidate CHNRT probe at the first lower endpoint (Fortran index 2) measured 0.0721450 ft³/s, 0.100964 lb/ft² effective shear, 0.0105 lb/ft² critical shear and 0.406681 ft flow and erodible width. The upstream and lateral loads were zero for all five classes. Lower capacities in lb/s/ft were 0.070598, 0.050220, 0.122425, 0.039902 and 0.012923. CASE12 selected case 2 at the first endpoint. The next nine selected CASE34 case 4. DETACH integrates the upstream and downstream class detachment rates over each segment. DCAP reduces remaining floor depth using twice the runoff duration and the fraction of that interval above critical shear. Set `WEPP_CHANNEL_SEDIMENT_TRACE=1` when running the watershed command to see the operands by event, segment and particle class.

With Forest passes on 3/153, Rust receives 1,102.566 kg from hillslopes, entrains 1.192 kg from the bed and exports 1,103.765 kg after Forest's flux and concentration conversions. The candidate prints 1,103.77 kg at 172.51 m³ and the release prints 1,103.75 kg at 170.69 m³. Rust passes produce 1,103.63 kg. Cumulative Rust bed detachment is 458.37 kg in both pass lanes. The low-shear deck produces byte-identical Rust daily and timestep water files to its respective control.

The deep control covers incision and transport below capacity. The low-gradient replay below exercises deposition and the within-segment return to detachment.

The validation run used the following commands from the Rust checkout, followed by the two replay commands at the start of this section.

```bash
cargo build --release --locked
cargo test --workspace --locked
python3 tools/replay_event.py
python3 tools/replay_p1.py ../wepp-forest /tmp/bed-m5/p1
python3 tools/replay_continuous.py ../wepp-forest /tmp/bed-m5/continuous
python3 tools/replay_m3.py ../wepp-forest /tmp/bed-m5/m3
python3 tools/run_m4.py --case sediment ../wepp-forest /tmp/bed-m5/p23-final
```

### CASE34 III in the fractious-injustice watershed

The archived 145-hillslope, 63-channel project reaches CASE34 III over its original 1986–2024 climate history. On July 19, 1992 the dated Forest release reached outlet segment 10 of channel 11 (element 156). All five upper rates and lateral supplies were zero. The first four classes retained a flux of 2.75061e−31 lb/s per class. The fifth reached zero capacity at the lower endpoint, 475.41687 ft from the origin.

On February 18, 1995 all five classes deposited in the last segment of element 147. The release supplied 45.8696463 lb/s from upstream and 2.41136136 lb/s laterally. The accepted flux was 42.63242538 lb/s. The 4,837.44 s effective duration gives 27,324.69 lb of net deposition. With the native segment operands, Rust reproduces the five onset stations and the accepted rates at Forest REAL precision.

Native traces with dated passes recorded 102 CASE34 III segments on 20 dates in the dated release and 103 on 21 dates in candidate `2219599f`. Each reference reached eight interior segments. Across the 1,025 class evaluations in the two traces, the Rust equations reproduced every defined onset station, lower flux and lower exchange rate at native precision. The alternate onset equation for five positive upper detachment rates with all upper loads equal to capacity has an analytical regression. It awaits an original-deck observation.

#### Frozen-soil correction at `47a8a6b49ffdc17a127ba66fa21f9d82c23fa2d1`

Across all 145 hills, the pass-boundary totals were approximately 10,326,684 kg for Rust and 10,179,934 kg for dated Forest, summed from per-hill values at their reported precision. The largest signed differences (Rust minus Forest) were −129,560 kg on hill 143, +113,540 kg on hill 140 and +73,482 kg on hill 2.

All four same-pass comparisons covered 14,245 dates from January 1, 1986 through December 31, 2024. The last three columns sum daily outlet exports rounded to 0.01 kg.

| Hillslope passes | Rust raw (kg) | Rust printed (kg) | Dated Forest printed (kg) | Candidate Forest printed (kg) |
| --- | ---: | ---: | ---: | ---: |
| Rust | 6,819,527.992 | 6,819,527.94 | 6,820,046.48 | 6,820,047.07 |
| Dated Forest | 6,673,874.154 | 6,673,874.11 | 6,673,843.87 | 6,673,848.35 |

On Rust passes, the largest daily sediment difference against Forest candidate `2219599f` occurred on January 10, 1995. Rust exported 981,574.60 kg and the candidate exported 982,127.00 kg. The joint report is archived locally at `/workdir/m5-fractious-joint-checked/result.json`.

#### Historical replay before the frozen-soil correction

All four same-pass comparisons cover 14,245 daily outlet keys from January 1, 1986 through December 31, 2024. The table gives the sum of unrounded daily outlet exports and the sum after daily rounding to 0.01 kg. Native unrounded masses use SEDOUT's ordered sum of the five REAL class loads and its 0.4536 kg/lb conversion.

| Hillslope passes | Watershed | Raw export (kg) | Sum of daily rounded exports (kg) | Positive export dates at printed precision |
| --- | --- | ---: | ---: | ---: |
| Dated Forest | Dated Forest | 6,673,843.930 | 6,673,843.87 | 173 |
| Dated Forest | Candidate Forest | 6,673,848.345 | 6,673,848.35 | 173 |
| Dated Forest | Rust | 6,673,874.154 | 6,673,874.11 | 173 |
| Rust | Dated Forest | 21,284,370.709 | 21,284,370.69 | 168 |
| Rust | Candidate Forest | 21,284,385.740 | 21,284,385.70 | 168 |
| Rust | Rust | 21,284,613.319 | 21,284,613.21 | 168 |

All three watersheds agree on which dates have positive printed exports for each pass producer. With dated passes the largest positive Rust daily differences were +10.83 kg against the release and +9.21 kg against the candidate on January 10, 1995. The corresponding daily exports were 979,653.21, 979,642.38 and 979,644.00 kg in Rust, release and candidate order. The largest negative differences were −1.89 kg on January 10, 1999 against the release and −1.59 kg on February 15, 1997 against the candidate. With Rust passes the largest positive difference was +54.11 kg on March 2, 2001 against both references (122,948.93 versus 122,894.82 kg). The largest negative differences were −13.77 and −13.71 kg respectively on March 6, 1989.

At outlet element 208, Rust accumulated 3,106.565 kg entrainment and 22.654 kg deposition with dated passes. The release accumulated 3,107.091 and 24.630 kg, and the candidate 3,105.807 and 22.046 kg. With Rust passes the corresponding pairs were 3,039.523 and 6,594.513 kg in Rust, 3,039.416 and 6,595.082 kg in the release, and 3,038.652 and 6,595.418 kg in the candidate. Rust separates positive and negative class exchange in each segment. Forest first sums the signed exchange across classes, then adds the segment total to entrainment or deposition.

The largest daily water-volume differences occurred on December 27, 2023. With dated passes Rust routed 238.71 m³ and both references routed 203.30 m³. With Rust passes the corresponding volumes were 236.07 and 200.57 m³. The sums of signed printed daily water balances were −53.45, −53.80 and −53.70 m³ with dated passes, and −61.13, −60.99 and −61.40 m³ with Rust passes, in Rust, release and candidate order.

### P23 shallow floor and widening

Run these commands from the Rust checkout with fresh output directories. The M4 replay generates the three HBP files for each pass producer and checks the below-critical controls. The M5 replay runs the deep low-shear control and then changes only the channel floor depth from 900 to 0.003 m. Side depth stays at 0.00010 m. Omit the candidate option on both commands for a dated-release-only comparison.

```bash
cargo build --release --locked
cargo test --workspace --locked
python3 tools/replay_m4.py ../wepp-forest /tmp/channel-floor/m4 --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py /tmp/channel-floor/m4 /tmp/channel-floor/final --shallow --candidate-watershed /tmp/rec-fix-both
```

CHNRT carries the upper inlet geometry and each lower endpoint across events. The ten-segment loop carries the accepted lower flux and class rates to the next segment. DCAP cuts off remaining floor depth below 0.005 ft. When the potential incision consumes the available floor within an event, only the remaining exposure above critical shear drives widening. After exhaustion, HYDCHN uses the rectangular bottom for flow and DCAP uses the erodible width for side shear and the area removed. The replay checks the following candidate probe values against the Rust entry trace (feet, Forest endpoint indices).

| Year 1 day | Endpoint | Remaining depth | Erodible width |
| ---: | ---: | ---: | ---: |
| 14 | 11 | 0.00527015 | |
| 15 | 2 | 0.00805839 | |
| 15 | 6 | 0.00619224 | |
| 15 | 11 | 0 | 0.807677 |
| 16 | 11 | 0 | 0.807956 |

| Shallow pass producer | Raw Rust export (kg, six decimals) | Sum of daily exports rounded to 0.01 kg | Entrained (kg, six decimals) |
| --- | ---: | ---: | ---: |
| Forest | 9792.158270 | 9792.14 | 195.559824 |
| Rust | 9792.719823 | 9792.68 | 195.559825 |

With Forest passes, all 1,095 Rust exports agree with both references to 0.01 kg. Day 1 stays at 13.73 kg and day 14 stays at 8.66 kg. Day 15 is the first printed change, from 8.34 to 7.58 kg. Day 16 exports 5.96 kg. Year 3/day 153 falls from 1,103.77 to 1,102.57 kg, including 0.000533 kg of newly entrained material. Both Forest loss reports print 65.2 kg mean annual channel soil loss. The two Forest builds produce different hydrographs, and each preserves its own printed daily outlet volumes and peaks across the depth change. Both Rust water files match their respective deep control byte for byte.

With Rust passes, year 3/day 153 exports 1,102.44 kg. Twelve daily masses differ from each Forest reference. The largest difference is year 2/day 242 at 40.21 versus 39.50 kg. All positive-export dates agree. Each shallow Rust lane saves its daily comparison CSVs, unrounded event exports and segment trace. The fixture exercises transport below capacity throughout the transition.

### Low-gradient P23 channel deposition at `f67ef2d`

The low-gradient replay stages a fresh deep, 0.5 Pa deck for each executable and pass producer. It sets the ten slope ordinates to 0.0010. The dated Forest release is the default reference. The candidate option adds the corrected watershed build using the same three Forest HBP files. The Rust lanes run the normal `watershed` command for all 1,095 dates.

```bash
cargo build --release --locked
cargo test --workspace --locked
out=/tmp/deposition-dec09/verified
python3 tools/replay_event.py
python3 tools/replay_p1.py ../wepp-forest "$out/p1"
python3 tools/replay_continuous.py ../wepp-forest "$out/continuous"
python3 tools/replay_m3.py ../wepp-forest "$out/m3"
python3 tools/replay_m4.py ../wepp-forest "$out/m4" --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py "$out/m4" "$out/floor" --shallow --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py "$out/m4" "$out/flat" --deposition --candidate-watershed /tmp/rec-fix-both
```

| Watershed and passes | Day 138 volume (m³) | Day 138 export (kg) | Raw export (kg) | Sum of daily rounded exports (kg) | Gross detachment (kg) | Gross deposition (kg) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Dated Forest, Forest passes | 97.27 | 86.98 | | 1734.83 | | |
| Corrected Forest, Forest passes | 97.61 | 87.34 | | 1750.68 | | |
| Rust, Forest passes | 97.6094 | 86.67 | 1741.055374 | 1741.05 | 14.880736 | 7870.424619 |
| Rust, Rust passes | 97.6086 | 86.67 | 1741.174256 | 1741.16 | 14.882175 | 7870.868593 |

On year 1/day 138 the upper endpoint carries zero sediment in all five classes. The 532.422 kg hillslope delivery enters laterally. The table gives the first segment operands with Rust water and identical Forest passes. Flux is in lb/s, lateral supply in lb/s/ft and settling velocity in ft/s. The first lower endpoint is 293.3214 ft from the inlet. All five upper capacities are zero.

| Class | Lateral supply | Settling velocity | First lower capacity | First lower flux | Outlet flux |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1.12427e-6 | 1.14406e-5 | 0.000329772 | 0.000329772 | 0.003297715 |
| 2 | 4.96134e-6 | 0.000294954 | 0.000212095 | 0.000622811 | 0.006940184 |
| 3 | 7.78339e-6 | 0.00140408 | 0.000529987 | 0.000694616 | 0.010435900 |
| 4 | 1.62021e-5 | 0.0636730 | 0.000112247 | 0.000122828 | 0.005419512 |
| 5 | 2.68250e-5 | 0.0812372 | 2.45280e-9 | 0.000014072 | 0.001074135 |

The CASE12 class update follows openWEPP `ce22bcd`, `02_ws20_segment_routing.rs`, with the CHNRT endpoint order. Each lower endpoint inherits the preceding segment's accepted flux, capacity and signed exchange rate. For case I the lower flux includes the suspended load above transport capacity. For case II each class receives lateral supply after its deposition ends. Detachment resumes over the distance downstream of the last class transition. The replay checks all ten day-138 segments and the first and last class fluxes. It also checks year 1/day 201, when the last class stops depositing at 2645.36 ft and leaves 287.86 ft for detachment. CASE34 case IV uses the trapezoidal integral of the two endpoint rates. Candidate debugger breakpoints recorded zero entries to case III, ENDDET or the capacity-limited DETACH iteration in this fixture.

Gross rates sum positive and negative class mass changes separately, accounting for lateral supply before converting to kg. On day 138 the Rust class balance gives 446.135 kg deposited and 0.382 kg gained. The outlet uses Forest's original flux-to-concentration conversion factors. The replay retains per-segment traces, daily water and mass, and daily differences from both references.

With identical passes the candidate's first lower discharge on day 138 is 0.050874 ft³/s against Rust's 0.049017 ft³/s. Setting the candidate CHNRT peak and duration to the Rust values in a debugger reproduces all five Rust outlet fluxes within 3e-9 lb/s. On year 3/day 164, FRICHN gives a first-segment friction slope of 0.00082155 at the Rust peak. This selects a 2.2967 ft wide section. Using the bed slope there selected a 0.5626 ft wide section. The critical-outlet friction calculation reproduces the matched-water candidate export of 155.98915 kg. The candidate with its own water prints 156.65 kg.

The largest same-pass difference from the release is year 2/day 240 at 47.74 versus 41.83 kg and 59.27 versus 53.34 m³. Against the candidate it is year 2/day 219 at 147.79 versus 149.27 kg, with peaks of 0.02606 versus 0.02766 m³/s. The Rust-pass lane has the same two worst dates and printed masses. The largest absolute volume differences are 5.93 m³ against the release on 2/240 and 0.33 m³ against the candidate on 3/327.

The same debugger check on those two dates isolates the water-routing contribution. At entry to CHNRT, set `peakot(4)` to the Rust daily peak and `rundur(4)` to Rust volume divided by peak. Read the five outlet fluxes `gstl(1:5)` after segment ten. Converting their sum with Rust volume and Forest's concentration factors gives 47.73883 kg for the release on 2/240 and 147.78547 kg for the candidate on 2/219. Both are within 0.00003 kg of the Rust watershed exports.

### Fixed-parameter routing width

The historical measurements below used the earlier Forest wave-speed formula. The corrected parabolic routing uses the focal height in the wetted-perimeter derivative and the water-surface width in `dQ/dA`. On Fractious-injustice element 146, January 1, 1986, this changes wave speed from 0.147919 to 0.136467 m/s. Both engines reproduced the independent Manning derivative. Across 14,245 matched outlet dates with identical hillslope inputs, the summed absolute daily volume difference changed from 82.21 to 81.42 m³. The corresponding sediment difference increased from 27.97 to 576.14 kg. On January 10, 1995 Forest exported 981,360.88 kg and Rust exported 980,803.85 kg at the same printed peak of 6.92 m³/s. [Forest work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/710bda6dd7cf92a0f56b0f75508936fe921dc932/docs/work-packages/20261210_parabolic_wave_speed/package.md)

The subsequent CASE12 correction follows Forest `3e2f2bf3a`. A sediment class entering below capacity carries its incoming and lateral load until it reaches capacity or DETACH takes over. In the 1986–2024 Fractious-injustice replay, with the same 145 Forest hillslope passes, the Rust port reduced the sum of absolute daily outlet sediment differences against that corrected Forest version from 1,782.67 to 23.63 kg. The largest remaining difference was on January 10, 1995, at 980,572.07 kg in Rust and 980,566.62 kg in Forest. The Rust water balance and peak reports reproduced their pre-port bytes on all 14,245 dates. [Forest field reproduction](https://github.com/wepp-in-the-woods/wepp-forest/blob/3e2f2bf3a/docs/work-packages/20261210_lateral_case12_mass/package.md)

For the parabolic reach, area is `(8/3) y sqrt(y f)` and its derivative with respect to depth is the water-surface width `B = 4 sqrt(y f)`. The deck width of 0.7 m determines the focal height of 1.749125 m. The reference discharge determines depth and hence the width used for both celerity and `cx = (1 − qref/(B ck slope dx))/2`. One set of coefficients routes all 144 steps that day. The fixed MC calculation in openWEPP `ce22bcd`, `kernel/diagnostics.rs::compute_muskingum_cunge_state`, uses conductivity and event duration. Forest WSHCHR provides the spatial discretization and recurrence for this deck.

| Forest-pass event | qref (m³/s) | depth / width (m) | ck (m/s) | segments / dx (m) | cx | c0 (1/s) | c1 / c2 / c3 | first peak (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| 1/138 | 0.00764914 | 0.074610 / 1.44500 | 0.155484 | 9 / 99.3333 | 0.328631 | 0.000685951 | 0.123539 / 0.699603 / 0.176858 | 6000 |
| 2/219 | 0.01634307 | 0.106015 / 1.72248 | 0.193546 | 7 / 127.7143 | 0.308077 | 0.000660872 | 0.127826 / 0.665220 / 0.206954 | 5400 |

The candidate MANN writes the width during each Newton iteration. On a cache hit within 1e-6 m³/s it restores depth alone. A breakpoint at `mann.for:149` recorded 165 hits from the low-gradient WSHCHR reference-depth call. On 1/207 the caller still held 0.7 m at a cached depth of 0.001228326 m. Rust derives width from its converged depth on every call. At zero reference flow it returns zero depth and bypasses the width division. A live grid retains its previous reference for recession. Interior discharge, outlet and storage carry forward across grid changes. On 3/104 the dry grid had zero celerity and 101 segments. On 3/105 a reference flow of 9.387435e-6 m³/s gave 0.307352 m width and 69 segments. The dry-to-pulse unit regression checks the 1,500 s inflow, the three-segment grid at 1.08744 m width, the 3,000 s peak and integrated volume.

| Low-gradient watershed / passes | 1/138 peak (m³/s) / export (kg) | 2/219 peak (m³/s) / export (kg) | Raw three-year export (kg) | Sum at daily print precision (kg) |
| --- | --- | --- | ---: | ---: |
| Dated Forest / Forest | 0.01435 / 86.98 | 0.02765 / 149.20 | 1734.828562 | 1734.83 |
| Corrected Forest / Forest | 0.01440 / 87.34 | 0.02766 / 149.27 | 1750.674991 | 1750.68 |
| Rust / Forest | 0.014403712 / 87.343911 | 0.027657442 / 149.271694 | 1750.679716 | 1750.69 |
| Rust / Rust | 0.014403591 / 87.343085 | 0.027657516 / 149.272385 | 1750.800877 | 1750.81 |

Forest raw totals come from the five `tgsd` classes at `sedout.for:530`, summed for element 4 and converted with 0.4536 kg/lb. All 1,095 values round to the corresponding EBE values. With Forest passes the two candidate residuals are 56.73 versus 56.71 kg on 2/88 and 162.22 versus 162.23 kg on 3/153. The corresponding volumes are 79.705 versus 79.45 m³ and 168.373 versus 168.39 m³. With Rust passes three printed masses differ, with the largest difference on 2/242 at 26.72 versus 26.59 kg. Against the release both producers differ on 21 printed masses, with the largest difference on 2/240 at 47.89 versus 41.83 kg.

All daily keys match for water and sediment. Each Rust low-gradient timestep file contains 118,498 unique keys across 821 full days and 274 single-row days. Against the candidate Rust emits full 600 s grids on 1/242 and 1/246 where Forest prints only the daily row. The reverse occurs on 2/289 and 2/290, giving 286 missing and 286 extra keys. Against the release the counts are 572 missing and 429 extra. Counting the earliest maximum at native print precision, the Rust lanes differ from the candidate on 100 and 99 daily peak times and from the release on 116 and 117. All four runs agree on the two diagnostic peak times. For both producers the largest printed timestep discharge differences are 0.00004 m³/s against the candidate and 0.00097 m³/s against the release. The largest daily volume differences are 0.33 and 5.93 m³ respectively. The largest absolute printed daily water balance is 1.90 m³ in all four runs.

The sediment regression uses independent candidate CASE12 endpoint probes at the new operating points. On 1/138 class-wise integration gives 445.454879 kg deposited and 0.373709 kg gained. The regression checks the first and final five-class fluxes through all ten segments. On 1/201 the last transition is at 2644.68042 ft. The 3/164 FRICHN check gives 156.65 kg. For the steeper deep and shallow controls, changing width moves daily peaks by at most 0.00002951 m³/s and daily volumes by at most 0.0006 m³. The deep daily-rounded totals remain 10054.83 and 10055.36 kg, and the shallow totals remain 9792.14 and 9792.68 kg (Forest and Rust passes respectively). Both variants retain the same water files for their respective pass producer.

Using the unrounded Rust exports, hillslope delivery plus gross detachment minus deposition and outlet export has a maximum daily residual of 0.0073 kg on 3/153 in both lanes. The three-year residual is −0.0634 kg for each producer with Forest's original mass conversion factors.

Reproduce from the Rust checkout with a fresh output directory. The candidate option adds the second reference to the default dated-release comparison.

```bash
out=/tmp/mc-width-verified
cargo build --release --locked
cargo test --workspace --locked
python3 tools/replay_event.py
python3 tools/replay_p1.py ../wepp-forest "$out/p1"
python3 tools/replay_continuous.py ../wepp-forest "$out/continuous"
python3 tools/replay_m3.py ../wepp-forest "$out/m3"
python3 tools/run_m4.py --case sediment ../wepp-forest "$out/standalone"
python3 tools/replay_m4.py ../wepp-forest "$out/m4" --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py "$out/m4" "$out/floor-final" --shallow --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py "$out/m4" "$out/flat-final" --deposition --candidate-watershed /tmp/rec-fix-both
CARGO_TARGET_DIR="$out/clean-target" cargo build --release --locked
WEPP_MC_TRACE=1 "$out/clean-target/release/wepp-forest-rs" watershed "$out/flat-final/forest-pass/runs/pw0.run" "$out/clean-replay" 2>"$out/mc.trace"
diff -qr "$out/flat-final/forest-pass/routed" "$out/clean-replay"
```

### M5 capacity-limited channel detachment

The numerical sensitivity deck raises channel erodibility from 0.000001 to 0.002 in both channel and soil inputs. It uses the low-gradient P23 deck with ten 0.0010 slope ordinates, 0.5 Pa critical shear, a 900 m floor and a 0.00010 m side layer. The watershed command reaches the capacity limit twice in 1,095 days, both times at the outlet. DETACH reevaluates DCAP and five-class TRNCAP from the entering geometry until the summed load is within 1% of capacity or 20 constrained trials have run. It carries forward the final class capacities as flux after multiplying by width, the final DCAP rates as endpoint exchange, and the final trial geometry.

On 1/201, CASE12 II resumes detachment over the final 288.534 ft. With Forest passes, Rust's class-five potential and capacity are 0.003946563 and 0.003860652 lb/s/ft. A single constrained trial uses excess 0.9923673 and the outlet exports 33.00 kg. On 2/88, CASE34 IV uses the full 293.3214 ft. Rust routes 79.704895 m³ at 0.009719627 m³/s and uses excesses 0.9821555 and 0.4695543. At candidate water (79.453278 m³ and 0.0096882274 m³/s), Rust gives 0.007480173 versus 0.007141112 lb/s/ft, excesses 0.9804639 and 0.4164353, and export 67.697123 kg. Forest gives 67.697116 kg. The first constrained trial with routed Rust water would leave 2952.5825 ft of floor. The accepted trial leaves 2952.583 ft, which the replay checks again at entry the next day. This 0.002 fixture exercises CASE34 IV through DETACH. Higher erodibilities exercise ENDDET in the next replay.

| Watershed / passes | 1/1 kg | 1/201 kg | 2/88 kg | 3/153 kg | Three-year raw kg | Sum of daily rounded kg | Gross entrainment kg | Gross deposition kg |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Dated Forest / Forest | 591.91 | 33.00 | 67.70 | 157.30 | 9111.075983 | 9111.07 | 7379.939 | 7865.459 |
| Corrected Forest / Forest | 591.91 | 33.00 | 67.70 | 162.23 | 9126.298134 | 9126.30 | 7379.314 | 7849.614 |
| Rust / Forest | 591.91 | 33.00 | 67.96 | 162.22 | 9126.531521 | 9126.52 | 7390.272 | 7860.339 |
| Rust / Rust | 591.91 | 33.00 | 67.96 | 162.21 | 9126.653959 | 9126.65 | 7390.273 | 7860.779 |

The replay reads Forest's five outlet class masses and cumulative channel erosion and deposition at CHNRT exit with GDB. Forest sums signed exchange over classes before accumulating gross segment totals. Rust accumulates positive and negative class changes separately, including the partial segment in CASE12. On the low-gradient control the corresponding entrainment/deposition totals in kg are 3.691/7865.460 (release), 3.691/7849.615 (candidate), 14.382/7860.301 (Rust with Forest passes), and 14.382/7860.742 (Rust passes).

Both Rust lanes differ from the dated release on 36 printed daily masses, with the largest difference on 2/240 (47.89 versus 41.83 kg). Against the corrected candidate, 5 and 7 printed days differ for Forest and Rust passes respectively. The largest difference for each is 0.26 kg on 2/88. Positive-export dates match across all four runs. Each lane produces byte-identical daily and timestep water files to its own low-gradient control. Across implementations the maximum daily volume differences are 5.93 m³ against the release and 0.33 m³ against the candidate. All daily keys match. Of the 118,498 Rust timestep keys, the comparisons report 572 missing and 429 extra against the release and 286 missing and 286 extra against the candidate. Maximum absolute timestep flow differences on common keys are 0.00097 and 0.00004 m³/s respectively.

Run from the Rust checkout with a fresh output directory and GDB available. The limited replay stages and verifies its low-gradient control, writes daily mass comparisons, and records the trial trace for each pass producer.

```bash
out=/tmp/cap-m5-replay
cargo build --release --locked
cargo test --workspace --locked
python3 tools/replay_event.py
python3 tools/replay_p1.py ../wepp-forest "$out/p1"
python3 tools/replay_continuous.py ../wepp-forest "$out/m2"
python3 tools/replay_m3.py ../wepp-forest "$out/m3"
python3 tools/run_m4.py --case sediment ../wepp-forest "$out/standalone"
python3 tools/replay_m4.py ../wepp-forest "$out/m4" --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py "$out/m4" "$out/floor" --shallow --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py "$out/m4" "$out/flat" --deposition --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py "$out/m4" "$out/limited" --limited --candidate-watershed /tmp/rec-fix-both
```

### M5 detachment ending inside a channel segment

The sensitivity decks start from the 0.002 limited control. Only the matching erodibility fields in the channel and soil inputs change. CASE34 first tests capacity against upstream plus full-segment lateral supply, then against that supply plus the full-span tapered upstream detachment. When the second comparison saturates every class, ENDDET shortens the detaching span. The trace records each trial's ending position, upstream tapered contribution (kg), potential and TRNCAP capacity (lb/s/ft), and summed relative load error. The accepted class flux is capacity times flow width. All five lower rates are zero and the lower endpoint retains its entering geometry. The mass budget uses accepted flux minus upstream and lateral supply over the event duration.

With candidate water on 2/88 (0.003), segment 9 ends detaching at 2542.20 ft on its first evaluation. Its accepted fifth capacity is 0.00663674 lb/s/ft and the tenth segment exports 67.74 kg. With Rust water and the same passes, volume is 79.704895 versus 79.453278 m³, peak is 0.009719627 versus 0.009688227 m³/s, and the first trial ends at 2545.32 ft. On 1/7 (0.01), the matched-water trials end at 2566.81 and 2603.35 ft with relative errors 0.022767 and 0.000201. Fifth capacity changes from 0.01036925 to 0.01036819 lb/s/ft. Both Rust lanes reproduce the two-evaluation exits at segment 9 on 1/7 and 1/10 and at segment 10 on 1/14 and 1/15. Rust and both Forest references print 1322.53 kg on 1/7 and 1101.72 kg on 1/10.

Three-year masses in kg. Printed outlet sums use the daily two-decimal values. Forest accumulates positive and negative segment exchange after summing classes. Rust accumulates positive and negative exchange per class, including partial segments in CASE12.

| Erodibility | Watershed / passes | Raw outlet | Printed outlet | Gross entrainment | Gross deposition |
| --- | --- | ---: | ---: | ---: | ---: |
| 0.003 | Release / Forest | 12795.449942 | 12795.48 | 11064.312 | 7865.459 |
| 0.003 | Candidate / Forest | 12810.359532 | 12810.34 | 11063.376 | 7849.614 |
| 0.003 | Rust / Forest | 12810.579054 | 12810.57 | 11074.282 | 7860.301 |
| 0.003 | Rust / Rust | 12810.701372 | 12810.71 | 11074.284 | 7860.742 |
| 0.01 | Release / Forest | 27457.793185 | 27457.80 | 25726.666 | 7865.459 |
| 0.01 | Candidate / Forest | 27470.490531 | 27470.50 | 25723.520 | 7849.614 |
| 0.01 | Rust / Forest | 27470.714492 | 27470.70 | 25734.469 | 7860.351 |
| 0.01 | Rust / Rust | 27470.829787 | 27470.82 | 25734.463 | 7860.792 |

For both pass producers and both sensitivities the largest printed difference from the release is +6.06 kg on 2/240 (47.89 versus 41.83 kg). Against the candidate the largest is on 2/88, +0.25 kg at 0.003 and +0.26 kg at 0.01. All lanes agree on positive-export dates. Each lane matches its own 0.002 daily and timestep water files byte for byte. All 1095 daily keys agree across implementations. Rust emits 118498 timestep keys, with 572 missing and 429 extra versus the release and 286 missing and 286 extra versus the candidate. Each comparison records the individual differing timestep keys and every daily printed mass in CSV.

Run from the Rust checkout. GDB supplies the raw Forest masses. The default reference is the b96bfced release. The separate candidate executable is from 2219599f.

```bash
out=$(mktemp -d /tmp/enddet-validation.XXXXXX)
cargo build --release --locked
cargo test --workspace --locked
python3 tools/replay_event.py
python3 tools/replay_p1.py ../wepp-forest "$out/p1"
python3 tools/replay_continuous.py ../wepp-forest "$out/m2"
python3 tools/replay_m3.py ../wepp-forest "$out/m3"
python3 tools/run_m4.py --case sediment ../wepp-forest "$out/standalone"
python3 tools/replay_m4.py ../wepp-forest "$out/m4" --candidate-watershed /tmp/rec-fix-both
for mode in shallow deposition limited; do
    python3 tools/replay_m5.py "$out/m4" "$out/$mode" --"$mode" --candidate-watershed /tmp/rec-fix-both
done
for v in 0.003 0.01; do
    python3 -u tools/replay_m5.py "$out/m4" "$out/enddet-$v" --enddet "$v" --limited-control "$out/limited" --candidate-watershed /tmp/rec-fix-both
done
```

### M5 constant discharge with top-fed P23 sediment

The `--top-fed` replay uses the deep, low-gradient deposition deck and changes the hillslope slots in `pw0.str` to `2 1 3`. H3 supplies sediment at the inlet. The comparison runs the pinned Forest release (`b96bfced`), the corrected Forest candidate (`2219599f`), then the Rust watershed with Forest passes and Rust passes. The side-fed control is `--deposition`.

```sh
out=$(mktemp -d /tmp/constant-discharge.XXXXXX)
cargo build --release --locked
cargo test --workspace --locked
python3 tools/replay_m4.py ../wepp-forest "$out/m4" --candidate-watershed /tmp/rec-fix-both
python3 tools/replay_m5.py "$out/m4" "$out/top" --top-fed --candidate-watershed /tmp/rec-fix-both
target/release/wepp-forest-rs watershed "$out/top/forest-pass/runs/pw0.run" "$out/direct"
```

CHNERO selects constant discharge for nonpositive effective lateral volume and for a top/lateral ratio above 100,000. CHNRT uses bed slope in the reach and retains the outlet control slope at the last endpoint. The constant-discharge branch follows Forest's CHNC12 and CHNCST. It integrates the entering load with linear capacity and lateral sediment supply. An under-capacity class carries its supply until it reaches capacity or the cohort resumes detachment. DETACH uses the distance downstream of the last class crossing.

On 1/211 the candidate routes 65.6253 m³ with a peak of 0.0157367 m³/s. Effective lateral volume is −0.33181 m³. At 0.555819 ft³/s the first 293.321 ft bring class two from 0.0171602 to 0.0147741 lb/s under exponential settling toward 0.00444754 lb/s. Class one stays at equilibrium. The ten-segment trace checks all five fluxes at the first and final endpoints. At segment ten detachment resumes over the last 289.82 ft and all five outlet exchange rates are positive. The replay covers 350 constant-discharge class updates on 1/211, 1/219, 2/135, 2/240, 2/242, 3/204 and 3/236.

| Watershed and pass producer | 1/211 kg | 3/153 kg | Sum of daily printed kg | Raw export kg | Gross entrainment kg | Gross deposition kg |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Forest release | 53.00 | 149.27 | 1692.54 | 1692.569454 | 5.951 | 7917.814 |
| Forest candidate | 53.29 | 148.43 | 1693.40 | 1693.425760 | 5.742 | 7916.750 |
| Rust with Forest passes | 53.29 | 148.42 | 1693.36 | 1693.389100 | 6.323 | 7917.368 |
| Rust with Rust passes | 53.29 | 148.41 | 1693.50 | 1693.509897 | 6.322 | 7917.808 |

Forest accumulates gross exchange after summing classes in each segment. Rust separates positive and negative class exchanges. Both Rust runs preserve all 1,095 event dates and all positive-export dates. Against the candidate, two Forest-pass daily masses differ at print precision (−0.03 kg on 2/88 and −0.01 kg on 3/153). Matched-water sediment tests reproduce the candidate's 63.003045 and 148.429390 kg within 0.001 kg. Five Rust-pass daily masses differ, with the largest difference +0.13 kg on 2/242.

Each Rust run emits 118,927 timestep keys, with 429 fewer than the candidate and 858 fewer than the release. The comparator records every differing key and per-event mass difference. Against the candidate, first printed daily peak times differ on 142 days with Forest passes and 141 with Rust passes. Maximum outlet volume differences are 0.33 m³ for both producers. Maximum peak differences are 0.00000562 and 0.00001662 m³/s respectively. Summed signed printed daily water balances are −74.78 m³ for the release, −56.07 for the candidate, −56.15 for Rust with Forest passes and −56.14 for Rust with Rust passes.
