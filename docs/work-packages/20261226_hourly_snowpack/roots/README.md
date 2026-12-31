# How far does Cedar’s forest draw down the deep soil?

27 December 2026 UTC · [Hourly snowpack](../package.md) · [Plan](plan.md) · [Soil contacts](../contacts/README.md) · [Reproduction](#reproduction) · [Follow-up Kcb sensitivity](../kcb/README.md)

**The simulated 600–1,400 mm interval on Cedar hill 1 lost a median 368 mm between June 30 and September 30.** The 1994 loss was 469 mm, the largest of 21 summers. In August 1994 that interval supplied 94% of plant water uptake while the deepest 200 mm remained almost full. Root access and drainage both matter to the autumn starting condition.

The forest maximum was 2 m on hill 1. Roots reached the 1.6 m profile bottom throughout the simulation. Replacing land-use hydraulic overrides with the project source values left nearly the same summer storage loss. Keep the 2 m maximum while investigating how unmet plant demand moves downward and how vertical and lateral drainage compete.

## How much moves?

All stocks are modeled water above the wilting reserve, including any ice. All depths and transfers below are mm. None of the September endpoints contained ice in the interval. The [annual pairs](years.csv) use June 30, September 30 and December 31 of each year, 1982–2002 at Cedar. Each loss or gain is computed within a year before taking medians. Results use distributed hydrology on the existing prepared soils unless labeled otherwise.

| Area | Median June | Median September | Summer loss, median (range) | Autumn gain, median (range) |
| --- | ---: | ---: | ---: | ---: |
| Cedar hill 1 | 471 | 77 | 368 (144–469) | 386 (144–471) |
| Cedar sample, 44 hills | 425 | 93 | 313 (91–396) | 316 (179–438) |

The four deep cells on hill 1 together hold 472.89 mm at their modeled upper limit and 79.18 mm at field capacity. September ended below that field capacity in 11 of 21 years. The profile can start summer with nearly 394 mm above field capacity in this interval alone. How long this water remains accessible to plants deserves independent scrutiny.

### The wetting and drying sequence in 1994

[End-of-month stocks](layers.csv) for hill 1. Each row is a layer measured from the ground surface.

| Depth in mm | Jun | Jul | Aug | Sep | Oct | Nov |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600–800 | 113.7 | 0.0 | 0.0 | 0.0 | 56.5 | 114.3 |
| 800–1,000 | 116.0 | 24.8 | 0.0 | 0.0 | 60.8 | 116.4 |
| 1,000–1,200 | 120.8 | 120.8 | 0.1 | 0.0 | 63.3 | 121.1 |
| 1,200–1,400 | 120.9 | 120.9 | 60.1 | 2.0 | 87.2 | 121.1 |
| **600–1,400** | **471.3** | **266.5** | **60.3** | **2.1** | **267.8** | **472.9** |
| 1,400–1,600, below the interval | 120.9 | 120.9 | 121.0 | 84.5 | 121.1 | 121.1 |

Drying progressed down through the profile. At the start of October 26, the middle interval held 4.97 mm on hill 1. Across the sample it held 42.04 mm. The October 26–27 storm added 196.19 mm to this interval across the sample, about 75% of the 261.89 mm full-profile gain. Only 2.08 mm reached the channels. On November 25, 1999, the same sampled interval already held 373.89 mm at opening. The storms differed in forcing as well as initial state.

## How did the water leave?

The [daily balance](summer.csv) sums the model’s hourly transfers at the two faces of the interval on hill 1. Net downward flux across 600 mm enters. Net downward flux across 1,400 mm leaves but remains inside the soil profile. Lateral withdrawal is water actually taken from these layers. The column demand that produced it can include other layers.

| 1994 | Opening | Net in at 600 | Net out at 1,400 | Lateral | Root uptake | Closing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| July | 471.31 | 5.97 | 39.68 | 53.96 | 117.10 | 266.54 |
| August | 266.54 | 0.00 | 38.91 | 28.80 | 138.58 | 60.25 |
| September | 60.25 | 0.00 | 16.71 | 5.44 | 36.05 | 2.05 |
| **Summer** | **471.31** | **5.97** | **95.30** | **88.20** | **291.73** | **2.05** |

Many hours move water down into a nearly full bottom layer and immediately redistribute excess upward. Gross traffic at 1,400 mm exceeded 54,000 mm **in each direction** during the three months. The net was 95.30 mm. This is repeated accounting of stored water in sequential updates. Interpreting gross transfers as physical throughflow would badly overstate drainage. See the [time-step investigation](../contacts/README.md).

### Why the deep roots draw so much

The [plant routine](../../../../src/continuous/perennial.rs) caps established root depth by both the crop maximum and available soil. The [uptake routine](../../../../src/continuous/uptake.rs) first uses water across the root zone to condition plant demand. After interception, it visits layers from the top down. At each depth it subtracts actual uptake so far from the cumulative target. A dry layer can pass its unmet demand to deeper layers.

With rooting depth R and remaining plant demand D, the nominal cumulative target down to z is `D × (1 − exp(−3.065 × min(z,R)/R)) / 0.953346`. Subtract the targets at the two faces to get the interval's share before redistribution of unmet demand. At R = 1.6 m the share is 26.1%.

* Hill 1 took 427.60 mm from the entire profile in July–September 1994. The nominal share for 600–1,400 mm was 111.41 mm. Actual withdrawal was 291.73 mm, or 68.2%. In August the interval supplied 138.58 of 147.94 mm.
* Across all sampled Cedar OFEs, the corresponding 1994 amounts were 103.36 mm nominal and 223.78 mm actual. Across all 21 summers the means were 97.46 and 177.69 mm.
* The difference measures redistribution under the current equations. It cannot predict how much water would remain in October if root uptake were constrained. Water left behind could also drain, evaporate or supply later demand.

## Are the forest root limits correct?

The [project inventory](management.csv) joins the NoDb OFE land-use keys to plant definitions in the staged management files for all 864 Cedar and 601 Blackwood hills. The [run audit](audit.csv) checks daily active values on the 75 Cedar and 103 Blackwood OFEs that were replayed.

| Forest assignments | 2.0 m | 0.3 m |
| --- | ---: | ---: |
| Cedar evergreen and mixed | 1,880 | 5 |
| Blackwood evergreen | 1,923 | 0 |

[Five Cedar exceptions](exceptions.csv) are hill/OFE 351/1, 395/2, 547/4, 556/2 and 561/2. All carry NoDb key 42, mapped to Old_Forest, but their decks contain For_2276 at 0.3 m. Blackwood uses that plant identity for developed land. In the sampled 561/2, the model actually used 0.3 m over 1.6 m of soil. The discrepancy is present in the supplied management file. Its cause and the intended historical assignment remain open. Preserve the archive and reconcile the OFE assignments before regenerating it.

Every sampled forest OFE configured at 2 m reached its profile limit to within 0.001 mm at the daily uptake call. Those limits ran from 1.56 to 1.62 m at Cedar and 0.30 to 1.80 m at Blackwood. Both Blackwood hill 1 OFEs used 0.97 m. Raising the maximum would leave the depth cap in place.

## What changed without the land-use hydraulic overrides?

The [paired experiment](panel.py) restores each project source horizon's vertical saturated conductivity and horizontal multiplier. It retains the explicit 200 mm split, partial bottom, soil water limits, basal contact, surface conductivity adjustments during storms, vegetation and erosion parameters. This isolates the hydraulic part of specialization. A full land-cover replacement would also change root depth and demand. No fire treatment was tested.

| Sample and quantity in mm | Distributed prepared | Distributed source | Standard prepared | Standard source |
| --- | ---: | ---: | ---: | ---: |
| Cedar June–September loss, 1994 | 372.20 | 371.61 | 372.28 | 371.96 |
| Cedar mean summer loss, 1982–2002 | 284.90 | 284.18 | 285.38 | 284.90 |
| Cedar delivery, 26–27 Oct 1994 | 2.08 | 3.57 | 1.92 | 1.95 |
| Cedar delivery, 25 Nov 1999 | 30.06 | 30.72 | 31.61 | 32.08 |
| Blackwood delivery, 1 Jan 1997 | 228.11 | 233.15 | 219.20 | 225.39 |
| Blackwood annual ET, 1982–2025 | 603.71 | 614.77 | 603.19 | 614.02 |

[Event results](events.csv) are terminal surface, lateral and baseflow deliveries per unit sampled area. Cedar’s additional October delivery came largely from surface flow, 0.18 → 1.63 mm distributed. Lateral export decreased from 0.54 to 0.51 mm. Standard produced zero surface delivery on those two days in either case. On hill 1 alone the distributed summer loss changed from 469.26 to 468.78 mm and October delivery fell by 0.11 mm. The aggregate change does not resolve the flood deficit.

At Blackwood on 1 January, distributed surface flow rose by 9.55 mm and lateral flow fell by 4.51 mm. Their partial cancellation matters when evaluating the [existing flood concern](../partial/README.md). These results provide no new routed discharge or sediment estimate. The [N5 observation results](../n5/README.md) remain the reference.

## Recommended next comparison

1. Keep both input cases, with source hydraulics as the baseline for new process diagnostics. Resolve the five management discrepancies independently. Defer fire effects, production changes and calibration. Check uptake by layer on the [uniform slope under subdivision](../donor/README.md). Track whether the same potential demand encounters different moisture deficits and whether that accounts for the 50 mm/year ET difference.
2. Use matched initial stocks to test simultaneous vertical and lateral drainage in a column. Compute both rates from existing layer properties and moisture, limit their combined withdrawal to available water, and retain the depth of the actual lateral withdrawal. Check the [analytical competition benchmark](../contacts/README.md#competing-losses) and the July–November balance. Track the gross vertical recycling and the net water that crosses each face. Measure whether earlier autumn activation costs summer storage, uptake or November flood performance.
3. Keep routing resolution separate from OFE grouping. A proposed flux law should converge under time and space refinement before any coupled evaluation. Run the same equations at Cedar and Blackwood under the [existing protection criteria](../qualification.md#shared-melt-physics-and-blackwood-protection). Seek measured seasonal ET and profile moisture before changing root access or adding stores. Simulated withdrawals alone cannot establish whether uptake was excessive.

## Reproduction

Use the [same-layer archive](../lateral/README.md#reproduction) built from Rust `69ba651b` with the N5 observer, partial bottom cells, active frost, corrected percolation and same-layer transfer in scratch. Both arms keep the [N5 Both settings](../n5/methods.md), smoothed temperature, zero-offset hourly Harder–Pomeroy, single-layer snow, albedo 0.50 and fixed hydrology including Blackwood S12 precipitation ×1.20. The full simulated histories are 1980–2003 for Cedar and 1980–2025 for Blackwood. Seasonal summaries use the earlier [uniform slope](../donor/README.md) years at Cedar and the full post-1981 interval at Blackwood. Those years describe the model's behavior, including years without coincident observations.

Run from the repository root with Cargo, the [project environment](../../../python.md) and the two archived WEPPpy projects under `/wc1/runs`. The project-wide inventory uses the staged one-plant-per-OFE management layout in these two projects. Only the systematic sample was simulated. It covers 4.27% of Cedar and 4.59% of Blackwood. Panel depths are area means over all sampled OFEs. Where Blackwood soils stop within the 600–1,400 mm interval, only the existing portion contributes. Shallower soils contribute zero.

```sh
set -eu
r=docs/work-packages/20261226_hourly_snowpack/roots
prior=/workdir/scratch/forest-link.074jg3
work=$(mktemp -d /workdir/scratch/forest-roots.XXXXXX)
py=.venv/bin/python
"$py" -B "$r/build.py" "$prior" "$work"
"$py" -B "$r/panel.py" "$prior" "$work" 40
"$py" -B "$r/summer.py" "$prior" "$work"
"$py" -B "$r/extract.py" "$work" 12
"$py" -B "$r/summary.py" "$prior" "$work" "$work"
"$py" -B "$r/ledger.py" "$work" "$work"
"$py" -B "$r/management.py" "$work"
for file in "$r"/*.csv; do cmp "$file" "$work/$(basename "$file")"; done
```

* The [daily observer](build.py) brackets the actual plant withdrawal. All 150 prepared passes matched archived bytes. The other 150 histories use matched, checksum-verified source soil files. The [hourly observer](summer.py) independently matched both distributed hill 1 passes over the full history.
* [Extraction](extract.py) checks each profile against reported water less the wilting reserve, and checks stock debits against plant ET less intercepted water consumed. Maximum absolute differences were below 0.000064 and 0.000058 mm respectively. Standard stock rounding contributes to the latter. [Aggregation](summary.py) checks control fluxes and SWE against the archive.
* [Daily interval accounting](ledger.py) uses stock differences during percolation and upward redistribution plus recorded lateral withdrawals. Changes before the first hourly update are recorded separately. They sum to less than 1e−10 mm in magnitude in July–September 1994. Maximum absolute daily closure error through November was below 3e−13 mm. [Management checks](management.py) matched the configured root maxima in every sampled case. Repeating extraction and analysis reproduced all seven CSV files byte for byte.
