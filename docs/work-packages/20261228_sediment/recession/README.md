# Summer recession and the 1986 sediment floods at Blackwood Creek

28 December 2026 · [Interactive report](recession.html) · [Sediment package](../package.md) · [Storage trials](../storage/README.md)

**Hold the fit.** With 50 mm of shallow storage and 30-day turnover, regional groundwater alone exceeds observed streamflow during every summer’s lowest measured week. During the two major 1986 floods the simulated channel network gains sediment while the gauge records a large suspended load. The evidence supports checking the source and timing of the water and sediment before changing the regional recession coefficient, channel erodibility or settling.

## Flow at the gauge

Take July 1 through September 29 in each of 1982–92 so every summer has 91 days. Use the earliest seven consecutive days with the lowest observed mean in each summer, recomputing each sum to resolve ties consistently. Keep those dates for all cases. These are eleven paired comparisons. Selecting each simulation’s minimum independently would allow a good match in the wrong week. The prior study used all available July–September dates for its seasonal volume.

All values below are eleven-week means in m³/s. USGS recorded **0.0709**. Regional discharge enters below the channels. The final two columns isolate regional discharge from the water present on July 1.

| Shallow capacity, turnover, ordinary local return | Gauge simulation | Routed | Regional | Both opening stores | Regional opening alone |
|---|---:|---:|---:|---:|---:|
| Original 1.66 mm, 10 d, 0% | 0.0287 | 0.0069 | 0.0218 | 0.0175 | 0.0164 |
| Local 50 mm, 10 d, 0% | 0.1539 | 0.0003 | 0.1535 | 0.1000 | 0.0856 |
| Local 50 mm, 30 d, 0% | 0.1424 | 0.0011 | 0.1413 | 0.1081 | 0.0664 |
| Local 50 mm, 10 d, 50% | 0.1124 | 0.0120 | 0.1004 | 0.0724 | 0.0640 |

The original case runs low in all eleven weeks. All three 50 mm cases run high in all eleven. A close overall minimum in the half-spring trial concealed a systematic error on matched dates. Capacity and return location both matter. The different turnover times also change which stock holds the water in July.

In the 30-day case May discharge averages 2.35 against 3.17 m³/s. June is 8.6% low, then July and August are 18.5% and 31.2% high. September averages 0.306 against 0.108 m³/s. Autumn storms affect the September mean. The low weeks help isolate the slow contribution. On July 1 the mean regional stock is 64.18 mm. Draining that stock alone gives 0.0664 m³/s during the low weeks. Letting the opening shallow stores drain into it adds 0.0417 m³/s. Subsequent recharge adds another 0.0331 m³/s. With just the two opening stocks, regional discharge exceeds measured total flow in ten summers. The exception is 1983.

### Accounting for stored water

Use basin-equivalent mm over 26.579114487 km². For an opening regional stock S and the fixed a = 0.0002292524618882221 mm⁻¹ d⁻¹, one day leaves S / (1 + a S) before new deep seepage arrives. Release is the difference. Without further seepage, the stock after t days is S₀ / (1 + a S₀ t). For the second calculation add the July 1 deep seepage multiplied by exp(−t/T) **after** each daily release, starting at t = 0. All reaches within a run have the same shallow turnover T and local fraction. This captures drainage of the opening shallow inventory without subsequent channel or hill recharge.

[The reduction](water.py) checks the actual stock recurrence, the shallow withdrawal, the gauge split and the sum of all 601 recharge passes. These are nested calculations for the regional store alone. Routing and pending overflow stay out of both. The increments depend on calculation order because recession is nonlinear. They cannot identify the age or origin of individual water molecules. The recession coefficient itself comes from mixed summer streamflow on this record. No independent observation separates aquifer gain from channel discharge.

## Sediment available during the floods

USGS reported 2,373.85 t suspended during February 13–22 and 2,853.91 t during March 6–11. The 30-day case exported 20.81 and 7.70 t of total sediment. To avoid reusing the February inventory in March, take **February 13 through March 11, including the lull**, as one continuous accounting period. USGS recorded 12.933 million m³ and 5,246.72 t. All masses below are metric tonnes.

