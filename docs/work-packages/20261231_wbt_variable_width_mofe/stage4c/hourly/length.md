# Sediment profiles for four Blackwood events

1 January 2027 · Forest-RS `6c29f5d4` and experimental builds · [Work package](../../package.md) · [Interactive profiles](length.html) · [Daily masses and checks](profiles.csv)

The [standalone report](length.html) follows detachment and deposition from the divide to the outlet. Select a day and a geometry, then use the period and distance controls to inspect an hour or an overland flow element (OFE). The example button under each daily finding selects the key hour. The CSV export includes the selected bins, their boundaries, width, mass and both normalizations.

The [sediment clock comparison](clocks.html) holds production water fixed on the same four days and varies erosion timing.

The [broader study](onset.html) measures whole-hillslope deposition capture on these four days and 691 additional days in both geometries.

## Where the runs differ

Each geometry uses its own length, widths, number of elements and opening history. These comparisons isolate the numerical schedule within each geometry. A difference between geometries includes all of those input changes.

| Event | Geometry | Production delivery, kg | Coupled 10 min, kg | Coupled 30 s, kg |
| --- | --- | ---: | ---: | ---: |
| 350 · 13 Oct 2009 | Mapped | 5,010.95 | 0 | 0 |
| 350 · 13 Oct 2009 | Rectangular | 1,696.24 | 1,125.57 | 297.51 |
| 548 · 12 Nov 1981 | Mapped | 723.23 | 384.50 | 384.26 |
| 548 · 12 Nov 1981 | Rectangular | 303.02 | 192.70 | 192.91 |
| 350 · 25 Oct 1982 | Mapped | 7,019.17 | 6,861.32 | 6,825.39 |
| 350 · 25 Oct 1982 | Rectangular | 1,626.81 | 1,103.58 | 1,105.62 |
| 581 · 30 Jun 1980 | Mapped | 38.25 | 37.78 | 38.05 |
| 581 · 30 Jun 1980 | Rectangular | 0 | 0 | 0 |

**350 in 2009 is the strongest test of a cheaper schedule.** On mapped widths the [03:00 transfer](transfer.md) moves the principal deposition from OFE 9 to OFE 10 at ten minutes. On the rectangle, ten-minute coupling deposits just 29.68 kg, compared with 835.32 kg at 30 seconds. Detachment differs by only 22.43 kg. One-minute coupling delivers 295.99 kg, close to the 30-second result. Include both geometries when testing refinement at runoff onset.

On rectangular 548, ten-minute coupling detaches 227.22 kg and deposits 34.52 kg. At 30 seconds the corresponding amounts are 193.27 and 0.36 kg. Daily delivery differs by only 0.21 kg. The two plots expose this cancellation. The 1982 storm and June melt test whether a proposed change preserves events with little or no deposition. None of these profiles is a field observation.

## Method and verification

For every hour and OFE, convert the 101 Wave-1 station loads to kilograms using the model's load scale and local width. Subtract adjacent loads in the downslope direction. Accumulate increases as detachment and the magnitudes of decreases as deposition before combining hours or intervals. This matches the signs reported in the [distributed sediment driver](../../../../../src/continuous/erosion/timed/distributed.rs). The profile describes load changes at the model's station resolution. Compensating changes within a station interval cannot be separated.

Each bin spans an equal fraction of one OFE. The default 25 bins combine four station intervals per bin. Choose 100 for individual intervals or 10 for a coarser view. The distance axis uses the original slope file lengths. For kg/m, divide by bin length. For kg/m², also divide by local width. The whole-slope ledger uses kilograms even when zoomed.

Production uses hourly soil exchange and ten-minute surface steps. The other schedules couple at ten minutes, five minutes, one minute or 30 seconds. Mapped 350 in 2009 also has the 15-second and single-hour refinement trials from the [transfer study](transfer.md). Each schedule runs only on the indicated day. All have hourly erosion, the same completed soil return rule and a 2 m target surface spacing. The 42 single-thread histories start in January 1980 and finish in December 1983 or December 2025 for the 2009 event.

The opening state and earlier daily flux hashes match within each event and geometry. All five water ledgers passed. Checks covered station endpoints, both signs of hourly load change, inter-element continuity, daily OFE totals and the sum of five outlet classes. The maximum daily profile residual was 1.82 × 10⁻¹² kg. The 24 overlapping early runs matched the [earlier storm totals](exchange.md) and seven mapped 2009 runs matched the [transfer totals](transfer/summary.csv) within 10⁻⁸ kg absolute and 10⁻¹⁰ relative tolerances.

The study-host archive `/home/workdir/scratch/blackwood-length.j5Z401Rn/length.tar.gz` contains the input decks, scratch instrumentation, generator, reference tables, pinned styling and output. From a fresh extraction run `bash reproduce.sh /home/workdir/wepp-forest-rs` with the project Python environment, cached Cargo dependencies and CPUs 0–15 available. The script rebuilds both diagnostic binaries and compares the CSV and standalone report byte for byte. Production and the release checks are unchanged.
