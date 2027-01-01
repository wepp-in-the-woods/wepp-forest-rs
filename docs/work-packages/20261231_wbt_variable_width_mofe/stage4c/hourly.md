# Hourly soil return and connected surface routing

1 January 2027 · [Blackwood 4c](../package.md) · [Run contract](../../../run-files/v1/hillslope.md) · [Subsequent 46-year benchmark](hourly/five.md)

The previous code could apply an hour of soil overflow in one hydraulic step and put the entire outlet return into the last pass interval. That concentrated discharge could overcome infiltration and critical shear on the next element. The defect affected both standard timed routing and distributed hydrology (D6), including hills without exposed rock. A change to the low-flow solver alone would have left the same problem during floods.

## Timing and conservation

- The hourly soil update determines overflow at the end of the hour. The next overland flow element (OFE) receives a constant rate during the **following hour**. At midnight this volume stays in transit until the next date. This convention adds a one-hour lag between source and receiver means. Crediting the receiver within the source hour would require water before the synchronized soil calculation had determined the amount.
- The terminal toe reports the mean rate over its **source hour**. Each ten-minute pass interval gets one sixth of that volume. Channel soil release uses the same rule for water from storage. A rejected withdrawal stays in its supplying interval. A return-only hour now has the same peak at every reporting resolution.
- Local water on exposed rock bypasses the soil in the forcing hour. It supplies no fresh sediment at the toe. Dated rain retains its ten-minute distribution. Connected D6 uses hourly rates for generated rain after interception and for melt. Direct water crosses each boundary on the same hydraulic interval. The next OFE can infiltrate that water.
- Connected D6 uses six backward upwind steps per hour on the existing strips of at most 2 m. After Green–Ampt intake and retention, each strip solves `h + k h^(3/2) = supply` for mobile depth in metres, with `k = alpha × dt / dx`. Storage and outflow exhaust supply by construction. Storage carries the recession with no discharge cutoff. The hourly soil update, eight drainage intervals and lateral redistribution stay in place.
- Connected D6 computes erosion hourly. Direct water crossing each interval apportions all five exported classes. Dissolved mass follows its carrier. Standard timed routing retains the adaptive explicit wave and spreads return over its accepted steps. An isolated D6 element retains the detailed direct wave and sediment schedule.

These changes apply at all discharges. They jointly change forcing, infiltration opportunity, routing and erosion. The release comparison measures their combined effect. Rebuild passes from the start of the history. No run-file option or pass format changed.

## Blackwood release screen

Compare `9ee27ee9` with `d9a8422d` on 1980–1983 from initialization. The water-quality follow-up `c5ee1260` corrected tied crossings. A fresh release build reproduced every output file byte for byte on all eleven four-year decks without water quality. The clock comparison holds soil updates and hourly erosion fixed.

| Profile and years | Wall s before → after | CPU s before → after | Peak RSS MiB before → after | Surface mm before → after | Peak m³/s before → after | Sediment kg before → after |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| G2 350, 1980–83 | 81.83 → 8.73 | 81.77 → 8.47 | 53.73 → 43.94 | 4049.32 → 4046.72 | 0.5455 → 0.5369 | 61464 → 68717 |
| G2 547, 1980 | 54.06 → 2.24 | 53.85 → 2.21 | 24.81 → 20.69 | 1391.63 → 1391.37 | 0.5169 → 0.5156 | 5002 → 5611 |
| G2 548, 1980 | 39.32 → 1.90 | 39.14 → 1.87 | 24.68 → 21.44 | 1246.92 → 1246.76 | 0.3874 → 0.3869 | 2865 → 3153 |
| G2 549, 1980 | 67.59 → 2.35 | 67.42 → 2.31 | 26.45 → 20.31 | 1721.17 → 1720.03 | 0.5098 → 0.5096 | 6808 → 8035 |
| G2 581, 1980–83 | 67.58 → 4.97 | 67.56 → 4.95 | 38.07 → 33.06 | 2311.17 → 2302.28 | 0.1435 → 0.1513 | 20564 → 12580 |
| Mineral 549, 1980–83 | 132.82 → 6.31 | 132.77 → 6.28 | 45.23 → 42.81 | 8233.92 → 8232.04 | 0.7845 → 0.6283 | 67875 → 61946 |