| History | Water, million m³ | Outlet | Net stock gain | All opening material + new inputs | Supply ceiling at recorded pickup |
|---|---:|---:|---:|---:|---:|
| Original | 11.006 | 38.61 | 119.24 | 2,554 | 314 |
| Local 50 mm, 10 d | 10.301 | 30.64 | 112.04 | 2,312 | 280 |
| Local 50 mm, 30 d | 10.702 | 35.41 | 116.17 | 2,425 | 301 |
| Half local return | 10.392 | 34.06 | 114.86 | 2,424 | 296 |
| Double K, settling ×0.1 | 10.301 | 220.85 | 212.31 | 6,176 | 511 |
| Double K, settling exponent 4 | 10.301 | 289.03 | 449.10 | 12,567 | 802 |

In the 30-day case, hill inputs (108.66 t) plus fresh channel erosion (42.91 t) equal export (35.41 t) plus the increase in loose and suspended stock (116.17 t), within rounding. The outlet load includes 15.15 t from hills and 20.26 t of channel origin. Of the total, 10.90 t had passed through loose storage, including possible pickup within the same storm. These classifications overlap.

The simulated load divided by combined gauge volume is 3.31 mg/L versus 405.70 mg/L observed. The 17% water shortfall alone cannot explain this disparity at fixed concentration. Changing peak flow can also change erosion, entrainment and transport, so this ratio cannot rule out a hydraulic cause.

### Inventory and pickup

Only count external hill supply, fresh substrate erosion and opening loose and suspended material. Incoming loads at internal reaches include upstream exports. Adding them would count the same material repeatedly. The largest possible contribution from the opening loose bed at recorded pickup is the sum of min(opening mass, gross pickup) over each of the 315 reaches and five particle classes. Each grain from that stock must leave its own bed at least once to reach the outlet. Deposits and repeated release can inflate gross pickup. Adding this generous maximum to fresh inputs and opening suspension gives a ceiling before downstream losses. It applies only to the measured flux history.

The 30-day run opens with 2,273.72 t on the bed. Gross pickup of 511.96 t can include at most 149.37 t from that inventory. Of 628.07 t gross deposition, 24.84 t was explicit capacity rejection. Other deposition includes material retained or redeposited during exchange. Neither gross quantity counts unique grains. The exponent-4 trial starts with 11,828.54 t on the bed, but at most 64.20 t could have come from it. That trial produces 629.47 t of fresh erosion and retains another 449.10 t overall. Increasing erosion can build inventory without delivering it during floods.

## What the surveys can resolve

