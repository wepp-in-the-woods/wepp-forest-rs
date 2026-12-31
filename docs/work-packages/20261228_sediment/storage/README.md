# Groundwater capacity and channel scaling in Blackwood Creek

28 December 2026 · [Interactive comparison](storage.html) · [Study plan](plan.md) · [Sediment package](../package.md) · [Earlier outlet calibration](../outlet/README.md)

[Follow-up on summer flows and flood sediment](../recession/README.md) · [Interactive diagnostics](../recession/recession.html)

**Use local contributing area as the first storage hypothesis. Hold adoption.** The location of storage changes the split between rapid overflow and delayed groundwater. A high daily discharge score can coexist with too much summer water, a dry week or too little flood sediment.

## Does allocating storage by area help?

The three 50 mm allocation cases have the same ten-day turnover and zero ordinary spring return. USGS recorded 133.03 million m³ during the storms and a minimum seven-day average of 0.0303 m³/s.

| Case | Overflow | Daily NSE | KGE | Seven-day min, m³/s | Storm volume, million m³ |
|---|---:|---:|---:|---:|---:|
| Original 1.66 mm | 95.0% | 0.671 | 0.821 | 0.0113 | 120.66 |
| Cumulative upstream | 79.0% | 0.696 | 0.823 | 0.0229 | 118.77 |
| Channel footprint | 46.5% | 0.732 | 0.815 | 0.0354 | 114.82 |
| Direct hill area | 26.3% | 0.745 | 0.807 | 0.0404 | 112.88 |
| Direct, half local spring | 26.3% | 0.739 | 0.816 | 0.0321 | 114.75 |
| Direct, all local spring | 26.2% | 0.724 | 0.830 | 0.0000 | 117.82 |

The largest 32 upstream catchments would receive 72% of added storage under cumulative weighting, yet their reaches take just 7.1% of direct hill recharge. In GW7, storage downstream cannot absorb groundwater before it spills upstream. The equivalent depth at one narrow channel exceeds 515 m under the 50 mm local case. A real producer should make the contributing area and storage volume explicit.

**Several water histories fit similarly.** Local 50 mm and 30 days led the 12-case grid by mean NSE and KGE (0.7783). The seven-day minimum was 0.0464 m³/s and July–September volume was 37.3% high. At 50 mm and ten days with half local return the score was 0.7772 and the minimum was close, but summer volume was still 35.2% high. Median summer decline was 0.186 versus 0.498 m³/s observed. Both matched the dates of 16 of 36 window maxima. The original summer bias was +7.5%. Investigate the spring-to-summer recession and shallow storage footprint before choosing capacity. Keep the zero, half and full return controls for qualification.

## Can channel area explain missing sediment?

At 50 mm and ten days, increasing K downstream raised storm delivery from 321 to 360 t. Reversing the trend yielded 287 t. Increasing C downstream yielded 307 t and decreasing it yielded 333 t. None hit even one window in the 50–150% band. Observed storm load was 13,238 t. Area is useful for geometry, but these gradients have little leverage on the deficit.

The two earlier uniform fits delivered 2,973 and 3,639 storm tonnes. K2power4 supplied only 202 of 5,228 t in the two 1986 floods while supplying 3,809 of 1,410 t on other days outside the 36 windows. For water years 1984–87 it supplied 687 t/year at the outlet and just 41.8% in 1986. The observed figures were 2,028 t/year and 77.7%.

During storms, 80–92% of wet intervals exceeded the shear threshold across the four area groups. Reach 821 was an exception. Its maximum was 7.3% of the threshold, it stored 267 t and it had zero pickup. Verify the flat profile there, but do not infer a network-wide failure to cross critical shear. Check channel source attribution and the flood hydrographs against field evidence before fitting further area laws. The results do not justify a bank erosion module on their own.

## Where the water goes

