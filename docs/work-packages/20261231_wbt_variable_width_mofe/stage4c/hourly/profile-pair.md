# Where the optimized hourly model spends time on 350 and 548

1 January 2027 · Blackwood 1980–2025 · [Work package](../../package.md) · [Five-hill validation](lookup.md) · [Discharge solver](discharge.md)

**Prioritize the strip calculations on 350 and the erosion calculations on 548.** The universal lookup is now a small part of runtime. Surface routing including intake accounts for 35.4% of the extra CPU on 350 and 23.4% on 548. Erosion and sediment account for 25.1% and 26.7% respectively. D6 and soil add another 16.7% and 19.3%. The costs are spread across several routines.

## CPU seconds per full history

The starting point for this profile is the scratch release with bounded infiltration and direct lookup. Each row is an estimate from pooled samples scaled to median plain CPU. The totals are measured. Differences use unrounded estimates.

| Calculation | 350 G2 | 350 rect | Gap | 548 G2 | 548 rect | Gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Kinematic routing | 7.39 | 1.58 | 5.80 | 2.77 | 0.88 | 1.90 |
| Strip intake and retention | 5.35 | 1.33 | 4.02 | 3.24 | 0.86 | 2.38 |
| Erosion and sediment | 11.29 | 4.32 | 6.97 | 7.80 | 2.91 | 4.89 |
| D6 and soil | 9.29 | 4.64 | 4.65 | 6.23 | 2.70 | 3.54 |
| Weather, snow and frost | 5.09 | 2.86 | 2.23 | 3.50 | 1.70 | 1.80 |
| Output and compression | 2.99 | 1.86 | 1.14 | 2.47 | 1.46 | 1.02 |
| Other and unresolved | 5.19 | 2.24 | 2.95 | 4.60 | 1.84 | 2.76 |
| System | 0.15 | 0.13 | 0.02 | 0.16 | 0.13 | 0.03 |
| **Measured CPU** | **46.74** | **18.96** | **27.78** | **30.78** | **12.47** | **18.31** |

At a paired limit of 1.50 the required G2 savings are **18.30 s on 350 and 12.08 s on 548**, plus 1.50 s for every second saved on the corresponding rectangle. Even removing the entire surface calculation from both geometries would leave ratios near 2.12 and 2.31. The [paired budget](profile-pair/paired.csv) includes this arithmetic for each component. The two surface subtotals overlap the component rows.

### Strip workload

| Count, millions | 350 G2 | 350 rect | 548 G2 | 548 rect |
| --- | ---: | ---: | ---: | ---: |
| Strip visits | 385.17 | 100.79 | 144.48 | 60.55 |
| Positive mobile supply | 143.39 | 16.38 | 51.42 | 9.31 |
| No available soil room | 140.68 | 16.92 | 30.64 | 10.56 |
| No water at entry | 66.24 | 18.62 | 15.19 | 8.25 |

These [conditions](profile-pair/work.csv) can overlap. Across all four histories there were zero Newton fallbacks. On G2 350 the lookup used 1.28 s and the complementary storage split used 1.49 s. The rest of the wave interval cost 4.61 s, with another 5.35 s for intake and retention. On G2 548 lookup and split together took 0.99 s. Its [earlier bounded profile](bounded.md) attributed 6.27 s to the Newton loop alone.

On 350, OFEs 6–9 accounted for 104.39 million of 143.39 million positive supplies. The [element counts](profile-pair/elements.csv) suggest testing a simpler update for strips with no soil room. Entry is then zero, but depression storage, capture, release, wetting-front reset and the face transfer must still be resolved. No water on entry also requires the correct dry-gap reset. Count both conditions separately before combining them.

### What the erosion calls do

The instrumented build measured wall time inside the Wave-1 solve for each OFE-hour. A quiet call had no positive incoming or exported load, detachment, deposition or interrill contribution. Those are outcomes of the full calculation. The inner timers exclude surrounding scheduling, output and source accounting. They overlap the sampled CPU estimates above.

| Profile | Calls | Quiet calls | All solves, s | Quiet solves, s | Incoming clean water, no direct outflow | With internal exchange |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 350 G2 | 884,802 | 870,405 | 8.66 | 8.27 | 465,495 | 26 |
| 350 rect | 351,109 | 349,574 | 3.33 | 3.29 | 267,373 | 0 |
| 548 G2 | 626,274 | 610,046 | 6.26 | 5.79 | 347,445 | 5 |
| 548 rect | 232,797 | 230,639 | 2.26 | 2.19 | 177,485 | 77 |

Quiet calls used 95.4% of measured solve time on G2 350 and 92.5% on G2 548. **A dry outlet and zero incoming sediment are insufficient to skip erosion.** In 108 such OFE-hours both detachment and deposition were positive. The first G2 350 example was OFE 7 on 12 January 1980, with two affected hours. The [exception dates](profile-pair/exceptions.csv), [flow and load combinations](profile-pair/modes.csv) and [detailed counts](profile-pair/sediment.csv) retain these cases. Each accepted solve returned 101 station values.