[Hill, Hill and Nolan (1990), Table 5](https://pubs.usgs.gov/of/1989/0618/report.pdf#page=17) report changes between summer surveys. Their bank displacement is area change divided by bank height. The [transcription](surveys.csv) includes 18 sections with at least one bank measured in 1985–86. Suffixes denote the ending summer. Blank fields are unavailable. Exclude combined 1984–86 changes. Match both banks across all three consecutive annual intervals at 15 sites. Add signed left and right movements within a section, positive for net retreat. Weight sections equally.

| Summers | Net retreat | Median summed displacement | Mean | Median excluding 110, 115 and 120 |
|---|---:|---:|---:|---:|
| 1984–85 | 8/15 | 0.004 m | 0.026 m | −0.054 m |
| 1985–86 | 12/15 | 0.134 m | 0.644 m | 0.0945 m |
| 1986–87 | 6/15 | −0.021 m | 0.009 m | −0.015 m |

Sections 110, 115 and 120 account for 7.464 of 10.724 m of summed **positive** bank movements at matched sites in 1985–86. The bed filled by 35, 58 and 195 mm respectively. [Table 8](https://pubs.usgs.gov/of/1989/0618/report.pdf#page=21) groups those sections. Three bank samples had 99%, 21% and 99% finer than 2 mm, compared with 21% for the bed. The table does not match individual samples to retreats. The size cutoff does not identify suspended load.

[Nolan and Hill (1991), Table 12](https://pubs.usgs.gov/wri/1991/4054/report.pdf#page=33) estimated 1,190 t/year from main-channel banks and 163 t/year net from the main bed in water years 1984–87. The surveys underpin this interpretation and do not independently validate that budget. Survey intervals cover both floods and other flows. No conversion from displacement to event mass or correspondence between field sections and modeled reach IDs is justified here. R3 uses fixed geometry and has no explicit bank collapse mechanism.

## Next decision

1. Retain local contributing area as the storage hypothesis. Trace the May shortfall and July opening inventories through snow release, bottom drainage, local overflow and regional recharge before varying the recession rate.
2. Check rain and melt timing and the peak hydrographs for both 1986 floods. Match surveyed channel sections, material and trapping features to modeled reaches before using area to assign erodibility. A distinct bank source remains a hypothesis.
3. Keep the original R3 and groundwater controls for GW8. No parameter adoption, new process or qualification in this study.

## Reproduction

Use the [outlet generation](../outlet/README.md#reproduction) and [storage study](../storage/README.md#replay-and-verification) through the channel trials and reduction. The paths below identify the completed study on this host. Substitute the corresponding scratch directories for regenerated runs. Use the uninstrumented GW7 scratch source in X. Run from the repository root with the project Python, Cargo and GNU time.

The experimental executable is Forest-RS a800d3e4 with GW5–7 patches. All six histories use the same 601 recharge passes from the Blackwood Rule run, distributed D6, nominal anisotropy 25, survey K where mapped and 0.10 mm/h otherwise, Kcb 0.95, Daymet ×1.20, hourly Harder–Pomeroy with pack and frost. Preserve 1980–92, including the two initial years. Use the existing 3,925 dates from January 1, 1982 through September 29, 1992 and existing event masks. The two double-K cases use 50 mm and 10 days, zero ordinary local return, K doubled from 0.000001 and unchanged 19 Pa critical stress. [USGS 10336660](../outlet/README.md) includes estimated daily flows. Suspended load parameter 80155 uses 907.18474 kg per US short ton. Model export includes all particle classes and the modeled area is 8.12% smaller. No rescaling or holdout. Flood sampling and unobserved bedload limit direct comparison.

```sh
N=docs/work-packages/20261228_sediment/recession
X=/workdir/scratch/forest-gw7.NlLtB1IY
Z=/workdir/scratch/blackwood-outlet.0LSraUCd
R=/workdir/scratch/blackwood-storage.xFn4SiJH
Y=$(mktemp -d /workdir/scratch/blackwood-recession.XXXXXXXX)
sha256sum --check docs/work-packages/20261228_groundwater/gw01/observations.sha256
bash "$N/trace.sh" "$X" "$Z" "$R" "$Y"
.venv/bin/python -B "$N/water.py" "$Z" "$R" "$Y/results"
.venv/bin/python -B "$N/sediment.py" "$Z" "$R" "$Y" "$Y/results"
diff -qr "$N/results" "$Y/results"
.venv/bin/python -B "$N/report.py"
```

For a reduction only, use Y=/workdir/scratch/blackwood-recession.YRr2JwLx and skip trace.sh. To rebuild just the standalone report use the final command. [Survey PDF](https://pubs.usgs.gov/of/1989/0618/report.pdf) SHA-256 is `ccd943525aaeae7646992f9209a89359b373f73ee6ad77857a6d8b0adcf40186`. Compare the transcription with printed pages 12–14.

[The scratch patch](source.patch) records capacity rejection within R3 and writes 18 little-endian f64 values in kg per day, reach and class in 1986. See [the reader](sediment.py) for field order. [Checks](results/checks.csv) compare each 4,749-day budget and five Parquet files byte for byte with the original. They verify upstream transfers, opening and closing continuity, class and hill-origin balances, source subsets and daily agreement with the network budget. The largest absolute class discrepancy was 2.35 × 10⁻⁸ kg or less. All masses were nonnegative. The seven tables reproduced exactly, including [events](results/events.csv), [daily channel totals](results/daily.csv), [bank summaries](results/banks.csv), [summer windows](results/summer.csv), [months](results/months.csv) and [daily water](results/water.csv). Rates are m³/s unless units appear in the field name. Channel net is the routed residual after surface, lateral, local spring and admitted overflow inputs. It includes storage changes and channel losses.

The first batch stopped after recording 1986, before final publication. All six 1986 binaries matched the completed repeats. Only the completed batch supplies the verification and costs. Six concurrent routes at seven threads each took 125–134 s per process, 4,364 CPU seconds combined and at most 396 MiB resident per process. These instrumented runs do not qualify release performance.

## References

Hill, B. R., Hill, J. R., & Nolan, K. M. (1990). *Sediment-source data for four basins tributary to Lake Tahoe, California and Nevada, August 1983–June 1988* (Open-File Report 89-618). U.S. Geological Survey. [https://doi.org/10.3133/ofr89618](https://doi.org/10.3133/ofr89618)

Nolan, K. M., & Hill, B. R. (1991). *Suspended-sediment budgets for four drainage basins tributary to Lake Tahoe, California and Nevada, 1984–87* (Water-Resources Investigations Report 91-4054). U.S. Geological Survey. [https://doi.org/10.3133/wri914054](https://doi.org/10.3133/wri914054)
