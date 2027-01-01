# Where sediment settled on Blackwood 350

1 January 2027 · Mapped widths (G2) · Forest-RS `6c29f5d4` and experimental builds · [Work package](../../package.md) · [Earlier coupled runs](reuse.md)

**At 03:00–04:00 on 13 October 2009, the ten-minute simulation moved water across OFE 9 early enough to carry 1,648 kg to OFE 10.** All of it settled there. At 15 seconds the wetting front stayed on OFE 9 through the hour. Incoming sediment and local detachment deposited 1,376 kg there. Both schedules delivered 20.85 m³ of surface water and zero sediment at the hillslope outlet that day.

Refining surface routing and transfers across the hillslope for that one hour reduced the sum of absolute daily deposition differences on OFEs 9–11 from 3,057 to 97 kg relative to the 15-second run. This measure counts a shift between two elements at both ends. Total hillslope detachment still exceeded the fine run by 99 kg. The fine run provides a numerical comparison for one event. We have no observed deposition profile for it.

![Ten-minute routing brings more runon to OFE 9 before 04:00. Refining surface flow for that hour moves most deposition from OFE 10 back to OFE 9.](transfer/transfer.png)

Explore [detachment and deposition by distance](length.html) for this storm and three earlier events on both geometries.

## Water and sediment during the first hour of transfer

Each row starts with zero surface storage on OFE 9 and adds 414.83 m³ of local mineral-surface input. Runon is all direct flow here. Soil entry, closing surface storage and outflow account for the total. The ten-minute case sends all 106.22 m³ across the lower boundary during the last ten minutes of the hour.

| Coupled step | Runon, m³ | Soil entry, m³ | Closing storage, m³ | Outflow, m³ | Load in, kg | Detached, kg | Deposited, kg | Load out, kg | Toe capacity, kg |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 min | 345.20 | 464.85 | 188.95 | 106.22 | 1,584.80 | 63.61 | 0 | 1,648.40 | 2,689.88 |
| 5 min | 243.62 | 486.87 | 165.35 | 6.23 | 1,487.78 | 21.24 | 1,388.81 | 120.22 | 93.79 |
| 1 min | 150.74 | 454.59 | 110.98 | 0 | 1,395.98 | 4.84 | 1,400.83 | 0 | 0 |
| 15 s | 132.21 | 446.69 | 100.35 | 0 | 1,374.04 | 2.21 | 1,376.25 | 0 | 0 |

### How the timing difference grows upstream

The [surface solver](../../../../../src/continuous/wave.rs) passes each cell’s discharge to the next cell within the same interval. The [connected driver](../../../../../src/continuous/hourly/connected.rs) likewise gives the receiving OFE the upstream interval volume for that interval. A coarse step can pass water through several cells before the model revisits the first cell. The recorded times label intervals. They do not locate an exact arrival instant within a step.

By 04:00, the ten-minute run had passed 55.7 m³ more water than the fine run across OFE 6, 121.0 m³ more across OFE 7 and 213.0 m³ more across OFE 8. The difference across OFE 8 alone exceeded the entire fine runon to OFE 9. The coarser run stored less water upstream and admitted less into the soil on OFE 8. Refining only the receiver leaves that additional supply in place.

### How hourly erosion responds

The [hourly erosion driver](../../../../../src/continuous/erosion/timed/distributed.rs) sums incoming water and sediment and uses the water leaving the element during that hour. [Wave-1](../../../../../third_party/openwepp/erosion/erosion_continuity.rs) computes load and transport capacity along the slope. The table expresses capacity at the last station as a mass over the same width and hour as the load. In the 15-second run the load halfway down OFE 9 was 1,376.25 kg. At the dry toe, both capacity and load reached zero. In the five-minute run, finite settling left 120.22 kg moving at a toe capacity of 93.79 kg. Clipping load to local capacity would change the solution.

At 04:00–05:00, OFE 9 passed 1,759 kg in the ten-minute run and 1,961 kg in the fine run. OFE 11 deposited 1,860 and 2,017 kg respectively after exchange with OFE 10. At 05:00–06:00, both runs deposited most remaining load on OFE 9. The 03:00–04:00 transfer accounts for 1,648 kg of the 1,603 kg daily difference on OFE 10. Later deposition offsets 45 kg of that shift.

### Isolating the sediment response

The isolated OFE 9 solves held the geometry, incoming mixture and storm fixed and left the model state unchanged. Starting with the ten-minute run, replacing just the incoming sediment mass with the fine value still passed 1,440 kg. Replacing just the incoming water volume still passed 1,588 kg. Changing only the outgoing water volume from 106.22 to 6.23 to 0 m³ reduced transfer from 1,648 to 134 to 0 kg. These are sensitivity tests. The water solver supplies physically consistent combinations in the full replays.

[Station profiles](transfer/stations.csv) · [242 isolated solves](transfer/probes.csv) · [Hourly water, sediment and five classes](transfer/hours.csv)