The original four-year G2 runs on 547, 548 and 549 exceeded the 180 s limit. Corrected runs finished in 10.07, 8.91 and 10.65 s respectively. For these hills the table compares fresh matched one-year runs. [All runs](hourly/runs.csv) retain the timeouts with empty physical fields. [Largest differences](hourly/extremes.csv) identify the day or hour and both values. Surface, lateral and basal columns give cumulative depths over the actual modeled area. Soil is the final stock. Peaks are hourly mean surface discharge at the outlet, dated by hour start.

Each completed run passed the surface, soil, link, lateral and hill balance checks. Maximum absolute cumulative hill drift across corrected four-year runs was 5.22 × 10⁻¹⁰ m³. Independent HBP decoding checked finite nonnegative intervals, daily volume and five class totals against recharge records. The two-year mixed and fully exposed dated-rain tests also passed their balance checks.

Two changes warrant physical review. On rectangle 581, surface runoff fell from 896.86 to 705.89 mm while lateral flow rose from 6283.28 to 6474.24 mm. The minute reference gave 706.56 mm of surface runoff. An earlier scratch comparison changing return timing alone gave 896.86 versus 704.28 mm with the same direction of lateral change. That comparison used experimental intake and sediment shortcuts. On mapped 581 sediment fell 38.8% while several other hills exported more. Refinement of the hydraulic interval alone cannot establish the accuracy of hourly erosion.

## Flood timing and recession

[Refinement](hourly/refinement.csv) repeats all eleven histories with 60 connected hydraulic steps per hour. The largest annual difference was 1.0481 mm across surface, lateral, basal, their sum, evapotranspiration and year-end soil. Across histories, the largest sum of absolute hourly volume differences divided by reference volume was 2.05%. Maximum differences in the four-year hourly peak magnitude and total sediment were 3.35% and 1.57%. Ten of eleven maxima kept their hour. On rectangle 547 two storms exchanged rank. The November 1981 and October 1982 peaks were 0.7558 and 0.7584 m³/s at ten minutes, versus 0.7603 and 0.7566 m³/s at one minute.

[Storm windows](hourly/events.csv) cover 96 hours each starting 12 January 1980, 12 November 1981 and 24 October 1982. In 31 of 33 windows the peak hour matched. Two shifted by one hour. The largest change in volume-weighted mean time was 0.41 h. Window volume differed by at most 2.27%. The largest event peak difference was on mapped 350 on 25 October 1982, 0.4486 versus 0.5021 m³/s (−10.65%).

For the 24 hours immediately after each reference peak, the volume difference was at most 1.80% of the reference four-day volume. A short recession can still differ sharply. On rectangle 350 the October peak moved from 01:00 to 00:00 and volume following the reference peak fell from 20.66 to 1.27 m³. At 02:00 discharge was 0.000351 versus 0.005739 m³/s. These are numerical sensitivity checks. They cannot validate flood response against observations or resolve subhourly soil timing.

## Reproduction and decision

Use the [frozen Blackwood inputs](speed/methods.md) for G2 and rectangle hills 350, 547, 548, 549 and 581. Set only `years = 4` or `years = 1` in each run file. The mineral control copies mapped 549 and sets every exposed rock area fraction to zero, preserving subsurface coarse fragments. [Input SHA-256 values](hourly/inputs.csv) cover every matched pair. Run `cargo build --locked --release` at each revision, then run the corresponding binary with `hillslopes output run.toml --threads 1` in fresh deck copies. For refinement of these generated-weather decks only, set `STEPS` in `src/continuous/hourly/connected.rs` to 60 in a scratch copy of `d9a8422d`.

Linux x86-64, Xeon E5-2697 v2, rustc 1.92.0. GNU time measured elapsed seconds, user plus system seconds and peak resident KiB divided by 1024. Each panel ran concurrently with one pinned core per deck, the same assignments in both versions and one timed observation per version. Host load can affect elapsed time. The local archive `/home/workdir/scratch/blackwood-return.5fv2Wzaw/hourly-replay.tar.gz` includes inputs, logs, analysis and the build script. From a fresh extraction run `bash reproduce.sh /home/workdir/wepp-forest-rs` with the project Python environment and CPUs 0–10 available.

The five mapped histories used 42.56 CPU s versus 18.65 s for rectangles, a ratio of **2.28**. Summed per-process elapsed times were 43.33 and 19.17 s. Peak resident memory per worker reached 43.94 and 31.95 MiB. All five pairs exceeded 1.50, with the largest ratio 4.27 on 548. The aggregate target is 1.10. The short screen gives no basis to qualify 1980–2025 performance. Keep H2–H6, the watershed restart and 4d on hold. Next review the 350 short storm and 581 erosion response and isolate the outstanding 2012 class allocation failure on 549 before resuming full histories.
