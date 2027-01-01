# Five Blackwood hills, 1980–2025

1 January 2027 · [Blackwood 4c](../../package.md) · [Hourly correction](../hourly.md) · [Measurements](full.csv) · [Largest differences](full-extremes.csv)

The corrected release completed all ten histories. Mapped G2 used **2.325 times** the rectangular CPU total. All five pairs exceeded the 1.50 target. Hill 547 was close enough to merit a repeat before drawing a conclusion about that hill alone. Reaching the 1.10 aggregate target at the measured rectangular cost would require cutting G2 from 435.26 to 205.93 CPU seconds.

**[The subsequent 548 profile](profile548.md) attributes 66% of the CPU difference on that hill to Green–Ampt inversion.** It had the largest CPU difference and highest ratio. Together 548, 350 and 549 accounted for 184.37 of the 248.05 additional CPU seconds (74%). Hill 549 had the longest elapsed time. It completed 2012 without the earlier class allocation failure. The new hourly sediment schedule changes the load sequence, so this does not settle the original allocation issue.

## Cost

Paired values below give **G2 / rectangle**. CPU includes user and system time. Peak resident memory is per process.

| Hill | Wall s | CPU s | CPU ratio | Extra G2 CPU s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| 547 | 101.19 / 66.66 | 101.17 / 66.65 | 1.52× | 34.52 | 96.1 / 76.3 |
| 548 | 89.19 / 20.16 | 89.18 / 20.02 | 4.45× | 69.16 | 87.4 / 68.8 |
| 549 | 112.39 / 55.03 | 112.36 / 55.01 | 2.04× | 57.35 | 99.0 / 79.6 |
| 350 | 83.84 / 25.98 | 83.82 / 25.96 | 3.23× | 57.86 | 93.6 / 73.9 |
| 581 | 48.76 / 19.75 | 48.73 / 19.57 | 2.49× | 29.16 | 85.2 / 68.6 |

G2 used 435.26 CPU s and 435.37 summed wall s. Wall time per hill had a median of 89.19 s, a linearly interpolated 95th percentile of 110.15 s and a maximum of 112.39 s.
Rectangle used 187.21 CPU s and 187.58 summed wall s. Wall time per hill had a median of 25.98 s, a linearly interpolated 95th percentile of 64.33 s and a maximum of 66.66 s.

The wall targets are 30, 90 and 180 s respectively. Five deliberately difficult hills give a small sample for the percentile. Summed wall seconds describe individual processes running concurrently.

### Profile and response differences

| Hill | OFEs | Length m | Exposed rock % | Surface mm/yr | Peak m³/s | Sediment t/yr |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 547 | 9 / 7 | 512 / 397 | 57.1 / 51.5 | 1445.1 / 1248.2 | 1.101 / 1.098 | 6.34 / 2.23 |
| 548 | 9 / 4 | 517 / 222 | 28.1 / 30.1 | 1277.3 / 1025.5 | 0.686 / 0.768 | 2.56 / 0.92 |
| 549 | 9 / 8 | 525 / 457 | 66.7 / 20.7 | 1769.1 / 819.0 | 1.079 / 0.739 | 10.06 / 3.19 |
| 350 | 11 / 6 | 1218 / 369 | 18.4 / 19.3 | 670.1 / 407.5 | 0.644 / 0.547 | 12.74 / 1.47 |
| 581 | 8 / 5 | 472 / 298 | 8.0 / 8.7 | 364.6 / 136.1 | 0.192 / 0.177 | 2.16 / 0.70 |

Surface runoff and sediment are annual means. Peak discharge is the maximum hourly surface volume divided by 3,600 s. Rock fraction is area weighted. Each pair has the same forcing and output settings, with different flowpath lengths, OFE boundaries, soil and management assignments. On 549 the exposed fraction changed from 20.7% to 66.7%. These differences prevent attributing response or runtime to width alone. All five G2 profiles exported more surface water and sediment. Peak discharge fell on 548. On 549 and 581 the largest peak changed date.

## Checks and replay

The release executable corresponds to `d2471194` (model code `c5ee1260`, rustc 1.92.0). All 70 input files matched the [frozen inventory](../speed/decks.json). Start each history in 1980 with its original initialization. In fresh deck copies, run `wepp-forest-rs hillslopes output run.toml --threads 1`. Launch all ten together, one process per physical core on the same Xeon E5-2697 v2 socket, assigning cores 0–9 in table order with G2 first within each pair. Record GNU time elapsed, user and system seconds and peak resident KiB, with a 180 s timeout. Each timing is one observation.

Each run passed all five balance checks on 16,802 days. Maximum absolute cumulative hillslope drift was 4.56 × 10⁻⁹ m³. Independent pass decoding verified finite, nonnegative interval water and class loads. Daily volumes, five class totals and bottom drainage matched the recharge records at relative tolerance 10⁻⁹ and absolute tolerance 10⁻⁸ in m³ or kg. The CSVs retain cumulative depths on each modeled area, total exported mass, hourly peaks by hour start and the largest daily and hourly differences.

The local archive `/home/workdir/scratch/blackwood-five.rtSGqcLk/five-hill-replay.tar.gz` contains the input copies, scripts and measurement logs. From a fresh extraction run `bash reproduce.sh /home/workdir/wepp-forest-rs` with the project Python environment. This targeted benchmark leaves the watershed campaign and H roadmap on hold.
