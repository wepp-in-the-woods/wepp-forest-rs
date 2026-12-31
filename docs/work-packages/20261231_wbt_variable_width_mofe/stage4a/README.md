# Stage 4a · Geometry, antecedent storage and export

[Report](hillslopes.html) · [Study data](data.json) · [Stage roadmap](../package.md)

Study and report revision 1, 31 December 2026. This is an experiment on Blackwood terrain using constructed rain. It measures modeled effects on individual hillslopes. It cannot establish improvement against observed outlet flow.

## What changed on the narrowing head

WBT 191 (WEPP 31) spans 4.95 ha. From divide to channel its five bands contain 19, 18, 8, 5 and 5 pixels. The rectangular control represents 690 m at 71.7 m wide. G2 spans 757.3 m, narrowing from 112.9 to 29.7 m. The matched diagnostic uses that same longer profile at 65.4 m width. Its difference from G2 isolates the redistribution of area along the profile.

| Response at five elements | Rectangle | Matched | G2 |
| --- | ---: | ---: | ---: |
| Two-hour pulse, day-seven surface export (mm) | 11.63 | 10.99 | 13.81 |
| Wet sequence, day-seven surface export (mm) | 80.20 | 81.51 | 77.40 |
| Wet sequence, day-seven lateral export (mm) | 4.86 | 4.44 | 2.02 |
| Wet sequence, day-seven soil return (mm) | 4.07 | 4.01 | 8.88 |
| Wet sequence, day-seven sediment leaving toe (kg) | 3,055 | 3,812 | 5,237 |
| Wet sequence, days 7–13 surface export (mm) | 81.93 | 83.25 | 113.15 |
| Same history without day-seven rain, days 7–13 surface export (mm) | 0.001 | 0.001 | 36.234 |
| Increment attributable to adding rain (mm) | 81.93 | 83.25 | 76.92 |

Wet G2 had 608.67 mm opening soil water on day seven versus 615.62 mm for the rectangle. The spatial distribution of storage matters. Under G2 even the omitted-pulse control continued to release surface water. The seven-day contrast in incremental surface response is −5.02 mm, despite a +31.22 mm difference in total surface export. This subtraction measures a paired perturbation, not a tracer fraction. The experiment cannot establish positive pressure or observed groundwater travel time.

The cap also matters. On narrowing side 1883, the wet surface contrast was +0.98 mm at five OFEs and +6.26 mm at three. On widening side 2023, width alone raised day-seven lateral export by 0.60 mm at five OFEs while the full profile change reduced it by 3.48 mm. A general direction of response cannot be inferred from the width ratio alone.

## Design and evidence

The Peridot producer was `976e8c1048653f963a440fae4ab907d01b3053ba` from WEPPpy `dc123cc3c`. Forest-RS was the R13 release build at `39382397689108e288342207c39ab581db890d2d` using distributed hydrology. The recorded input hashes, geometry, 49 eligible hills, selected pixels, 150 histories of summary measurements and 40 timing samples are in the JSON download.

