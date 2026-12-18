# Hydrograph routing · 18 December 2026

**R12 revision 1 · Verified locally at 600 s** · [Methods and builds](methods.md) · [Storm results](storms.csv) · [Daily extremes and period totals](changes.csv)

Does terminal hillslope runoff reach the intended channel with its sediment at the modeled time? **Yes for the represented ten-minute amounts.** Timed departures survive the pass. Ordinary CLIGEN now preserves the modeled pattern of runoff generation within each accepted hour as an **estimate** of departure timing. The ordinary solver supplies no independently solved travel clock. Short-pulse peak accuracy remains open.

The [local scientific review](#scientific-review) supports this revision for interval delivery. WEPPpy can pass HBP 2.2 through unchanged, preserve physical dates and consume the separate peak fields. Regenerate passes from day one. Old passes retain the old timing and the schema alone cannot identify the calculation. Do not certify sub-bin peaks or observational accuracy. The next decision is whether short-storm applications need a finer clock and an explicit travel model. Seek paired high-frequency rainfall and outlet observations before selecting either. Publication, versioning, integration and deployment remain separate.

## Model decision

The requirement is R12 in WEPPpy 8e219dd16cacfe284026b2d828b03a29dce4755c. The baseline, failing control, implementation, connected qualification and handoff are complete. No calibration, geometry, clock, chemistry or release change is included.

1. In [continuous](../../../src/continuous/mod.rs), ordinary CLIGEN assumes midnight onset. GRNA and DEPSTO retain cumulative post-interception, post-infiltration and post-storage excess. QINF reduces total runoff for recession infiltration. [Partition](../../../src/continuous/hourly.rs) first reduces the varying increments to hourly depths. Previously [HourlyChain](../../../src/continuous/erosion.rs) divided every hour equally. The watershed received exactly those flat intervals.
2. At export only, intersect each positive increment with the HBP bins, assuming constant generation between its endpoints. For a single plane with direct amount D and weights w, allocate D × w / sum(w) within each hour. This extends the existing proportional QINF allocation. On connected planes carry direct water per metre of width, preserve the shape of surviving runon under proportional absorption and assign at most the lesser of net local export and integrated excess to the local excess clock. Respect each receiver's accepted total. Equivalent-plane excess cannot identify individual donor parcels. Keep unsupported surplus, untimed return, irrigation and compressed melt on hourly support. Add only terminal toe return to the final mixture. Apply terminal width once. Hold the concentration of each of the five hourly exported classes constant in that hour. No new erosion, water generation, travel delay or overnight reservoir enters this reconstruction.
3. Scheduled and breakpoint rain, persistent surface and transit water and furrow histories retain [accepted departures](../../../src/continuous/erosion/timed.rs), including actual overlapping flux durations, class loads and hour-close timed return. Skip reconstruction entirely. Preserve physical midnight edges and the receiving OFE's pending link. Dry slots stay dry.
4. [HBP](../../../src/continuous/hbp.rs) retains the maximum hourly mean and equivalent duration. [Pass admission](../../../src/pass_store.rs) checks the hourly peak and dates. [Sources](../../../src/channel.rs) distributes admitted volume by interval share, adds uniform slow inflow and integrates tributary endpoints. [Channel water](../../../src/continuous/channel_water.rs) uses maximum incoming support in TRNLOS or with local storm duration, limits withdrawal to available water and returns rejected intake. [Interval sediment](../../../src/channel_interval.rs) takes the two side arrays and head array separately. R3 still performs two exchanges per accepted water step. Gross pickup and deposition transfer material internally. P6b stays reporting-only. WQ never reads this reconstruction.
5. This is a Rust scientific revision. openWEPP ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2, direct_runtime/runoff.rs and kernel/hourly.rs, supplies hourly partition and interval transport context. Native Forest 3ac8e81ff53378a364ec7f3ea62eea3f53829688 src/qinf.for computes a scalar reduction, watbal_hourly.for adds SURDRA and chrqin.for reconstructs from storm and return components. Neither defines this Rust 2.2 reconstruction. No corresponding native translation defect was identified or native parity claimed.

The comparisons below through verification at fac09db describe the initial revision. The [review](#scientific-review) records the correction and repeat checks separately.

## Grand Lake

Year 1 day 1, 80 mm in 1.30 h, normalized peak time 0.10 and intensity ratio 3.10. Empty surface, transit, bed and suspension, no ice. Initial layer water 15.600182, 15.600182 and 27.720183 mm. Interception 2.003471 mm, conductivity 20 mm/h, suction 5.157954 mm. Traced cumulative excess reaches 41.19482 mm at 3600 s and 41.765217 mm at 4680 s. Post-QINF outlet depths are 36.165701 and 0.500763 mm with zero return. The parent failed the cumulative interpolation regression. Both earlier executables sent six equal means of 0.931169942 m³/s then six of 0.012893304 m³/s. The revised first eight are 0.797098, 2.348779, 1.456748, 0.941569, 0.014116, 0.028710, 0.039716 and 0.037644 m³/s. All later bins are dry.

| Year 1 day 1 | Issued 1.2.0 | Parent | Revised |
| --- | ---: | ---: | ---: |
| P6b five-minute direct m³/s, starts 1460 s | 1.804820 | 1.804820 | 1.804820 |
| Hourly pass peak m³/s | 0.931170 | 0.931170 | 0.931170 |
| Maximum pass mean m³/s | 0.931170 | 0.931170 | 2.348779 |
| Maximum outlet mean m³/s, ends 1800 s | 0.965202 | 0.965202 | 1.996649 |
| Solved outlet peak m³/s at 1200 s | 0.985271 | 0.985271 | 2.359636 |
| Outlet sediment kg | 6263.243 | 4254.397 | 4816.487 |

Hillslope surface 3398.627686 m³, lateral 154.246964 m³, channel local 46.852024 m³, zero tile and base, duration 3649.846855 s and loss 2.428223 m³ are unchanged. Closing reach water falls from 0.911351 to 0.692928 m³, raising discharge volume from 3596.387207 to 3596.605469 m³. Day 2 loses 0.219574 m³ of discharge. Annual volumes differ by −0.000149 m³ within REAL accounting precision. The largest revised daily residual is 0.0001874 m³.

The earlier release comparison includes the [R3 change](../20261217_default_r3/package.md). In the timing comparison both receive 16324.685988 kg. Higher concentrated flow passes more load and alters shear. Gross deposition falls by 560.204501 kg, pickup rises by 1.809880 kg and fresh detachment rises by 0.075366 kg. The net bed reduction plus new detachment accounts for 562.089747 kg more export. Class and source residuals stay below 1.2 × 10⁻¹¹ kg. R3 starts with about 8.66 × 10⁸ kg of substrate using the mapped bottom footprint, 900 m depth and 96 lb/ft³. Only the 0.096148 kg fresh cut consumes reserve.

## Timed controls

Scheduled, breakpoint and daily outputs matched byte for byte between parent and candidate. The 80 mm rectangles at 0 and 600 s each pass 3424.536865 m³. The peak interval shifts 4200 → 4800 s and outlet mean 4800 → 5400 s. Hourly peaks change 0.533150 → 0.575953 m³/s, so durations change 6423.210 → 5945.866 s. The two losses are 28.337015 and 28.337029 m³. Lateral input falls 153.312378 → 152.900696 m³ and closing storage 0.898045 → 0.895480 m³, accounting for day-one outlet volume 3548.614258 → 3548.205078 m³ within REAL rounding.

The shift changes the hourly soil and rill updates. First-hour surface export is 1919.341450 versus 1351.107734 m³. Hour two starts with rill width 0.15534525 versus 0.15 m. Detachment less deposition is 17961.337 − 1838.897 versus 17848.824 − 1831.573 kg. Both finish with empty mobile load. This explains the differing 16122.439 and 16017.251 kg delivered before channel processing. Breakpoint day one matches the second rectangle.

The 20 mm pulses starting at 540 and 3540 s each pass 519.768066 m³ and 1861.536364 kg, shifting by 3000 s. Two 10 mm pulses at 60 and 420 s share a forcing bin. Moving the second to 1620 s allows different intake and storage recovery, giving 343.481 versus 127.178 m³. For the late pulse, 33.828434 m³ leaves by midnight and 411.799927 m³ on the next date. No added transfer at midnight. See the [full controls](storms.csv).

## Resolution decision

Keep HBP 2.2 and 600 s for conservative interval delivery. Summing 60 s amounts back to 600 s recovered all nine cases within 1.14 × 10⁻¹² m³ or kg. Binning loses internal timing. For example, two equal departures at 60 and 420 s and one double departure at 240 s encode identical water and class totals.

| Solved peak m³/s | Production | 120 s with 600 s inputs held flat | 120 s | 60 s |
| --- | ---: | ---: | ---: | ---: |
| Ordinary | 2.35964 | 2.38998 | 2.70765 | 2.72270 |
| Scheduled at 0 s | 0.96682 | 0.97689 | 0.98627 | 0.98612 |
| 120 s pulse at 540 s | 0.39942 | 0.58974 | 0.61520 | 0.71261 |

The held experiment isolates the response of channel stepping, exchange and loss allocation. For ordinary rain the principal peak change comes from input resolution. For the short storm the production peak is 44% lower and 540 s later than the 60 s result. Even 120 and 60 s disagree. Ordinary 60 s annual loss falls by 0.782 m³ and export rises 318.250 kg. Loss changes include later days with different withdrawal opportunities, especially day 219 (0.905049 → 0.678705 m³). A separate 120 s trial forcing the continuous wave on the ordinary shape moved the HBP maximum from 960 to 1560 s and changed runoff from 3398.628 to 3733.612 m³. It changes infiltration and erosion physics. The difference illustrates uncertainty in travel time. Neither trial is observational truth.

For genuine sub-bin applications consider a versioned optional interval section with explicit spacing, a paired finer channel clock and conservative aggregation for old readers. Keep the legacy 144 rows or generate a separate compatible file. Each extra dense minute series costs 69,120 uncompressed bytes per event for six binary64 fields, versus 6,912 for 600 s, and ten times as many routing steps. Five-run median wall seconds for the connected year were 0.257 parent, 0.272 revised, 0.878 at 120 s and 1.785 at 60 s. Small timings include startup and file I/O.

## Connected histories

**Blackwood, straightforward-periodical.** All 625 parent passes matched the verified issued archive. The revised run changed 580 pass files. All seven hillslope Parquet tables remained byte-identical over 1,598,125 hill-days. Reaggregating 572,013 wet hill-hours gave maximum absolute water and individual class changes below 10⁻¹² m³ and 10⁻¹² kg. Both histories delivered 42,778,272.545 m³ surface, 149,693,692.180 m³ lateral, zero tile and 2,390,109.195 m³ base water. The five arrival totals were 24,167.810, 219,681.587, 157,135.708, 331,948.269 and 652,482.375 kg. Daily class sums matched element 0 to 2.2 × 10⁻¹¹ kg. Each run started from empty bed and suspension.

| 1980–86, 2557 days | Parent | Revised |
| --- | ---: | ---: |
| Outlet volume m³ | 195043529.115 | 195043528.854 |
| Net loss at outlet reach m³ | 21253.65 | 21253.66 |
| Period peak m³/s | 36.295036 | 36.300995 |
| Fresh channel erosion kg | 1064410.053 | 1063951.621 |
| Gross pickup kg | 13000920.418 | 13013203.839 |
| Gross deposition kg | 14845110.766 | 14857135.295 |
| Closing loose stock kg | 1844190.347 | 1843931.457 |
| Closing suspension kg | 0.832583 | 0.832552 |
| Outlet sediment kg | 605634.621 | 605435.081 |
| Hillslope + watershed wall seconds | 84.0 + 265.8 | 96.6 + 257.6 |

The period crest remains at 24000 s on 1982 day 298. The largest daily peak change was 2.428956 → 2.593981 m³/s on 1981 day 300. Peak times changed on 95 dates. On 1982 day 269 the volume fell 40.84 m³ with outlet reach inflow down 37.36 m³ and altered carryover. Reach 950 ends both runs at 44.98 m³. Its cumulative inflow less outlet, net loss and final storage closes to 0.81 and 0.30 m³ using rounded text, within the accumulated 0.01 m³ field resolution. Maximum reported daily balance magnitudes are 0.10 and 0.09 m³. A negative loss means net return. The text archive does not supply a full-network water ledger.

Timing redistributes hydraulic exposure and changes R3 pickup and fresh supply even on days with similar outlet peaks. The largest daily export difference occurs on 1986 day 175, 2397.137 → 2371.523 kg. Across the history the 458.431 kg decrease in fresh cut is offset by 258.891 kg less accumulation. Gross cycling is internal. Class and origin balances close within 3.1 × 10⁻⁹ kg per day. The 325 mapped bottom areas sum to about 74,354 m². The 900 m depths give about 1.0292 × 10¹¹ kg initial substrate, debited only for fresh erosion. The standard reports support a network reserve calculation and lack individual time series of remaining substrate. Timings are single manual runs on a shared machine.

**Multiple OFEs and calendar checks.** Run each binary with `hillslopes OUT --write-pass 1 tests/fixtures/run-files/road.run.toml` and decode H1. McMinnville's three OFEs cover 2000–2015. The 262 events pass 10106.151705 m³ and 1414.450517 kg in both runs. Maximum hourly changes were 1.43 × 10⁻¹⁴ m³ and 3.56 × 10⁻¹⁵ kg or less. The largest interval change, 2015 day 351 ending 4200 s, is 11.440641 → 8.120463 m³. All 5844 P6b estimates remain null. Grand Lake has one positive peak and 364 dry zeros with null start. Blackwood retains 36446 null rates, 1560907 zeros and 772 positive rates. The leap-year Parquet test checks February 29 and the September 30 to October 1 transition. Timed rain tests retain pending water and sediment across midnight and unequal widths. Confluence tests exercise both side and head delivery.

## Verification at fac09db

The new ordinary pass test failed on the parent at the first interpolated share and passed after implementation. Analytical tests cover adjacent REAL endpoints on either side of 600 and 3600 s, a split pulse, dry gap, partial absorption and an independent return-only hour. All commands below passed. The manual peakflow campaigns were excluded.

```sh
cargo test --locked --lib continuous::hourly
cargo test --locked --test timed_rain --test breakpoint --test parquet --test run_files
cargo test --workspace --locked
cargo build --release --locked --bin wepp-forest-rs
cargo test --locked --test subhourly_clock
python3 -B tools/test_subhourly.py -v
cargo fmt --all -- --check
```

17 hourly checks, 30 requested integration tests, 571 workspace tests with four ignored, four clock checks and seven Python harness tests passed. The counts overlap.

## Scientific review

**Accept b931c43 for 600 s interval delivery.** The first implementation
could give an entire connected hour's local export the timing of a trace
of excess. The hourly solver can draw additional water from the remaining
supply after it assigns incoming runoff and local excess. That extra
water has no resolved time. The correction caps the amount with local
timing at the hour's integrated GRNA excess and divides the surplus
equally. This can place some water before the first excess increment.
It estimates unknown timing within the hour. It cannot resolve the onset
of flow or establish parcel travel times.

The new test failed against fac09db. Over a 1 m receiver, supply 3.90625 mm
of runon in bin six and 15.625 mm of local water. Retain 7.8125 mm.
With no resolved excess the local contribution in each bin is 1.302083 mm.
With only 0.000119209 mm resolved in bin one, the old first bin jumped
to 7.8125 mm. It now receives 1.302183 mm. Subtracting a background bin
recovers the timed excess and the incoming runon independently. The test
also covers both neighboring REAL values at the 7.8125 mm bound.

### McMinnville from 2000 through 2015

The original three-OFE deck exposed 141 hours with direct runon on OFE 2 where net local
export exceeded positive resolved excess. The first was 2000 day 357,
00–01 h, with 0.04400388 m² assigned versus 0.04364531 m² supported per
metre of width. The largest ratio was 24.53 on 2014 day 113, 03–04 h.
Rain was 62.4 mm over 4.3 h with normalized peak time 0 and intensity
ratio 1.6. OFE 2 entered the day with layer water 13.316, 19.589, 28.188
and 28.732 mm and no ice. Incoming direct water was 0.000057102 m² that
hour. Of the 0.001958763 m² net local export, only 0.01747534 mm × 4.57 m
had a resolved clock. In the [two-OFE diagnostic](methods.md#receiver-diagnostic)
the bin ending 11400 s fell from 0.137476 to 0.069984 m³. The third OFE
masked this difference in the original deck.

Relative to fac09db, the largest original-deck ten-minute volume change
was 2.224482 → 2.213620 m³ on 2013 day 271 ending 7800 s. The largest
mass change was 39.247484 → 39.227573 kg ending 1200 s that day. All
seven hillslope tables matched byte for byte. Hourly and daily changes
were below 8 × 10⁻¹⁵ m³ and 1.5 × 10⁻¹⁴ kg per class. Period totals
remain 10106.151705 m³ and 1414.450517 kg.

### Two OFEs feeding one reach

This synthetic check exposes the second OFE directly to the Grand Lake
channel. It uses McMinnville weather throughout. Both runs delivered
1841.005600 m³ and 1479.547915 kg from the hillslope. The largest
ten-minute change was 0.249440 → 0.159975 m³ on 2003 day 347 ending
7800 s. Hourly and daily water and class changes stayed below 4 × 10⁻¹⁵
m³ and kg. The table compares fac09db with b931c43.

| Quantity | Largest daily change, year and Julian day | Earlier → reviewed on that date | Period total or maximum |
| --- | --- | ---: | ---: |
| Outlet peak m³/s | 2008 day 317 | 0.012588 → 0.012496 | 0.019135 → 0.019129 |
| Outlet volume m³ | 2005 day 157 | 8.119554 → 8.108211 | 28363.373674 → 28363.362296 |
| Net loss m³ | 2005 day 157 | 2.474581 → 2.485923 | −1879.196496 → −1879.185145 |
| Outlet sediment kg | 2008 day 317 | 4.651290 → 4.640145 | 245.086740 → 244.981714 |
| Deposition kg | 2008 day 317 | 18.341546 → 18.352690 | 1234.461175 → 1234.566200 |

All 5844 daily peak times matched. On 2005 day 157 the two bins ending
3000 and 3600 s each gained 0.0056712 m³, all taken by the reach.
Unmet intake fell from 0.305160 to 0.293817 m³. Total inflow remained
26484.487696 m³ and final storage 0.310549 m³. Negative net loss denotes
return. Maximum daily water residual was 8.59 × 10⁻⁶ m³ or less. With
no fresh cut, pickup or final suspended mass, extra bed storage accounts
for the 0.105026 kg export reduction. Daily class arrivals matched decoded
delivery within 2.2 × 10⁻¹⁴ kg. Daily class and origin residuals were
below 2.1 × 10⁻¹² kg.

### Repeat checks

All ten Grand Lake output trees matched fac09db byte for byte. Regenerating
the 625 Blackwood passes and seven hillslope tables took 86.9 s and also
gave byte-identical outputs. The channel code did not change. The reported
seven-year watershed run remains the fac09db run. The new connected run
is the two-OFE diagnostic above.

The [verification commands](#verification-at-fac09db) passed again with
18 hourly checks, 30 integration tests, 572 workspace tests and four
ignored, four clock tests and seven harness tests. The release build
and formatting check passed. Use the [reviewed binary](methods.md#inputs-and-builds)
for subsequent comparisons.