## Which calculations need finer steps?

Start with ten-minute surface steps and soil exchanges and twelve internal D6 steps per hour. Keep erosion and reporting hourly. The last column sums absolute daily differences in deposition on OFEs 9, 10 and 11 against the 15-second run.

| Change to the ten-minute run | OFE 9 runon at 03:00, m³ | Outflow, m³ | Load out, kg | Daily gap, kg |
| --- | ---: | ---: | ---: | ---: |
| None | 345.20 | 106.22 | 1,648.40 | 3,057 |
| One-minute D6 steps all day | 345.23 | 106.30 | 1,648.41 | 3,057 |
| One-minute surface steps all day | 198.05 | 0 | 0 | 223 |
| One-minute surface steps only at 04:00 | 345.20 | 106.22 | 1,648.40 | 2,998 |
| Five-minute surface steps only at 03:00 | 270.68 | 27.49 | 739.40 | 1,316 |
| Two-minute surface steps only at 03:00 | 217.86 | 0 | 0 | 125 |
| One-minute surface steps only at 03:00 | 197.34 | 0 | 0 | 97 |

One-minute surface solves **within** OFE 9 still passed 1,552 kg when ten-minute incoming volumes were spread evenly over each interval. Applying that subdivision to OFEs 1–8 alone passed 1,213 kg at OFE 9. Subdividing every OFE but exchanging water between them every ten minutes passed 12 kg. Resolving both the upstream advance and local routing mattered. Exchanging water at one-minute resolution also resolved the remaining transfer.

Soil exchange still matters. With one-minute surface and internal D6 steps, exchanging with the soil every 20 minutes restored 550 kg of transfer at 03:00 and 2,300 kg of daily outlet delivery. Production with hourly exchange delivered 5,011 kg that day. Neither the first dry toe nor the closest daily match here establishes a general timestep.

**Next experiment.** Test shorter surface steps across connected elements as direct runoff starts. In the ten-minute, one-hour refinement and 15-second replays, no element produced direct outflow from midnight through 03:00, even though some already held surface water. A trigger based on empty surface stores alone could miss the upstream advance. Use the preceding direct flow, entering storage and new forcing to identify likely onset, without a prescribed date, hour or OFE. Preserve the hourly sediment calculation and use coarser routing again during recession. Check the 350 and 548 storms and the 581 melt case for missed and unnecessary refinements, timing, mass, internal deposition and five-class delivery. Measure end-to-end CPU, wall time and memory against production before adoption. Keep coupling experimental.

[All 24 schedules and daily results](transfer/summary.csv) · [Water intervals on OFEs 6–11](transfer/water.csv)

## Reproduction and checks

Run the mapped 350 deck with hourly water balance, a 2 m target cell length, CLIGEN forcing and a single model thread for 1980–2025. Apply each experimental schedule only on day 10,879 and resume production scheduling afterward. The pre-event daily water and five-class delivery records and all eleven opening state traces matched. Use the [earlier study's compensated soil accounting](reuse.md#verification-and-replay) for multiple exchanges. Soil return timing stays fixed. The stock, one-minute, 30-second and 15-second cases matched all ten files from the earlier study byte for byte.

In the summary, the three numbers in each schedule give surface steps, soil exchanges and D6 steps per hour. The base schedule for the hour-specific trials is 6/6/12. The `at` suffix specifies the hours with one-minute routing, with `five` and `two` denoting alternate step lengths. The `local`, `up` and `interior` cases subdivide the surface calculation on OFE 9, OFEs 1–8 and all elements respectively, retaining ten-minute boundary transfers. The final unprefixed water and sediment fields describe OFE 9 at 03:00. Water intervals start at the indicated seconds within the hour and use ten-minute totals where steps align, otherwise native volumes. Hourly rows cover 03:00–06:00. Empty diagnostic fields indicate no corresponding solve. In the isolated solves, labels give the source of incoming mass, incoming water and outgoing water in order. The `p0` to `p100` series scales the ten-minute outflow from zero to 100%.

All five water ledgers passed. The largest surface step residual was 2.78 × 10⁻¹⁶ m. The largest daily residual over the histories for detachment less deposition and outlet delivery was 1.46 × 10⁻¹¹ kg. Checks included water continuity at each boundary, all five incoming and outgoing sediment classes, nonnegative station values, gross load changes along the 101 stations and agreement with daily records. The isolated solves reproduced their controls and left all output files unchanged.

The study-host archive `/home/workdir/scratch/blackwood-350.bIAMcKHh/study.tar.gz` contains the deck, source patches, scripts, previous output hashes and evidence. From a fresh extraction run `bash reproduce.sh /home/workdir/wepp-forest-rs` with the project Python environment, cached Cargo dependencies and CPUs 0–14 available. The script builds three diagnostic executables, runs the histories, redraws the figure and compares all five CSVs byte for byte. These diagnostic runs do not measure production speed.