- We regenerated slope and channel distance in scratch from conditioned relief and the masked stream network. The archived WBT distance had 112 missing values and 142 discrepancies above 1 cm. All 29,532 pixels passed after regeneration on the 30 m grid.
- Of 601 hills, 38 heads and 11 sides were all evergreen (NLCD 42) and realized three and five OFEs in both profiles. Before simulating, we ranked the five-band G2 profiles by the sum of their last two widths divided by the sum of the first two. We selected the lowest ratio per landform, the highest on a side and the smallest width coefficient of variation per landform. Ties used ID. “Uniform” denotes this relative control. Only side 2082 has exactly equal widths at five OFEs.
- The target was 60 m with no forced buffer or clipping. G2 distance increases from the channel, with each band open at its near edge and closed at its far edge. The report gives trapezoidal mean gradient from the emitted slope profile. The rectangular profile uses the weighted flowpath convention. Its rounded area differs from mapped area by at most 0.055%. G2 uses pixel area divided by band length. The maximum solver area difference for G2 was below 0.000007%.
- Each hill reused its own archived uniform soil. The management files were evergreen Tah_4899 with Kcb 0.95, p6 for three elements and p360 for five. Treatment was fixed within each profile. The count comparison includes aggregation and count-specific decks. It is not a pure grid refinement study.
- Each run starts on January 1 of a synthetic 366-day 1980 calendar. Daily air temperatures were 20/10 °C and dew point 7 °C. On day seven we used 100 mm in 12 hours after 40 mm per day on days 2–5, or a dry lead-in followed by 140 mm in two hours or 240 mm in 30 minutes. These cases produced no day-seven soil return. We added 100 mm per day on days 2–5 with and without the 100 mm day-seven pulse. Day six and days 8–366 were dry. All 30 wet pairs matched through day six and in opening soil stock on day seven.
- For each run the diagnostic daily CSV matched production byte for byte. Every production surface, soil, link, lateral and hill residual passed its own scale-dependent bound. We reconstructed 219,600 daily OFE balances. Surface supply plus arrivals and soil return equals infiltration, outgoing surface water and change in detention. Upstream export plus opening transit equals arrivals plus closing transit. Soil input includes lateral inflow and infiltration. Outflows include lateral, basal, tile, soil return and signed atmospheric removal. The remainder is stock change.
- The largest absolute whole-hill daily water residual was 4.76 × 10⁻¹¹ m³ or less. Hourly totals reconciled within 5.46 × 10⁻¹² m³. Accepted sediment plus detachment minus deposition and export closed within 1.46 × 10⁻¹¹ kg per element on day seven. The displayed load is hillslope export, before channel transport. The equal-width control reproduced the G2 measurements for all five histories at five elements on 2082.

The five wet-hill median runtimes summed to 1.695 s for rectangles and 2.965 s for G2. Hill 191 took 0.380 versus 1.235 s wall, 0.370 versus 1.230 s CPU and 13.0 versus 14.5 MiB peak RSS. These are alternating serial release runs on one Xeon E5-2697 v2 machine, with tracing disabled. Timing includes startup. The short selected histories cannot establish watershed performance.

## Reproduction

Peridot replay commit `5879f46b6a5ec614f447e24eba44a8386ecc0515` includes the [experiment and commands](https://github.com/wepp-in-the-woods/peridot/tree/5879f46b6a5ec614f447e24eba44a8386ecc0515/docs/work-packages/20261231_wbt_variable_width_mofe/stage4a). Until publication, use the same relative path in the local Peridot task checkout. Replaying the model requires the private project. Rendering the report uses only the archived data and standard library.

From the Forest-RS root, set `python_browser` to a Python with Playwright and `chromium` to an installed Chromium executable. Use a fresh preview directory.

```bash
study=docs/work-packages/20261231_wbt_variable_width_mofe/stage4a
preview=$(mktemp -d)
.venv/bin/python -B "$study/report.py" "$study/data.json" "$preview/check.html"
cmp "$preview/check.html" "$study/hillslopes.html"
.venv/bin/python -B tools/pages/build.py "$preview/wepp-forest-rs"
.venv/bin/python -B tools/pages/check.py "$preview/wepp-forest-rs"
"$python_browser" -B "$study/check.py" "$preview/wepp-forest-rs" "$chromium"
```

The browser check compares all 50 selections with the archived surface exports at 1366 and 390 px, exercises keyboard and pointer selection, checks local links and downloads, and reopens the standalone file offline. The CSV has one row per OFE and repeats the selected profile’s hourly toe exports. Sum only the final OFE’s hourly columns to obtain daily export. Missing first-return hours are blank.

Chromium 147.0.7727.15 passed the local viewer and standalone checks for revision 1. The viewer listed a single study in this package. The 4a producer replay commit was paired with WEPPpy `f7d9088d5` after the study. The paired build passed all four binary provenance and output checks. The tested geometry and model revisions above remain the scientific baseline.