## Testing the earlier Wave-1 changes

The first substitution reuses daily inputs within the current OFE, including particle properties, erosion adjustments and slope segments. The second adds the previously developed exact zero-load calculation. It requires positive outflow, zero incoming load and interrill driver, a supported flow domain and verified below-critical shear on every segment after the inter-OFE rewrite. The 108 counterexamples use the full solver. Both substitutions retain the hourly clock and hydraulic boundary updates.

The [separate timing trial](profile-pair/trials.csv) used the lookup build as the control. Two rounds each used both sockets. Each socket ran all three methods and four profiles simultaneously, one physical core per process with assignments rotated. The [medians and ranges](profile-pair/comparison.csv) cover four observations per case. Times below give G2 / rectangle in seconds. RSS is the largest per-process peak in MiB.

| Hill | Method | CPU s | Wall s | Peak RSS MiB | CPU ratio |
| --- | --- | ---: | ---: | ---: | ---: |
| 350 | Control | 47.015 / 18.985 | 47.030 / 19.000 | 94.08 / 73.95 | 2.48 |
| 350 | Daily reuse | 45.890 / 18.635 | 45.900 / 18.635 | 94.13 / 74.12 | 2.46 |
| 350 | Both | 45.095 / 18.470 | 45.160 / 18.475 | 93.90 / 73.95 | 2.44 |
| 548 | Control | 30.490 / 12.550 | 30.560 / 12.560 | 87.97 / 69.05 | 2.43 |
| 548 | Daily reuse | 29.815 / 12.165 | 29.830 / 12.170 | 87.38 / 69.16 | 2.45 |
| 548 | Both | 29.125 / 12.215 | 29.135 / 12.230 | 87.87 / 69.40 | 2.38 |

Both changes together saved 1.92 G2 CPU seconds on 350 (4.1%) and 1.365 on 548 (4.5%). On mapped 350 the combined version was faster in three of four comparisons and 0.31 s slower in the fourth. On mapped 548 it was faster in all four. Only 1.15 s and 0.86 s of the savings respectively count toward the paired 1.50 limit after allowing for the faster rectangles. Keep both changes experimental. Next test a simpler strip update when the soil has no room for infiltration, with 350 as the demanding case and 548 as a second control.

## Measurement and replay

The [five-hill candidate](lookup.md#methods-and-evidence) was built from Forest-RS `8fdb895a` with both hydraulic substitutions, SHA-256 `4fd5114cd9514b1aed7867969e79d6c93c551155a664b61fdd6a12385e01d3ca`. All runs used the same [inputs](../speed/decks.json), history, reports and one worker. The host was a Xeon E5-2697 v2. GNU time measured wall seconds, user plus system CPU and peak resident memory. The [plain and profiled runs](profile-pair/timings.csv) gave plain median wall times of 46.76 / 18.98 s and 30.79 / 12.47 s for G2 / rectangle on 350 and 548. Maximum plain RSS was 94.10 / 74.29 and 87.48 / 69.06 MiB. The 548 G2 CPU observations ranged from 30.70 to 32.05 s.

A first concurrent perf launch exceeded the memory mapping limit. We discarded that panel. The replacement ran three plain and three sampled processes per geometry on separate physical cores, one hill at a time. The counter build compiled on the other socket during the 548 measurements. Linux perf sampled user CPU at 397, 499 and 601 Hz with 8 KiB DWARF stacks and reported no lost chunks. Of 163,664 samples, eight had no frames and count as unresolved. Assign each sample to the nearest recognized routine from the leaf. The lookup uses offsets [0x440, 0x49f) and [0x507, 0x54a) in Wave::interval on this binary. Partition uses [0x54a, 0x59a). Instruction attribution is approximate. [CPU estimates](profile-pair/budget.csv), [routine groups](profile-pair/detail.csv) and [leaf symbols](profile-pair/leaves.csv) give the range across sample sets.

All 24 retained profile runs, four counter runs and 48 timing trials reproduced all ten output files and the model log of their corresponding [validated lookup run](lookup.md) byte for byte after excluding diagnostic messages. This covers all five balance checks on 16,802 days. The same output comparison cannot establish equality of unreported internal states. The first failed profiling panel contributed no measurements. Production source and the watershed hold are unchanged.

The local archive `/home/workdir/scratch/blackwood-lookup-profile.xyXjbKmy/lookup-profile.tar.gz` contains scripts, both sediment patches, stacks, counter logs and measurements. From a fresh extraction on this host with the earlier study directories present, run

```sh
bash reproduce.sh /home/workdir/wepp-forest-rs /home/workdir/scratch/blackwood-five-lookup.041pj3FR /home/workdir/scratch/blackwood-548-discharge.Ykwj7sZU
```