We routed 18 new water histories and retained three controls from the outlet study. All use the same 601 recharge passes, 315 reaches and original R3 settings. Six additional channel trials share the 50 mm, ten-day local-area water history. Two instrumented repeats check stress and erosion independently of the score.

The staged [GW7 implementation](../../20261228_groundwater/gw7/README.md) uses a finite store at each reach. It accepts local hillslope drainage and channel recharge. Withdrawal from the opening stock is the fraction 1 − exp(−1/T) each day. Ordinary spring flow returns the share f to the reach. The rest feeds the regional aquifer. Water over capacity spills locally the following day. Regional discharge enters at the gauge after channel routing. There is no direct transfer of shallow groundwater along the channel network.

The original mapped channel stores hold 44,234 m³ in total, or 1.664 mm over 26.579 km² of modeled hills. For a total target depth D in mm and allocation weights w, reach i receives capacity in m³ of

```text
C₀ᵢ = 0.6 m × mapped reference widthᵢ × lengthᵢ
Cᵢ  = C₀ᵢ + (D × basin area / 1000 − Σ C₀) × wᵢ / Σ w
```

Direct contributing area sums the original hill slots assigned to each reach. Sixteen reaches have none. They retain the footprint storage. Cumulative upstream area includes the entire upstream tree plus direct hills. We normalize it before distributing volume since summing across reaches counts a hill repeatedly. The footprint contrast uses length × width as the weight. A producer can divide capacity by the mapped footprint to obtain the existing `drainable_depth_m` field. This can be a very large equivalent depth over a narrow channel. It is neither a measured water table nor a literal aquifer thickness. Hydraulic width stays fixed.

## What area already controls

The [corrected Blackwood geometry](../../20261222_s7_wave1/blackwood11.md) uses Peridot’s regional Bieger widths based on flow accumulation at the reach head. Rebuilding upstream area changed 239 of the 315 widths. The outlet reference width changed from 0.6 to 5.3 m. This study’s cumulative area is calculated from the modeled hills at the bottom of each reach. Its outlet area differs from the 28.7802 km² terrain input at the terminal reach head. Neither should silently replace the other.

We verified the [original geometry hashes](../spatial/inputs.txt). The reference values are uniform across the network for the parabolic shape parameter (19.99), bare Manning n (0.03), routing Manning n (0.04), erodibility (10⁻⁶), critical stress (19 Pa) and available bed depth (900 m). These are deck assignments, with no reach-specific field calibration established here. [Channel parameter definitions](../../../usersum/channel-parameterization.md) describe the roles of bare and routing roughness. The R3 diagnostic records the actual stress divided by the model critical stress at positive interval-mean flow. The same stress serves both 300 s updates on each accepted MC4 water interval. Counting a wet interval once avoids double-counting time.

## Field evidence and limitations

