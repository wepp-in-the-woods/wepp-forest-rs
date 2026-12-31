# R1 · Where does Cedar Creek’s hillslope water go?

29 December 2026 · [Interactive report](hillslopes.html) · [R campaign](../package.md) · [R0 control histories](../r0/README.md#control-histories) · [Vegetation comparison](../cover.md)

**Decision for review.** Carry both assignments into R2. Use B as the starting point for geological changes. Reassigning soil changes autumn water delivery in both directions. The experiment still gives exposed bedrock mineral-soil storage. It cannot establish the response of a soil-free boundary or an improvement at the gauge.

## What changed

A repeats the historical map unit across each hill. B uses the unique leading survey unit in each overland flow element (OFE). The same 102 hills ran twice from January 1980 through December 2003. The first two years initialize the model. Annual statistics cover 22 complete calendar years. The flood comparison uses the 23 nonoverlapping October and November weeks from [R0](../r0/results/events.csv). Peak dates come from USGS 14139700 within the trimmed observation record ending 29 September 2003. Asterisks in the report identify windows containing estimated observations.

The 68 candidate hills cover 240.85 ha, or 12.51% of the modeled basin. Each depth below uses their modeled area. Surface plus lateral is terminal hillslope delivery to the stream network. Basal recharge has a separate groundwater pathway. No new channel or groundwater routing was run.

| Measure in mm | A | B | B minus A |
| --- | ---: | ---: | ---: |
| Saturated capacity | 1,007.55 | 999.27 | −8.28 |
| Field capacity | 245.22 | 229.84 | −15.38 |
| September mean soil water | 539.76 | 509.49 | −30.26 |
| Annual surface | 1,478.45 | 1,514.71 | +36.26 |
| Annual lateral | 1,210.05 | 1,181.68 | −28.37 |
| Annual recharge | 333.79 | 331.26 | −2.53 |
| Annual ET | 693.15 | 687.82 | −5.33 |
| Surface plus lateral across 23 weeks | 2,775.27 | 2,819.39 | +44.12 |

The [paired results](results/paired.csv) show 25 hills with higher autumn delivery, 34 lower and nine unchanged. Giving each hill equal weight increases the mean change to +67.11 mm. By area the 64 majority hills gained 54.90 mm and the four plurality hills lost 34.67 mm. For the eight hills entering 61829 the area mean was +9.00 mm and the equal-hill mean was −2.20 mm. Keep both denominators visible. See [group comparisons](results/impact.csv).

The area-weighted increase of 1.59% represents 5.52 mm spread over the entire modeled basin before routing. R0 found a cumulative signed gauge deficit of about 1,882 mm. This scale comparison holds all other hills unchanged. The extent, travel times and groundwater returns differ between these quantities. The 5.52 mm cannot be credited directly against the gauge deficit.

## Why the effects differ

Three of the lower OFEs on hill 612 switch from Lastance to Zygore. The two modeled profiles have similar pore capacity but differ in field capacity (96 versus 299 mm) and horizon K (100.8 versus 32.4 mm/h). September water increases by 244 mm and cumulative autumn delivery by 1,222 mm. On hill 733 Kinzel and Lastance replace parts of Zygore. September water decreases by 205 mm and delivery by 1,091 mm. Neither case depends on removing the R horizon in 61829.

Across the 68 hills, changes in field capacity and September water have a [Spearman correlation](results/responses.csv) of +0.95. Changes in autumn delivery track September water (+0.75) more closely than saturated capacity (+0.55). The correlations describe co-varying properties including depth, fragments, albedo, storage and conductivity. September water is a seasonal indicator. Use the actual opening stocks to interpret a particular event.

In 15 of the [23 weeks](results/windows.csv), B increased candidate-area delivery. The mean change was +1.92 mm per week, ranging from −15.60 to +9.39 mm. The largest single-hill absolute change occurred on hill 612 in the week centered on 11 November 1995, from 133.64 to 280.50 mm. The candidate-area mean decreased 12.00 mm that week.

| Seven-day surface plus lateral export in mm | October 1994 A → B | November 1999 A → B |
| --- | ---: | ---: |
| 68 hills, by area | 21.83 → 19.37 | 197.36 → 203.65 |
| Hill 149 | 3.11 → 19.81 | 187.68 → 148.48 |
| Hill 793 | 46.09 → 7.00 | 197.79 → 252.25 |

- **149, terminal.** OFE 5 has 75% coverage by 61829 and estimated outcrop of 41.25%. B also replaces OFEs 1 and 4 with Lastance. In November 1999, OFE 4 opened with 520 mm instead of 891 mm. Incoming lateral water at OFE 5 increased from 60.88 to 148.03 mm while whole-hill delivery decreased by 39.20 mm. The receiving area is only one fifth of the hill.
- **793, interior.** All pixels on OFE 2 belong to 61829, giving 55% estimated outcrop. Its mean grade is 23.43 percentage points steeper than the donor. Another 165.36 m lies downslope, with 141.75 m equivalent non-outcrop length. The unchanged donor supplied 53.84 mm in both November runs. OFE 2 opened with 722.86 versus 590.63 mm and passed 120.56 versus 44.70 mm laterally to OFE 3. Delivery at the toe increased 54.46 mm. These totals cannot identify the fate of individual parcels.

Inspect [A](results/local_A.csv) and [B](results/local_B.csv) at each OFE and the [paired weeks](results/events.csv) at the toe. The report presents the observed and historical routed basin depths as context. No OFE discharge measurements were available.

## Cohort and controls

The [R0 selection](../r0/README.md#transition-cohort) preserves all seven reported 61829 identities. The entirely forested donor screen recovers the reported count of 54 hills entering 61859. The original 54 IDs remain unavailable. Hill 790 belongs to both groups. Add 525, 553, 556 and 725 for mixed donor pixels under forest management. Keep 133, 224, 396 and 792 separate for plurality receivers. None of the selected OFEs has a tie. The union contains 68 hills and 307 OFEs. Hills 615, 640 and 790 each have two entries. The [71 entries](results/contacts.csv) include eight into 61829 and 63 into 61859. R0 flags rock on both sides in 60 of 67 majority contacts.

Add historical diagnostic hill 1, a single OFE with 4.22% estimated outcrop. Include every multi-OFE evergreen hill with forest specialization throughout, no assigned or pixel-derived outcrop, and unambiguous Lastance leaders (61787 or 61788) throughout. These 33 controls span project slopes of 3.0–57.3% versus 14.9–61.0% for candidates. Absence of recorded outcrop allows rubble and coarse fragments.

[Match](results/matches.csv) using project elevation within 100 m and project slope within 10 percentage points. Minimize the sum of squared normalized differences in elevation, slope, wrapped aspect divided by 180°, log length ratio and log area ratio. Use the lower WEPP ID on ties. Reuse controls. Distances are independent of hydrologic outcomes. For 15 unsupported candidates, display the nearest hill for orientation and exclude it from the [matched comparison](results/paired_controls.csv). Among 53 supported candidates using 14 distinct controls, historical September soil water averaged 547 versus 299 mm. Lastance dominates the controls. This comparison cannot isolate a rock effect.

## Terrain and material

[Terrain reconstruction](terrain.py) links the [410 OFEs](results/ofes.csv) and [308 internal boundaries](results/boundaries.csv) to the R0 pixel grid, TOPAZ IDs, survey footprints and the 371-reach network. Footprint fractions weight survey component percentages, including 55% rock in 61829 and 25% in 61859. These are spatial expectations. SSURGO does not map individual outcrops within the polygons. Rubble, within-horizon fragment volume and lithic contact depth are different quantities. A blank contact means no restriction row for the selected component. R0 documents the [survey coverage and direction checks](../r0/README.md#spatial-support-and-direction).

- Preserve [2,662 slope points](results/knots.csv). Four first OFEs end at fraction 0.9999 (190, 432, 446 and 862). Extend their last grade to the toe for plotting only. Integrate piecewise linear grade over model distance, then translate elevations to match the pixel-weighted DEM mean. The line represents the model plane. DEM means and D8 flow distances represent many flowpaths. The channel distance range brackets entry at either end of the receiving reach. Use its midpoint for descriptive correlations.
- Relative position uses the start of the receiver divided by total plane length. Contributing area sums preceding OFEs. Remaining soil length weights each **subsequent** length by one minus estimated outcrop fraction. It gives no measure of hydraulic connectivity. Thirteen entries end at the channel. The other 58 have another OFE below.
- Compare receiver and donor mean grades. The lowest third by absolute difference (up to 7.037 percentage points) gives 24 low-change contacts, with 18 flattening and 29 steepening. The immediate grade at the common boundary is continuous on 70 contacts. Hill 190 has an 8.19 point jump. Shape labels affect only the analysis.
- [Group means](results/groups.csv) average over the 23 weeks first. Weight by receiver area or give each hill one vote within each group, splitting repeated contacts on that hill. Groups can overlap. By receiver area, historical incoming water averaged 82.24 mm at flattening, 77.67 at low-change and 60.29 at steepening contacts. Dividing the same volumes by source area gives 52.74, 49.39 and 41.89 mm respectively.
- [Rank correlations](results/relations.csv) use 68 hill means with average ranks on ties. Incoming volume correlates with source area (+0.73), receiver grade (+0.08) and channel distance (+0.11). Receiving depth correlates with relative position (+0.63) and mean grade change (−0.34). The largest mean weekly volume is 4,636 m³ at hill 396 OFE 2, a plurality receiver. Avoid treating slope alone as a connection criterion.

## Run contract and checks

[Stage and run](replay.py) uses the archived GW8 hill executable at `babcf255` for both arms. The R0 gauge comparison used router `831319f3`. Preserve gridMET ×1.00, distributed D6, Harder–Pomeroy hourly with zero offset, single-layer pack, snow albedo 0.5, frost, Kcb 0.80, initial saturation 0.75 and each mapped basal K. Initial water in mm can change with the profile. Management, erosion coefficients and all non-soil decks stay fixed.

Reconstruct each original profile from the project soil file using terminal survey depth and the D7b 200 mm break. Check every numeric field against A before substituting a local profile, including its own albedo, layer K and anisotropy. Retain the management coefficients even for the shrub on hill 143. B includes previously unused 61786 and 61862 profiles. In [the decks](results/decks.csv) 131 candidate OFEs change labels and 101 change values. Nine further control labels change with equal numeric profiles. [B layers](results/layers.csv) retain the artificial 1,520 mm mineral profile on 61829 despite mapped lithic bedrock at 0 cm. The profile has 632.5 mm saturated storage.

[Reduce](reduce.py) reads all 8,766 days per hill, checks the calendar, area, nonnegative water stocks and exports and zero tile flow. Surface and lateral handoff volumes divided by hill area give the two exported depths. Basal recharge stays separate. Internal lateral depths use each OFE’s own area. September water averages daily closing SoilWaterTotal. ET sums Ep, Es and Er. The liquid column uses RM. Peak in the event CSV is the largest daily surface depth.

- All 102 [A pass hashes](results/histories_A.csv) match GW8. The four A reductions (histories, annual, daily windows and local windows) also reproduce the archive byte for byte. All 43 [B passes](results/histories_B.csv) with unchanged numerical profiles match A.
- The native [A](results/audit_A.csv) and [B](results/audit_B.csv) surface, soil, link, lateral and hill ledgers met their per-run bounds. Maximum absolute daily hill residual was 4.15 × 10⁻¹⁰ m³ or less, maximum cumulative drift 1.19 × 10⁻⁷ m³ or less. Rounded daily reporting gives up to 0.000291 m³ difference between neighboring lateral volumes and 0.000028 mm between reported and handoff depths. Those diagnostics omit mobile surface stocks and cannot replace the native ledgers.
- [Independent check](verify.py) compares all 1,633 historical receiver-weeks to R0. It selects dates directly from recharge Parquet, sums volumes before area conversion and reproduces each weighted event total within 5 × 10⁻¹⁰ mm. A fresh reduction from both completed runs reproduced all tables.
- Twelve threads per arm, overlapping runs on this host. A used 800.61 s elapsed, 5,456.84 CPU seconds and 617,268 KiB peak RSS. B used 912.80 s, 6,140.65 CPU seconds and 667,864 KiB. These are study costs under contention. No performance comparison or production change is proposed.

## Reproduction

Use the [project Python](../../../python.md). The recorded run used Python 3.12.3, pandas 3.1.2, DuckDB 1.5.6 and PyArrow 26.0.1. From the repository root, verify both frozen reductions and render without network access or simulation.

```sh
D=docs/work-packages/20261229_rock_outcrop/r1
PY=$PWD/.venv/bin/python
R=$(mktemp -d)
uv pip install --python "$PY" --target "$R/lib" numpy==2.6.0 rasterio==1.5.2 playwright==1.66.1
export PYTHONPATH="$R/lib"
(cd "$D/../r0/results" && sha256sum --quiet -c outputs.sha256)
(cd "$D/results" && sha256sum --quiet -c outputs.sha256)
(cd "$D" && sha256sum --quiet -c evidence.sha256)
"$PY" -B "$D/report.py" "$D/results" "$R/hillslopes.html"
cmp "$D/hillslopes.html" "$R/hillslopes.html"
```

For a manual full replay use fresh scratch on a host with the original archive. The [history manifest](results/history.sha256) uses logical roots gw8 and project. Compare before running. Use the frozen cover tables or follow the [cover rebuild](../cover.md#r1-reconstruction) immediately after staging.

```sh
I=/workdir/scratch/forest-gw8.cUfVUdSA
C=/wc1/runs/wa/warming-championship
"$PY" -B "$D/replay.py" "$I" "$C" "$R" stage
cmp "$R/results/history.sha256" "$D/results/history.sha256"
cp "$D"/results/{cedar,blackwood}_*.csv "$R/results/"
"$PY" -B "$D/terrain.py" "$R" "$I"
for arm in A B; do
  "$PY" -B "$D/replay.py" "$I" "$C" "$R" "$arm"
  "$PY" -B "$D/reduce.py" "$R" "$I" "$arm"
done
"$PY" -B "$D/reduce.py" "$R" "$I" compare
"$PY" -B "$D/verify.py" "$R"
(cd "$R/results" && sha256sum --quiet -c "$OLDPWD/$D/results/outputs.sha256")
```

To reduce the archived control instead, run the A reduction with an extra `archive` argument in separate scratch with the staged results. The [browser check](browser.py) takes a Chromium executable path followed by the standalone file and optionally its local Pages URL. It exercises maps, plots, selectors, controls, downloads and keyboard navigation at 1,300 and 390 pixels. [Report generator](report.py) and [template](viewer.html) embed the shared theme and reduced data.

**Next decision.** Review A and B before R2. Start with a conservative zero-depth receiver on an analytical plane, then carry the entire cohort through contact and fraction contrasts. Use 149 and 793 to bound the effects of terminal versus interior exposure. Keep 612 and 733 to detect a soil reassignment effect masquerading as a geological effect. Preserve vegetation and defer armor to R3.