[Nolan and Hill (1991), Table 12](https://pubs.usgs.gov/wri/1991/4054/report.pdf#page=33) estimated Blackwood’s average annual suspended-sediment budget over water years 1984–87. The estimates in metric tonnes per year were 106 from hillslopes, 343 and 625 from first- and second-order tributaries, 1,190 from main-channel banks and 163 net from the main bed. Their gross budget of approximately 2,420 fell to about 2,100 after an allowance for trapping by a gravel-extraction pond. These field-based estimates and assumptions carry uncertainty. The observed load record overlaps the field study and is not independent validation.

The [daily gauge series](../outlet/README.md) gives 2,028 t/year for those four water years. Water year 1986 carried 77.7% of the total. The field budget distinguishes mobile bed and eroding banks in nine main-channel sections. R3 tracks new substrate erosion plus deposition and release of loose material in a fixed section. It has no explicit bank collapse mechanism. The modeled network includes tributaries. Assigning all measured bank erosion to modeled bed detachment would confound the source categories. Nor does the budget establish the mechanism of an individual flood.

[Regional hydraulic geometry](https://doi.org/10.1111/jawr.12282) supports drainage area as a predictor of channel dimensions. [Gravel-bed measurements](https://doi.org/10.1029/2004WR003692) link reference Shields stress to gradient. They do not supply a universal relationship between area and dimensional R3 critical stress. Treat paired area trends as sensitivity tests. Seek cross-sections, substrate and bank material evidence before imposing such a rule.

## Replay and verification

Use the project Python environment, GNU time and Cargo. Follow the [original generation instructions](../outlet/README.md#reproduction) through the three groundwater controls. The scratch run below reuses those results. The staged executable is pinned by SHA-256. Code lives under the sediment package and runs from the repository root.

```sh
A=docs/work-packages/20261228_sediment/storage
P=.venv/bin/python
Z=/workdir/scratch/blackwood-outlet.0LSraUCd
X=/workdir/scratch/forest-gw7.NlLtB1IY
E=$X/pair/wepp_forest_rs_261228
R=$(mktemp -d /workdir/scratch/blackwood-storage.XXXXXXXX)
sha256sum --check docs/work-packages/20261228_groundwater/gw01/observations.sha256
"$P" -B "$A/study.py" "$Z" "$E" "$R" 6 7
"$P" -B "$A/channel.py" "$Z" "$E" "$R" area
bash "$A/trace.sh" "$X" "$Z" "$R"
"$P" -B "$A/analyze.py" "$Z" "$R" "$R/results"
"$P" -B "$A/exposure.py" "$Z" "$R" "$R/results"
diff -rq "$A/results" "$R/results"
"$P" -B "$A/report.py"
```

The original run used `/workdir/scratch/blackwood-storage.xFn4SiJH`. The [water driver](study.py) accepts concurrent jobs and threads per job. The [channel trials](channel.py) use five threads each. The [diagnostic patch](exposure.patch) applies only to the isolated GW7 scratch sources. The [exposure check](exposure.py) compares six output files byte for byte per repeat and independently sums fresh erosion to the daily network budget. The [reduction](analyze.py) checks hill assignments, recharge projections, stock and flux balances, interval and daily outlet quantities, particle classes and reach bed changes. Reported overflow is generated spill divided by total shallow inflow including recycled channel recharge. Final pending spill can differ from water already admitted to the surface.

[Scores](results/scores.csv) · [Daily flows and loads](results/daily.csv) · [Event volumes, daily maxima and timing](results/events.csv) · [Seasonal discharge](results/seasonal.csv) · [Budgets](results/budgets.csv) · [Checks](results/checks.csv) · [Reach values](results/reaches.csv) · [Stress by area](results/exposure.csv)

Daily discharge is m³/s and loads are kg. The table uses the 3,925 dates with USGS suspended load from January 1982 through September 29, 1992. Model sediment is total export. There is no correction for the 8.12% smaller modeled area or bedload. July–September decline is the median over years of the July 1–7 mean minus the September 23–29 mean. Scoring uses all observations including estimated flows. It retains the [earlier log objective](../calibration/plan.md) and the mean of daily flow NSE and KGE. Water balances and spill cover all 4,749 days, including warmup. Neither the short in-sample comparison nor the development timings qualify GW8.

All eight result tables reproduced byte for byte. The previous outlet reduction with ten-day turnover also reproduced exactly. The largest absolute daily basin water residual was below 0.172 m³ across the 27 histories. The maximum full-history absolute net water residual was 2.30 m³. Maximum absolute network sediment residuals were 6.01 × 10⁻⁸ kg daily and 2.74 × 10⁻⁶ kg cumulative. Both stress repeats reproduced the original gauge, reach, water and sediment files exactly.

The 24 new uninstrumented routes ran concurrently in batches on this host. Elapsed times ranged from 123 to 160 s per watershed. They used 17,287 CPU seconds combined with a maximum 384 MiB resident per process. Two diagnostic runs used a further 1,402 CPU seconds. These figures describe throughput during the investigation. They are outside the paired release benchmark.
